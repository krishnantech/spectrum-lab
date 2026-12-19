// Word time: browser tests with Playwright (real Chromium, emulated iPad and phones).
// Plays the game like a child would: drags letters, checks the levels, the hints,
// the phonics order, the turn-sideways screen, the grown-up settings, and that the
// longest words fit on the smallest phone. Speech is replaced by a stub that records
// what would be said, so no voices are needed and the run is quick.
//
//   cd games/word-time/tests && npm install && npx playwright install chromium && npm test
//
// Screenshots go to tests/screenshots/ (not committed). Exit code 1 if anything fails.
const {chromium,devices}=require('playwright');
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const PAGE=path.join(__dirname,'..','index.html');
const FILE=pathToFileURL(PAGE).href;
const OUT=path.join(__dirname,'screenshots');
fs.mkdirSync(OUT,{recursive:true});
let fails=0;const ok=(c,m)=>{console.log((c?'PASS ':'FAIL ')+m);if(!c)fails++};

// speech stub: records what is said and "finishes" quickly
const STUB=`(()=>{window.__said=[];
  class U{constructor(t){this.text=t}}
  window.SpeechSynthesisUtterance=U;
  const ss={speak(u){if(u.text.trim())__said.push(u.text);setTimeout(()=>u.onend&&u.onend(),60)},cancel(){},getVoices(){return[]},onvoiceschanged:null};
  Object.defineProperty(window,'speechSynthesis',{value:ss});
})();`;

// static check: every word's sound units spell the word
{
  const src=fs.readFileSync(PAGE,'utf8');
  const list=eval(src.match(/const LIST=(\[[\s\S]*?\n\]);/)[1]);
  for(const [name,,spec] of list){
    const spelled=spec.split(' ').map(t=>t.slice(0,t.indexOf(':'))).join('').replace(/_/g,' ');
    if(spelled!==name.toUpperCase())ok(false,`units spell ${name}: got ${spelled}`);
  }
  ok(list.length===26,'26 words, units spell each word');
}

async function drag(page,from,to){
  const a=await from.boundingBox(),b=await to.boundingBox();
  await page.mouse.move(a.x+a.width/2,a.y+a.height/2);await page.mouse.down();
  await page.mouse.move(b.x+b.width/2,b.y+b.height/2,{steps:8});await page.mouse.up();
  await page.waitForTimeout(400);
}
const level=page=>page.evaluate(()=>[...document.querySelectorAll('#stars svg')].findIndex(s=>s.classList.contains('now'))+1);
async function waitUnlocked(page){await page.waitForSelector('.slot.next',{timeout:15000})}
async function nextLetter(page){return page.evaluate(()=>{const s=[...document.querySelectorAll('#slots .slot')];const i=s.findIndex(x=>x.classList.contains('next'));return document.querySelector('#label').children[i].textContent})}
async function fillWithHints(page){
  while(await page.$('.slot.next')){
    const L=await nextLetter(page);
    const tile=page.locator('#tiles .tile:not(.used):not(.spacer):not(.off)',{hasText:L}).first();
    await drag(page,tile,page.locator('.slot.next'));
    await page.waitForTimeout(150);
  }
}
async function fits(page,tag){
  const r=await page.evaluate(()=>{const vw=innerWidth,vh=innerHeight;const els=[...document.querySelectorAll('.slot,.tile:not(.spacer),#card,#label,header button')];
    const bad=els.filter(e=>{const b=e.getBoundingClientRect();return b.left<-1||b.top<-1||b.right>vw+1||b.bottom>vh+1});
    // label must stay inside the card
    const c=document.querySelector('#card').getBoundingClientRect(),l=document.querySelector('#label').getBoundingClientRect();
    return{bad:bad.length,label:l.right<=c.right+1,t:getComputedStyle(document.documentElement).getPropertyValue('--t')}});
  ok(r.bad===0&&r.label,`${tag}: everything on screen, label inside card (tile ${r.t})`);
}

(async()=>{
  const browser=await chromium.launch();

  /* ---------- full play-through on iPad landscape ---------- */
  {
    const ctx=await browser.newContext({...devices['iPad (gen 7) landscape']});
    await ctx.addInitScript(STUB);
    const page=await ctx.newPage();
    const errs=[];page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
    await page.goto(FILE);
    await page.screenshot({path:OUT+'/ipad-start.png'});
    await page.click('#play',{force:true});
    await waitUnlocked(page);
    const said=await page.evaluate(()=>__said.slice());
    ok(JSON.stringify(said)===JSON.stringify(['Cat.','kuh','ah','tuh','Cat.']),'intro sounds out CAT: '+said.join(' | '));
    ok(await level(page)===1,'level 1');
    // tiles sit under their blanks
    const aligned=await page.evaluate(()=>{const s=[...document.querySelectorAll('#slots .slot')],t=[...document.querySelectorAll('#tiles .tile')];
      return s.every((x,i)=>Math.abs((x.getBoundingClientRect().left+x.getBoundingClientRect().right)/2-(t[i].getBoundingClientRect().left+t[i].getBoundingClientRect().right)/2)<2)&&t.map(x=>x.textContent).join('')==='CAT'});
    ok(aligned,'L1: C A T each under its own blank');
    ok(await page.locator('#tiles .tile.off').count()===2&&await page.locator('#tiles .tile.hint').textContent()==='C','L1: only C is live and glowing');
    ok(!(await page.isVisible('#skip')),'no skip arrow in level 1');
    await page.screenshot({path:OUT+'/ipad-L1.png'});
    // dragging a greyed letter does nothing
    await drag(page,page.locator('#tiles .tile').nth(2),page.locator('#slots .slot').nth(0));
    ok(await page.locator('.slot.fill').count()===0,'L1: greyed T cannot be placed');
    // drop outside the word: floats back
    await drag(page,page.locator('#tiles .tile').nth(0),page.locator('#card'));
    ok(await page.locator('.slot.fill').count()===0,'L1: C dropped on the picture floats back');
    await page.evaluate(()=>__said.length=0);
    for(let i=0;i<3;i++){await drag(page,page.locator('#tiles .tile').nth(i),page.locator('#slots .slot').nth(i));if(i===0)await page.screenshot({path:OUT+'/ipad-L1-placed.png'})}
    await page.waitForTimeout(900);
    const said1=await page.evaluate(()=>__said.slice());
    ok(said1.slice(0,4).join(' ')==='kuh ah tuh Cat!','L1: each letter says its sound, then the word: '+said1.join(' | '));
    await page.screenshot({path:OUT+'/ipad-L1-done.png'});

    /* level 2 */
    await page.waitForFunction(()=>document.querySelectorAll('#stars svg.on').length===1&&document.querySelector('.slot.next'),null,{timeout:15000});
    ok(await level(page)===2,'level 2');
    const order=await page.evaluate(()=>[...document.querySelectorAll('#tiles .tile')].map(t=>t.textContent).join(''));
    ok(order!=='CAT'&&[...order].sort().join('')==='ACT','L2: letters shuffled: '+order);
    ok(await page.locator('.tile.hint').textContent()===await nextLetter(page),'L2: glowing tile is the next letter');
    ok(await page.locator('#tiles .tile.off').count()===2,'L2: the other letters are greyed');
    await page.screenshot({path:OUT+'/ipad-L2.png'});
    await fillWithHints(page);

    /* level 3 */
    await page.waitForFunction(()=>document.querySelectorAll('#stars svg.on').length===2&&document.querySelector('.slot.next'),null,{timeout:15000});
    ok(await level(page)===3,'level 3');
    ok(await page.isVisible('#skip'),'L3: skip arrow shown');
    ok(await page.locator('.tile.hint').count()===0&&await page.locator('.tile.off').count()===0,'L3: no glow, nothing greyed');
    await page.screenshot({path:OUT+'/ipad-L3.png'});
    const want=await nextLetter(page);
    const wrong=page.locator('#tiles .tile',{hasText:want==='C'?'T':'C'});
    await page.evaluate(()=>__said.length=0);
    for(let k=0;k<3;k++){
      await drag(page,wrong,page.locator('.slot.next'));
      await page.waitForTimeout(200);
      if(k<2)ok(await page.locator('.tile.hint').count()===0,`L3: no glow after ${k+1} wrong`);
    }
    ok(await page.locator('.slot.fill').count()===0,'L3: wrong letters never placed');
    const saidW=await page.evaluate(()=>__said.slice());
    ok(saidW.length===3&&saidW.every(s=>s===(want==='C'?'tuh':'kuh')),'L3: wrong letter says its own sound: '+saidW.join(' | '));
    ok(await page.locator('.tile.hint').textContent()===want,'L3: after 3 tries the right letter glows');
    await page.screenshot({path:OUT+'/ipad-L3-help.png'});
    await fillWithHints(page);

    /* next word: DOG, then skip from level 3 */
    await page.waitForFunction(()=>document.querySelector('#label').textContent==='DOG'&&document.querySelector('.slot.next'),null,{timeout:15000});
    ok(true,'after CAT level 3 comes DOG level 1');
    const st=await page.evaluate(()=>JSON.parse(localStorage.getItem('word-time')));
    ok(st.idx===1&&st.level===1&&st.done.includes('Cat'),'progress saved');
    for(let lv=1;lv<=2;lv++){await fillWithHints(page);await page.waitForFunction(n=>document.querySelectorAll('#stars svg.on').length===n&&document.querySelector('.slot.next'),lv,{timeout:15000})}
    await page.click('#skip');
    await page.waitForFunction(()=>document.querySelector('#label').textContent==='SUN',null,{timeout:5000});
    ok(true,'skip in level 3 goes to SUN');

    /* idle: "show the way" ghost appears */
    await waitUnlocked(page);
    await page.waitForSelector('.ghost.guide',{timeout:9000}).then(()=>ok(true,'show the way glides a faint letter after a pause'),()=>ok(false,'show the way'));

    /* settings: short tap shows hint, hold opens */
    const g=await page.locator('#gear').boundingBox();
    await page.mouse.move(g.x+26,g.y+26);await page.mouse.down();await page.waitForTimeout(200);await page.mouse.up();
    ok(await page.locator('#ghint.show').count()===1&&await page.isHidden('#set'),'gear: short tap only shows the hint');
    await page.mouse.down();await page.waitForTimeout(1200);await page.mouse.up();
    ok(await page.isVisible('#set'),'gear: hold for 1s opens settings');
    await page.screenshot({path:OUT+'/ipad-settings.png'});
    await page.uncheck('#l3');await page.selectOption('#goto','25');await page.click('#close');
    await waitUnlocked(page);
    ok(await page.locator('#label').textContent()==='ICE\u00a0CREAM'&&await page.locator('#stars svg').count()===2,'go to Ice cream, 2 stars with level 3 off');
    ok(await page.locator('#tiles .tile.spacer').count()===1&&await page.locator('.slot.gap').count()===1,'space is pre-filled, not a tile');
    const saidI=await page.evaluate(()=>__said.slice(-7));
    await fits(page,'iPad Ice cream');
    await page.screenshot({path:OUT+'/ipad-icecream.png'});
    // finish Ice cream L1 + L2 → finale
    await fillWithHints(page);
    await page.waitForFunction(()=>document.querySelectorAll('#stars svg.on').length===1&&document.querySelector('.slot.next'),null,{timeout:15000});
    await fillWithHints(page);
    await page.waitForSelector('#fin:not([hidden])',{timeout:15000});
    ok(true,'level 3 off: Ice cream L2 → finale');
    await page.waitForTimeout(1500);
    await page.screenshot({path:OUT+'/ipad-finale.png'});

    /* portrait: turn sideways */
    await page.setViewportSize({width:810,height:1080});
    ok(await page.isVisible('#turn'),'portrait shows Turn me sideways');
    await page.waitForTimeout(800);
    await page.screenshot({path:OUT+'/ipad-portrait.png'});
    await page.setViewportSize({width:1080,height:810});
    ok(await page.isHidden('#turn'),'landscape hides it again');
    ok(errs.length===0,'no page errors '+errs.join('; '));
    await ctx.close();
  }

  /* ---------- portrait pause mid-intro ---------- */
  {
    const ctx=await browser.newContext({...devices['iPad (gen 7) landscape']});
    await ctx.addInitScript(STUB);
    const page=await ctx.newPage();
    await page.goto(FILE);await page.click('#play',{force:true});
    await page.waitForTimeout(500);
    await page.setViewportSize({width:810,height:1080});
    const n=await page.evaluate(()=>__said.length);await page.waitForTimeout(2000);
    ok(await page.evaluate(()=>__said.length)===n&&!(await page.$('.slot.next')),'portrait pauses the intro');
    await page.setViewportSize({width:1080,height:810});
    await waitUnlocked(page);ok(true,'turning back resumes it');
    await ctx.close();
  }

  /* ---------- phones, landscape: every word fits ---------- */
  for(const name of ['iPhone 13 landscape','iPhone SE landscape','Pixel 7 landscape']){
    const ctx=await browser.newContext({...devices[name]});
    await ctx.addInitScript(STUB);
    const page=await ctx.newPage();
    await page.goto(FILE);
    const tag=name.replace(/ /g,'-');
    await page.screenshot({path:OUT+`/${tag}-start.png`});
    await page.click('#play',{force:true});await waitUnlocked(page);
    await page.screenshot({path:OUT+`/${tag}-cat.png`});
    for(const i of [0,11,22,23,24,25]){
      await page.evaluate(i=>{const s=JSON.parse(localStorage.getItem('word-time')||'{}');s.idx=i;s.level=2;s.sayq=false;localStorage.setItem('word-time',JSON.stringify(s))},i);
      await page.reload();await page.click('#play',{force:true});await waitUnlocked(page);
      const w=await page.locator('#label').textContent();
      await fits(page,`${name} ${w}`);
      if(i===22||i===25)await page.screenshot({path:OUT+`/${tag}-${i}.png`});
    }
    // one real drag at phone size
    await drag(page,page.locator('.tile.hint'),page.locator('.slot.next'));
    ok(await page.locator('.slot.fill').count()===1,`${name}: drag works`);
    await page.setViewportSize({width:390,height:844});
    ok(await page.isVisible('#turn'),`${name}: portrait shows Turn me sideways`);
    await page.screenshot({path:OUT+`/${tag}-portrait.png`});
    await ctx.close();
  }
  await browser.close();
  console.log(fails?`\n${fails} FAILED`:'\nALL PASSED');
  process.exit(fails?1:0);
})();
