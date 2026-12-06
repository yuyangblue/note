/* 救火脚本：让 11-29 版注册的旧 Service Worker 自动退出
   旧 SW 的策略是「静态文件缓存优先」且版本号写死 v3，导致线上更新后
   老访客一直看到旧版。本脚本装上去后：清空所有缓存 → 注销自己 → 刷新页面。
   新版 index.html 本身不再注册 SW，所以清完就不会再回来。 */
self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.registration.unregister(); })
      .then(function () { return self.clients.matchAll({ type: "window" }); })
      .then(function (list) {
        list.forEach(function (c) {
          try { c.navigate(c.url); } catch (err) { /* ignore */ }
        });
      })
  );
});

self.addEventListener("fetch", function () {
  /* 不拦截，全部走网络 */
});
