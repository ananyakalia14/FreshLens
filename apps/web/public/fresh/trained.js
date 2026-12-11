const api = '/api/trained';
const form = document.querySelector('#forecast-form');
const status = document.querySelector('#forecast-status');
const submit = form.querySelector('button[type=submit]');
const reset = document.querySelector('#reset-example');

async function request(options) {
  const response = await fetch(api, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Check the measurements or try again.');
  }
  return response.json();
}

async function setup() {
  const model = await request();
  const combination = form.elements.namedItem('combination');
  for (const value of model.combinations) {
    combination.add(new Option(value.replace('/', ' · '), value));
  }
  function fillExample() {
    const {species, storage, ...measurements} = model.example;
    combination.value = species + '/' + storage;
    for (const [key, value] of Object.entries(measurements)) form.elements.namedItem(key).value = value;
    status.textContent = 'Study example ready.';
  }
  reset.addEventListener('click', fillExample);
  fillExample();
  submit.disabled = reset.disabled = false;
  const m = model.validation;
  document.querySelector('#benchmark-summary').textContent =
    `Mean absolute error was ${m.nested_mae_days.toFixed(2)} days in grouped validation across ${m.nested_specimens} fruits and ${m.reserved_mae_days.toFixed(2)} days on ${m.reserved_specimens} reserved fruits.`;
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const [species, storage] = form.elements.namedItem('combination').value.split('/');
  const payload = {species, storage};
  for (const input of form.querySelectorAll('input')) payload[input.name] = input.valueAsNumber;
  submit.disabled = true;
  reset.disabled = true;
  status.textContent = 'Running prediction…';
  try {
    const result = await request({method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
    const estimate = `${result.days.toFixed(2)} days to stage 2. Estimated range ${result.lower_days.toFixed(2)}–${result.upper_days.toFixed(2)} days.`;
    status.textContent = [estimate, ...result.warnings].join(' ');
  } catch (error) {
    status.textContent = error.message;
  } finally {
    submit.disabled = false;
    reset.disabled = false;
  }
});

setup().catch(error => { status.textContent = error.message; });
