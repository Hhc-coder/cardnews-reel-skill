"""Local, user-initiated card production. Browser state stays outside the skill."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import html
import webbrowser
import json
import os
from pathlib import Path
import re
import shutil
import sys

import imageio_ffmpeg
from PIL import Image
from playwright.sync_api import sync_playwright

import cards
import instagram as ig

HOME = Path(os.environ.get("CARDNEWS_HOME", "~/.cardnews-reel")).expanduser().resolve()
CHAT = "https://chatgpt.com/"
EDITOR = '#prompt-textarea:visible, textarea[data-id="root"]:visible'
IMAGES = '[data-testid="generated-image-preview"] img, img[alt*="Generated image"], img[alt*="생성된 이미지"]'


@contextmanager
def browser(service):
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            str(HOME / service), headless=False, chromium_sandbox=True,
            locale="en-US", viewport={"width": 1400, "height": 1000})
        try:
            page = ctx.new_page()
            page.set_default_timeout(20000)
            yield page
        finally:
            ctx.close()


def username(value):
    value = value.strip().removeprefix("@").lower()
    if not re.fullmatch(r"[a-z0-9_][a-z0-9_.]{0,29}", value) or ".." in value:
        raise ValueError("Enter an Instagram username")
    return value


def login():
    with browser("chat") as page:
        page.goto(CHAT, wait_until="domcontentloaded")
        input("Sign in to ChatGPT in the new browser, then press Enter here. ")
        page.goto(CHAT, wait_until="domcontentloaded")
        page.locator(EDITOR).first.wait_for()
        page.locator('[data-testid="accounts-profile-button"], [data-testid="profile-button"], button[aria-label*="profile menu" i], button[aria-label*="프로필 메뉴"]').first.wait_for()
    value = input("Instagram username (Enter for local video only): ").strip()
    if value:
        account = username(value)
        with browser("instagram") as page:
            page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
            input("Sign in to Instagram, then press Enter here. ")
            ig.verify_account(page, account)
        cards.atomic(HOME / "account.json", {"account": account})
    else:
        (HOME / "account.json").unlink(missing_ok=True)
    print("Connected. Publishing still requires --publish ACCOUNT.")


def validate(path):
    with Image.open(path) as im:
        if im.width < 512 or im.height < 768 or im.width >= im.height:
            raise ValueError("Expected a portrait card")
        im.verify()


def generate(page, prompt, path, pending):
    editor = page.locator(EDITOR).first
    editor.wait_for()
    if editor.evaluate("e => (e.value || e.innerText || '').trim()"):
        raise ValueError("Existing draft. Stopped.")
    pictures = page.locator(IMAGES)
    before = pictures.count()
    editor.fill(prompt)
    send = page.locator('[data-testid="send-button"]:visible')
    send.wait_for()
    pending.write_text(path.name)
    send.click()
    image = pictures.nth(before)
    image.wait_for(state="visible", timeout=600000)
    page.wait_for_function(
        """([selector,i]) => {
          const img = document.querySelectorAll(selector)[i];
          return img && img.complete && img.naturalWidth >= 512 &&
            img.naturalHeight > img.naturalWidth &&
            !document.querySelector('[data-testid="stop-button"]');
        }""", arg=[IMAGES, before], timeout=600000)
    image.hover()
    container = image.locator("xpath=ancestor::*[.//button][1]")
    download = container.get_by_role("button", name=re.compile(
        r"^(Download|Download image|이미지 다운로드|다운로드)$", re.I))
    with page.expect_download(timeout=60000) as event:
        if download.count() == 1:
            download.click()
        else:
            page.get_by_role("button", name=re.compile(
                r"^(Download|Download image|이미지 다운로드|다운로드)$", re.I)).last.click()
    tmp = path.with_suffix(".download")
    event.value.save_as(tmp)
    validate(tmp)
    with Image.open(tmp) as im:
        im.convert("RGB").save(path.with_suffix(".tmp"), format="PNG")
    path.with_suffix(".tmp").replace(path)
    tmp.unlink()
    pending.unlink()


def collect(folder, paths):
    pending = folder / "pending.txt"
    if pending.exists():
        raise ValueError(f"Inspect the last ChatGPT request for {pending.read_text()}. "
                         "Save the result into cards/ or confirm it was never sent, "
                         "then remove pending.txt manually.")
    missing = [(i, p) for i, p in enumerate(paths, 1) if not p.exists()]
    if missing:
        with browser("chat") as page:
            page.goto(CHAT, wait_until="domcontentloaded")
            for i, path in missing:
                print(f"Generating card {i}/{len(paths)}", flush=True)
                generate(page, (folder / "prompts" / f"{i:02}.txt").read_text(
                    encoding="utf-8"), path, pending)
    for path in paths:
        validate(path)


def publish(page, output, account, caption):
    if cards.status(output).get("state") != "not_submitted":
        raise ValueError("Publication already attempted. Check Instagram first.")
    ig.verify_account(page, account)
    ig.compose(page, {"video": str(output / "reel.mp4"), "caption": caption})
    if not ig.checked(ig.ai_switch(page)):
        raise ValueError("Missing AI disclosure")
    share = ig.button(page, "share")
    cards.record(output, account, "submitting")
    share.click()
    page.get_by_text(re.compile(ig.N["success"], re.I)).first.wait_for(timeout=240000)
    url = ig.find_post(page, account, caption)
    ig.verify_public_ai(page, url)
    cards.record(output, account, "published", url)
    print(url)


def run(source, account=None):
    raw = source.read_bytes()
    data = json.loads(raw)
    for i, item in enumerate(data["cards"], 1):
        item["image"] = f"cards/{i:02}.png"
    key = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    folder = HOME / "jobs" / key
    (folder / "cards").mkdir(parents=True, exist_ok=True)
    print("Job:", folder, flush=True)
    plan = folder / "plan.json"
    output = folder / "output"
    if account:
        binding = HOME / "account.json"
        if not binding.exists() or json.loads(binding.read_text())["account"] != account:
            raise ValueError("Account mismatch. Run login first.")
    status = cards.status(output)
    if status.get("state") != "not_submitted":
        print(status)
        return
    cards.atomic(plan, data)
    _, story, images = cards.read_plan(plan)
    cards.prompts(plan)
    collect(folder, list(map(Path, images)))
    print(cards.render(plan, output))
    if account:
        with browser("instagram") as page:
            publish(page, output, account, story["caption"])


def dashboard():
    rows = []
    for path in sorted((HOME / "jobs").glob("*/plan.json"),
                       key=lambda file: file.stat().st_mtime, reverse=True):
        folder = path.parent
        data = json.loads(path.read_text(encoding="utf-8"))
        output = folder / "output"
        status = cards.status(output)["state"]
        total = len(data["cards"])
        done = len(list((folder / "cards").glob("*.png")))
        video = output / "reel.mp4"
        if status == "not_submitted":
            status = "Ready" if video.exists() else "Pending" if (folder / "pending.txt").exists() else "In progress"
        title = html.escape(str(data.get("title") or data["caption"])[:100])
        preview = f'<video controls preload="metadata" src="{html.escape(video.as_uri())}"></video>' if video.exists() else ""
        rows.append(f'<article>{preview}<h2>{title}</h2><b>{done}/{total} · {status}</b></article>')
    index = HOME / "studio.html"
    index.write_text("""<!doctype html><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; media-src file:; style-src 'unsafe-inline'">
    <title>Cardnews Reel</title><style>body{background:#111322;color:white;font:16px system-ui;margin:5%}
    main{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:20px}
    article{background:#222538;border-radius:20px;padding:20px;overflow-wrap:anywhere}
    video{width:100%;max-height:52vh}b{color:#8fffd8}h2{font-size:18px}</style>
    <h1>Cardnews Reel</h1><main>""" + ("".join(rows) or "No jobs yet") + "</main>", encoding="utf-8")
    print(index)
    webbrowser.open(index.as_uri())


def main():
    os.umask(0o077)
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("login")
    actions.add_parser("dashboard")
    actions.add_parser("doctor")
    job = actions.add_parser("run")
    job.add_argument("plan", type=Path)
    job.add_argument("--publish", type=username)
    args = parser.parse_args()
    with (HOME / "studio.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == "login":
            login()
        elif args.action == "dashboard":
            dashboard()
        elif args.action == "doctor":
            with sync_playwright() as pw:
                ctx = pw.chromium.launch(headless=True)
                ctx.close()
            print("Chromium OK. FFmpeg:", shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe())
        else:
            run(args.plan, args.publish)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, ig.Stop, OSError) as exc:
        sys.exit(str(exc))
