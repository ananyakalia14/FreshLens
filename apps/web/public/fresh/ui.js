import {e,pair,navText} from './copy.js';
import {layout,views,notFound} from './views.js';
import {queuePut,queueList,queueRemove,saveState,loadState,clearOffline} from './offline.js';
const app = document.getElementById('app');
const bootLoaderHTML = app?.innerHTML || '';
const keys = ['produce','store','storage','supplier','variety','source'];
const preferences = {
  get(key,fallback) { try { return localStorage.getItem(key)||fallback; } catch { return fallback; } },
  set(key,value) { try { localStorage.setItem(key,value); } catch { /* private storage may be disabled */ } }
};
const s = {
  online:navigator.onLine, menu:false, data:null, report:null, queued:0, page:'overview', id:'',
  filter:'all', search:'', lang:preferences.get('freshlens-lang','en'), store:preferences.get('freshlens-store','andheri'),
  importType:'environment', sim:null, scenarios:{}, simParams:{days:28,runs:100,demand:42,delivery:138,restock:3,elasticity:1.5,seed:52,unit_cost:39,unit_price:65},
  impact:{sales:42000,waste:7,recovery:20,subscription:1500}
};
const t = (en,hi) => pair(s,en,hi);
let photo = null, stream = null, preview = '', toastId, syncing = false;
let generation = 0;
let routedSearch = null;
const tidy = () => {
  if (stream) stream.getTracks().forEach(track=>track.stop());
  if (preview) URL.revokeObjectURL(preview);
  preview=''; stream=null; photo=null;
};
function locationState() {
  const [page,id=''] = window.location.hash.slice(1).split('/');
  s.page = Object.hasOwn(views,page)?page:'overview';
  s.id = /^[a-zA-Z0-9_-]+$/.test(id) ? id : '';
}
function render(focus=false) {
  if (!s.data) return;
  tidy();
  document.documentElement.lang = s.lang;
  document.title = `${navText(s,s.page)} | FreshLens`;
  app.setAttribute('aria-busy','false');
  app.innerHTML = layout(s,(views[s.page]||notFound)(s));
  if (focus) document.getElementById('view-heading')?.focus({preventScroll:true});
}
function notify(message,error=false) {
  const root = document.getElementById('toast');
  if (!root) return;
  clearTimeout(toastId);
  const item = document.createElement('div');
  item.className = `toast${error?' error':''}`;
  item.textContent = message;
  root.replaceChildren(item);
  toastId = setTimeout(()=>item.remove(),6500);
}
class ApiError extends Error {
  constructor(message,status) { super(message); this.status=status; }
}
async function api(path,method='GET',data) {
  const body = data instanceof FormData ? data : data===undefined ? undefined : JSON.stringify(data);
  const response = await fetch(path,{method,body,headers:body&&!(data instanceof FormData)?{'Content-Type':'application/json'}:undefined,
    signal:AbortSignal.timeout(45000)});
  const result = await response.json().catch(()=>null);
  if (!response.ok) {
    const message = result?.detail;
    throw new ApiError(typeof message==='string'?message:Array.isArray(message)?message.slice(0,3).map(item=>`${item.loc?.at(-1) ?? ''} ${item.msg}`).join('; '):
      t('The request could not be completed.','अनुरोध पूरा नहीं हुआ।'),response.status);
  }
  if (result===null) throw new ApiError('Expected a JSON response.',502);
  return result;
}
function failure(error) {
  return error instanceof ApiError?error.message:t('FreshLens could not reach the service. Try again when connected.','FreshLens सेवा से नहीं जुड़ पाया। कनेक्शन होने पर फिर प्रयास करें।');
}
async function refresh() {
  const revision = ++generation;
  const data = await api('/api/state');
  if (revision!==generation) return;
  s.data = data;
  if (s.store!=='all'&&!Object.hasOwn(s.data.stores,s.store)) s.store='andheri';
  await saveState(s.data).catch(()=>{});
}
async function refreshBackground() {
  try { await refresh(); render(); }
  catch { /* Retain the local snapshot until the next online refresh. */ }
}
async function modelReport() {
  try { s.report=await api('/api/model-report'); if (s.page==='lab') render(); }
  catch { if (s.page==='lab') notify(t('Model report unavailable offline.','मॉडल रिपोर्ट ऑफ़लाइन उपलब्ध नहीं है।'),true); }
}
async function boot() {
  const started = performance.now();
  const animate = app.querySelector('.boot--loading') && !matchMedia('(prefers-reduced-motion: reduce)').matches;
  locationState();
  try { await refresh(); }
  catch {
    s.data=await loadState().catch(()=>null);
    s.online=false;
    if (!s.data) {
      app.setAttribute('aria-busy', 'false');
      app.innerHTML = `<div class="boot">FreshLens <span>${t('No workspace snapshot is available. Connect to FreshLens and reload.','कार्यक्षेत्र की प्रति उपलब्ध नहीं है। FreshLens से जुड़कर फिर लोड करें।')}</span><p><button type="button" class="btn" data-click="reload">${t('Retry','फिर कोशिश करें')}</button></p></div>`;
      return;
    }
  }
  s.queued = (await queueList().catch(()=>[])).length;
  const introTime = 1600 - (performance.now() - started);
  if (animate && introTime > 0) await new Promise(resolve => setTimeout(resolve, introTime));
  render();
  if (s.page==='lab') void modelReport();
  if (s.online) void sync();
}
async function navigate() {
  const old=s.page;
  locationState();
  if (old !== s.page) {
    s.filter = 'all';
    s.search = s.page === 'batches' ? routedSearch ?? '' : '';
  }
  routedSearch = null;
  s.menu=false;
  if (old !== 'overview' && s.page === 'overview' && bootLoaderHTML && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    app.setAttribute('aria-busy', 'true');
    app.innerHTML = bootLoaderHTML;
    await new Promise(resolve => setTimeout(resolve, 900));
  }
  render(true);
  window.scrollTo(0,0);
  if (s.page==='lab'&&!s.report) await modelReport();
}
function viewPhoto(blob) {
  photo=blob;
  if (stream) stream.getTracks().forEach(track=>track.stop());
  stream=null;
  if (preview) URL.revokeObjectURL(preview);
  preview=URL.createObjectURL(blob);
  const view=document.querySelector('[data-camera-view]');
  const overlay=view?.querySelector('.overlay');
  if (view) {
    const image=new Image();
    image.src=preview;
    image.alt=t('Selected produce photo','चुनी हुई उत्पाद फ़ोटो');
    view.replaceChildren(image,...(overlay?[overlay]:[]));
  }
  const shutter=document.querySelector('[data-click=shutter]');
  if (shutter) shutter.hidden=true;
}
async function imageBlob(input) {
  if (!input || input.size>25_000_000) throw new ApiError(t('Choose a photo smaller than 25 MB.','25 MB से छोटी फ़ोटो चुनें।'),422);
  let image;
  try { image=await createImageBitmap(input); }
  catch { throw new ApiError(t('Choose a readable JPEG, PNG or WebP photo.','सही JPEG, PNG या WebP फ़ोटो चुनें।'),422); }
  try { return await compress(image,image.width,image.height); }
  finally { image.close(); }
}
async function compress(image,width,height) {
  const scale=Math.min(1,1280/Math.max(width,height));
  const canvas=document.createElement('canvas');
  canvas.width=Math.max(1,Math.round(width*scale));
  canvas.height=Math.max(1,Math.round(height*scale));
  const context=canvas.getContext('2d',{alpha:false,willReadFrequently:true});
  context.drawImage(image,0,0,canvas.width,canvas.height);
  const quality=document.querySelector('[data-quality]');
  if (quality) {
    const small=document.createElement('canvas');
    small.width=40;small.height=40;
    const tiny=small.getContext('2d',{willReadFrequently:true});
    tiny.drawImage(canvas,0,0,40,40);
    const pixels=tiny.getImageData(0,0,40,40).data;
    let sum=0;
    for (let offset=0;offset<pixels.length;offset+=4) sum+=(pixels[offset]*.2126+pixels[offset+1]*.7152+pixels[offset+2]*.0722);
    const exposure=sum/(1600*255);
    quality.textContent=exposure<.24?t('Image looks dark. Better lighting may help.','फ़ोटो अंधेरी लगती है। बेहतर रोशनी उपयोग करें।'):
      exposure>.82?t('Image looks overexposed. Try softer light.','फ़ोटो बहुत उजली लगती है। हल्की रोशनी आज़माएँ।'):
        t('Photo ready. FreshLens will also check blur, framing, and reference card.','फ़ोटो तैयार। FreshLens धुंधलापन, फ़्रेम और कार्ड की जाँच करेगा।');
  }
  for (const level of [.82,.72,.59,.46]) {
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',level));
    if (blob&&blob.size<=(level===.46?1_200_000:310_000)) return blob;
  }
  throw new ApiError(t('The image could not be compressed.','फ़ोटो को कंप्रेस नहीं किया जा सका।'),422);
}
async function openCamera(el) {
  if (!navigator.mediaDevices?.getUserMedia) throw new ApiError(t('Camera needs localhost or HTTPS. Choose a photo instead.','कैमरे के लिए localhost या HTTPS चाहिए। फ़ोटो चुनें।'),422);
  stream?.getTracks().forEach(track=>track.stop());
  try {
    const candidate=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
    if (!el.isConnected) { candidate.getTracks().forEach(track=>track.stop()); return; }
    stream=candidate;
  } catch { throw new ApiError(t('Camera permission unavailable. Choose a photo instead.','कैमरा अनुमति उपलब्ध नहीं है। फ़ोटो चुनें।'),422); }
  const camera=document.querySelector('[data-camera-view]');
  const overlay=camera.querySelector('.overlay');
  const video=document.createElement('video');
  video.autoplay=true;video.playsInline=true;video.muted=true;video.srcObject=stream;
  camera.replaceChildren(video,overlay);
  const shutter=document.querySelector('[data-click=shutter]');
  shutter.hidden=false;
  shutter.focus();
}
async function snap() {
  const video=document.querySelector('video');
  if (!video?.videoWidth) throw new ApiError(t('Wait until the camera preview is ready.','कैमरा प्रीव्यू तैयार होने का इंतज़ार करें।'),422);
  viewPhoto(await compress(video,video.videoWidth,video.videoHeight));
}
function details(job) {
  const form=new FormData();
  if (job.photo) form.append('image',job.photo,'produce.jpg');
  Object.entries(job.fields).forEach(([key,value])=>form.append(key,value));
  form.append('id',job.key);
  return form;
}
async function capture(route,fields,blob,immediate=false) {
  const key = 'OB-'+(globalThis.crypto?.randomUUID?.()||`${Date.now()}-${Math.random().toString(36).slice(2)}`);
  const job={key,route,fields:{...fields,at:new Date().toISOString()},photo:blob};
  if (immediate || (s.online&&navigator.onLine)) {
    try { return await api(route,'POST',details(job)); }
    catch (error) { if (immediate || (error instanceof ApiError && error.status<500)) throw error; }
  }
  try { await queuePut(job); }
  catch { throw new ApiError(t('The device could not save this photo offline.','डिवाइस इस फ़ोटो को ऑफ़लाइन सेव नहीं कर पाया।'),422); }
  s.queued=(await queueList()).length;
  return null;
}
async function sync() {
  if (syncing||!s.online) return;
  syncing=true;
  let added=0, failed=0;
  try {
    const jobs=await queueList();
    for (const job of jobs) {
      try { await api(job.route,'POST',details(job)); await queueRemove(job.key); added++; }
      catch (err) {
        if (err instanceof ApiError && err.status<500) failed++;
        else break;
      }
    }
    s.queued=(await queueList()).length;
    if (added) await refresh();
    if (added||failed) {
      render();
      notify(failed?t(`${added} synced; ${failed} need review. Admin reset clears the queue.`,`${added} सिंक हुए, ${failed} की समीक्षा करें। एडमिन रीसेट कतार साफ़ करता है।`):
        t(`${added} observations synced.`,`${added} अवलोकन सिंक हुए।`),Boolean(failed));
    }
  } catch { /* Keep unacknowledged jobs for a later retry. */ }
  finally { syncing=false; }
}
function changeEventKind(select) {
  const form=select.form, kind=select.value;
  form.querySelector('[data-quantity]').disabled=!['sale','disposal'].includes(kind);
  form.querySelector('[data-zone]').disabled=kind!=='movement';
  form.querySelector('[data-intervention]').disabled=kind!=='action';
}
const isoField = value => value?new Date(value).toISOString():undefined;
const nums = data => Object.fromEntries(Object.entries(data).map(([key,value])=>[key,Number(value)]));
const go = hash => { if (window.location.hash==='#'+hash) render(); else window.location.hash=hash; };
async function notifyAfterRefresh(message) { await refresh(); render(); notify(message); }

app.addEventListener('change',async event=>{
  const target=event.target;
  if (target.matches('[data-store]')) {
    s.store=target.value; preferences.set('freshlens-store',s.store); s.menu=false; render();
    document.querySelector('[data-store]')?.focus();
  } else if (target.matches('[data-event-kind]')) changeEventKind(target);
  else if (target.matches('[data-photo]')&&target.files[0]) {
    try { const blob=await imageBlob(target.files[0]); if (target.isConnected) viewPhoto(blob); }
    catch (err) { notify(failure(err),true); }
  }
});
app.addEventListener('click',async event=>{
  const skip=event.target.closest('.skip');
  if (skip) { event.preventDefault(); document.getElementById('main-content')?.focus(); return; }
  const button=event.target.closest('[data-click]');
  if (!button) return;
  const {click,value,id}=button.dataset;
  try {
    if (click==='reload') return void boot();
    if (click==='language') {
      s.lang=s.lang==='hi'?'en':'hi'; preferences.set('freshlens-lang',s.lang); render();
      document.querySelector('[data-click=language]')?.focus();
    }
    if (click==='mobile-menu') { s.menu=!s.menu; render(); document.querySelector('[data-click=mobile-menu]')?.focus(); }
    if (click==='filter'||click==='import-type') {
      if (click==='filter') s.filter=value; else s.importType=value;
      render(); document.querySelector(`[data-click="${click}"][data-value="${value}"]`)?.focus();
    }
    if (click==='camera') await openCamera(button);
    if (click==='shutter') await snap();
    if (click==='sample') {
      button.disabled=true;
      const result=await capture(`/api/batches/${id}/scan`,{demo:'1'},null);
      if (result) await refresh();
      go(`batch/${id}`); if (!result) setTimeout(()=>notify(t('Observation queued.','अवलोकन कतार में है।')),150);
    }
    if (click==='jump-event') {
      const form=document.querySelector('[data-form=event]');
      const select=form.querySelector('[data-event-kind]');
      select.value='action'; changeEventKind(select);
      form.scrollIntoView({block:'center'}); select.focus({preventScroll:true});
    }
    if (click==='demo-stream') {
      button.disabled=true; await api('/api/demo/stream','POST');
      await notifyAfterRefresh(t('Simulated inventory sale recorded.','सिम्युलेटेड बिक्री दर्ज हुई।'));
    }
    if (click==='delete'||click==='reset') {
      const reset=click==='reset';
      if (!window.confirm(reset?t('Replace records with the original demo data?','रिकॉर्ड को मूल डेमो डेटा से बदलें?'):
         t('Delete all shared inventory and photo records?','साझा स्टॉक और फ़ोटो रिकॉर्ड हटाएँ?'))) return;
      button.disabled=true;
      await api('/api/admin/reset','POST',{confirm:reset?'RESET':'DELETE'});
      await clearOffline().catch(()=>{});
      s.queued=0; s.scenarios={}; s.sim=null;
      await notifyAfterRefresh(reset?t('Demo data restored.','डेमो डेटा बहाल हुआ।'):t('Records deleted.','रिकॉर्ड हटाए गए।'));
    }
  } catch (err) { notify(failure(err),true); }
  finally { button.disabled=false; }
});
app.addEventListener('submit',async event=>{
  const form=event.target;
  if (!form.matches('[data-form]')) return;
  event.preventDefault();
  const {form:kind,id}=form.dataset;
  const button=form.querySelector('button[type=submit]');
  if (button) button.disabled=true;
  const data=Object.fromEntries(new FormData(form));
  try {
    if (kind==='global-search') {
      const query = data.search.trim();
      s.filter = 'all';
      if (s.page === 'batches') { s.search = query; render(true); }
      else { routedSearch = query; go('batches'); }
      return;
    }
    if (kind==='batch') {
      const body=Object.fromEntries(keys.filter(k=>k in data).map(k=>[k,data[k]]));
      ['qty','demand','cost','price'].forEach(key=>{body[key]=Number(data[key]);});
      body.arrivalAt=isoField(data.arrivalAt);body.harvestAt=isoField(data.harvestAt);body.simulated=data.simulated==='on';
      const value=await api('/api/batches','POST',body);
      await refresh(); go(`scan/${value.id}`);
    } else if (kind==='scan'||kind==='specimen-photo') {
      const blob=photo||(data.photo?.size?await imageBlob(data.photo):null);
      if (!blob) throw new ApiError(t('Choose a photo first.','पहले फ़ोटो चुनें।'),422);
      const route=kind==='scan'?`/api/batches/${id}/scan`:`/api/specimens/${id}/capture`;
      delete data.photo;
      const result=await capture(route,data,blob,kind==='specimen-photo');
      if (result) await refresh();
      if (kind==='scan') go(`batch/${id}`); else render();
      setTimeout(()=>notify(result?t('Observation saved.','अवलोकन सेव हुआ।'):t('Observation queued for sync.','अवलोकन सिंक कतार में है।')),150);
    } else if (kind==='event') {
      if (data.qty!==undefined) data.qty=Number(data.qty);
      data.at=isoField(data.at);
      await api(`/api/batches/${id}/events`,'POST',data);
      await notifyAfterRefresh(t('Timeline updated.','समयरेखा अपडेट हुई।'));
    } else if (kind==='scenario') {
      s.scenarios[id]=await api(`/api/batches/${id}/scenario`,'POST',nums(data));render();
    } else if (kind==='sim') {
      s.simParams=nums(data);s.sim=await api('/api/simulate','POST',s.simParams);render();
    } else if (kind==='impact') {
      s.impact=nums(data);render();
    } else if (kind==='specimen') {
      data.startAt=isoField(data.startAt);data.batchId=data.batchId||null;
      const result=await api('/api/specimens','POST',data);
      await refresh();go(`specimen/${result.id}`);
    } else if (kind==='label') {
      await api(`/api/specimens/${id}/label`,'POST',{at:isoField(data.at)});
      await notifyAfterRefresh(t('Visible spoilage label saved.','दिखाई देने वाले खराबपन का लेबल सेव हुआ।'));
    } else if (kind==='import') {
      const result=await api(`/api/import/${id}`,'POST',new FormData(form));
      await notifyAfterRefresh(t(`${result.imported} imported, ${result.duplicate} duplicates.`,`${result.imported} आयात हुए, ${result.duplicate} डुप्लिकेट।`));
    } else if (kind==='role') {
      await api('/api/session','POST',data);
      await notifyAfterRefresh(t('Demo role updated.','डेमो भूमिका अपडेट हुई।'));
    } else if (kind==='settings') {
      await api('/api/settings','PATCH',nums(data));
      await notifyAfterRefresh(t('Decision settings saved.','निर्णय सेटिंग सेव हुई।'));
    }
  } catch (err) { notify(failure(err),true); }
  finally { if (button) button.disabled=false; }
});
window.addEventListener('hashchange',()=>void navigate());
window.addEventListener('keydown',event=>{ if (event.key==='Escape'&&s.menu) { s.menu=false; render(); document.querySelector('[data-click=mobile-menu]')?.focus(); } });
window.addEventListener('offline',()=>{s.online=false;if (s.data&&!photo&&!stream) render();});
window.addEventListener('online',async()=>{s.online=true; if (!s.data) return void boot(); if (!photo&&!stream) await refreshBackground(); await sync();});
window.addEventListener('pagehide',tidy);
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(()=>{});
void boot();
