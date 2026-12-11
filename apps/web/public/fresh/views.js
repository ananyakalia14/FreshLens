import {nav,e,i,pair,word,navText,n,rs,dateText,dayValue,produceName,actionName,storeName,produceIcon,simBadge,badge} from './copy.js';
const text = pair;
const heading = (s,key,subtitle='',actions='') => `<header class="heading"><div><h1 id="view-heading" tabindex="-1">${navText(s,key)}</h1>${subtitle ? `<p>${subtitle}</p>`:''}</div>${actions ? `<div class="inline">${actions}</div>`:''}</header>`;
const btn = (label,href,icon='',type='') => `<a class="btn ${type}" href="${e(href)}">${icon?i(icon):''}${label}</a>`;
const arrowFillBtn = (label,href,variant='primary') => `<a class="arrow-fill-btn arrow-fill-btn--${variant}" href="${e(href)}"><span class="arrow-fill-base">${label}</span><span class="arrow-fill-bg" aria-hidden="true"></span><span class="arrow-fill-overlay" aria-hidden="true"><span>${label}</span></span><span class="arrow-fill-circle" aria-hidden="true"><span class="arrow-in">${i('arrow')}</span><span class="arrow-out">${i('arrow')}</span></span></a>`;
const actionBtn = (label,action,type='',icon='',extra='') => `<button type="button" class="btn ${type}" data-click="${action}" ${extra}>${icon?i(icon):''}${label}</button>`;
const cardHead = (title,subtitle='',extra='') => `<div class="card-head"><div><h2>${title}</h2>${subtitle?`<p>${subtitle}</p>`:''}</div>${extra}</div>`;
const pick = (items,value) => items.map(([key,label])=>`<option value="${e(key)}"${String(key)===String(value)?' selected':''}>${e(label)}</option>`).join('');
const field = (caption, control, full=false) => `<label class="field${full?' full':''}">${caption}${control}</label>`;
const input = (name,type='text',value='',attrs='') => `<input name="${name}" type="${type}" value="${e(value)}" ${attrs}>`;
const select = (name,items,value,attrs='') => `<select name="${name}" ${attrs}>${pick(items,value)}</select>`;
const submit = label => `<button class="btn submit" type="submit">${label}</button>`;
const options = (s,group) => group === 'produce' ? Object.keys(s.data.catalogue).map(key=>[key,produceName(s,key)]) :
  group === 'stores' ? Object.keys(s.data.stores).map(key=>[key,storeName(s,key)]) :
  group === 'zones' ? Object.entries(s.data.zones).map(([key,z])=>[key,`${storeName(s,z.store)} · ${word(s,z.storage)}`]) :
  [['ambient',word(s,'ambient')],['cold',word(s,'cold')]];
const localDT = () => {
  const at = new Date();
  return new Date(at.valueOf() - at.getTimezoneOffset()*60000).toISOString().slice(0,16);
};
const empty = message => `<p class="empty">${message}</p>`;
const auth = s => `<div class="callout">${text(s,'Demo roles use shared, local data. Switch to Admin for data export, reset, and deletion.','डेमो भूमिकाएँ साझा स्थानीय डेटा का उपयोग करती हैं। निर्यात, रीसेट और हटाने के लिए एडमिन चुनें।')}</div>`;
const batchLookup = (s,id) => s.data.batches.find(batch=>batch.id===id);
const rowLookup = (s,id) => s.data.decisions.rows.find(row=>row.id===id);
const storeRows = s => s.data.decisions.rows.filter(row=>s.store==='all'||batchLookup(s,row.id)?.store===s.store);
const statusCounts = rows => Object.fromEntries(['sell-now','soon','watch','healthy'].map(key=>[key,rows.filter(row=>row.qty>0&&row.bucket===key).length]));
const whatsApp = (s,batch,row) => `https://wa.me/?text=${encodeURIComponent(text(s,
  `FreshLens demo recommendation for ${produceName(s,batch.produce)} (${batch.id}, ${storeName(s,batch.store)}): ${actionName(s,row)}. Estimated visible-quality life: ${row.prediction.rsl_days.p50} days. Heuristic demo estimate. Inspect before handling near-expiry stock.`,
  `FreshLens डेमो ${produceName(s,batch.produce)} (${batch.id}, ${storeName(s,batch.store)}): ${actionName(s,row)}। अनुमानित शेष समय ${row.prediction.rsl_days.p50} दिन। कार्रवाई से पहले स्टॉक जाँचें।`))}`;
const navLink = (s,key) => `<a class="nav-link" href="#${key}" title="${e(navText(s,key))}" ${s.page===key?'aria-current="page"':''}>${i(nav[key][2])}<span class="nav-label">${navText(s,key)}</span></a>`;

function chart(series, label, opts={}) {
  const groups = series.filter(item=>item.values.some(value=>typeof value==='number'&&Number.isFinite(value)));
  if (!groups.length) return empty(e(label));
  const max = Math.max(1,...groups.flatMap(item=>item.values).filter(value=>typeof value==='number'));
  const w = 320, h = opts.spark ? 96 : 140;
  const step = (w - 28) / Math.max(1,...groups.map(item=>item.values.length-1));
  const y = value => h - 16 - Math.max(0,value) / max * (h - 28);
  const points = (values) => values.map((value,k)=>typeof value==='number'?[14+k*step,y(value)]:null);
  const rules = [0,.25,.5,.75,1].map(t=>`<line x1="14" x2="${w-14}" y1="${y(t*max)}" y2="${y(t*max)}" stroke="${opts.spark?'#9ab69b':'#e2eadf'}" stroke-width=".6" vector-effect="non-scaling-stroke"/>`).join('');
  const lines = groups.map((item,index)=>{
    const pts = points(item.values);
    const segments = pts.reduce((all,pt,k)=>{
      if (pt) all.push(`${!k||!pts[k-1]?'M':'L'}${pt.map(v=>v.toFixed(1)).join(' ')}`);
      return all;
    },[]).join(' ');
    const valid = pts.filter(Boolean), last = valid.at(-1);
    const area = opts.spark && index===0 && valid.length>1 ? `<polygon points="${valid[0][0]},${h-16} ${valid.map(o=>o.join(',')).join(' ')} ${last[0]},${h-16}" fill="#d9f38b" opacity=".12"/>` : '';
    return `${area}<path d="${segments}" stroke="${item.color}" fill="none" stroke-width="${opts.spark?2.65:2.4}" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round"/>`+
      (opts.spark&&last?`<circle cx="${last[0]}" cy="${last[1]}" r="4.9" fill="#d9f38b" stroke="#234a34" stroke-width="1.5"/>`:'');
  }).join('');
  return `<svg class="${opts.spark?'spark':'chart'}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="${e(label)}">${rules}${lines}</svg>`+
    (opts.spark?'':`<div class="legend">${groups.map(item=>`<span style="--series:${item.color}">${e(item.name)} · ${n(item.values.filter(v=>typeof v==='number').at(-1),1)}</span>`).join('')}</div>`);
}

function layout(s, view) {
  const ops = ['vision', 'overview', 'batches', 'actions', 'simulate'];
  const signal = ['studio', 'sensors'];
  const stores = [...options(s, 'stores'), ['all', text(s, 'All stores', 'सभी स्टोर')]];
  const online = s.online ? text(s, 'Connected', 'कनेक्टेड') : text(s, 'Offline', 'ऑफ़लाइन');
  const searchLabel = text(s, 'Search produce or batch ID', 'उत्पाद या बैच आईडी खोजें');
  const selected = s.page === 'batch' ? 'batches' : s.page === 'scan' ? 'new' : s.page;
  const navSections = `<div class="nav-title">${text(s, 'Retail workspace', 'रिटेल कार्यक्षेत्र')}</div>
        ${ops.map(key => navLink(s, key)).join('')}
        <div class="nav-title">${text(s, 'Data & evidence', 'डेटा और प्रमाण')}</div>
        ${signal.map(key => navLink(s, key)).join('')}`;
  const profileCard = `<div class="sidebar-footer"><div class="profile"><span class="avatar" aria-hidden="true">FL</span><div class="profile-meta"><strong>${word(s, s.data.role)}</strong><div class="small">${text(s, 'Demo workspace', 'डेमो कार्यक्षेत्र')}</div></div></div></div>`;
  const menu = s.menu ? `<div class="mobile-menu" id="mobile-link-menu" role="dialog" aria-modal="true" aria-label="${text(s, 'Navigation menu', 'नेविगेशन मेनू')}">
    <div class="mobile-menu-top">
      <div class="mobile-menu-head">
        <a class="brand" href="#overview" aria-label="FreshLens"><img src="/fresh/logo.png" width="38" height="38" alt=""><span>FreshLens</span></a>
        <button type="button" class="mobile-menu-close" data-click="mobile-menu" aria-label="${text(s, 'Close navigation', 'नेविगेशन बंद करें')}">${i('close')}</button>
      </div>
      <nav aria-label="${text(s, 'Mobile full navigation', 'मोबाइल पूर्ण नेविगेशन')}">${navSections}</nav>
    </div>
    ${profileCard}
  </div>` : '';

  return `<a class="skip" href="#main-content">${text(s, 'Skip to content', 'कंटेंट पर जाएँ')}</a>
  <div class="frame">
    <header class="topbar">
      <a class="brand" href="#overview" aria-label="FreshLens"><img src="/fresh/logo.png" width="54" height="54" alt=""><span>FreshLens</span></a>
      <div class="site-switch">${i('shop')}<div><label for="store-switch">${text(s, 'Active store', 'सक्रिय स्टोर')}</label>${select('store', stores, s.store, 'id="store-switch" data-store')}</div></div>
      <form class="top-search" data-form="global-search" role="search">
        <button type="submit" aria-label="${text(s, 'Search', 'खोजें')}">${i('search')}</button>
        <input type="search" name="search" aria-label="${searchLabel}" placeholder="${searchLabel}" value="${s.page === 'batches' ? e(s.search) : ''}">
      </form>
      <div class="top-actions">
        <button class="english" type="button" data-click="language" aria-label="${text(s, 'Switch to Hindi', 'English चुनें')}">${s.lang === 'hi' ? 'EN' : 'हिन्दी'}</button>
      </div>
    </header>
    <aside class="sidebar">
      <nav aria-label="${text(s, 'Main navigation', 'मुख्य नेविगेशन')}">
        ${navSections}
      </nav>
      ${profileCard}
    </aside>
    <main class="main" id="main-content" tabindex="-1">
      ${view}
    </main>
    <nav class="mobile-nav" aria-label="${text(s, 'Mobile navigation', 'मोबाइल नेविगेशन')}">
      ${['overview', 'batches', 'actions', 'new'].map(key => `<a href="#${key}" ${selected === key ? 'aria-current="page"' : ''}>${i(nav[key][2])}${key === 'overview' ? text(s, 'Home', 'होम') : key === 'actions' ? text(s, 'Actions', 'कार्य') : key === 'new' ? word(s, 'scan') : navText(s, key)}</a>`).join('')}
      <button type="button" data-click="mobile-menu" aria-expanded="${s.menu}" ${s.menu ? 'aria-controls="mobile-link-menu"' : ''}>${i('menu')}${text(s, 'More', 'और')}</button>
    </nav>${menu}
  </div><div class="toast-region" id="toast" aria-live="polite"></div>`;
}

function queue(s, rows, limit, compact = false) {
  const filters = [['all', text(s, 'All batches', 'सभी बैच')], ['sell-now', word(s, 'urgent')], ['soon', word(s, 'soon')], ['watch', word(s, 'watch')], ['healthy', word(s, 'healthy')]];
  const query = s.search.toLocaleLowerCase();
  const list = rows.filter(row => (s.filter === 'all' || row.bucket === s.filter) &&
    (!query || (produceName(s, row.produce) + ' ' + row.id).toLocaleLowerCase().includes(query))).slice(0, limit);
  return `<div class="chips" role="group" aria-label="${text(s, 'Filter by risk', 'जोखिम के आधार पर फ़िल्टर करें')}">
    ${filters.map(([key, label]) => `<button type="button" class="chip" data-click="filter" data-value="${key}" aria-pressed="${s.filter === key}">${label}</button>`).join('')}
  </div>
  ${list.length ? `<div class="inventory-grid${compact ? ' inventory-compact' : ''}">${list.map(row => {
    const batch = batchLookup(s, row.id);
    const name = e(produceName(s, row.produce));
    const href = '#batch/' + e(row.id);
    const days = dayValue(s, row.prediction.rsl_days.p50);
    const gap = row.gap == null ? text(s, 'No demand', 'मांग नहीं') : `${row.gap > 0 ? '+' : ''}${dayValue(s, row.gap)}`;
    return `<article class="inventory-card">
      <div class="inventory-art risk-${e(row.bucket)}">
        ${produceIcon(s, row.produce)}${badge(s, row.bucket)}
      </div>
      <div class="inventory-body">
        <a class="inventory-name" href="${href}">${name}</a>
        <div class="inventory-id muted">${e(row.id)} · ${n(row.qty, 1)} ${word(s, 'kg')}</div>
        ${batch.simulated ? simBadge(s) : ''}
        <dl class="inventory-values">
          <div><dt>${text(s, 'Est. life', 'अनुमानित समय')}</dt><dd>${days}</dd></div>
          <div><dt>${text(s, 'Sellability gap', 'बिक्री का अंतर')}</dt><dd>${gap}</dd></div>
        </dl>
        <a class="inventory-action" href="${href}" aria-label="${e(actionName(s, row))} · ${name} · ${e(row.id)}">
          <span>${e(actionName(s, row))}</span>${i('chevron', 14)}
        </a>
      </div>
    </article>`;
  }).join('')}</div>` : empty(text(s, 'No batches match this view.', 'इस सूची में कोई बैच नहीं है।'))}`;
}

function overview(s) {
  const rows = storeRows(s).filter(row => row.qty > 0);
  const counts = statusCounts(rows);
  const exposure = rows.reduce((acc, row) => acc + row.exposure, 0);
  const kilos = rows.reduce((acc, row) => acc + row.atRiskKg, 0);
  const due = rows.filter(row => row.monitor === 'verify' || row.monitor === 'inspect');
  const first = rows[0], batch = first && batchLookup(s, first.id);
  const signal = (batch?.events || []).filter(event => event.kind === 'scan').sort((a, b) => a.at.localeCompare(b.at)).map(event => event.prediction.rsl_days.p50);
  const actions = rows.filter(row => row.action !== 'hold').slice(0, 5);
  const shortcuts = [
    ['batches', text(s, 'Browse batches', 'बैच देखें'), 'boxes', 'mint'],
    ['actions', text(s, 'Action queue', 'कार्य सूची'), 'bolt', 'coral'],
    ['simulate', text(s, 'Simulator', 'सिम्युलेटर'), 'bars', 'peach'],
    ['studio', text(s, 'Time-lapse Studio', 'टाइम-लैप्स स्टूडियो'), 'camera', 'leaf']
  ];
  const metric = (key, value, detail, icon, mood = '') => `<article class="card metric">
    <div class="metric-title"><span>${key}</span><span class="icon-tile ${mood}">${i(icon)}</span></div>
    <div class="metric-value num">${value}</div><div class="small muted">${detail}</div>
  </article>`;

  return `${heading(s, 'overview', text(s, 'Prioritize fresh stock across your store.', 'अपने स्टोर में ताज़े स्टॉक को प्राथमिकता दें।'), btn(navText(s, 'new'), '#new', 'plus'))}
    <section class="hero market-hero" aria-labelledby="hero-title">
      <div class="hero-copy">
        <h2 id="hero-title">${text(s, 'Move the right batch first.', 'सही बैच को पहले भेजें।')}</h2>
        <p>${first ? text(s, `${e(produceName(s, first.produce))} has the shortest estimated quality life in this view.`, `इस सूची में ${e(produceName(s, first.produce))} की अनुमानित गुणवत्ता अवधि सबसे कम है।`)
          : text(s, 'Register a batch to start tracking quality and sell-through.', 'गुणवत्ता और बिक्री की निगरानी के लिए बैच जोड़ें।')}</p>
        <div class="inline">
          ${arrowFillBtn(first ? text(s, 'Review first batch', 'पहला बैच देखें') : text(s, 'Register a batch', 'बैच पंजीकृत करें'),
            first ? `#batch/${e(first.id)}` : '#new', 'primary')}
          ${arrowFillBtn(text(s, 'Vision Scanner', 'विज़न स्कैनर'), '#vision', 'secondary')}
        </div>
      </div>
      <div class="hero-media">
        <img src="/fresh/market-produce.webp" width="1050" height="700" alt="" fetchpriority="high">
        ${first ? `<div class="hero-signal">${i('clock')}<div><span>${text(s, 'Estimated quality life', 'अनुमानित गुणवत्ता अवधि')}</span><strong>${dayValue(s, first.prediction.rsl_days.p50)}</strong></div></div>` : ''}
      </div>
    </section>
    <section class="metrics" aria-label="${text(s, 'Store metrics', 'स्टोर आँकड़े')}">
      ${metric(word(s, 'active'), n(rows.length), text(s, 'In current inventory', 'वर्तमान स्टॉक में'), 'boxes')}
      ${metric(text(s, 'Immediate attention', 'तुरंत ध्यान'), n(due.length), text(s, 'Inspect or verify', 'जाँच या पुष्टि करें'), 'alert', 'red')}
      ${metric(text(s, 'Quantity at risk', 'जोखिम में मात्रा'), `${n(kilos, 1)} ${word(s, 'kg')}`, text(s, 'Estimated at-risk stock', 'अनुमानित जोखिम वाला स्टॉक'), 'activity', 'blue')}
      ${metric(word(s, 'exposure'), rs(exposure), text(s, 'Estimated cost of at-risk stock', 'जोखिम वाले स्टॉक की अनुमानित लागत'), 'rupee', 'amber')}
    </section>
    ${rows.some(row => batchLookup(s, row.id).simulated) ? `<div class="metrics-provenance">${simBadge(s)} <span class="small muted">${text(s, 'Store totals include demo records', 'स्टोर के कुल आँकड़ों में डेमो रिकॉर्ड शामिल हैं')}</span></div>` : ''}
    <div class="split dashboard-split">
      <section class="card pad queue-panel">${cardHead(text(s, 'Batch priority queue', 'बैच प्राथमिकता सूची'), text(s, 'Earliest estimated expiry first (FEFO).', 'सबसे कम अनुमानित समय पहले (FEFO)।'), btn(text(s, 'View all', 'सभी देखें'), '#batches', 'chevron', 'secondary compact'))}
        ${queue(s, rows, rows.length, true)}
      </section>
      <div class="stack side-stack">
        <section class="card pad">${cardHead(text(s, 'Risk distribution', 'जोखिम वितरण'), '', i('bars'))}
          ${Object.entries(counts).map(([key, number]) => `<div class="risk-row">${badge(s, key)}<strong class="num">${number}</strong></div>`).join('')}
        </section>
        ${signal.length > 1 ? `<section class="card pad trend-card">${cardHead(text(s, 'Latest quality trend', 'गुणवत्ता का हालिया रुझान'), e(produceName(s, first.produce)) + ' · ' + e(first.id), batch.simulated ? simBadge(s) : '')}
          ${chart([{values: signal, color: '#bd3626'}], text(s, 'Recent shelf-life estimates', 'हाल के शेल्फ़-लाइफ़ अनुमान'), {spark: true})}
        </section>` : ''}
        <section class="card pad assistant-card">${cardHead(text(s, 'Intervention planner', 'हस्तक्षेप योजनाकार'), text(s, 'Compares margin, storage and demand.', 'मार्जिन, भंडारण और मांग की तुलना।'), i('bolt'))}
          ${actions.length ? actions.map(row => `<div class="action-item">${produceIcon(s, row.produce)}<div><strong>${e(actionName(s, row))}</strong><p>${e(produceName(s, row.produce))} · ${e(row.id)}</p></div><a class="link-btn" href="#batch/${e(row.id)}" aria-label="${e(produceName(s, row.produce))} ${e(row.id)}">${i('arrow')}</a></div>`).join('') : empty(text(s, 'No immediate interventions.', 'कोई तत्काल हस्तक्षेप नहीं।'))}
        </section>
      </div>
    </div>`;
}

function batches(s) {
  return `${heading(s,'batches',text(s,'Register inventory once and follow each batch through its history.','स्टॉक एक बार दर्ज करें और हर बैच का इतिहास देखें।'),btn(navText(s,'new'),'#new','plus'))}
  <section class="card pad">${cardHead(text(s,'Inventory and forecasts','स्टॉक और अनुमान'))}
  ${queue(s,storeRows(s),100)}</section>`;
}

function register(s) {
  const store = s.store==='all'?'andheri':s.store;
  return `${heading(s,'new',text(s,'Enter receiving details. Capture can follow whenever needed.','प्राप्ति का विवरण दर्ज करें। फ़ोटो बाद में ले सकते हैं।'),btn(word(s,'back'),'#batches','back','secondary compact'))}
   <div class="two"><section class="card pad"><form data-form="batch"><div class="fields">
   ${field(text(s,'Produce','उत्पाद'),select('produce',options(s,'produce'),'tomato'))}${field(text(s,'Store','स्टोर'),select('store',options(s,'stores'),store))}
   ${field(text(s,'Storage zone','भंडारण क्षेत्र'),select('storage',options(s,'storage'),'ambient'))}${field(text(s,'Supplier','आपूर्तिकर्ता'),input('supplier','text','','maxlength="100" placeholder="Supplier or co-op"'))}
   ${field(text(s,'Arrival date and time','प्राप्ति की तारीख और समय'),input('arrivalAt','datetime-local',localDT(),'required'))}${field(text(s,'Harvest date (optional)','कटाई की तारीख (वैकल्पिक)'),input('harvestAt','datetime-local'))}
   ${field(text(s,'Received quantity (kg)','प्राप्त मात्रा (किग्रा)'),input('qty','number',20,'required min=".1" max="100000" step=".1"'))}
   ${field(text(s,'Expected daily sales (kg)','अनुमानित दैनिक बिक्री (किग्रा)'),input('demand','number',7,'required min="0" max="100000" step=".1"'))}
   ${field(text(s,'Cost per kg (₹)','प्रति किग्रा लागत (₹)'),input('cost','number',40,'required min=".01" max="100000" step=".01"'))}
   ${field(text(s,'Sale price per kg (₹)','प्रति किग्रा बिक्री मूल्य (₹)'),input('price','number',65,'required min=".01" max="100000" step=".01"'))}</div>
   <label class="inline small" style="margin-top:13px"><input type="checkbox" name="simulated">${word(s,'simulated')}</label>${submit(text(s,'Register batch','बैच दर्ज करें'))}</form></section>
   <aside class="card pad soft">${cardHead(text(s,'Start with receiving data','माल प्राप्ति से शुरुआत करें'))}<p>${text(s,'Use expected daily sales as an editable starting assumption. Sales logs can refine it. Temperature and humidity can come from zone logger CSVs.','अनुमानित दैनिक बिक्री को शुरुआती धारणा के रूप में रखें। बिक्री रिकॉर्ड इसे सुधार सकते हैं। तापमान और नमी ज़ोन CSV से आ सकते हैं।')}</p></aside></div>`;
}

function actionList(s) {
  const rows = storeRows(s).filter(row=>row.qty>0);
  const target = rows.filter(row=>row.action!=='hold');
  const completed = s.data.batches.flatMap(batch=>batch.events.filter(event=>event.kind==='action').map(event=>({batch,event}))).filter(item=>s.store==='all'||item.batch.store===s.store).sort((a,b)=>b.event.at.localeCompare(a.event.at));
  return `${heading(s,'actions',text(s,'Use the FEFO order, review intervention trade-offs, and record what was done.','FEFO क्रम अपनाएँ, विकल्पों की तुलना करें और पूरा काम दर्ज करें।'))}
  <div class="split"><section class="card pad">${cardHead(text(s,'Interventions to review','समीक्षा के लिए हस्तक्षेप'))}
  ${target.length?target.map(row=>{const batch=batchLookup(s,row.id); return `<div class="action-item">${produceIcon(s,row.produce)}<div><a href="#batch/${e(row.id)}"><strong>${e(produceName(s,row.produce))} · ${e(row.id)}</strong></a><p>${e(actionName(s,row))} · ${rs(row.exposure)} ${text(s,'estimated exposure','अनुमानित जोखिम')}${batch.simulated?' · '+word(s,'simulated'):''}</p></div><a class="btn secondary compact" href="${e(whatsApp(s,batch,row))}" target="_blank" rel="noopener noreferrer" aria-label="WhatsApp ${e(row.id)}">${i('share')} WhatsApp</a></div>`}).join(''):empty(text(s,'No interventions in this store.','इस स्टोर में कोई हस्तक्षेप नहीं।'))}</section>
  <section class="card pad">${cardHead(text(s,'Completed interventions','पूर्ण हस्तक्षेप'))}${completed.length?completed.slice(0,12).map(({batch,event})=>`<div class="risk-row"><div><a href="#batch/${e(batch.id)}">${e(batch.id)}</a> · ${e(actionName(s,event.action))}<p class="small muted">${e(event.outcome)} ${batch.simulated?'· '+word(s,'simulated'):''}</p></div>${i('check')}</div>`).join(''):empty(text(s,'No completed actions.','कोई कार्य पूरा नहीं हुआ।'))}</section></div>`;
}

function resultRange(s,row) {
  const {p10,p50,p90} = row.prediction.rsl_days;
  const scale = Math.max(p90*1.15,1);
  return `<div class="measure"><strong class="metric-value num">${dayValue(s,p50)}</strong><p class="small muted">${text(s,'Central estimate until first visible spoilage','पहला खराबपन दिखने तक का केंद्रीय अनुमान')}</p>
    <div class="range" role="img" aria-label="p10 ${p10}, p50 ${p50}, p90 ${p90}"><span style="left:${p10/scale*100}%;width:${(p90-p10)/scale*100}%"></span><i style="left:${p50/scale*100}%"></i></div>
    <div class="range-keys"><span>P10 · ${dayValue(s,p10)}</span><strong>P50 · ${dayValue(s,p50)}</strong><span>P90 · ${dayValue(s,p90)}</span></div></div>`;
}

function cameraBox(s,batchId,example=false) {
  return `<div class="camera" data-camera-view><div class="placeholder">${i('camera')}<p>${text(s,'Place produce inside the guide','उत्पाद को गाइड के भीतर रखें')}</p></div><div class="overlay" aria-hidden="true"></div></div>
  <div class="inline" style="margin:10px 0">
  ${actionBtn(text(s,'Use camera','कैमरा खोलें'),'camera','secondary compact','camera')}
  ${actionBtn(text(s,'Take photo','फ़ोटो लें'),'shutter','secondary compact','camera','hidden')}</div>
  ${field(text(s,'Choose a photo','फ़ोटो चुनें'),'<input type="file" name="photo" accept="image/jpeg,image/png,image/webp" capture="environment" data-photo>',true)}
  <p class="small muted" style="margin-top:8px" data-quality>${text(s,'Use even light, a clean background, and the same angle each time. Keep people and identifying labels out of frame.','समान रोशनी, साफ पृष्ठभूमि और हर बार एक ही कोण रखें। लोगों और पहचान वाले लेबल को फ़्रेम से दूर रखें।')}</p>`;
}

function scan(s) {
  const batch = batchLookup(s,s.id);
  if (!batch) return notFound(s);
  return `${heading(s,'scan',`${e(produceName(s,batch.produce))} · ${e(batch.id)}`)}
  <section class="card pad"><form data-form="scan" data-id="${e(batch.id)}">${cameraBox(s,batch.id,batch.simulated)}
  ${submit(text(s,'Analyse observation','अवलोकन का विश्लेषण करें'))}</form></section>`;
}

function batchDetail(s) {
  const batch = batchLookup(s,s.id), row = rowLookup(s,s.id);
  if (!batch || !row) return notFound(s);
  const events = [...batch.events].sort((a,b)=>a.at.localeCompare(b.at));
  const scans = events.filter(event=>event.kind==='scan');
  const recent = scans.at(-1);
  const observed = events.find(event=>event.kind==='spoilage');
  const env = s.data.environment.filter(log=>log.zone===batch.zone&&log.at>=batch.arrivalAt&&(batch.simulated||!log.simulated)).sort((a,b)=>a.at.localeCompare(b.at)).slice(-20);
  const spoilage = observed ? new Date(observed.at).valueOf() : null;
  const actualValues = scans.map(event=>spoilage ? Math.max(0,(spoilage-new Date(event.at).valueOf())/864e5) : null);
  const leadFlag = observed && scans.find(event=>event.at<=observed.at && event.prediction.risk48h>=.5);
  const lead = leadFlag ? (spoilage-new Date(leadFlag.at).valueOf())/864e5 : null;
  const scenario = s.scenarios[batch.id];
  const timeline = [...events].reverse().map(event=>`<li><strong>${word(s,event.kind==='scan'?'observation':event.kind)}${event.kind==='action'?` · ${e(actionName(s,event.action))}`:''}</strong>
    <p class="small muted">${dateText(s,event.at)}${event.qty?` · ${n(event.qty,2)} ${word(s,'kg')}`:''}${event.zone ? ` · ${e(event.zone)}`:''}
    ${['demo','simulation'].includes(event.origin)?' · '+word(s,'simulated'):''}${event.prediction?` · ${dayValue(s,event.prediction.rsl_days.p50)} P50 · ${event.prediction.temporal.compared?text(s,'Temporal comparison','तुलनात्मक अवलोकन'):text(s,'Current input','वर्तमान इनपुट')}`:''}</p>
    ${event.outcome?`<p class="small">${e(event.outcome)}</p>`:''}${event.media?`<a href="/api/media/${e(event.media)}" target="_blank" rel="noopener"><img src="/api/media/${e(event.media)}" alt="${text(s,'Recorded produce observation','दर्ज उत्पाद अवलोकन')}" loading="lazy" width="72" height="53"></a>`:''}</li>`).join('');
  const stages = {review_required:text(s,'Review required','समीक्षा आवश्यक'),late_stage_proxy:text(s,'Late-stage proxy','देर की अवस्था का अनुमान'),
    mid_stage_proxy:text(s,'Mid-stage proxy','मध्य अवस्था का अनुमान'),early_stage_proxy:text(s,'Early-stage proxy','प्रारंभिक अवस्था का अनुमान')};
  const scenarioPanel = `<section class="card pad">${cardHead(text(s,'What-if storage comparison','वैकल्पिक भंडारण तुलना'),'',simBadge(s,'sim'))}
    <form data-form="scenario" data-id="${e(batch.id)}"><div class="fields">
    ${field(text(s,'Hours of exposure removed','कम किए गए एक्सपोज़र घंटे'),input('hoursReduced','number',12,'min="0" max="168" required'))}
    ${field(text(s,'Temperature reduction (°C)','तापमान में कमी (°C)'),input('cooling','number',7,'min="0" max="25" required'))}</div>${submit(text(s,'Compare conditions','स्थितियों की तुलना करें'))}</form>
    ${scenario?`<hr><div class="three"><div>${text(s,'Current estimate','वर्तमान अनुमान')}<h3>${dayValue(s,scenario.actual)}</h3></div><div>${text(s,'Alternative','वैकल्पिक')}<h3>${dayValue(s,scenario.alternative)}</h3></div><div>${text(s,'Estimated difference','अनुमानित अंतर')}<h3>+${dayValue(s,scenario.difference)}</h3></div></div>
    <p class="small muted">${n(scenario.startingTemp,1)}°C → ${n(scenario.alternativeTemp,1)}°C · ${n(scenario.hoursReduced,1)}h · ${scenario.environmentSource==='logger'?text(s,'Logger readings','लॉगर रीडिंग'):text(s,'Zone temperature assumption','ज़ोन तापमान धारणा')}</p>`:''}
    <p class="small muted" style="margin-top:9px">${text(s,'Uncalibrated model estimate under editable assumptions. Causal impact has not been established.','संपादन योग्य धारणाओं पर आधारित असत्यापित अनुमान। कारणात्मक प्रभाव स्थापित नहीं है।')}</p></section>`;
  const eventKinds = ['sale','movement','transport','spoilage','disposal','action'];
  const isManager = s.data.role!=='receiving';
  return `${heading(s,'batch',`${e(produceName(s,batch.produce))} · ${e(batch.id)} · ${e(storeName(s,batch.store))} ${batch.simulated?simBadge(s):''}`,
    btn(text(s,'Re-scan','फिर स्कैन करें'),`#scan/${batch.id}`,'camera'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'Remaining quality life','शेष गुणवत्ता अवधि'),text(s,'Visible condition forecast','दिखने वाली स्थिति का अनुमान'),badge(s,row.bucket))}
  ${resultRange(s,row)}
  <div class="two"><div><p><strong>${text(s,'48h risk score','48 घंटे का जोखिम स्कोर')}</strong> · ${n(row.prediction.risk48h*100)}%</p><p class="small muted">${text(s,'Illustrative interval and risk score.','दर्शाने के लिए दिया गया अंतराल और जोखिम स्कोर।')}</p></div>
  <div><p><strong>${text(s,'Confidence','विश्वास स्तर')}</strong> · ${word(s,row.prediction.confidence)}</p><p class="small muted">${word(s,row.prediction.source)} · ${word(s,row.monitor)}</p></div></div>
  ${recent?.prediction.stage?`<hr><p class="small"><strong>${stages[recent.prediction.stage]||e(recent.prediction.stage)}</strong>${recent.prediction.temporal.compared?` · ${text(s,'Compared with the earliest usable photo','सबसे पुरानी उपयोग योग्य फ़ोटो से तुलना')}`:''}</p>`:''}
  ${recent?.prediction.quality.warnings.length?`<ul class="feature-list small">${recent.prediction.quality.warnings.map(key=>`<li>${word(s,key)}</li>`).join('')}</ul>`:''}</section>
  <section class="card pad">${cardHead(text(s,'Predicted and observed deterioration','अनुमानित और दर्ज खराबपन'),text(s,'P50 at the time each observation was taken.','प्रत्येक अवलोकन के समय का P50।'))}
  ${chart([{name:text(s,'Predicted P50','अनुमानित P50'),values:scans.map(event=>event.prediction.rsl_days.p50),color:'#477749'},
    {name:text(s,'Observed lead to spoilage','खराबपन तक दर्ज समय'),values:actualValues,color:'#ad6a26'}],text(s,'Remaining quality trajectory','शेष गुणवत्ता की समयरेखा'))}
  ${observed?`<p class="small">${word(s,'spoilage')} · ${dateText(s,observed.at)}${lead==null?'':` · ${text(s,'First flag lead','पहले संकेत का समय')} ${dayValue(s,lead)}`}</p>`:
    `<p class="small muted">${text(s,'Visible spoilage has not been recorded for this batch.','इस बैच में दिखाई देने वाला खराबपन दर्ज नहीं हुआ है।')}</p>`}</section>
  <section class="card pad">${cardHead(text(s,'Batch event history','बैच का घटनाक्रम'),'',i('clock'))}<ul class="timeline">${timeline}</ul></section>
  ${scenarioPanel}</div>
  <div class="stack"><section class="card pad assistant-card">${cardHead(text(s,'Recommended intervention','सुझाया गया हस्तक्षेप'),'',i('bolt'))}<h3>${e(actionName(s,row))}</h3>
  <p class="small muted">${word(s,row.monitor)}</p><hr>
  <div class="risk-row">${text(s,'Expected sell-through','अनुमानित बिक्री अवधि')} <strong>${dayValue(s,row.demandDays)}</strong></div>
  <div class="risk-row">${text(s,'Sellability gap','बिक्री का अंतर')} <strong>${row.gap>0?'+':''}${dayValue(s,row.gap)}</strong></div>
  <div class="risk-row">${text(s,'Stock at risk','जोखिम वाला स्टॉक')} <strong>${n(row.atRiskKg,1)} ${word(s,'kg')}</strong></div>
  <div class="risk-row">${text(s,'Cost exposure','लागत का जोखिम')} <strong>${rs(row.exposure)}</strong></div>
  <div class="risk-row">${text(s,'Recorded disposal','दर्ज निपटान')} <strong>${n(row.disposedKg,1)} ${word(s,'kg')}</strong></div>
  ${row.replenishmentReview?`<p class="small muted">${word(s,'reduce')}</p>`:''}
  <div class="inline" style="margin-top:10px">${btn('WhatsApp',whatsApp(s,batch,row),'share','secondary compact').replace('<a ','<a target="_blank" rel="noopener noreferrer" ')}
  ${isManager&&row.action!=='hold'?actionBtn(text(s,'Record action','कार्रवाई दर्ज करें'),'jump-event','compact','check') : ''}</div></section>
  <section class="card pad">${cardHead(text(s,'Recent zone temperature','ज़ोन का हालिया तापमान'))}
  ${chart([{name:'°C',values:env.map(log=>log.temp),color:'#448261'}],text(s,'No logger readings for this batch.','इस बैच के लिए लॉगर रीडिंग नहीं हैं।'))}
  ${env.some(log=>log.simulated)?simBadge(s):''}<p class="small muted">${text(s,'Storage-zone context for current batch location.','बैच के वर्तमान भंडारण ज़ोन का संदर्भ।')}</p></section>
  <section class="card pad" id="record-outcome">${cardHead(text(s,'Record activity or outcome','गतिविधि या परिणाम दर्ज करें'))}<form data-form="event" data-id="${e(batch.id)}">
  <div class="fields">${field(text(s,'Event type','घटना प्रकार'),select('kind',eventKinds.filter(kind=>kind!=='action'||isManager).map(key=>[key,word(s,key)]),'sale','data-event-kind'))}
  ${field(text(s,'Date and time','तारीख और समय'),input('at','datetime-local',localDT(),'required'))}
  ${field(text(s,'Quantity (kg)','मात्रा (किग्रा)'),input('qty','number',1,'min="0" max="100000" step=".01" data-quantity'))}
  ${field(text(s,'Destination zone','गंतव्य ज़ोन'),select('zone',options(s,'zones'),batch.zone,'data-zone disabled'))}
  ${field(text(s,'Intervention','हस्तक्षेप'),select('action',['verify','prioritize','markdown','cold','transfer','redirect','hold','compost','reduce'].map(key=>[key,actionName(s,key)]),row.action,'data-intervention disabled'))}
  ${field(text(s,'Outcome or notes','परिणाम या नोट्स'),'<textarea name="outcome" maxlength="280" rows="2"></textarea>',true)}</div>${submit(text(s,'Save to timeline','समयरेखा में सेव करें'))}</form></section></div></div>`;
}

function notFound(s) {
  return `<section class="card pad">${cardHead(text(s,'Record unavailable','रिकॉर्ड उपलब्ध नहीं'))}${btn(text(s,'Go to operations','संचालन पर जाएँ'),'#overview','back','secondary')}</section>`;
}

function simulator(s) {
  const params = s.simParams;
  const result = s.sim;
  const impactSaved = (s.impact.sales*s.impact.waste/100*s.impact.recovery/100)*30;
  const numeric = (key,label,min,max,step='1') => field(label,input(key,'number',params[key],`min="${min}" max="${max}" step="${step}" required`));
  return `${heading(s,'simulate',text(s,'Compare stock policies using paired demand and spoilage scenarios.','समान मांग और खराबपन वाले परिदृश्यों में स्टॉक नीतियों की तुलना करें।'),simBadge(s,'sim'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'FIFO vs. FreshLens FEFO','FIFO बनाम FreshLens FEFO'),text(s,'FEFO sorts by predicted expiry and may mark down near-expiry units.','FEFO अनुमानित समाप्ति के आधार पर छाँटता है और दाम घटा सकता है।'))}
  ${result?`<div class="table-wrap"><table><thead><tr><th scope="col">${text(s,'Metric','माप')}</th><th scope="col">FIFO</th><th scope="col">FEFO</th></tr></thead><tbody>
  <tr><th scope="row">${text(s,'Avg. discarded kg','औसत फेंका गया किग्रा')}</th><td>${n(result.fifo.waste,1)}</td><td>${n(result.fefo.waste,1)}</td></tr>
  <tr><th scope="row">${text(s,'Waste cost','बर्बादी की लागत')}</th><td>${rs(result.fifo.wasteCost)}</td><td>${rs(result.fefo.wasteCost)}</td></tr>
  <tr><th scope="row">${text(s,'Gross contribution','सकल योगदान')}</th><td>${rs(result.fifo.margin)}</td><td>${rs(result.fefo.margin)}</td></tr>
  <tr><th scope="row">P10–P90 ${text(s,'waste kg','बर्बाद किग्रा')}</th><td>${result.fifo.band.join('–')}</td><td>${result.fefo.band.join('–')}</td></tr>
  <tr><th scope="row">${text(s,'Closing inventory kg','अंतिम स्टॉक किग्रा')}</th><td>${n(result.fifo.endingInventory,1)}</td><td>${n(result.fefo.endingInventory,1)}</td></tr></tbody></table></div>
  <hr>${chart([{name:'FIFO',values:result.fifo.series,color:'#b46d30'},{name:'FEFO',values:result.fefo.series,color:'#41764a'}],text(s,'Average waste accumulated over time','समय के साथ औसत संचयित बर्बादी'))}
  <div class="callout" style="margin-top:13px">${text(s,'Paired waste difference','युग्मित बर्बादी का अंतर')} <strong>${n(result.difference.kg,1)} ${word(s,'kg')}</strong> · ${rs(result.difference.cost)} · P10–P90 ${result.difference.band.join(' to ')} ${word(s,'kg')}</div>`
  :empty(text(s,'Run a simulation to compare both policies.','दोनों नीतियों की तुलना के लिए सिम्युलेशन चलाएँ।'))}</section>
  <section class="card pad">${cardHead(text(s,'Impact calculator','प्रभाव कैलकुलेटर'),text(s,'Assumptions editable. Values are illustrative.','धारणाएँ संपादन योग्य हैं। मूल्य उदाहरण हैं।'),simBadge(s,'sim'))}
  <form data-form="impact"><div class="fields">
  ${field(text(s,'Daily fresh sales (₹)','ताज़े उत्पादों की दैनिक बिक्री (₹)'),input('sales','number',s.impact.sales,'min="0" required'))}
  ${field(text(s,'Baseline waste (%)','आधार बर्बादी (%)'),input('waste','number',s.impact.waste,'min="0" max="100" step=".1" required'))}
  ${field(text(s,'Recoverable share (%)','बचाई जा सकने वाली हिस्सेदारी (%)'),input('recovery','number',s.impact.recovery,'min="0" max="100" step=".1" required'))}
  ${field(text(s,'Monthly subscription (₹)','मासिक सदस्यता (₹)'),input('subscription','number',s.impact.subscription,'min="0" required'))}</div>${submit(text(s,'Update illustration','उदाहरण अपडेट करें'))}</form>
  <hr><div class="two"><div>${text(s,'Monthly estimated gross saving','अनुमानित मासिक सकल बचत')}<h3>${rs(impactSaved)}</h3></div><div>${text(s,'Monthly estimated net benefit','अनुमानित मासिक शुद्ध लाभ')}<h3>${rs(impactSaved-s.impact.subscription)}</h3></div></div>
  <p class="small muted">${text(s,'Break-even recoverable share','ब्रेक-ईवन बचत हिस्सेदारी')} ${s.impact.sales*s.impact.waste>0?`${n(100*s.impact.subscription/(s.impact.sales*s.impact.waste/100*30),1)}%`:'—'} · ${text(s,'30-day month assumption','30 दिन का महीना माना गया है')}</p></section></div>
  <section class="card pad">${cardHead(text(s,'Simulation assumptions','सिम्युलेशन धारणाएँ'),text(s,'Both policies use identical deliveries and demand draws.','दोनों नीतियों में समान डिलीवरी और मांग का उपयोग होता है।'))}
  <form data-form="sim"><div class="fields">${numeric('days',text(s,'Days','दिन'),7,60)}${numeric('runs',text(s,'Runs','रन'),20,400)}
  ${numeric('demand',text(s,'Demand kg/day','मांग किग्रा/दिन'),1,2000,.1)}${numeric('delivery',text(s,'Delivery kg','डिलीवरी किग्रा'),1,10000,.1)}
  ${numeric('restock',text(s,'Restock cycle','रीस्टॉक चक्र'),1,10)}${numeric('elasticity',text(s,'Price elasticity','मूल्य लोच'),0,5,.1)}
  ${numeric('unit_cost',text(s,'Unit cost ₹','प्रति इकाई लागत ₹'),0,10000,.1)}${numeric('unit_price',text(s,'Unit price ₹','प्रति इकाई मूल्य ₹'),1,10000,.1)}
  ${numeric('seed',text(s,'Random seed','रैंडम सीड'),0,100000)}</div>${submit(text(s,'Run simulation','सिम्युलेशन चलाएँ'))}</form>
  <p class="small muted" style="margin-top:12px">${text(s,'Assumed mean lot life 3.8 days, demand volatility 25%, forecast noise 0.58 days, and a 15% near-expiry markdown. P10–P90 bands describe simulated runs.','बैच अवधि 3.8 दिन, मांग में 25% उतार-चढ़ाव, अनुमान त्रुटि 0.58 दिन और 15% मार्कडाउन माना गया है। P10–P90 सिम्युलेटेड रनों पर आधारित हैं।')}</p></section></div>`;
}

function studio(s) {
  return `${heading(s,'studio',text(s,'Collect repeated photos and label the first visible change.','समय के साथ फ़ोटो लें और पहले दिखाई देने वाले बदलाव को दर्ज करें।'),
    btn(text(s,'Export dataset','डेटासेट निर्यात'),'/api/studio/export','download','secondary compact'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'Specimen registry','नमूना रजिस्टर'),'',i('plant'))}
  ${s.data.specimens.length?s.data.specimens.map(item=>`<div class="action-item">${produceIcon(s,item.produce)}<div><a href="#specimen/${e(item.id)}"><strong>${e(produceName(s,item.produce))} · ${e(item.variety||item.id)}</strong></a><p>${e(item.id)} · ${item.photos.length} ${text(s,'observations','अवलोकन')} · ${item.spoilageAt?text(s,'Label recorded','लेबल दर्ज'):text(s,'Label pending','लेबल लंबित')}</p>${item.simulated?simBadge(s):''}</div><a class="btn secondary compact" href="#specimen/${e(item.id)}">${word(s,'open')}</a></div>`).join(''):empty(text(s,'Register a specimen to start collecting.','संग्रह शुरू करने के लिए एक नमूना दर्ज करें।'))}</section>
  <section class="card pad soft">${cardHead(text(s,'Collection workflow','संग्रह प्रक्रिया'))}<p>${text(s,'Keep specimens separate. Keep framing stable. Record first visible deterioration as soon as observed. Unlabelled captures export with an empty RSL field. Demo specimens are excluded by default.','नमूनों को अलग रखें। फ़्रेम स्थिर रखें। पहला दिखाई देने वाला खराबपन तुरंत दर्ज करें। बिना लेबल वाली फ़ोटो में RSL खाली रहेगा। डेमो नमूने डिफ़ॉल्ट से बाहर हैं।')}</p>
  <div class="inline" style="margin-top:9px">${btn(text(s,'Reference card','रेफ़रेंस कार्ड'),'/fresh/reference-card.pdf','download','secondary compact')}${btn(text(s,'Daily reminder','दैनिक रिमाइंडर'),'/api/studio/reminder','clock','secondary compact')}</div></section></div>
  <section class="card pad">${cardHead(text(s,'Register a specimen','नमूना दर्ज करें'))}
  <form data-form="specimen"><div class="fields">${field(text(s,'Produce','उत्पाद'),select('produce',options(s,'produce'),'tomato'))}
  ${field(text(s,'Variety','किस्म'),input('variety','text','','maxlength="80"'))}${field(text(s,'Source','स्रोत'),input('source','text','','maxlength="100"'))}
  ${field(text(s,'Storage','भंडारण'),select('storage',options(s,'storage'),'ambient'))}
  ${field(text(s,'Batch (optional)','बैच (वैकल्पिक)'),select('batchId',[['','—'],...s.data.batches.map(batch=>[batch.id,batch.id+' · '+produceName(s,batch.produce)])],''),true)}
  ${field(text(s,'Start time','आरंभ समय'),input('startAt','datetime-local',localDT(),'required'),true)}</div>${submit(text(s,'Create specimen','नमूना बनाएँ'))}</form></section></div>`;
}

function specimen(s) {
  const item = s.data.specimens.find(entry=>entry.id===s.id);
  if (!item) return notFound(s);
  const latest = item.photos.at(-1);
  const latestVision = latest?.vision ? `<div class="callout" style="margin-bottom:12px"><strong>${e(latest.vision.label)}</strong> · ${text(s,'Freshness','ताज़गी')} ${latest.vision.freshness}%${latest.rsl_days?` · ${text(s,'Estimated life','अनुमानित अवधि')}: <strong>${dayValue(s,latest.rsl_days.days)}</strong>`:''}</div>` : '';
  return `${heading(s,'specimen',`${e(produceName(s,item.produce))} · ${e(item.id)} ${item.simulated?simBadge(s):''}`,btn(word(s,'back'),'#studio','back','secondary compact'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'Add a repeat photo','नई फ़ोटो जोड़ें'))}<form data-form="specimen-photo" data-id="${e(item.id)}">${cameraBox(s,item.id)}
  <div class="fields" style="margin-top:13px">${field(text(s,'Temperature °C (optional)','तापमान °C (वैकल्पिक)'),input('temp','number','','min="-40" max="80" step=".1"'))}
  ${field(text(s,'Humidity % (optional)','नमी % (वैकल्पिक)'),input('humidity','number','','min="0" max="100" step=".1"'))}
  ${field(text(s,'Observed stage (optional)','दिखी अवस्था (वैकल्पिक)'),select('stage',[['','—'],['fresh',text(s,'Fresh','ताज़ा')],['semi-fresh',text(s,'Semi-fresh','आंशिक ताज़ा')],['rotten',text(s,'Visible spoilage','दिखाई देने वाला खराबपन')]],''))}
  ${field(text(s,'Notes','नोट्स'),input('notes','text','','maxlength="280"'))}</div>${submit(text(s,'Save capture','फ़ोटो सेव करें'))}</form></section>
  <section class="card pad">${cardHead(text(s,'Capture history','कैप्चर इतिहास'))}${latestVision}${item.photos.length?`<ul class="timeline">${[...item.photos].reverse().map(photo=>`<li><strong>${dateText(s,photo.at)}</strong><p class="small muted">${e(photo.stage||photo.quality.orientation)} · ${photo.quality.usable?text(s,'Usable','उपयोग योग्य'):text(s,'Review quality','गुणवत्ता जाँचें')}</p>${photo.vision?`<p class="small"><strong>${e(photo.vision.label)}</strong> · ${photo.vision.freshness}%${photo.rsl_days?` · ${dayValue(s,photo.rsl_days.days)}`:''}</p>`:''}<img src="/api/media/${e(photo.media)}" alt="${text(s,'Specimen observation','नमूने का अवलोकन')}" width="72" height="53" loading="lazy"></li>`).join('')}</ul>`:empty(text(s,'No photos yet.','अभी कोई फ़ोटो नहीं।'))}</section></div>
  <section class="card pad">${cardHead(word(s,'spoilage'),text(s,'Set this once a visible sign has been recorded.','दिखाई देने वाला संकेत दर्ज होने पर समय सेट करें।'))}
  ${item.spoilageAt?`<p>${dateText(s,item.spoilageAt)}</p>`:''}<form data-form="label" data-id="${e(item.id)}">
  ${field(text(s,'Observed date and time','दर्ज तारीख और समय'),input('at','datetime-local',localDT(),'required'))}${submit(text(s,'Save label','लेबल सेव करें'))}</form></section></div>`;
}

function sensors(s) {
  const tabs = [['environment',text(s,'Environmental logger','पर्यावरण लॉगर'),'zone,timestamp,temp_c,humidity_pct,simulated'],
    ['sensor',text(s,'Spectral sensor CSV','स्पेक्ट्रल सेंसर CSV'),'batch_id,timestamp,ch_450,ch_550,ch_650,simulated'],
    ['inventory',text(s,'Inventory CSV','इन्वेंटरी CSV'),'produce,store,storage,supplier,arrival_at,qty_kg,demand_kg_day,cost_per_kg,price_per_kg,simulated']];
  const selected = tabs.find(row=>row[0]===s.importType)||tabs[0], active = selected[0];
  const store = s.store==='all'?'andheri':s.store;
  const sampleTime = new Date(Date.now()-3600e3).toISOString();
  const sample = active==='environment'?`${store}-ambient,${sampleTime},26.4,74,true`:active==='sensor'?`FL-101,${sampleTime},0.34,0.42,0.58,true`:`tomato,${store},ambient,Example supplier,${sampleTime},24,6,40,65,true`;
  const entries = s.data.environment.filter(log=>s.store==='all'||s.data.zones[log.zone]?.store===s.store).sort((a,b)=>a.at.localeCompare(b.at)).slice(-18);
  const readings = s.data.sensors.filter(row=>s.store==='all'||batchLookup(s,row.batchId)?.store===s.store);
  return `${heading(s,'sensors',text(s,'Import zone readings, spectral channels, and receiving records.','ज़ोन रीडिंग, स्पेक्ट्रल चैनल और माल प्राप्ति रिकॉर्ड आयात करें।'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'Zone history','ज़ोन इतिहास'),'',i('temp'))}
  ${chart([{name:'°C',values:entries.map(log=>log.temp),color:'#417753'},{name:'RH %',values:entries.map(log=>log.humidity),color:'#a97a37'}],text(s,'Temperature and humidity trend','तापमान और नमी का रुझान'))}
  ${entries.some(log=>log.simulated)?simBadge(s):''}
  <div class="table-wrap scroll-list"><table><thead><tr><th scope="col">${text(s,'Zone','ज़ोन')}</th><th scope="col">${text(s,'Recorded','दर्ज')}</th><th scope="col">°C</th><th scope="col">RH %</th></tr></thead><tbody>${[...entries].reverse().map(log=>`<tr><td>${e(log.zone)}${log.simulated?` ${simBadge(s)}`:''}</td><td>${dateText(s,log.at)}</td><td>${n(log.temp,1)}</td><td>${n(log.humidity,1)}</td></tr>`).join('')}</tbody></table></div></section>
  <section class="card pad">${cardHead(text(s,'Spectral adapter readings','स्पेक्ट्रल एडैप्टर रीडिंग'),text(s,'Imported channels are stored for evaluation and do not feed the current forecast.','आयातित चैनल मूल्यांकन के लिए सेव हैं और वर्तमान अनुमान में शामिल नहीं हैं।'))}
  ${readings.length?readings.slice(-10).map(reading=>`<div class="risk-row"><span>${e(reading.batchId)} · ${dateText(s,reading.at)} ${reading.simulated?simBadge(s):''}</span><strong>${Object.entries(reading.channels).map(([key,value])=>`${e(key)} ${n(value,3)}`).join(' · ')}</strong></div>`).join(''):empty(text(s,'No spectral readings imported.','कोई स्पेक्ट्रल रीडिंग आयात नहीं।'))}</section></div>
  <section class="card pad">${cardHead(text(s,'Import data','डेटा आयात'))}<div class="chips">${tabs.map(([key,label])=>`<button class="chip" type="button" data-click="import-type" data-value="${key}" aria-pressed="${key===active}">${label}</button>`).join('')}</div>
  <form data-form="import" data-id="${e(active)}">${field(text(s,'CSV file','CSV फ़ाइल'),'<input name="file" type="file" accept=".csv,text/csv" required>')}${submit(text(s,'Validate and import','सत्यापित और आयात करें'))}</form>
  <hr><p class="small muted">${text(s,'Columns for this import','इस आयात के कॉलम')}</p><p class="small" style="overflow-wrap:anywhere"><code>${e(selected[2])}</code></p>
  <a class="link-btn" download="${active}-example.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent(selected[2]+'\n'+sample+'\n')}">${i('download')} ${text(s,'Download CSV example','CSV उदाहरण डाउनलोड करें')}</a>
  <p class="small muted">${text(s,'Use timezone-qualified timestamps. Imports are atomic and duplicate records are skipped.','टाइमज़ोन वाले टाइमस्टैम्प का उपयोग करें। आयात एक साथ होता है और डुप्लिकेट छोड़ दिए जाते हैं।')}</p>
  <hr>${actionBtn(text(s,'Emit simulated sale','सिम्युलेटेड बिक्री भेजें'),'demo-stream','secondary compact','activity')}</section></div>`;
}

const external = (label,link) => `<a href="${e(link)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
const pib = 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2202875&lang=2&reg=48';
const parliament = 'https://sansad.in/getFile/loksabhaquestions/annex/183/AU1773_tyKJYF.pdf?source=pqals';
const dataset = 'https://data.mendeley.com/datasets/42m5tb7yv9/1';

function lab(s) {
  const report = s.report;
  const metrics = [['maeDays',text(s,'RSL mean absolute error','RSL औसत निरपेक्ष त्रुटि')],
    ['leadTimeDays',text(s,'Lead time before visible spoilage','खराबपन दिखने से पहले का समय')],
    ['riskPrecision',text(s,'48h precision','48 घंटे की प्रिसिशन')],['riskRecall',text(s,'48h recall','48 घंटे की रिकॉल')],
    ['intervalCoverage',text(s,'Empirical interval coverage','अनुभवजन्य अंतराल कवरेज')]];
  const status = text(s,'Not measured','मापा नहीं गया');
  return `${heading(s,'lab',text(s,'Try the trained model or review the camera workflow’s evidence.','प्रशिक्षित मॉडल आज़माएँ या कैमरा वर्कफ़्लो के प्रमाण देखें।'),btn(text(s,'Try trained model','प्रशिक्षित मॉडल आज़माएँ'),'/fresh/trained.html','arrow','compact')+btn('metrics.json','/api/model-report','download','secondary compact'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'Camera workflow validation','कैमरा वर्कफ़्लो का सत्यापन'))}
  ${metrics.map(([key,label])=>`<div class="risk-row"><strong>${label}</strong><span>${report?.metrics[key]??status}</span></div>`).join('')}
  <p class="small muted">${text(s,'Validation requires real timestamped outcomes and separation by batch or specimen.','सत्यापन के लिए वास्तविक समय-चिह्नित परिणाम और बैच या नमूने का विभाजन आवश्यक है।')}</p></section>
  <section class="card pad">${cardHead(text(s,'Ablations and internal-quality study','तुलनात्मक प्रयोग और आंतरिक गुणवत्ता अध्ययन'))}
  ${(report?.ablations||[]).map((ablation,index)=>`<div class="risk-row"><strong>${s.lang==='hi'?['एक RGB चित्र','समय के साथ RGB','समय के साथ RGB और कोल्ड चेन'][index]:e(ablation.name)}</strong><span>${ablation.status==='not_run'?text(s,'Not run','चलाया नहीं गया'):e(ablation.status)}</span></div>`).join('')}
  <div class="risk-row"><strong>RGB vs. multispectral / HSI</strong><span>${text(s,'Not run','चलाया नहीं गया')}</span></div>
  <p class="small muted">${text(s,'An advantage from temporal photos or temperature history has yet to be demonstrated on labelled specimens.','लेबल वाले नमूनों पर समयक्रम फ़ोटो या तापमान इतिहास का लाभ अभी प्रमाणित होना है।')}</p></section></div>
  <section class="card pad soft">${cardHead(text(s,'Model card','मॉडल कार्ड'),'',i('lab'))}
  <p><strong>${e(report?.model||'Visible-quality heuristic demo-1.0')}</strong></p>
  <ul class="feature-list"><li>${text(s,'Target: days until the first recorded sign of visible spoilage.','लक्ष्य: पहले दिखाई देने वाले खराबपन तक के दिन।')}</li>
  <li>${text(s,'Inputs: age, catalogue assumption, RGB quality features, previous observation, zone readings.','इनपुट: उम्र, कैटलॉग धारणा, RGB गुणवत्ता, पिछला अवलोकन और ज़ोन रीडिंग।')}</li>
  <li>${text(s,'RGB cannot directly measure internal tissue damage.','RGB आंतरिक ऊतक क्षति सीधे नहीं माप सकता।')}</li>
  <li>${text(s,'Grad-CAM requires a fitted image backbone and is unavailable in this demo.','Grad-CAM के लिए प्रशिक्षित मॉडल चाहिए और इस डेमो में उपलब्ध नहीं है।')}</li></ul>
  <p class="small muted">${text(s,'Report status','रिपोर्ट स्थिति')} · ${report?.validationStatus==='not_run'?text(s,'Not run','चलाया नहीं गया'):e(report?.validationStatus||status)} · ${n(report?.groupCount)} ${text(s,'labelled groups','लेबल समूह')}</p></section></div>`;
}

function judges(s) {
  const steps = [
    ['Review the earliest batch','सबसे कम समय वाला बैच देखें','overview','Compare the predicted quality window with expected sell-through and the cost exposure.','अनुमानित गुणवत्ता अवधि, बिक्री अवधि और लागत जोखिम की तुलना करें।'],
    ['Add a second observation','दूसरा अवलोकन जोड़ें','scan/FL-101','Use the labelled sample or upload real produce images. Check the quality and temporal comparison.','लेबल वाला नमूना या असली उत्पाद फ़ोटो चुनें। गुणवत्ता और समयक्रम तुलना देखें।'],
    ['Compare interventions','हस्तक्षेपों की तुलना करें','batch/FL-101','Open the digital twin, compare feasible actions, and record the chosen outcome.','डिजिटल ट्विन खोलें, विकल्पों की तुलना करें और परिणाम दर्ज करें।'],
    ['Run the paired simulation','युग्मित सिम्युलेशन चलाएँ','simulate','Inspect waste, contribution, and the spread of paired runs.','बर्बादी, योगदान और रनों के अंतर की जाँच करें।'],
    ['Inspect the evidence','प्रमाण देखें','lab','Review the scope of the heuristic and the longitudinal validation status.','हीयूरिस्टिक का दायरा और समयक्रम सत्यापन की स्थिति देखें।']
  ];
  return `${heading(s,'judges',text(s,'A 90-second route through the operational demo.','संचालन डेमो का 90 सेकंड का मार्ग।'))}
  <div class="split"><section class="card pad">${cardHead(text(s,'Walkthrough','डेमो क्रम'))}
  ${steps.map(([en,hi,route,desc,descHi])=>`<div class="action-item">${i('flag')}<div><a href="#${route}"><strong>${text(s,en,hi)}</strong></a><p>${text(s,desc,descHi)}</p></div>${btn(word(s,'open'),'#'+route,'arrow','secondary compact')}</div>`).join('')}</section>
  <aside class="stack"><section class="card pad assistant-card">${cardHead(text(s,'What the prototype demonstrates','प्रोटोटाइप क्या दिखाता है'))}
  <p>${text(s,'A working batch history, repeat-photo comparison, an auditable retail decision, and a dataset collection workflow.','काम करता बैच इतिहास, दोहराई गई फ़ोटो की तुलना, जाँच योग्य रिटेल निर्णय और डेटासेट संग्रह प्रक्रिया।')}</p></section>
  <section class="card pad">${cardHead(text(s,'Roadmap','आगे की योजना'))}<ul class="feature-list"><li>${text(s,'Collect verified longitudinal examples in Indian stores.','भारतीय स्टोर में सत्यापित समयक्रम उदाहरण जुटाएँ।')}</li>
  <li>${text(s,'Test with real inventory and cold-chain feeds.','असली स्टॉक और कोल्ड चेन फ़ीड पर जाँच करें।')}</li><li>${text(s,'Benchmark a validated spectral sensor when available.','स्पेक्ट्रल सेंसर उपलब्ध होने पर सत्यापित परीक्षण करें।')}</li></ul></section></aside></div>`;
}

function sources(s) {
  return `${heading(s,'sources',text(s,'Data provenance and editable assumptions for the prototype.','प्रोटोटाइप के डेटा स्रोत और बदलने योग्य धारणाएँ।'))}
  <div class="split"><div class="stack"><section class="card pad">${cardHead(text(s,'Evidence from India','भारत से प्रमाण'))}
  <p>${text(s,'The NABCONS study commissioned by MoFPI estimated chain-wide post-harvest monetary losses of ₹29,545 crore for fruit and ₹27,459 crore for vegetables. The study covers the supply chain, and the dashboard uses separate demo inventory.','MoFPI के NABCONS अध्ययन में फलों के लिए ₹29,545 करोड़ और सब्ज़ियों के लिए ₹27,459 करोड़ की कटाई के बाद की आपूर्ति शृंखला हानि का अनुमान है। डैशबोर्ड अलग डेमो स्टॉक का उपयोग करता है।')}</p>
  <div class="inline" style="margin-top:9px">${external('PIB · MoFPI',pib)}${external('Lok Sabha Q1773',parliament)}</div></section>
  <section class="card pad">${cardHead(text(s,'Research inputs','शोध इनपुट'))}<p>${text(s,'AgriFreshNET provides stage labels and approximate shelf-life bands. FreshLens has no verified repeated-specimen benchmark from it.','AgriFreshNET अवस्था लेबल और लगभग शेल्फ़-लाइफ़ श्रेणियाँ देता है। इसमें FreshLens के लिए सत्यापित समयक्रम बेंचमार्क उपलब्ध नहीं है।')}</p>
  ${external('AgriFreshNET · DOI 10.17632/42m5tb7yv9.1',dataset)}
  <p class="small muted">${text(s,'Spectral measurements require separate instrumentation and validation.','स्पेक्ट्रल माप के लिए अलग उपकरण और सत्यापन आवश्यक हैं।')}</p></section></div>
  <section class="card pad">${cardHead(text(s,'Catalogue assumptions','कैटलॉग धारणाएँ'),text(s,'Starting shelf-life values in days. Every item is demo-supported and unvalidated.','शुरुआती शेल्फ़-लाइफ़ दिनों में। सभी आइटम डेमो पर आधारित हैं और सत्यापित नहीं हैं।'))}
  <div class="table-wrap"><table><thead><tr><th scope="col">${text(s,'Produce','उत्पाद')}</th><th scope="col">${word(s,'ambient')}</th><th scope="col">${word(s,'cold')}</th></tr></thead>
  <tbody>${Object.entries(s.data.catalogue).map(([k,value])=>`<tr><th scope="row">${e(produceName(s,k))}</th><td>${n(value[3],1)}</td><td>${n(value[4],1)}</td></tr>`).join('')}</tbody></table></div>
  <p class="small muted">${text(s,'Storage settings and sensor readings are used as operating context. Follow your produce-specific storage guidance.','भंडारण सेटिंग और सेंसर रीडिंग केवल संचालन संदर्भ हैं। अपने उत्पाद की भंडारण प्रक्रिया अपनाएँ।')}</p></section></div>`;
}

function settingsView(s) {
  const settings = [['sellNow',text(s,'Sell-now threshold (days)','अभी बेचें सीमा (दिन)')],['soon',text(s,'Soon threshold (days)','जल्द सीमा (दिन)')],
    ['watch',text(s,'Watch threshold (days)','नज़र रखें सीमा (दिन)')],['marginFloor',text(s,'Minimum margin (%)','न्यूनतम मार्जिन (%)')],
    ['markdownMax',text(s,'Maximum markdown (%)','अधिकतम मार्कडाउन (%)')],['coldFreeKg',text(s,'Available cold space (kg)','उपलब्ध कोल्ड स्पेस (किग्रा)')],
    ['transferFee',text(s,'Transfer fee per sold kg (₹)','प्रति बिके किग्रा ट्रांसफ़र शुल्क (₹)')],['restockDays',text(s,'Days until restock','रीस्टॉक तक दिन')]];
  return `${heading(s,'settings',text(s,'Choose a demo role and configure decision thresholds.','डेमो भूमिका चुनें और निर्णय की सीमाएँ सेट करें।'))}
  <div class="split"><section class="card pad">${cardHead(text(s,'Decision settings','निर्णय सेटिंग'),text(s,'Editable prototype assumptions.','प्रोटोटाइप की संपादन योग्य धारणाएँ।'))}
  <form data-form="settings"><div class="fields">${settings.map(([key,label])=>field(label,input(key,'number',s.data.settings[key],
    'min="0" max="1000" step=".01" required '+(s.data.role==='receiving'?'disabled':'')))).join('')}</div>${s.data.role==='receiving'?'':submit(word(s,'save'))}</form></section>
  <div class="stack"><section class="card pad">${cardHead(text(s,'Demo sign-in','डेमो साइन-इन'))}${auth(s)}
  <form data-form="role" style="margin-top:12px">${field(text(s,'Demo role','डेमो भूमिका'),select('role',['manager','receiving','admin'].map(key=>[key,word(s,key)]),s.data.role))}${submit(text(s,'Switch role','भूमिका बदलें'))}</form></section>
  <section class="card pad">${cardHead(text(s,'Data controls','डेटा नियंत्रण'))}
  ${s.data.role==='admin'?`<div class="inline">${btn(text(s,'Export records','रिकॉर्ड निर्यात'),'/api/admin/export','download','secondary compact')}${actionBtn(text(s,'Reset demo','डेमो रीसेट'),'reset','secondary compact')}${actionBtn(text(s,'Delete all records','सभी रिकॉर्ड हटाएँ'),'delete','danger compact')}</div>`:
    `<p class="muted">${text(s,'Admin role is required to export or wipe shared demo data.','साझा डेमो डेटा निर्यात या हटाने के लिए एडमिन भूमिका आवश्यक है।')}</p>`}</section></div></div>`;
}

function pitch(s) {
  return `${heading(s,'pitch',text(s,'Stock decisions before visible quality deteriorates.','दिखाई देने वाली गुणवत्ता घटने से पहले स्टॉक निर्णय।'))}
  <section class="hero"><div><div class="hero-kicker">${i('plant')} FreshLens</div><h2>${text(s,'Give fresh stock a better chance to sell.','ताज़े स्टॉक को बिकने का बेहतर मौका दें।')}</h2>
  <p>${text(s,'Use batch photos, storage history and expected demand to prioritise the next sale, transfer or inspection.','अगली बिक्री, ट्रांसफ़र या जाँच तय करने के लिए बैच फ़ोटो, भंडारण इतिहास और मांग का उपयोग करें।')}</p>${btn(text(s,'Open the demo store','डेमो स्टोर खोलें'),'#overview','arrow','lime')}</div></section>
  <section class="card pad">${cardHead(text(s,'Indian fresh retail context','भारतीय ताज़ा रिटेल का संदर्भ'))}<p>${text(s,'An official study estimated ₹29,545 crore in post-harvest fruit losses and ₹27,459 crore for vegetables across the supply chain.','आधिकारिक अध्ययन ने आपूर्ति शृंखला में फलों के लिए ₹29,545 करोड़ और सब्ज़ियों के लिए ₹27,459 करोड़ की कटाई के बाद की हानि आँकी।')}</p>
  ${btn(navText(s,'sources'),'#sources','docs','secondary compact')}</section>`;
}

function vision(s) {
  return `<iframe id="vision-frame" src="/vision" scrolling="no" title="${text(s,'FreshLens Vision Scanner','FreshLens विज़न स्कैनर')}" style="width:100%;min-height:700px;border:0;background:transparent;display:block;overflow:hidden" onload="try{const d=this.contentWindow.document;this.style.height=d.documentElement.scrollHeight+'px'}catch{}"></iframe>`;
}

const views = {vision,overview,batches,new:register,actions:actionList,scan,batch:batchDetail,simulate:simulator,studio,
  specimen,sensors,lab,judges,sources,settings:settingsView,pitch};
export {layout,views,notFound};
