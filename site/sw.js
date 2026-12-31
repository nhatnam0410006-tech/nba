// Dữ liệu mới: thử mạng trước. File ít đổi (lịch sử, biểu tượng): dùng bản đã lưu cho nhanh, cập nhật ngầm.
const C='nba-v2',F=['./','index.html','season.json','history.json','manifest.webmanifest','icon-192.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
const net=fetch(e.request,{cache:'no-cache'}).then(async r=>{if(r.ok){const c=r.clone();await (await caches.open(C)).put(e.request,c)}return r}),old=()=>caches.match(e.request,{ignoreSearch:true});
e.waitUntil(net.catch(()=>{}));
e.respondWith(/history\.json|icon-/.test(e.request.url)?old().then(r=>r||net):net.catch(()=>old().then(r=>r||Response.error())))});
