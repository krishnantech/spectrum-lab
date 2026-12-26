// Shared by the menu and every game. It turns on offline support (sw.js), and in a game it adds
// the home button:
//  - while playing: press and hold for 1 second, like the settings gear, so a child
//    doesn't leave by accident
//  - on the start and finished screens: a tap is enough
// Games keep working without this file (for example a single downloaded index.html).
(()=>{
const HOUSE='<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 3 2 11.6l1.5 1.7L5 12v8.5h5.2V15h3.6v5.5H19V12l1.5 1.3 1.5-1.7z"/></svg>';
const local=location.protocol==='file:'; // opened from disk: a folder address would list the files
const page=dir=>local?dir+'index.html':dir;
function go(dir){
  try{speechSynthesis.cancel()}catch(e){}
  // In the iPad / iPhone home screen app a swipe from the edge goes "back". Leaving no history
  // means a child dragging near the edge can't swipe out of a game.
  if(navigator.standalone)location.replace(page(dir));else location.href=page(dir);
}
function hold(btn,hintText,action){
  const hint=document.createElement('span');hint.className='sh-hint';hint.setAttribute('aria-hidden','true');hint.textContent=hintText;btn.append(hint);
  let holdT=null,hintT=null;
  btn.addEventListener('contextmenu',e=>e.preventDefault());
  btn.addEventListener('pointerdown',e=>{
    e.preventDefault();
    try{btn.setPointerCapture(e.pointerId)}catch(_){} // a drifting finger keeps the hold
    btn.classList.add('hold');hint.classList.remove('show');
    clearTimeout(holdT);holdT=setTimeout(()=>{holdT=null;btn.classList.remove('hold');action()},1000);
  });
  const end=()=>{ // released too early: explain instead of doing nothing
    btn.classList.remove('hold');
    if(!holdT)return;
    clearTimeout(holdT);holdT=null;
    hint.classList.add('show');clearTimeout(hintT);hintT=setTimeout(()=>hint.classList.remove('show'),2200);
  };
  ['pointerup','pointerleave','pointercancel','lostpointercapture'].forEach(t=>btn.addEventListener(t,end));
  btn.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();action()}});
  return hint;
}
function homeButton(needsHold){
  const b=document.createElement('button');b.className='sh-btn sh-home';b.innerHTML=HOUSE;
  if(needsHold){b.setAttribute('aria-label','All games (press and hold)');hold(b,'Hold to see all games',()=>go('../'))}
  else{b.classList.add('sh-tap');b.setAttribute('aria-label','All games');b.addEventListener('click',()=>go('../'))}
  return b;
}
window.Shell={go,hold};
if('serviceWorker' in navigator&&!local)navigator.serviceWorker.register(new URL('../sw.js',document.currentScript.src),{updateViaCache:'none'}).catch(()=>{});
if(document.documentElement.hasAttribute('data-menu'))return;
const at=(sel,needsHold)=>{const el=document.querySelector(sel);if(el)el.prepend(homeButton(needsHold))};
at('header',true);
at('#turn',true); // can appear in the middle of a game
at('#start',false);
at('#fin',false);
})();
