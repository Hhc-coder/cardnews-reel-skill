#!/usr/bin/env python3
"""Card prompts, local slideshow rendering and a publication coordination journal."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def read_plan(path):
    path=Path(path).resolve();plan=json.loads(path.read_text(encoding='utf-8'))
    cards=plan.get('cards',[])
    if not 2<=len(cards)<=12:raise ValueError('Use 2–12 cards')
    if not isinstance(plan.get('caption'),str) or not 0<len(plan['caption'])<=2200:raise ValueError('Caption must contain 1–2200 characters')
    for c in cards:
        for k in ('headline','visual','image'):
            if not isinstance(c.get(k),str) or not c[k].strip():raise ValueError('Missing card '+k)
        if type(c.get('seconds')) not in (int,float) or not 2<=c['seconds']<=12:raise ValueError('Card duration must be 2–12 seconds')
    images=[str((path.parent/c['image']).resolve()) for c in cards]
    if len(set(images))!=len(images):raise ValueError('Use a distinct file for each card')
    return path,plan,images


def prompts(path):
    path,p,_=read_plan(path);folder=path.parent/'prompts';folder.mkdir(exist_ok=True)
    for i,c in enumerate(p['cards'],1):
        text=(f"Create one finished vertical 9:16 card-news image, card {i} of {len(p['cards'])}. "
              f"Use the same typography and layout system as the other cards in this conversation. "
              f"Style: {p.get('style','Clean editorial design')}. Visual: {c['visual']}. "
              f"Language: {p.get('language','English')}. Exact headline: {json.dumps(c['headline'],ensure_ascii=False)}. "
              f"Exact body: {json.dumps(c.get('body',''),ensure_ascii=False)}. "
              "Large readable text, strong contrast; keep essential content out of the bottom 20% and right 12%. "
              "No extra words, watermarks, logos or narration subtitles. Generate the image now.")
        (folder/f'{i:02}.txt').write_text(text,encoding='utf-8')
    return str(folder)


def atomic(path,value):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)


def render(path,output,music=None):
    from PIL import Image
    path,p,images=read_plan(path);output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    ffmpeg,ffprobe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    journal=output/'publication.json'
    if journal.exists() and json.loads(journal.read_text()).get('state') in ('submitting','published'):
        raise ValueError('Output is already submitted; use a new output folder for a revision')
    digest=hashlib.sha256(path.read_bytes())
    for file in images:
        with Image.open(file) as im:
            if im.width<512 or im.height<768 or im.width>=im.height:raise ValueError('Use portrait cards at least 512×768')
            im.verify()
        digest.update(Path(file).read_bytes())
    if music:
        music=Path(music).resolve();digest.update(music.read_bytes())
    duration=sum(c['seconds'] for c in p['cards'])
    with tempfile.TemporaryDirectory(prefix='cardnews-') as temp:
        temp=Path(temp);concat=[]
        for i,(file,c) in enumerate(zip(images,p['cards'])):
            # Normalize size before concat; fixed safe local filenames avoid concat quoting issues.
            with Image.open(file) as im:
                from PIL import ImageOps
                ImageOps.pad(ImageOps.exif_transpose(im).convert('RGB'),(1080,1920),color='#111111').save(temp/f'{i:02}.png')
            concat.extend([f"file '{i:02}.png'",f"duration {c['seconds']}"])
        concat.append(f"file '{len(images)-1:02}.png'")
        listing=temp/'frames.txt';listing.write_text('\n'.join(concat)+'\n')
        target=temp/'reel.mp4'
        cmd=[ffmpeg,'-y','-v','error','-f','concat','-safe','1','-i',str(listing)]
        if music:cmd+=['-stream_loop','-1','-i',str(music)]
        cmd+=['-map','0:v:0']
        if music:cmd+=['-map','1:a:0','-af',f'volume=0.20,afade=t=in:d=0.5,afade=t=out:st={max(0,duration-1)}:d=1','-c:a','aac','-b:a','192k']
        else:cmd+=['-an']
        cmd+=['-vf','fps=24','-t',str(duration),'-c:v','libx264','-threads','2','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
        subprocess.run(cmd,check=True,timeout=600)
        if ffprobe:
            actual = float(subprocess.check_output([ffprobe, '-v', 'error', '-show_entries',
                'format=duration', '-of', 'csv=p=0', str(target)]))
        else:
            report = subprocess.run([ffmpeg, '-i', str(target), '-f', 'null', '-'],
                                    capture_output=True, text=True, check=True, timeout=180)
            h, m, sec = re.search(r'Duration: (\d+):(\d+):([\d.]+)', report.stderr).groups()
            actual = int(h)*3600 + int(m)*60 + float(sec)
        if abs(actual-duration) > .15:
            raise RuntimeError('Unexpected video duration')
        shutil.copy2(target,output/'reel.mp4')
    (output/'caption.txt').write_text(p['caption'],encoding='utf-8')
    atomic(output/'manifest.json',{'digest':digest.hexdigest(),'title':p.get('title',''),'cards':len(images),'duration':duration,'narration':False,'timed_subtitles':False,'music':bool(music),'video':str(output/'reel.mp4')})
    return str(output/'reel.mp4')


def record(output,account,state,url=None):
    output=Path(output).resolve();manifest=json.loads((output/'manifest.json').read_text());path=output/'publication.json'
    if not re.fullmatch(r'[A-Za-z0-9_.]{1,30}',account):raise ValueError('Invalid account')
    old=json.loads(path.read_text()) if path.exists() else {}
    if old and (old['account']!=account or old['digest']!=manifest['digest']):raise ValueError('Account or content changed')
    if old.get('state')=='published':raise ValueError('Already published')
    if state=='submitting' and old:raise ValueError('Submission exists; reconcile before retrying')
    if state=='published' and old.get('state')!='submitting':raise ValueError('Record submitting first')
    if state=='published' and not re.fullmatch(r'https://www\.instagram\.com/(?:[A-Za-z0-9_.]+/)?(?:reel|p)/[A-Za-z0-9_-]+/?',url or ''):raise ValueError('Verified Instagram URL required')
    atomic(path,{'account':account,'state':state,'url':url,'digest':manifest['digest']})
    return state


def status(output):
    journal = Path(output) / 'publication.json'
    if journal.exists():
        return json.loads(journal.read_text(encoding='utf-8'))
    return {'state': 'not_submitted'}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['prompts','render','status','record'])
    ap.add_argument('--plan',type=Path);ap.add_argument('--output',type=Path);ap.add_argument('--music',type=Path)
    ap.add_argument('--account');ap.add_argument('--state',choices=['submitting','published']);ap.add_argument('--url');a=ap.parse_args()
    if a.action in ('prompts','render') and not a.plan:ap.error('--plan required')
    if a.action!='prompts' and not a.output:ap.error('--output required')
    if a.action=='prompts':print(prompts(a.plan))
    elif a.action=='render':print(render(a.plan,a.output,a.music))
    elif a.action=='status':print((a.output/'publication.json').read_text() if (a.output/'publication.json').exists() else '{"state":"not_submitted"}')
    elif not a.account or not a.state:ap.error('--account and --state required')
    else:print(record(a.output,a.account,a.state,a.url))

if __name__=='__main__':main()
