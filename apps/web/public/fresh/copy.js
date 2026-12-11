const paths = {
  home:'M3 10l9-7 9 7v10H3z M9 20v-6h6v6', boxes:'M3 6l9-4 9 4-9 4z M3 6v11l9 5 9-5V6 M12 10v12',
  bolt:'M13 2L4 14h7l-1 8 10-12h-7z', bars:'M3 20h18 M6 16v-5 M12 16V5 M18 16V8',
  camera:'M3 7h4l2-3h6l2 3h4v12H3z M15.5 13a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0',
  temp:'M10 4a2 2 0 0 1 4 0v10a4 4 0 1 1-4 0z M12 9v8', lab:'M9 3h6 M10 3v7l-5 8a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-8V3 M8 15h8',
  flag:'M5 22V3 M5 4h14l-3 4 3 4H5', docs:'M5 3h11l3 3v15H5z M9 9h6 M9 13h6 M9 17h6',
  cog:'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6 M12 2l2 3 3 1 3 1v4l2 1-2 2v3l-3 1-3 1-2 3-2-3-3-1-3-1v-3l-2-2 2-1V7l3-1 3-1z',
  shop:'M3 9l2-5h14l2 5-2 3H5z M5 12v8h14v-8 M10 20v-5h4v5', plus:'M12 5v14 M5 12h14',
  chevron:'M9 6l6 6-6 6', arrow:'M4 12h15 M13 5l7 7-7 7', alert:'M12 3L2 20h20z M12 9v5 M12 17v.5',
  activity:'M2 12h5l3-7 4 14 3-7h5', rupee:'M6 4h13 M6 8h13 M7 4c8 0 8 8 0 8H6l10 8',
  clock:'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M12 7v5l3 2', eye:'M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  share:'M12 15V3 M8 7l4-4 4 4 M5 12v8h14v-8', check:'M5 12l5 5L20 7', menu:'M4 6h16 M4 12h16 M4 18h16',
  download:'M12 3v12 M8 11l4 4 4-4 M4 16v5h16v-5', back:'M20 12H4 M10 6l-6 6 6 6',
  wifi:'M2 8a16 16 0 0 1 20 0 M5 12a11 11 0 0 1 14 0 M8 16a6 6 0 0 1 8 0 M12 20h.01',
  plant:'M12 21v-9 M12 14C5 15 3 10 3 6c6 0 9 2 9 8 M12 12c0-6 4-8 9-8 0 5-3 9-9 8',
  search:'M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0 M14.5 14.5L21 21',
  close:'M18 6L6 18 M6 6l12 12',
  timelapse:'M4 5h16v14H4z M8 5v14 M16 5v14 M4 9h4 M4 15h4 M16 9h4 M16 15h4 M10.5 9.5l4 2.5-4 2.5z'
};
const nav = {
  vision:['Vision Scanner','विज़न स्कैनर','camera'],
  overview:['Operations','संचालन','home'], batches:['Batches','बैच','boxes'], actions:['Action queue','कार्य सूची','bolt'],
  simulate:['Simulator','सिम्युलेटर','bars'], studio:['Time-lapse Studio','टाइम-लैप्स स्टूडियो','timelapse'],
  sensors:['Cold chain & sensors','कोल्ड चेन और सेंसर','temp'], lab:['Model Lab','मॉडल लैब','lab'],
  judges:['Judge walkthrough','जजों के लिए डेमो','flag'], sources:['Sources & assumptions','स्रोत और धारणाएँ','docs'],
  settings:['Settings & admin','सेटिंग्स और एडमिन','cog'], pitch:['About FreshLens','FreshLens क्या है','plant'],
  new:['New batch','नया बैच','plus'], batch:['Batch digital twin','बैच डिजिटल ट्विन','boxes'],
  scan:['Capture observation','अवलोकन कैप्चर','camera'], specimen:['Specimen','नमूना','camera']
};
const labels = {
  active:['Active batches','सक्रिय बैच'], exposure:['Financial exposure','वित्तीय जोखिम'], urgent:['Sell now','अभी बेचें'],
  soon:['Soon','जल्द'], watch:['Watch','नज़र रखें'], healthy:['Healthy','स्थिर'],
  simulated:['SIMULATED DEMO DATA','सिम्युलेटेड डेमो डेटा'], sim:['SIMULATION','सिम्युलेशन'],
  days:['days','दिन'], day:['day','दिन'], kg:['kg','किग्रा'],
  scan:['Scan','स्कैन'], save:['Save','सेव करें'], open:['Open','खोलें'], back:['Back','वापस'],
  confirm:['Confirm','पुष्टि करें'], admin:['Admin','एडमिन'], manager:['Store manager','स्टोर मैनेजर'],
  receiving:['Receiving staff','माल प्राप्ति टीम'], ambient:['Ambient','सामान्य तापमान'], cold:['Cold zone','कोल्ड ज़ोन'],
  hold:['Continue monitoring','निगरानी जारी रखें'], verify:['Inspect and verify','निरीक्षण और पुष्टि करें'],
  prioritize:['Prioritize for sale','पहले बेचें'], markdown:['Apply markdown','दाम घटाएँ'],
  transfer:['Transfer stock','स्टॉक स्थानांतरित करें'], redirect:['Review surplus','अधिशेष की समीक्षा करें'],
  reduce:['Review replenishment','नई खरीद की समीक्षा करें'], compost:['Segregate and review disposal','अलग करें और निपटान जाँचें'],
  'cold-action':['Move to cold storage','कोल्ड स्टोरेज में भेजें'], inspect:['Inspect sample','नमूने की जाँच करें'],
  observe:['Schedule observation','अवलोकन तय करें'], routine:['Routine monitoring','सामान्य निगरानी'],
  low:['Low','कम'], limited:['Limited','सीमित'], moderate:['Moderate','मध्यम'], observed:['Observed','दर्ज'],
  receipt:['Received','प्राप्त'], sale:['Sale','बिक्री'], movement:['Storage movement','स्थानांतरण'],
  transport:['Transport note','परिवहन नोट'], spoilage:['First visible spoilage','पहला दिखाई देने वाला खराबपन'],
  disposal:['Disposal','निपटान'], action:['Intervention completed','कार्रवाई पूरी'], observation:['Observation','अवलोकन'],
  manual:['Manual','मैनुअल'], demo:['Simulated','सिम्युलेटेड'], inventory:['Inventory integration','इन्वेंटरी इंटीग्रेशन'],
  context:['Storage and age inputs','भंडारण और समय के इनपुट'], recorded:['Recorded observation','दर्ज अवलोकन']
};
const warnings = {
  soft_focus:['Photo appears blurred','फ़ोटो धुंधली है'], underexposed:['Too dark','बहुत अंधेरा'],
  overexposed:['Too bright','बहुत उजाला'], low_subject_detail:['Subject is unclear or obstructed','वस्तु अस्पष्ट या ढकी है'],
  reference_missing:['Reference card not detected','रेफ़रेंस कार्ड नहीं मिला'],
  strong_color_cast:['Strong colour cast','रंग में अधिक बदलाव'],
  framing_or_lighting_changed:['Framing or lighting changed','फ़्रेमिंग या रोशनी बदल गई']
};
const e = value => String(value ?? '').replace(/[&<>"']/g, character =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
const i = (name, size = 18) => `<svg class="ico" aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name] || paths.activity}"/></svg>`;
const pair = (state, a, b) => state.lang === 'hi' ? b : a;
const word = (state, key) => {
  const item = labels[key] || warnings[key];
  return item ? item[state.lang === 'hi' ? 1 : 0] : key;
};
const navText = (state, key) => pair(state, nav[key]?.[0] || key, nav[key]?.[1] || key);
const n = (value, decimals = 0) => new Intl.NumberFormat('en-IN',{maximumFractionDigits:decimals}).format(value || 0);
const rs = value => `₹${n(value)}`;
const dateText = (state,value) => value ? new Intl.DateTimeFormat(state.lang === 'hi' ? 'hi-IN' : 'en-IN',
  {day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(new Date(value)) : '—';
const dayValue = (state, value) => value == null ? '—' : `${n(value,1)} ${word(state,'days')}`;
const produceName = (state, key) => state.data.catalogue[key]?.[state.lang === 'hi' ? 1 : 0] || key;
const actionName = (state, row) => {
  const action = typeof row === 'string' ? row : row.action;
  const markdown = typeof row === 'object' && action === 'markdown' && row.preferred.discount;
  return word(state, action === 'cold' ? 'cold-action' : action) + (markdown ? ` · ${markdown}%` : '');
};
const storeName = (state, key) => state.data.stores[key]?.[state.lang === 'hi' ? 'hi' : 'name'] || key;
const veggieImages = {
  banana: 'banana.jpg',
  coriander: 'coriander.jpg',
  'green-chilli': 'green-chilli.jpg',
  guava: 'guava.jpg',
  lemon: 'lemon.jpg',
  mango: 'mango.jpg',
  okra: 'okra.jpg',
  onion: 'onion.jpg',
  papaya: 'papaya.jpg',
  potato: 'potato.jpg',
  spinach: 'spinach.jpg',
  tomato: 'tomatoes-growing-garden_1268-35916.avif'
};
const produceIcon = (state, key) => veggieImages[key]
  ? `<img class="produce produce-img" src="/veggies/${veggieImages[key]}" alt="" loading="lazy">`
  : `<span class="produce" aria-hidden="true">${state.data.catalogue[key]?.[2] || '🌱'}</span>`;
const simBadge = () => '';
const badge = (state, key) => `<span class="badge ${e(key)}">${key === 'sell-now' ? i('alert',12) : i(key === 'healthy' ? 'check' : 'clock',12)} ${word(state,key === 'sell-now' ? 'urgent' : key)}</span>`;
export {nav,e,i,pair,word,navText,n,rs,dateText,dayValue,produceName,actionName,storeName,produceIcon,simBadge,badge};
