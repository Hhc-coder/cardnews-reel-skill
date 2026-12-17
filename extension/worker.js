importScripts('local.js');
async function request(path, body) {
  const response = await fetch('http://127.0.0.1:18768/' + path, {
    method:'POST', headers:{'X-Reel-Key':REEL_KEY}, redirect:'error',
    credentials:'omit', body:body || ''
  });
  if (!response.ok) throw Error('Local job unavailable');
  return response.json();
}
let checking=false;
async function poll() {
  if(checking) return;
  checking=true;
  try {
    const job=await request('start');
    if(!job.id) return;
    const tab=await chrome.tabs.create({url:'https://chatgpt.com/',active:true});
    for(let n=0;n<90;n++) {
      await new Promise(resolve=>setTimeout(resolve,1000));
      const info=await chrome.tabs.get(tab.id);
      if(info.status==='complete' && info.url==='https://chatgpt.com/') {
        await chrome.scripting.executeScript({target:{tabId:tab.id},files:['content.js']});
        await chrome.tabs.sendMessage(tab.id,job);
        return;
      }
    }
  } catch { /* No local runner between jobs. */ }
  finally {checking=false;}
}
chrome.runtime.onMessage.addListener((m,sender,reply)=>{
  if(sender.origin!=='https://chatgpt.com' || !sender.tab ||
     !/^(next|sent|image|error)$/.test(m.op) || !/^[a-f0-9]{32}$/.test(m.id)) return;
  request(m.op+'/'+m.id,m.data).then(reply,()=>reply({error:'Runner unavailable'}));
  return true;
});
chrome.alarms.onAlarm.addListener(poll);
chrome.action.onClicked.addListener(poll);
function setup(){chrome.alarms.create('jobs',{periodInMinutes:1});poll();}
chrome.runtime.onInstalled.addListener(setup);
chrome.runtime.onStartup.addListener(setup);
