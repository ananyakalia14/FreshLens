import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp, rm} from 'node:fs/promises';
import {createInterface} from 'node:readline';
import {createRequire} from 'node:module';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
const {chromium} = require(process.env.FRESHLENS_PLAYWRIGHT || 'playwright');
const directory = await mkdtemp(join(tmpdir(),'freshlens-browser-'));
const bridge = spawn(process.env.FRESHLENS_PYTHON || 'python',['-u','-m','tests.browser_bridge'],{
  cwd:fileURLToPath(new URL('..',import.meta.url)),
  env:{...process.env,FRESHLENS_DB:join(directory,'test.sqlite3'),FRESHLENS_ML_URL:''},
  stdio:['pipe','pipe','inherit']
});
const outbound = createInterface({input:bridge.stdout});
const pending = [];
outbound.on('line', line => {
  const job=pending.shift();
  if (job) job.resolve(JSON.parse(line));
});
bridge.on('exit',()=>pending.splice(0).forEach(job=>job.reject(new Error('ASGI bridge exited.'))));
const forward = request => new Promise((resolve,reject)=>{
  pending.push({resolve,reject});
  bridge.stdin.write(JSON.stringify(request)+'\n');
});
let browser;
try {
  browser=await chromium.launch({executablePath:process.env.FRESHLENS_CHROME || undefined,headless:true});
  const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,deviceScaleFactor:1,
    hasTouch:true,serviceWorkers:'block',locale:'en-IN'});
  let simulateOffline = false;
  const origin='http://freshlens.test';
  await context.route(origin+'/**',async route=>{
    const request=route.request();
    if (simulateOffline&&new URL(request.url()).pathname.startsWith('/api/')) return route.abort('internetdisconnected');
    const response=await forward({method:request.method(),url:request.url(),headers:await request.allHeaders(),
      body:request.postDataBuffer()?.toString('base64')||''});
    if (response.error) return route.fulfill({status:500,body:response.error});
    return route.fulfill({status:response.status,headers:response.headers,body:Buffer.from(response.body,'base64')});
  });
  const page=await context.newPage();
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  await page.goto(origin);
  await page.getByRole('heading',{name:'Operations',exact:true}).waitFor();
  assert.equal(await page.locator('html').getAttribute('lang'),'en');
  assert(await page.getByText('DEMO MODEL, NOT TRAINED',{exact:true}).isVisible());
  assert(await page.evaluate(()=>document.documentElement.scrollWidth===390));
  if (process.env.FRESHLENS_TEST_SCREENSHOT) await page.screenshot({path:process.env.FRESHLENS_TEST_SCREENSHOT,fullPage:true});
  await page.getByRole('link',{name:'New batch',exact:true}).click();
  await page.locator('[name="supplier"]').fill('Browser test farm');
  await page.getByLabel('SIMULATED DEMO DATA').check();
  await page.getByRole('button',{name:'Register batch'}).click();
  await page.getByRole('heading',{name:'Capture observation',exact:true}).waitFor();
  const batchId=page.url().split('/').at(-1);
  await page.getByRole('button',{name:'Use simulated sample'}).click();
  await page.getByRole('heading',{name:'Batch digital twin',exact:true}).waitFor();
  assert(await page.getByText('Remaining quality life',{exact:true}).isVisible());
  assert.match(await page.getByRole('link',{name:'WhatsApp',exact:true}).getAttribute('href'),/^https:\/\/wa\.me\/\?text=/);
  await page.locator('form[data-form=event] [name=kind]').selectOption('action');
  await page.locator('[name=outcome]').fill('Reviewed in mobile test');
  await page.getByRole('button',{name:'Save to timeline'}).click();
  await page.getByText('Reviewed in mobile test',{exact:true}).waitFor();
  await page.getByRole('link',{name:'Re-scan'}).click();
  simulateOffline=true;
  await page.getByRole('button',{name:'Use simulated sample'}).click();
  await page.getByText('1 queued',{exact:false}).waitFor();
  simulateOffline=false;
  await page.evaluate(()=>window.dispatchEvent(new Event('online')));
  await page.getByText('Compared with the earliest usable photo',{exact:false}).waitFor();
  await page.getByRole('button',{name:'Switch to Hindi'}).click();
  assert.equal(await page.locator('html').getAttribute('lang'),'hi');
  await page.getByRole('button',{name:'English चुनें'}).click();
  await page.goto(origin+'/#simulate');
  await page.getByRole('button',{name:'Run simulation'}).click();
  await page.getByText('Paired waste difference',{exact:false}).waitFor();
  await page.goto(origin+'/#lab');
  await page.getByText('Visible-quality heuristic demo-1.0',{exact:true}).waitFor();
  assert(await page.getByText('Not measured',{exact:true}).first().isVisible());
  await page.getByRole('button',{name:'Switch to Hindi'}).click();
  const hindiRoutes = {'overview':'संचालन','batches':'बैच','actions':'कार्य सूची','studio':'टाइम-लैप्स स्टूडियो',
    'sensors':'कोल्ड चेन और सेंसर','judges':'जजों के लिए डेमो','sources':'स्रोत और धारणाएँ',
    'settings':'सेटिंग्स और एडमिन','pitch':'FreshLens क्या है'};
  for (const [route,title] of Object.entries(hindiRoutes)) {
    await page.goto(origin+'/#'+route);
    await page.getByRole('heading',{name:title,exact:true,level:1}).waitFor();
    assert(await page.evaluate(()=>document.documentElement.scrollWidth===390));
  }
  await page.getByRole('button',{name:'English चुनें'}).click();
  const problems=await page.evaluate(()=>{
    const missingLabel=[...document.querySelectorAll('button,a,input,select,textarea')].filter(node=>{
      if (!node.getClientRects().length) return false;
      return !node.textContent.trim()&&!node.getAttribute('aria-label')&&
        !node.getAttribute('title')&&!node.labels?.length;
    });
    return missingLabel.map(node=>node.outerHTML.slice(0,180));
  });
  assert.deepEqual(problems,[]);
  assert.deepEqual(errors,[]);
  console.log(`390 px mobile browser workflow passed (${batchId}): registration, scan, digital twin, WhatsApp link, outcome, offline replay, Hindi routes, simulator and report.`);
} finally {
  await browser?.close();
  bridge.stdin.end();
  await new Promise(resolve=>{if (bridge.exitCode!==null) resolve(); else bridge.once('exit',resolve);});
  await rm(directory,{recursive:true,force:true});
}
