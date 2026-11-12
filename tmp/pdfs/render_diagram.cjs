const fs = require('fs');
const path = require('path');
const { chromium } = require('/Users/qudo7496/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const chunks = '/Users/qudo7496/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/chunks';
(async () => {
 const browser = await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless:true});
 const page = await browser.newPage({viewport:{width:1500,height:600},deviceScaleFactor:2});
 await page.route('http://diagram.local/**', async route => {
  const name = path.basename(new URL(route.request().url()).pathname);
  if (name.endsWith('.mjs')) {
   const content = fs.readFileSync(path.join(chunks,name),'utf8').replace(/^import \{ createRequire[^\n]*\n/, '');
   await route.fulfill({contentType:'text/javascript',body:content});
  } else await route.fulfill({contentType:'text/html',body:'<html><body style="margin:0;background:white"><div id="diagram"></div></body></html>'});
 });
 await page.goto('http://diagram.local/');
 const source = fs.readFileSync('output/pdf/checkpoint-2-diagram.mmd','utf8');
 await page.evaluate(async source => {
  const {default:mermaid} = await import('/mermaid.core-IBIRCUCB.mjs');
  mermaid.initialize({startOnLoad:false,theme:'base',themeVariables:{fontFamily:'Arial',fontSize:'18px',primaryColor:'#edf4f8',primaryTextColor:'#163247',primaryBorderColor:'#6b8ea3',lineColor:'#6b8ea3'},flowchart:{htmlLabels:false,curve:'linear',nodeSpacing:22,rankSpacing:30}});
  const {svg} = await mermaid.render('workflow',source);
  document.querySelector('#diagram').innerHTML=svg;
 },source);
 await page.locator('#diagram svg').screenshot({path:'tmp/pdfs/diagram.png'});
 await browser.close();
})();
