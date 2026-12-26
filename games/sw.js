// Offline support: keeps a copy of the menu and every game on the device.
// scripts/build-games-site.sh fills in the next two lines when the site is published, so
// there is no file list or version number to maintain by hand. As checked in, this does nothing.
const VERSION='dev';
const FILES=[];

// The blog on the same domain could have caches too: only ever touch our own.
const PREFIX='game-time ',CACHE=PREFIX+VERSION;

self.addEventListener('install',e=>{
  self.skipWaiting();
  // all or nothing: if one file fails, the version already on the device stays in use
  if(FILES.length)e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))));
});

// Taking over straight away is safe mid-game: a game that is open has already loaded everything
// it needs. The next page opened is the new version.
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  for(const k of await caches.keys())if(k.startsWith(PREFIX)&&k!==CACHE)await caches.delete(k);
  await self.clients.claim();
})()));

self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(!FILES.length||e.request.method!=='GET'||!u.href.startsWith(self.registration.scope))return;
  e.respondWith((async()=>{
    const key=u.origin+u.pathname.replace(/index\.html$/,'');
    const c=await caches.open(CACHE),hit=await c.match(key);
    if(hit)return hit;
    try{return await fetch(e.request)}
    catch(err){
      if(e.request.mode!=='navigate')throw err;
      // offline: "juice-time" without the final slash, or an unknown address → the menu
      return Response.redirect(await c.match(key+'/')?key+'/':self.registration.scope);
    }
  })());
});
