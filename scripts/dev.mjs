import {spawn} from 'node:child_process';
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const base = fileURLToPath(new URL('..', import.meta.url));
const next = fileURLToPath(new URL('../apps/web/node_modules/next/dist/bin/next', import.meta.url));
const python = process.env.FRESHLENS_PYTHON || 'python';
const nextReady = existsSync(next) && !process.env.FRESHLENS_PYTHON_ONLY;
const host = process.env.FRESHLENS_HOST || '127.0.0.1';
const ml = 'http://127.0.0.1:8001';
const make = (command, args, env = {}, cwd = base) =>
  spawn(command, args, {cwd, stdio: 'inherit', env: {...process.env, ...env}});
const children = [
  make(python, ['-m', 'uvicorn', 'services.ml.main:app', '--host', '127.0.0.1', '--port', '8001']),
  make(python, ['-m', 'uvicorn', 'services.app:app', '--host', nextReady ? '127.0.0.1' : host,
    '--port', nextReady ? '8000' : (process.env.PORT || '3000')], {FRESHLENS_ML_URL: ml})
];
if (nextReady) {
  children.push(make(process.execPath, [next, 'dev', '--hostname', host, '--port', process.env.PORT || '3000'],
    {}, fileURLToPath(new URL('../apps/web', import.meta.url))));
} else {
  console.log('FreshLens is using the Python web launcher. Install apps/web dependencies to launch Next.js.');
}
let stopping = false;
function stop(code) {
  if (stopping) return;
  stopping = true;
  children.forEach(child => child.kill());
  process.exitCode = code;
}
children.forEach(child => {
  child.on('exit', code => stop(code ?? 0));
  child.on('error', error => { console.error(error.message); stop(1); });
});
process.on('SIGINT', () => stop(0));
process.on('SIGTERM', () => stop(0));
