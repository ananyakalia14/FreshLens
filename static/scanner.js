const byId = id => document.getElementById(id);
const fileInput = byId('file');
const mobileCamera = byId('mobile-camera');
const drop = byId('drop');
const dropTarget = byId('drop-target');
const preview = byId('photo-preview');
const video = byId('video');
const capture = byId('capture');
const result = byId('result');
const stockResult = byId('stock-result');
const trayResult = byId('tray-result');
const regions = byId('regions');
const nirUpload = byId('nir-upload');
const simulate = byId('simulate');
const figure = byId('nir-figure');
let scanRequest, nirRequest, activePhoto, stream;
let cameraVersion = 0;
let previewUrl, simulatedUrl, trayItems = [], selectedCrop = '';

function status(id, message, error = false) {
  const element = byId(id);
  element.textContent = message;
  element.classList.toggle('error', error);
  element.classList.remove('sr-only');
}

function stopCamera() {
  cameraVersion++;
  stream?.getTracks().forEach(track => track.stop());
  stream = null;
  video.srcObject = null;
  video.hidden = true;
  capture.hidden = true;
  byId('camera').textContent = 'Take photo';
  byId('camera').disabled = false;
}

async function post(path, photo, signal, nir) {
  const form = new FormData();
  form.append('photo', photo);
  if (nir) form.append('nir', nir);
  if (path === '/api/scan') {
    form.append('storage', byId('storage').value);
    form.append('hours', byId('hours').value || '0');
  }
  const response = await fetch(path, {method: 'POST', body: form, signal});
  if (response.ok) return response;
  const error = await response.json().catch(() => ({}));
  throw new Error(typeof error.detail === 'string' ? error.detail : 'The service could not analyse the image.');
}

function clearInfrared() {
  nirRequest?.abort();
  if (simulatedUrl) URL.revokeObjectURL(simulatedUrl);
  simulatedUrl = undefined;
  byId('nir-image').removeAttribute('src');
  figure.hidden = true;
  status('nir-status', '');
}

const resultTypes = {
  clear: 'No visible disease detected',
  disease: 'Possible disease',
  disorder: 'Possible surface disorder',
  uncertain: 'Uncertain result',
  unsupported: 'Unrecognised photo',
  retake: 'Photo needs review',
};

function positionRegions() {
  if (preview.hidden || !preview.naturalWidth || !trayItems.length) {
    regions.hidden = true;
    return;
  }
  const ratio = Math.min(preview.clientWidth / preview.naturalWidth, preview.clientHeight / preview.naturalHeight);
  const width = ratio * preview.naturalWidth;
  const height = ratio * preview.naturalHeight;
  regions.style.width = `${width}px`;
  regions.style.height = `${height}px`;
  regions.style.left = `${preview.offsetLeft + (preview.clientWidth - width) / 2}px`;
  regions.style.top = `${preview.offsetTop + (preview.clientHeight - height) / 2}px`;
  regions.hidden = false;
}
preview.addEventListener('load', positionRegions);
new ResizeObserver(positionRegions).observe(preview);

const cropPlurals = {tomato: 'tomatoes', potato: 'potatoes', orange: 'oranges'};
const capitalise = word => word[0].toUpperCase() + word.slice(1);
const clearFinding = 'No visible disease detected';

function selectItem(index) {
  const item = trayItems[index];
  Array.from(regions.children).forEach((marker, i) => {
    marker.classList.toggle('selected', i === index);
    marker.setAttribute('aria-pressed', i === index);
  });
  Array.from(byId('tray-items').children).forEach((button, i) => button.setAttribute('aria-pressed', i === index));
  const heading = `${capitalise(selectedCrop)} ${index + 1}`;
  const finding = item.finding ? `Possible ${item.finding.label.toLowerCase()}` :
    item.darkPatch ? 'Dark patch visible' : item.action === 'hold' && item.shelfLife?.basis !== 'storage' ? 'Check for advanced deterioration' :
    item.screen === 'clear' ? clearFinding : 'Disease screen inconclusive';
  byId('tray-item-title').textContent = `${heading} · ${finding}`;
  if (item.finding) {
    byId('tray-item-note').textContent = `${item.finding.score}/100 model match. Confirm the suspected condition before acting.`;
  } else if (item.darkPatch) {
    byId('tray-item-note').textContent = 'Inspect this tomato. The cause of the visible patch remains uncertain.';
  } else if (item.shelfLife?.basis === 'storage') {
    const next = item.action === 'hold' ? 'Hold for inspection.' :
      item.screen === 'clear' ? 'Finding applies to the visible surface.' : 'Check the other side for signs the photo may have missed.';
    byId('tray-item-note').textContent = `${storageWindow(item.shelfLife)} under the selected storage assumptions. ${next}`;
  } else if (item.action === 'hold') {
    byId('tray-item-note').textContent = 'Hold for inspection. The shelf-life model flagged this tomato for a quality review.';
  } else if (item.shelfLife) {
    byId('tray-item-note').textContent = `About ${daysText(item.shelfLife.days)} to visible deterioration. ${item.action === 'sell_today' ? 'Prioritize sale today after inspection.' : 'Sell first after inspection.'}`;
  } else {
    byId('tray-item-note').textContent = 'Check the other side or upload a closer photo of this item.';
  }
}

function addRegion(item, index, flagged, label, onSelect) {
  const marker = document.createElement(onSelect ? 'button' : 'span');
  marker.className = flagged ? 'region flagged' : 'region';
  if (onSelect) {
    marker.type = 'button';
    marker.setAttribute('aria-label', `Select ${label.toLowerCase()} on photo`);
    marker.addEventListener('click', () => {
      onSelect(index);
      const selection = byId('tray-selection');
      if (selection.getBoundingClientRect().bottom > innerHeight) selection.scrollIntoView({block: 'nearest'});
    });
  }
  const [left, top, right, bottom] = item.box;
  marker.style.left = `${left * 100}%`;
  marker.style.top = `${top * 100}%`;
  marker.style.width = `${(right - left) * 100}%`;
  marker.style.height = `${(bottom - top) * 100}%`;
  const number = document.createElement('span');
  number.textContent = index + 1;
  marker.append(number);
  regions.append(marker);
}

function showTray(items, crop) {
  trayItems = items;
  selectedCrop = crop;
  drop.classList.add('boxed');
  const list = byId('tray-items');
  const review = items.filter(item => item.action === 'hold' || item.darkPatch || item.finding).length;
  const counted = items.length === 1 ? crop : cropPlurals[crop];
  byId('tray-title').textContent = `${items.length} ${counted} detected`;
  byId('tray-summary').textContent = review ?
    `${review} flagged for closer inspection. Select a box or number to see the finding.` :
    'Select a box or number to inspect an individual finding.';
  items.forEach((item, index) => {
    const flagged = item.action === 'hold' || Boolean(item.darkPatch || item.finding);
    const label = `${capitalise(crop)} ${index + 1}${flagged ? ', inspect' : ''}`;
    const tile = document.createElement('button');
    tile.type = 'button';
    tile.className = flagged ? 'tray-tile flagged' : 'tray-tile';
    tile.setAttribute('aria-label', label);
    tile.textContent = index + 1;
    tile.addEventListener('click', () => selectItem(index));
    list.append(tile);

    addRegion(item, index, flagged, label, selectItem);
  });
  const visibleFlag = items.findIndex(item => item.darkPatch || item.finding);
  const flagged = visibleFlag >= 0 ? visibleFlag : items.findIndex(item => item.action === 'hold');
  selectItem(Math.max(0, flagged));
  trayResult.hidden = false;
  positionRegions();
  announceResult(`${items.length} ${counted} detected. ${review} flagged for inspection.`, stockResult);
}

function announceResult(message, panel) {
  status('scan-status', message);
  byId('scan-status').classList.add('sr-only');
  if (matchMedia('(max-width: 760px)').matches && panel.getBoundingClientRect().bottom > innerHeight) {
    panel.scrollIntoView({block: 'nearest'});
  }
}

function showResult(data) {
  showStock(data);
  if (data.state === 'tray') {
    showTray(data.items, data.crop);
    return;
  }
  if (data.box) {
    trayItems = [{box: data.box}];
    addRegion(trayItems[0], 0, data.action === 'hold', data.crop);
    positionRegions();
  }
  result.dataset.state = data.state;
  const type = byId('result-type');
  const displayCrop = data.cropName || (data.crop ? data.crop[0].toUpperCase() + data.crop.slice(1) : '');
  type.textContent = displayCrop + (data.cropConfidence != null ? ` (${data.cropConfidence}%)` : '');
  if (data.label && data.state !== 'clear') type.textContent += ` · ${resultTypes[data.state]}`;
  type.hidden = !type.textContent;
  const finding = data.state === 'clear' ? clearFinding : data.label || resultTypes[data.state];
  byId('result-title').textContent = finding;
  byId('score').hidden = data.score == null;
  if (data.score != null) {
    byId('score-value').textContent = `${data.score}/100`;
    byId('score-meter').value = data.score;
  }
  const alts = (data.alternatives || []).map(a => `${a.name} (${a.score}%)`).join(', ');
  byId('result-note').textContent = data.reason || (alts ? `Top alternatives: ${alts}.` : 'The score measures how closely the photo matches the model’s examples.');
  result.hidden = false;
  announceResult(`Scan complete. ${finding}.`, stockResult);
}

function daysText(value) {
  const rounded = Math.round(value * 10) / 10;
  return `${rounded} ${rounded === 1 ? 'day' : 'days'}`;
}

function storageWindow(forecast) {
  return forecast.high <= 0 ? 'Typical storage window elapsed' :
    `${Number(forecast.low.toFixed(1))}–${daysText(forecast.high)} remaining`;
}

const stockActions = {
  sort: ['Sort before selling', 'Hold flagged produce for inspection.'],
  hold: ['Hold for inspection', 'Set this produce aside for a physical inspection before sale.'],
  sell_today: ['Prioritize sale today', 'Inspect first, then sell this stock before longer-life stock.'],
  sell_first: ['Sell first after inspection', 'Inspect first, then rotate this stock ahead of longer-life stock.'],
  inspect: ['Inspect before sale', 'Check the produce in person before deciding when to sell it.'],
};

function showStock(data) {
  const [title, note] = stockActions[data.action] || stockActions.inspect;
  byId('stock-title').textContent = title;
  byId('stock-note').textContent = data.action === 'sort' ?
    `Hold ${data.held} of ${data.items.length} ${cropPlurals[data.crop]} for inspection.${data.shelfLife ? ' Inspect the rest and sell the shortest-life stock first.' : ''}` : note;
  const forecast = data.shelfLife;
  byId('shelf-days').textContent = forecast ?
    forecast.basis === 'storage' ? storageWindow(forecast) : `About ${daysText(forecast.days)}` : 'Estimate unavailable';
  byId('disease-status').textContent = ({
    suspected: data.label || 'Possible disease match',
    no_match: clearFinding,
    partial_clear: `${clearFinding} on ${data.clearCount} of ${data.items?.length} pictured`,
    inconclusive: 'Inconclusive',
  })[data.diseaseStatus] || 'Inconclusive';
  const storage = byId('storage');
  const when = Array.from(storage.options).find(option => option.value === data.storage)?.textContent.toLowerCase();
  const roomColdNote = (data.roomDays && data.coldDays) ? ` Typical healthy life: ${daysText(data.roomDays)} at room temp, ${daysText(data.coldDays)} refrigerated.` : '';
  byId('stock-context').textContent = forecast?.basis === 'storage' ?
    `Storage-based quality estimate for sound potatoes at ${when}, assuming ${data.hoursSinceArrival} hours since arrival. Applies after inspection.` :
    forecast ?
    `${data.state === 'tray' ? 'Shortest estimate among tomatoes without a hold flag. ' : ''}Range ${daysText(forecast.low)} to ${daysText(forecast.high)} at ${when}, assuming ${data.hoursSinceArrival} hours since arrival.${roomColdNote}` :
    data.crop === 'potato' ?
      ['room', 'cool'].includes(data.storage) ? 'Hold flagged potatoes for inspection before estimating their shelf life.' :
      'Choose room temperature or cool, dark storage for a potato quality estimate.' :
    data.crop === 'tomato' && data.storage === 'cold' ? 'Trained tomato shelf-life model covers ambient storage.' :
    'A closer inspection is needed before estimating visible shelf life.';
  const dailyBox = byId('daily-guidance');
  if (data.dailyTip || data.storageTip) {
    byId('daily-tip').textContent = data.dailyTip || '';
    byId('storage-tip').textContent = data.storageTip ? `Storage tip: ${data.storageTip}` : '';
    dailyBox.hidden = false;
  } else {
    dailyBox.hidden = true;
  }
  stockResult.hidden = false;
  storage.querySelector('[value=cool]').hidden = data.crop !== 'potato';
  if (data.crop !== 'potato' && storage.value === 'cool') storage.value = 'room';
  byId('stock-settings').hidden = !data.crop;
}

async function runScan(source) {
  scanRequest?.abort();
  const controller = new AbortController();
  scanRequest = controller;
  stopCamera();
  clearInfrared();
  activePhoto = null;
  nirUpload.disabled = simulate.disabled = true;
  result.hidden = true;
  stockResult.hidden = true;
  trayResult.hidden = true;
  trayItems = [];
  drop.classList.remove('boxed');
  regions.hidden = true;
  regions.replaceChildren();
  byId('tray-items').replaceChildren();
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = undefined;
  preview.removeAttribute('src');
  preview.hidden = true;
  dropTarget.hidden = false;
  status('scan-status', 'Analysing photo…');
  try {
    const photo = typeof source === 'function' ? await source(controller.signal) : source;
    if (controller.signal.aborted) return;
    if (photo.size > 12_000_000) throw new Error('Choose a photo under 12 MB.');
    previewUrl = URL.createObjectURL(photo);
    preview.src = previewUrl;
    preview.hidden = false;
    dropTarget.hidden = true;
    const response = await post('/api/scan', photo, controller.signal);
    const data = await response.json();
    if (controller.signal.aborted) return;
    activePhoto = photo;
    nirUpload.disabled = simulate.disabled = false;
    showResult(data);
  } catch (error) {
    if (!controller.signal.aborted) status('scan-status', error.message, true);
  }
}

byId('storage-form').addEventListener('submit', event => {
  event.preventDefault();
  if (activePhoto) void runScan(activePhoto);
});

function browse() {
  fileInput.click();
}

byId('upload').addEventListener('click', browse);
dropTarget.addEventListener('click', browse);
for (const input of [fileInput, mobileCamera]) {
  input.addEventListener('change', () => {
    const file = input.files[0];
    input.value = '';
    if (file) void runScan(file);
  });
}
drop.addEventListener('dragover', event => {
  event.preventDefault();
  drop.classList.add('drag');
});
drop.addEventListener('dragleave', () => drop.classList.remove('drag'));
drop.addEventListener('drop', event => {
  event.preventDefault();
  drop.classList.remove('drag');
  const file = event.dataTransfer.files[0];
  if (file) void runScan(file);
});
byId('sample').addEventListener('click', () => {
  void runScan(async signal => {
    const response = await fetch('/assets/orange-canker.jpg', {signal});
    if (!response.ok) throw new Error('The sample photo could not load.');
    return new File([await response.blob()], 'sample-orange.jpg', {type: 'image/jpeg'});
  });
});

byId('camera').addEventListener('click', async () => {
  if (stream) {
    stopCamera();
    preview.hidden = !previewUrl;
    dropTarget.hidden = Boolean(previewUrl);
    status('scan-status', '');
    return;
  }
  if (matchMedia('(pointer: coarse)').matches || !navigator.mediaDevices?.getUserMedia) {
    mobileCamera.click();
    return;
  }
  const version = ++cameraVersion;
  byId('camera').disabled = true;
  try {
    const candidate = await navigator.mediaDevices.getUserMedia({video: {facingMode: {ideal: 'environment'}}, audio: false});
    if (version !== cameraVersion) {
      candidate.getTracks().forEach(track => track.stop());
      return;
    }
    stream = candidate;
    video.srcObject = stream;
    video.hidden = false;
    dropTarget.hidden = preview.hidden = true;
    capture.hidden = false;
    byId('camera').textContent = 'Close camera';
    status('scan-status', '');
  } catch {
    if (version === cameraVersion) status('scan-status', 'Camera unavailable. Upload a photo or allow camera access.', true);
  } finally {
    if (version === cameraVersion) byId('camera').disabled = false;
  }
});

capture.addEventListener('click', () => {
  if (!video.videoWidth) {
    status('scan-status', 'Wait for the camera preview.');
    return;
  }
  const version = cameraVersion;
  const canvas = document.createElement('canvas');
  const scale = Math.min(1, 1600 / Math.max(video.videoWidth, video.videoHeight));
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
  canvas.toBlob(blob => {
    if (blob && version === cameraVersion) void runScan(new File([blob], 'camera.jpg', {type: 'image/jpeg'}));
  }, 'image/jpeg', .9);
});

async function infrared(file) {
  if (!activePhoto) return;
  clearInfrared();
  const controller = new AbortController();
  nirRequest = controller;
  status('nir-status', file ? 'Comparing captures…' : 'Creating preview…');
  try {
    if (file?.size > 12_000_000) throw new Error('Choose an NIR image under 12 MB.');
    const response = await post(file ? '/api/nir/compare' : '/api/nir/simulate', activePhoto, controller.signal, file);
    if (file) {
      const {contrast} = await response.json();
      if (!controller.signal.aborted) status('nir-status', `BioVision contrast: ${contrast.toFixed(3)}. This relative index depends on capture and lighting conditions.`);
    } else {
      const blob = await response.blob();
      if (controller.signal.aborted) return;
      simulatedUrl = URL.createObjectURL(blob);
      byId('nir-image').src = simulatedUrl;
      figure.hidden = false;
      status('nir-status', '');
    }
  } catch (error) {
    if (!controller.signal.aborted) status('nir-status', error.message, true);
  }
}
const nirInput = byId('nir-file');
nirUpload.addEventListener('click', () => nirInput.click());
nirInput.addEventListener('change', () => {
  const file = nirInput.files[0];
  nirInput.value = '';
  if (file) void infrared(file);
});
simulate.addEventListener('click', () => void infrared());
const guidePanel = byId('guide-panel');
let guideLoaded = false;
guidePanel?.addEventListener('toggle', async () => {
  if (!guidePanel.open || guideLoaded) return;
  const grid = byId('produce-guide');
  grid.textContent = 'Loading shelf-life guide…';
  try {
    const res = await fetch('/api/produce-guide');
    const data = await res.json();
    guideLoaded = true;
    grid.replaceChildren(...(data.items || []).map(item => {
      const card = document.createElement('div');
      card.className = 'guide-card';
      const title = document.createElement('strong');
      title.textContent = `${item.name} · ${item.category}`;
      const days = document.createElement('span');
      days.className = 'guide-days';
      days.textContent = `Room: ${item.roomDays}d · Fridge: ${item.coldDays}d`;
      const tip = document.createElement('p');
      tip.textContent = item.storageTip;
      card.append(title, days, tip);
      return card;
    }));
  } catch {
    grid.textContent = 'Could not load shelf-life guide.';
  }
});
addEventListener('pagehide', () => {
  stopCamera();
  scanRequest?.abort();
  nirRequest?.abort();
});
