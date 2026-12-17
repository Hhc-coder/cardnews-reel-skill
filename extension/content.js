(() => {
  const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const visible=e=>e.getClientRects().length;
  const images=()=>Array.from(document.querySelectorAll(
    '[data-testid="generated-image-preview"] img,img[alt*="Generated image"],img[alt*="생성된 이미지"]'));
  async function wait(get,seconds=45){
    for(let i=0;i<seconds;i++){
      const value=get();
      if(value)return value;
      await sleep(1000);
    }
    throw Error('Timed out waiting for ChatGPT');
  }
  async function run(id){
    async function call(op,data){
      const res=await chrome.runtime.sendMessage({id,op,data});
      if(!res || res.error)throw Error('Local collection stopped');
      return res;
    }
    try {
      while(true){
        const {prompt}=await call('next');
        if(!prompt)return;
        const editor=await wait(()=>Array.from(document.querySelectorAll(
          '#prompt-textarea,textarea[data-id="root"],[contenteditable=true][role=textbox]')).find(visible));
        if(document.querySelector('[data-testid="login-button"]'))throw Error('Sign in first');
        if((editor.value||editor.innerText||'').trim())throw Error('Existing draft');
        const before=new Set(images().map(e=>e.currentSrc||e.src));
        editor.focus();
        if(editor.tagName==='TEXTAREA'){
          Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(editor,prompt);
          editor.dispatchEvent(new Event('input',{bubbles:true}));
        } else document.execCommand('insertText',false,prompt);
        const send=await wait(()=>Array.from(document.querySelectorAll('button')).find(b=>
          visible(b)&&!b.disabled&&(b.dataset.testid==='send-button'||/^(Send|Send message|보내기|메시지 보내기)$/.test(b.ariaLabel))));
        if((editor.value||editor.innerText||'').trim()!==prompt.trim())throw Error('Draft changed');
        await call('sent');
        send.click();
        let stable=0,last='';
        const img=await wait(()=>{
          if(document.querySelector('[data-testid="stop-button"]')){stable=0;return;}
          const im=images().find(e=>visible(e)&&e.complete&&e.naturalWidth>=512&&
            e.naturalHeight>e.naturalWidth&&!before.has(e.currentSrc||e.src));
          if(!im){stable=0;return;}
          const src=im.currentSrc||im.src;
          stable=src===last?stable+1:1;last=src;
          return stable>=5 && im;
        },900);
        const canvas=document.createElement('canvas');
        canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
        canvas.getContext('2d').drawImage(img,0,0);
        if((await call('image',canvas.toDataURL('image/png').split(',')[1])).done)return;
      }
    } catch(error){
      console.error(error);
      await call('error',error.name).catch(()=>{});
    }
  }
  chrome.runtime.onMessage.addListener((job,sender,reply)=>{
    if(sender.id!==chrome.runtime.id || !job.id)return;
    reply({ok:true});run(job.id);
  });
})();
