/* 救火脚本：让 11-29 版注册的旧 Service Worker 自动退出
   旧版会优先使用过期的静态文件。注销后重新加载受控窗口即可转回网络。 */
self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    self.registration.unregister()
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
