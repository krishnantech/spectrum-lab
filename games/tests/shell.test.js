// Menu, home buttons and offline support: browser tests with Playwright (real Chromium).
// Builds the site like the publish workflow does, serves it under /spectrum-lab/ like GitHub
// Pages, then stops the server to check that everything still opens without internet.
//
//   cd games/tests && npm install && npx playwright install chromium && npm test
const {chromium,devices}=require('playwright');
const fs=require('fs'),os=require('os'),path=require('path'),http=require('http'),{execFileSync}=require('child_process');
const BUILD=path.join(__dirname,'..','..','scripts','build-games-site.sh');
const TMP=fs.mkdtempSync(path.join(os.tmpdir(),'games-')),GAMES=['juice-time','alphabet-time','word-time'];
let fails=0;const ok=(c,m)=>{console.log((c?'PASS ':'FAIL ')+m);if(!c)fails++};
const build=name=>{const d=path.join(TMP,name);execFileSync('bash',[BUILD,d]);return d};
const TYPES={'.html':'text/html','.js':'text/javascript','.css':'text/css','.png':'image/png','.woff2':'font/woff2','.webmanifest':'application/manifest+json'};

let dir,server,port=0;const missing=[];
function start(){return new Promise(res=>{
  server=http.createServer((q,r)=>{
    let p=decodeURIComponent(new URL(q.url,'http://x').pathname);
    if(!p.startsWith('/spectrum-lab/')){r.writeHead(404).end();return}
    let f=path.join(dir,p.slice(14));
    if(fs.existsSync(f)&&fs.statSync(f).isDirectory()){if(!p.endsWith('/')){r.writeHead(301,{location:p+'/'}).end();return}f=path.join(f,'index.html')}
    if(!fs.existsSync(f)){missing.push(p);r.writeHead(404).end();return}
    r.writeHead(200,{'content-type':TYPES[path.extname(f)]||'text/plain','cache-control':'max-age=600'}).end(fs.readFileSync(f)); // Pages caches for 10 minutes
  }).listen(port,'127.0.0.1',()=>{port=server.address().port;res()})})}
const stop=()=>new Promise(r=>{server.close(r);server.closeAllConnections()});
const press=async(page,sel,ms)=>{const b=await page.locator(sel).boundingBox();await page.mouse.move(b.x+b.width/2,b.y+b.height/2);await page.mouse.down();await page.waitForTimeout(ms);await page.mouse.up()};

(async()=>{
  dir=build('v1');await start();
  const ROOT=`http://127.0.0.1:${port}/spectrum-lab/`;
  const browser=await chromium.launch();

  /* ---------- layout and navigation ---------- */
  await Promise.all(['iPad (gen 7) landscape','iPad (gen 7)','iPhone SE','iPhone SE landscape','iPhone 13','Pixel 7'].map(async name=>{
    const ctx=await browser.newContext({...devices[name],serviceWorkers:'block'}),page=await ctx.newPage();
    const errs=[],outside=[];page.on('pageerror',e=>errs.push(e.message));page.on('request',q=>{if(!q.url().startsWith(ROOT))outside.push(q.url())});
    await page.goto(ROOT);
    ok(await page.evaluate(()=>[...document.querySelectorAll('.game,header button')].every(e=>{const b=e.getBoundingClientRect();return b.left>=0&&b.top>=0&&b.right<=innerWidth&&b.bottom<=innerHeight})),`${name}: whole menu on screen`);
    const upright=page.viewportSize().height>page.viewportSize().width;
    for(const g of GAMES){
      await page.goto(ROOT);await page.click(`.game[href="${g}/"]`);await page.waitForURL(ROOT+g+'/');
      if(g==='word-time'&&upright){ // turn-sideways screen covers the game
        await press(page,'#turn .sh-home',1200);await page.waitForURL(ROOT);ok(true,`${name}: ${g} home from turn-sideways screen`);continue}
      await page.click('#start .sh-home');await page.waitForURL(ROOT);
      await page.goto(ROOT+g+'/');await page.click('#play',{force:true});await page.waitForTimeout(300);
      const fit=await page.evaluate(()=>{const r=[...document.querySelectorAll('header>*')].map(e=>e.getBoundingClientRect());return r.every((b,i)=>b.left>=0&&b.right<=innerWidth&&(!i||b.left>=r[i-1].right-1))});
      await press(page,'header .sh-home',200);await page.waitForTimeout(200);
      const stayed=page.url()===ROOT+g+'/'&&await page.locator('header .sh-hint.show').count()===1;
      await press(page,'header .sh-home',1200);await page.waitForURL(ROOT);
      ok(fit&&stayed,`${name}: ${g} header fits, short tap stays, hold goes home`);
    }
    ok(!errs.length&&!outside.length,`${name}: no errors, nothing loaded from other sites ${errs} ${outside}`);
    await ctx.close();
  }));

  /* ---------- offline and updates ---------- */
  {
    const ctx=await browser.newContext(devices['iPad (gen 7) landscape']),page=await ctx.newPage();
    const saved=()=>page.evaluate(()=>caches.keys());
    const until=async(f,ms=15000)=>{const t=Date.now();while(Date.now()-t<ms){if(await f().catch(()=>false))return true;await page.waitForTimeout(100)}return false};
    await page.goto(ROOT);
    await page.evaluate(async()=>{localStorage.setItem('juice-time',JSON.stringify({level:3,cups:7}));await caches.open('someone-else')});
    ok(await until(()=>page.evaluate(()=>!!navigator.serviceWorker.controller)),'offline copy saved on the first visit to the menu');
    const v1=(await saved()).find(k=>k.startsWith('game-time '));
    await stop();
    await page.goto(ROOT);ok(await page.locator('.game').count()===GAMES.length,'offline: menu opens');
    ok(await page.evaluate(async()=>(await document.fonts.load('800 20px "Baloo 2"')).length===1),'offline: font loads');
    for(const g of GAMES){await page.goto(ROOT);await page.click(`.game[href="${g}/"]`);await page.waitForURL(ROOT+g+'/');await page.click('#play',{force:true});await page.waitForTimeout(200);ok(await page.isHidden('#start')&&await page.locator('header .sh-home').count()===1,`offline: ${g} opens and starts`)}
    await page.goto(ROOT+'juice-time');ok(page.url()===ROOT+'juice-time/'&&await page.locator('#scnum').textContent()==='7','offline: address without the last slash works, progress kept');
    await page.goto(ROOT+'nothing-here/');ok(page.url()===ROOT,'offline: unknown address goes to the menu');
    await press(page,'#gear',1200);await page.waitForTimeout(200);
    ok((await page.locator('#offline').textContent()).includes(v1.slice(10)),'grown-up panel: '+await page.locator('#offline').textContent());
    await page.screenshot({path:path.join(TMP,'panel.png')});

    // publish a new version while a game is open
    dir=build('v2');{const f=path.join(dir,'juice-time/index.html');fs.writeFileSync(f,fs.readFileSync(f,'utf8').replace('<title>Juice time','<title>Juice time v2'))}
    fs.writeFileSync(path.join(dir,'sw.js'),fs.readFileSync(path.join(dir,'sw.js'),'utf8').replace(/^const VERSION='.*'/m,"const VERSION='test v2'"));
    await start();
    await page.goto(ROOT+'word-time/');await page.click('#play',{force:true});
    ok(await until(async()=>(await saved()).join()==='someone-else,game-time test v2'),'update: new copy replaces the old one, other caches untouched');
    ok(await page.isHidden('#start'),'update: the open game carries on');
    await page.goto(ROOT+'juice-time/');ok(await page.title()==='Juice time v2','update: next game opened is the new version');

    // a broken publish must not damage the copy on the device
    dir=build('v3');fs.rmSync(path.join(dir,'word-time/index.html'));
    await page.goto(ROOT);await page.evaluate(async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update().catch(()=>{})});await page.waitForTimeout(1500);
    await stop();await page.goto(ROOT+'word-time/');ok(missing.includes('/spectrum-lab/word-time/')&&await page.locator('#play').count()===1,'broken publish: the working copy stays');
    await ctx.close();
  }
  await browser.close();
  console.log(fails?`\n${fails} FAILED`:'\nALL PASSED','(files in '+TMP+')');process.exit(fails?1:0);
})().catch(e=>{console.error(e);process.exit(1)});
