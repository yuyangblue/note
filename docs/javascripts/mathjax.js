window.MathJax = {
  startup: { typeset: false },
  tex: {
    inlineMath: [["$", "$"], ["\\(", "\\)"]],
    displayMath: [["$$", "$$"], ["\\[", "\\]"]],
  },
  options: {
    skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code']
  }
};

(() => {
  let loading;
  let rendering = Promise.resolve();

  function loadMathJax() {
    if (!loading) {
      loading = new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js";
        script.onload = () => resolve(window.MathJax.startup.promise);
        script.onerror = () => {
          script.remove();
          loading = undefined;
          reject(new Error("MathJax 加载失败"));
        };
        document.head.append(script);
      });
    }
    return loading;
  }

  // 即时导航会替换正文。普通页面无需提前下载 MathJax。
  document$.subscribe(() => {
    const article = document.querySelector(".md-content__inner");
    if (!article || (!article.querySelector(".arithmatex, math") &&
        !/\\\(|\\\[|\\begin\{|\$\$|\$[^$\n]+\$/.test(article.textContent))) {
      return;
    }

    rendering = rendering.then(async () => {
      if (!article.isConnected) return;
      await loadMathJax();
      if (!article.isConnected) return;

      const mathjax = window.MathJax;
      mathjax.typesetClear();
      mathjax.texReset();
      await mathjax.typesetPromise([article]);
    }).catch(error => console.error(error));
  });
})();
