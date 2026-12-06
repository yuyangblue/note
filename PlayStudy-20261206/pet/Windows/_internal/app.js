(function () {
  'use strict';

  // 启动阶段异常直接显示在界面上，不必开控制台
  function showErr(msg) {
    let d = document.getElementById('__err');
    if (!d) {
      d = document.createElement('div');
      d.id = '__err';
      d.style.cssText = 'position:fixed;left:6px;top:6px;right:6px;z-index:999;background:#fff3f3;'
        + 'border:1px solid #e0a0a0;color:#a33;font:10px/1.5 monospace;padding:5px 7px;'
        + 'border-radius:6px;white-space:pre-wrap;max-height:80px;overflow:auto';
      document.body.appendChild(d);
    }
    d.textContent = String(msg).slice(0, 400);
  }
  window.addEventListener('error', e => showErr('ERR ' + e.message + ' @' + (e.filename || '').split('/').pop() + ':' + e.lineno));
  window.addEventListener('unhandledrejection', e => {
    const r = e.reason;
    showErr('REJ ' + ((r && (r.stack || r.message)) || r));
  });

  /* ================= 存储 =================
     localStorage 按 origin（协议+域名+端口）隔离，早先服务器用随机端口，
     每次重启 origin 都不同 → 待办全部「消失」。现在：
       1) main.py 用固定端口；
       2) 同时把 DB 同步到 %APPDATA%/WhalePet/data.json（第二重保险）。
     页面启动优先读 Python 侧文件，读不到再退回 localStorage。 */
  const KEY = 'whalepet.v1';
  // 记忆常量必须早于 normalizeDB：它初始化时会调 memNorm
  const MEM_MAX = 80;
  const MEM_RECALL_N = 4;
  const MEM_CORE_MAX = 200;
  const MEM_KINDS = ['fact', 'preference', 'episode', 'promise', 'legacy'];
  let DB = loadDB();
  let nativeDataReady = false;

  function normalizeDB(d) {
    d = d || {};
    d.dues = d.dues || [];
    d.todos = d.todos || [];
    d.history = d.history || [];
    d.checkins = d.checkins || {};
    d.skin = d.skin || 'default';
    d.wear = d.wear || {};      // 自由搭配：{ eye:'圆眼镜', head:['兔兔贴纸','头箍'], ... }
    d.theme = d.theme || '';    // 配色主题名（空 = 原色），走 ColorMatrixFilter
    d.aff = d.aff || {};        // 好感度：{ v:0~100, day:'YYYY-MM-DD', gain:当日已涨, lastDay:上次互动日 }
    d.notes = d.notes || [];    // 随手记
    d.courses = d.courses || [];// 课程表
    d.week1 = d.week1 || '';    // 第 1 周周一日期，用来把「周次」换算成真实日期
    d.focus = d.focus || [];    // 专注记录 { d:'YYYY-MM-DD', min, at }
    d.chat = d.chat || [];      // 聊天记录（只留最近 60 条）
    d.rest = d.rest || {};      // 提醒开关
    d.chatCfg = d.chatCfg || {}; // LLM 接口配置（本机明文存储）
    d.chatMemo = d.chatMemo || ''; // 旧版长期记忆（每 8 轮压成一句）；v111 起迁移进 d.mem
    d.mem = memNorm(d.mem, d.chatMemo);  // 结构化记忆：{ core, items, version, legacyMigrated }
    d.memMeta = d.memMeta && typeof d.memMeta === 'object' ? d.memMeta : {};
    d.mood = d.mood || {};       // 四维心情：joy/arousal/intimacy/trust
    d.user = d.user || {};       // 用户状态：valence/energy/distress
    d.care = d.care || {};       // 关心节流：今日次数、上次时间
    d.updUrl = d.updUrl || '';   // 更新清单地址（可选，http(s) 或本地 json 路径）
    d.csView = (typeof d.csView === 'number') ? d.csView : 0;  // 课程表看哪周：0 本周 / N 第 N 周 / -1 全部
    // 旧的 checkins 迁到任务 0
    if (!d.ckTasks) {
      const days = Object.keys(d.checkins).filter(k => d.checkins[k]);
      d.ckTasks = days.length
        ? [{ id: 'migrated', name: '每日打卡', days: d.checkins, since: days[0] }]
        : [];
    }
    d.ckTasks.forEach(t => { t.days = t.days || {}; t.since = t.since || Object.keys(t.days)[0] || todayKey(); });
    return d;
  }
  function loadDB() {
    try {
      const s = localStorage.getItem(KEY);
      if (s) return normalizeDB(JSON.parse(s));
    } catch (e) { /* ignore */ }
    return normalizeDB({ dues: [], todos: [], pin: true, collapsed: false, checkins: {}, skin: 'default' });
  }
  function dbText(obj) {
    // 投喂期间的临时食物不落盘：序列化时把手持替换回原值，
    // 否则咀嚼中崩溃/退出会把「巴菲/蛋包饭」永久写进存档。
    const src = (obj || DB) === DB && feedActive
      ? Object.assign({}, DB, { wear: Object.assign({}, DB.wear, { hand: feedPrev }) })
      : (obj || DB);
    return JSON.stringify(src);
  }
  /* 所有落盘排队走一条链：后写的状态一定最后落地，不会被更早的慢写顶回去 */
  let saveChain = Promise.resolve();
  function callSave(text) {
    const a = api();
    if (!a || typeof a.save_data !== 'function') return Promise.resolve(null);
    return new Promise(res => {
      try {
        Promise.resolve(a.save_data(text)).then(
          r => res(r),
          e => res({ ok: false, err: '保存抛错：' + ((e && e.message) || e) }));
      } catch (e) {
        res({ ok: false, err: (e && e.message) || String(e) });
      }
    });
  }
  function enqueueSave(text) {
    const p = saveChain.then(() => callSave(text));
    saveChain = p.then(() => {}, () => {});
    return p;
  }
  function saveDB() {
    const s = dbText();
    try { localStorage.setItem(KEY, s); } catch (e) { /* ignore */ }
    // 必须等文件版数据读完再允许写盘：启动时 syncFromHost 会先 saveDB()，
    // 若这时就写，空 DB 会覆盖掉 data.json，刚读出来的待办又丢了。
    if (!nativeDataReady) return;
    enqueueSave(s);
  }
  /* 需要拿到结果的写盘：等原生明确成功；返回 false / 抛错 / 超时都给出可重试的原因 */
  function saveTextConfirmed(text, timeoutMs) {
    if (!nativeDataReady) return Promise.resolve({ ok: false, err: '存档还没读完，稍后再试' });
    const a = api();
    if (!a || typeof a.save_data !== 'function') {
      return Promise.resolve({ ok: false, err: '这个版本没有原生保存接口' });
    }
    const ms = timeoutMs || 5000;
    const p = enqueueSave(text);        // 排在前面那些随手保存之后，顺序不乱
    return new Promise(resolve => {
      let done = false, timer = null;
      const finish = r => { if (done) return; done = true; if (timer) clearTimeout(timer); resolve(r); };
      timer = setTimeout(() => finish({ ok: false, err: '保存超时（' + Math.round(ms / 1000) + ' 秒没有返回）' }), ms);
      p.then(r => {
        if (r === true) return finish({ ok: true });
        if (r && typeof r === 'object' && r.ok) return finish({ ok: true });
        if (r === null) return finish({ ok: false, err: '这个版本没有原生保存接口' });
        finish({ ok: false, err: (r && r.err) ? r.err : '原生保存返回了 ' + String(r) });
      });
    });
  }
  // 启动后从 Python 侧读权威数据；读完再刷新界面
  function loadNativeData() {
    const a = api();
    if (!a || !a.load_data) { nativeDataReady = true; return; }
    Promise.resolve(a.load_data()).then(s => {
      nativeDataReady = true;
      if (!s) { saveDB(); return; }
      try {
        const d = normalizeDB(JSON.parse(s));
        DB = d;
        localStorage.setItem(KEY, JSON.stringify(DB));
        renderCalendar(); renderDue(); renderTodo(); renderCheckin();
        applySkin();
        applyTheme();   // 配色也存在 DB 里，读回后必须重挂 CSS filter
        saveDB();   // 把读到的数据写回，确保下次仍在
        const a0 = api();
        if (a0 && a0.log) a0.log('native data loaded: todos=' + DB.todos.length + ' tasks=' + DB.ckTasks.length);
      } catch (e) { /* ignore corrupt file */ }
    }).catch(() => { nativeDataReady = true; });
  }

  /* ================= 工具 ================= */
  const $ = id => document.getElementById(id);
  const pad = n => (n < 10 ? '0' : '') + n;
  const WD = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];
  const ymd = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const todayKey = () => ymd(new Date());
  const dayDiff = (dateStr) => {
    const t = new Date(); t.setHours(0, 0, 0, 0);
    const d = new Date(dateStr + 'T00:00:00');
    return Math.round((d - t) / 86400000);
  };
  /* ================= 农历 / 节日 ================= */
  // lunar.js（MIT）离线打包在 assets/vendor，提供公历↔农历、传统节日、节气
  const hasLunar = () => typeof window.Lunar !== 'undefined';
  function lunarInfo(ds) {
    const [y, m, d] = ds.split('-').map(Number);
    try {
      const solar = Solar.fromYmd(y, m, d);
      const lu = Lunar.fromSolar(solar);
      const parts = [];
      const mf = lu.getFestivals();          // 农历节日（春节/端午/中秋…）
      const sf = solar.getFestivals();       // 公历节日（元旦/劳动/国庆…）
      const jq = lu.getJieQi();              // 节气
      [...sf, ...mf].forEach(x => { if (x) parts.push({ n: x, k: 'festival' }); });
      if (jq) parts.push({ n: jq, k: 'jieqi' });
      const month = lu.getMonthInChinese();
      const day = lu.getDayInChinese();
      return {
        text: '农历' + month + '月' + day + (parts.length ? ' · ' + parts.map(p => p.n).join(' · ') : ''),
        festivals: parts,
        lunarMonth: month, lunarDay: day,
        ganZhi: lu.getYearInGanZhi() + '年'
      };
    } catch (e) {
      return { text: '', festivals: [] };
    }
  }

  const api = () => (window.pywebview && window.pywebview.api) || null;

  /* ================= 时钟 ================= */
  function tick() {
    const n = new Date();
    $('hh').textContent = pad(n.getHours());
    $('mm').textContent = pad(n.getMinutes());
    $('ss').textContent = pad(n.getSeconds());
    $('date').textContent = n.getFullYear() + '年' + (n.getMonth() + 1) + '月' + n.getDate() + '日';
    $('wd').textContent = WD[n.getDay()];
    const mc = $('miniClock');
    if (mc) {
      mc.querySelector('b').textContent = pad(n.getHours()) + ':' + pad(n.getMinutes());
      mc.querySelector('span').textContent = (n.getMonth() + 1) + '月' + n.getDate() + '日 ' + WD[n.getDay()].slice(2);
    }
    if (n.getSeconds() === 0) renderCalendar();
    // 收起时也让人知道今天还有几件事没做
    const mb = $('miniBadge');
    if (mb) {
      const n2 = DB.todos.filter(t => !t.done).length;
      mb.hidden = n2 === 0;
      mb.textContent = n2;
    }
  }

  /* ================= 日历 ================= */
  let calY, calM;
  function initCal() {
    const n = new Date();
    calY = n.getFullYear(); calM = n.getMonth();
  }
  let selectedDate = '';      // 日历里点中的那一天

  /* ================= 自定义打卡任务 =================
     DB.ckTasks = [{ id, name, since, days: { 'YYYY-MM-DD': true } }]
     每个任务独立记录日期，进度互不影响。旧的单轨 checkins 在 normalizeDB 里迁移。 */
  function getTasks() { return DB.ckTasks || (DB.ckTasks = []); }
  function taskDates(t) { return Object.keys(t.days || {}).filter(k => t.days[k]).sort(); }
  function taskStreak(t) {
    const dates = new Set(taskDates(t));
    if (!dates.size) return 0;
    let cur = new Date(); cur.setHours(0, 0, 0, 0);
    if (!dates.has(ymd(cur))) cur.setDate(cur.getDate() - 1);
    let n = 0;
    while (dates.has(ymd(cur))) { n++; cur.setDate(cur.getDate() - 1); }
    return n;
  }
  function taskDone(t, ds) { return !!(t.days && t.days[ds]); }
  function dayChecked(ds) {
    const ts = getTasks().filter(t => ds >= (t.since || '0000-00-00'));
    return ts.length > 0 && ts.every(t => taskDone(t, ds));
  }
  // 漏卡：任务创建之后到今天为止，该任务没打的日子
  function missedDays() {
    const out = new Set();
    const today = todayKey();
    getTasks().forEach(t => {
      const start = t.since || taskDates(t)[0];
      if (!start) return;
      const cur = new Date(start + 'T00:00:00');
      const end = new Date(); end.setHours(0, 0, 0, 0);
      while (cur <= end) {
        const ds = ymd(cur);
        if (!taskDone(t, ds)) out.add(ds);
        cur.setDate(cur.getDate() + 1);
      }
    });
    return out;
  }
  let missedCache = new Set();
  function toggleCheckin(ds, taskId) {
    const key = ds || todayKey();
    const t = getTasks().find(x => x.id === taskId) || getTasks()[0];
    if (!t) { showBubble('先添加一个打卡任务'); return; }
    snapshot();
    t.days = t.days || {};
    if (taskDone(t, key)) delete t.days[key];
    else t.days[key] = true;
    // 同步旧字段，兼容老界面
    DB.checkins = {};
    getTasks().forEach(x => Object.assign(DB.checkins, x.days));
    saveDB();
    missedCache = missedDays();
    renderCalendar(); renderCheckin(); refreshHitRects();
    if (taskDone(t, key)) {
      petReact('done');
      bumpAffinity(5, 'checkin');
      showBubble(t.name + ' 打卡成功 · 连续 ' + taskStreak(t) + ' 天');
    } else showBubble('取消了「' + t.name + '」这天的打卡');
  }
  function addTask() {
    const inp = $('ckNew');
    if (!inp) return;
    const name = inp.value.trim();
    if (!name) return;
    snapshot();
    getTasks().push({ id: uid(), name: name, since: todayKey(), days: {} });
    inp.value = '';
    saveDB(); renderCheckin(); renderCalendar();
    showBubble('加了「' + name + '」，今天就可以打卡');
    setTimeout(() => inp.focus(), 30);
  }
  function delTask(id) {
    const t = getTasks().find(x => x.id === id);
    if (!t) return;
    snapshot();
    DB.ckTasks = getTasks().filter(x => x.id !== id);
    saveDB(); renderCheckin(); renderCalendar();
    showBubble('删掉了「' + t.name + '」');
  }

  function dayHasEvent(dateStr) {
    if (DB.todos.some(t => (t.date === dateStr) || (t.at && t.at.slice(0, 10) === dateStr))) return true;
    if (DB.dues.some(d => d.date === dateStr)) return true;
    return false;
  }
  function renderCalendar() {
    const first = new Date(calY, calM, 1);
    const startPad = (first.getDay() + 6) % 7;
    const days = new Date(calY, calM + 1, 0).getDate();
    const prevDays = new Date(calY, calM, 0).getDate();
    const tk = todayKey();
    missedCache = missedDays();
    let html = '';

    for (let i = startPad - 1; i >= 0; i--) html += '<div class="day dim">' + (prevDays - i) + '</div>';
    for (let d = 1; d <= days; d++) {
      const ds = calY + '-' + pad(calM + 1) + '-' + pad(d);
      let cls = 'day';
      if (ds === tk) cls += ' today';
      if (ds === selectedDate) cls += ' sel';
      if (hasLunar() && lunarInfo(ds).festivals.length) cls += ' festival';
      if (dayHasEvent(ds)) cls += ' has';
      if (dayChecked(ds)) cls += ' checked';
      else if (missedCache.has(ds) && ds <= tk) cls += ' missed';
      html += '<div class="' + cls + '" data-d="' + ds + '">' + d + '</div>';
    }
    const total = startPad + days;
    for (let i = 0; total + i < 42; i++) html += '<div class="day dim">' + (i + 1) + '</div>';

    $('calGrid').innerHTML = html;
    $('calTitle').textContent = calY + '年 ' + (calM + 1) + '月';

    const todays = DB.todos.filter(t => !t.done && (t.date === tk || (t.at && t.at.slice(0, 10) === tk))).length;
    const duesT = DB.dues.filter(d => d.date === tk).length;
    let tip = (todays + duesT)
      ? ('今天 ' + (todays ? todays + ' 项待办' : '') + (duesT ? (todays ? ' · ' : '') + duesT + ' 个倒数' : ''))
      : '今天没有安排';
    if (hasLunar()) {
      const li = lunarInfo(tk);
      if (li.festivals.length) tip += ' · <b>' + esc(li.festivals.map(f => f.n).join('/')) + '</b>';
    }
    $('calTip').innerHTML = tip;
    renderSelectedDay();
  }

  /* 点中某一天：显示农历/节日 + 那天的待办，可直接加待办 */
  function renderSelectedDay() {
    const box = $('calDayInfo');
    if (!box) return;
    if (!selectedDate) { box.hidden = true; return; }
    box.hidden = false;
    const d = new Date(selectedDate + 'T00:00:00');
    const info = hasLunar() ? lunarInfo(selectedDate) : { text: '', festivals: [] };
    $('diTitle').textContent = (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + WD[d.getDay()];
    $('diLunar').textContent = info.text;
    const list = DB.todos.filter(t => t.date === selectedDate)
      .sort((a, b) => (a.done ? 1 : 0) - (b.done ? 1 : 0));
    $('diList').innerHTML = list.length
      ? list.map(t => '<div class="it' + (t.done ? ' done' : '') + '">'
          + '<div class="ck' + (t.done ? ' on' : '') + '" data-ditck="' + t.id
          + '" title="' + (t.done ? '标成没做完' : '标记完成') + '"></div>'
          + '<span>' + esc(t.text) + '</span>'
          + '<button class="x" data-dit="' + t.id + '" title="删掉这条">×</button></div>').join('')
      : '<div class="empty">这天还没有待办</div>';
    const cb = $('diChecks');
    if (cb) {
      const ts = getTasks().filter(t => selectedDate >= (t.since || '0000-00-00'));
      cb.innerHTML = ts.length
        ? ts.map(t => '<button class="dichk' + (taskDone(t, selectedDate) ? ' on' : '')
            + '" data-dick="' + t.id + '">' + (taskDone(t, selectedDate) ? '✓ ' : '○ ')
            + esc(t.name) + '</button>').join('')
        : '';
    }
  }

  /* ---- 鼠标悬停：把这个日期能显示的信息全列出来 ---- */
  function dayPreview(ds) {
    const d = new Date(ds + 'T00:00:00');
    const info = hasLunar() ? lunarInfo(ds) : { text: '', festivals: [], ganZhi: '' };
    const lines = [];
    lines.push('<b>' + (d.getMonth() + 1) + '月' + d.getDate() + '日 · ' + WD[d.getDay()] + '</b>');
    if (info.text) lines.push('<div>' + esc(info.text) + '</div>');
    if (info.ganZhi) lines.push('<div class="dim">' + esc(info.ganZhi) + '</div>');
    const dues = DB.dues.filter(x => x.date === ds);
    if (dues.length) lines.push('<div class="twarn">倒数 · ' + esc(dues.map(x => x.name).join('、')) + '</div>');
    const todos = DB.todos.filter(t => t.date === ds || (t.at && t.at.slice(0, 10) === ds));
    if (todos.length) {
      lines.push('<div class="sep">待办 ' + todos.length + ' 项</div>');
      todos.forEach(t => lines.push('<div class="todo-line' + (t.done ? ' done' : '') + '">'
        + (t.done ? '✓ ' : '· ') + esc(t.text) + '</div>'));
    }
    const tasks = getTasks().filter(t => ds >= (t.since || '0000-00-00'));
    if (tasks.length) {
      lines.push('<div class="sep">打卡 ' + tasks.filter(t => taskDone(t, ds)).length + '/' + tasks.length + '</div>');
      tasks.forEach(t => lines.push('<div class="' + (taskDone(t, ds) ? 'tok' : 'tmiss') + '">'
        + (taskDone(t, ds) ? '✓ ' : '○ ') + esc(t.name) + '</div>'));
    }
    return lines.join('');
  }
  function showDayTip(ds, x, y) {
    const tip = $('dayTip');
    if (!tip) return;
    tip.innerHTML = dayPreview(ds);
    tip.hidden = false;
    const panel = $('panel');
    const pr = panel.getBoundingClientRect();
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    let left = x - pr.left + 12, top = y - pr.top + 12;
    if (left + tw > pr.width - 6) left = x - pr.left - tw - 12;
    if (top + th > pr.height - 6) top = pr.height - th - 6;
    tip.style.left = Math.max(6, left) + 'px';
    tip.style.top = Math.max(6, top) + 'px';
  }
  function hideDayTip() { const t = $('dayTip'); if (t) t.hidden = true; }

  function selectDay(ds) {
    // 注意：WebView2 收到真实点击后，原生轮询还会再注入一次合成点击。
    // __tap 里做了去重，这里再挡一层，防止「选中→立刻取消」。
    const now = performance.now();
    if (now - lastDayClick < 350) return;
    lastDayClick = now;
    selectedDate = (selectedDate === ds) ? '' : ds;
    renderCalendar();
    if (selectedDate) {
      // 点完日期直接把焦点给输入框，不用再点一次
      setTimeout(() => {
        const inp = $('diText');
        if (!inp || !selectedDate) return;
        inp.focus();
        const box = $('calDayInfo');
        if (box && box.scrollIntoView) box.scrollIntoView({ block: 'nearest' });
        refreshHitRects();
      }, 60);
    }
  }
  let lastDayClick = 0;

  function addDayTodo() {
    const inp = $('diText');
    if (!inp) return;
    const text = inp.value.trim();
    if (!text || !selectedDate) return;
    snapshot();
    DB.todos.push({ id: uid(), text: text, date: selectedDate, done: false });
    inp.value = '';
    saveDB();
    renderCalendar(); renderTodo(); refreshHitRects();
    showBubble('记下了 ' + selectedDate.slice(5).replace('-', '/') + ' 的待办');
    setTimeout(() => inp.focus(), 30);
  }

  /* ================= 打卡页 ================= */
  function renderCheckin() {
    renderBond();
    if (!$('ckTasks')) return;
    const tasks = getTasks();
    // 每个任务一张卡：名称 + 连续/累计 + 今日打卡按钮 + 14 天进度点 + 删除
    if (!tasks.length) {
      $('ckTasks').innerHTML = '<div class="empty">还没有打卡任务 · 下面加一个</div>';
    } else {
      $('ckTasks').innerHTML = tasks.map(t => {
        const dates = taskDates(t);
        const month = dates.filter(d => d.slice(0, 7) === todayKey().slice(0, 7)).length;
        const done = taskDone(t, todayKey());
        let strip = '';
        const cur = new Date(); cur.setHours(0, 0, 0, 0); cur.setDate(cur.getDate() - 13);
        for (let i = 0; i < 14; i++) {
          const ds = ymd(cur);
          const st = taskDone(t, ds) ? 'on' : (ds >= (t.since || '') && ds < todayKey() ? 'miss' : '');
          strip += '<i class="dot ' + st + (ds === todayKey() ? ' today' : '') + '" title="' + ds + '"></i>';
          cur.setDate(cur.getDate() + 1);
        }
        return '<div class="cktask" data-task="' + t.id + '">'
          + '<div class="ckrow"><b>' + esc(t.name) + '</b>'
          + '<span class="mini-stat">连续 ' + taskStreak(t) + ' · 共 ' + dates.length + ' · 月 ' + month + '</span>'
          + '<button class="x" data-delck="' + t.id + '" title="删除任务">×</button></div>'
          + '<div class="ckstrip">' + strip + '</div>'
          + '<button class="ckbtn' + (done ? ' done' : '') + '" data-cktask="' + t.id + '">'
          + (done ? '✓ 今天已打卡（取消）' : '○ 今天打卡') + '</button></div>';
      }).join('');
    }
    // 全部任务的汇总
    const total = tasks.reduce((n, t) => n + taskDates(t).length, 0);
    const best = tasks.reduce((n, t) => Math.max(n, taskStreak(t)), 0);
    const todayDone = tasks.filter(t => taskDone(t, todayKey())).length;
    $('ckTotal').textContent = total;
    $('ckStreak').textContent = best;
    $('ckMonth').textContent = tasks.length ? (todayDone + '/' + tasks.length) : '0';
    const allDone = tasks.length > 0 && todayDone === tasks.length;
    const btn = $('ckToday');
    if (btn) {
      btn.textContent = allDone ? '✓ 今天全部打完啦' : '○ 还有 ' + (tasks.length - todayDone) + ' 项没打';
      btn.classList.toggle('done', allDone);
    }
  }

  /* ================= 倒数 ================= */
  const PRESETS = [
    { n: '元旦', d: '2027-01-01' },
    { n: '圣诞', d: '2026-12-25' },
    { n: '五一', d: '2027-05-01' },
    { n: '国庆', d: '2027-10-01' }
  ];
  function renderDue() {
    const list = DB.dues
      .map(d => ({ ...d, diff: dayDiff(d.date) }))
      .filter(d => d.diff >= 0)
      .sort((a, b) => a.diff - b.diff);

    if (!list.length) {
      $('dueList').innerHTML = '<div class="empty">还没有倒数 · 下面加一个</div>';
    } else {
      $('dueList').innerHTML = list.map(d => {
        const c = d.diff === 0 ? '就是今天'
          : '<span class="c">' + d.diff + '<small>天</small></span>';
        return '<div class="due' + (d.diff <= 7 ? ' soon' : '') + '">' +
          '<span class="n">' + esc(d.name) + '</span>' +
          '<span class="d">' + d.date.slice(5).replace('-', '/') + '</span>' +
          (d.diff === 0 ? '<span class="c" style="font-size:11px">今天</span>' : c) +
          '<button class="x" data-del="' + d.id + '">×</button></div>';
      }).join('');
    }

    $('dueChips').innerHTML = PRESETS
      .filter(p => dayDiff(p.d) >= 0 && !DB.dues.some(x => x.name === p.n))
      .map(p => '<button class="chip" data-preset="' + p.d + '" data-name="' + p.n + '">+ ' + p.n + '</button>')
      .join('');
  }

  /* ================= 待办 ================= */
  function renderTodo() {
    const list = DB.todos.slice().sort((a, b) => {
      if (a.done !== b.done) return a.done ? 1 : -1;
      if (a.date && b.date) return a.date < b.date ? -1 : 1;
      if (a.at && b.at) return a.at < b.at ? -1 : 1;
      if (a.date || a.at) return -1;
      if (b.date || b.at) return 1;
      return 0;
    });

    if (!list.length) {
      $('todoList').innerHTML = '<div class="empty">暂无待办</div>';
    } else {
      $('todoList').innerHTML = list.map(t => {
        let tm = '';
        if (t.date) {
          const dd = dayDiff(t.date);
          const lbl = dd === 0 ? '今天' : dd === 1 ? '明天' : t.date.slice(5).replace('-', '/');
          tm = '<span class="tm' + (!t.done && dd <= 0 ? ' warn' : '') + '">' + (t.done ? '' : '📅 ') + lbl + '</span>';
        } else if (t.at) {
          const dd = dayDiff(t.at.slice(0, 10));
          const lbl = dd === 0 ? '今天 ' + t.at.slice(11, 16)
            : dd === 1 ? '明天 ' + t.at.slice(11, 16)
              : (t.at.slice(5, 10).replace('-', '/') + ' ' + t.at.slice(11, 16));
          const warn = !t.done && dd <= 0;
          tm = '<span class="tm' + (warn ? ' warn' : '') + '">' + (t.done ? '' : '⏰ ') + lbl + '</span>';
        }
        return '<div class="todo' + (t.done ? ' done' : '') + '">' +
          '<div class="ck' + (t.done ? ' on' : '') + '" data-ck="' + t.id + '"></div>' +
          '<div class="tx">' + esc(t.text) + tm + '</div>' +
          '<button class="x" data-tdel="' + t.id + '">×</button></div>';
      }).join('');
    }

    const undone = DB.todos.filter(t => !t.done).length;
    const b = $('badge');
    b.hidden = undone === 0;
    b.textContent = undone;
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  }
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

  /* ================= 提醒 ================= */
  const notified = new Set();
  function checkReminders() {
    const now = Date.now();
    DB.todos.forEach(t => {
      if (t.done || !t.at || notified.has(t.id)) return;
      const due = new Date(t.at).getTime();
      if (!isNaN(due) && now >= due && now - due < 3600e3) {
        notified.add(t.id);
        showBubble('⏰ ' + t.text);
        petReact('alert');
        notify('该做这件事了', t.text);
      }
    });
  }

  // 供 Python 侧回调（系统通知弹不出时兜底）
  window.__nativeNotify = function (title, body) { showBubble(body || title); };

  // 只要系统通知，别动页面气泡（专注完成有自己的庆祝文案）
  function sysNotify(title, body) {
    const a = api();
    if (a && a.toast) {
      try { a.toast(title, body); } catch (e) { /* ignore */ }
      return true;
    }
    return false;
  }

  function notify(title, body) {
    const a = api();
    if (a && a.toast) {                     // 有托盘走 Windows 气泡，人不在电脑前也看得到
      try { a.toast(title, body); } catch (e) { /* ignore */ }
    }
    if (a && a.notify) {
      a.notify(title, body);
      try {
        if (window.Notification && Notification.permission === 'granted') {
          new Notification(title, { body });
        }
      } catch (e) { /* ignore */ }
      return;
    }
    if (window.Notification && Notification.permission === 'granted') {
      new Notification(title, { body });
    }
  }

  /* ================= 气泡 ================= */
  let bubbleTimer = 0;
  function showBubble(text, ms) {
    const b = $('bubble');
    if (!b) return;                 // 防御：元素尚未挂载时别抛错打断后续逻辑
    b.textContent = text;
    b.hidden = false;
    requestAnimationFrame(() => b.classList.add('show'));
    clearTimeout(bubbleTimer);
    bubbleTimer = setTimeout(() => {
      b.classList.remove('show');
      setTimeout(() => { b.hidden = true; }, 240);
    }, ms || 2600);
  }

  /* ================= 桌面工具（模型贴图上的三个按钮） ================= */
  // 模型贴图里的纸上有 ↶ ✎ ⌫ 三个图标，本来只是画上去的。
  // 这里在同样位置叠透明按钮，让图标真的能用。
  let history = [];
  function snapshot() {
    try { history.push(JSON.stringify({ todos: DB.todos, dues: DB.dues })); if (history.length > 20) history.shift(); }
    catch (e) { /* ignore */ }
  }
  function undoLast() {
    if (!history.length) { showBubble('没有可撤销的操作'); return; }
    try {
      const o = JSON.parse(history.pop());
      DB.todos = o.todos || []; DB.dues = o.dues || [];
      saveDB(); renderTodo(); renderDue(); renderCalendar(); renderSelectedDay();
      showBubble('撤销啦');
    } catch (e) { showBubble('撤销失败'); }
  }
  function clearDone() {
    const n = DB.todos.filter(t => t.done).length;
    if (!n) { showBubble('没有已完成的事'); return; }
    snapshot();
    DB.todos = DB.todos.filter(t => !t.done);
    saveDB(); renderTodo(); renderCalendar(); renderSelectedDay();
    showBubble('清掉了 ' + n + ' 件已完成');
  }
  function gotoAdd() {
    document.querySelectorAll('.tab').forEach(x => x.classList.toggle('on', x.dataset.tab === 'todo'));
    document.querySelectorAll('.view').forEach(v => v.classList.toggle('on', v.dataset.view === 'todo'));
    curTab = 'todo';
    $('tdText').focus();
    showBubble('想做什么？');
  }
  // 以模型内容框为基准定位，窗口缩放/折叠后跟着走
  function placeDeskTools() {
    const box = $('deskTools');
    if (!box || box.hidden || !model || !app) return;
    const area = $('petArea');
    const aw = area.clientWidth, ah = area.clientHeight;
    const bx = model.x + bbox.x * baseW * model.scale.x;
    const by = model.y + bbox.y * baseH * model.scale.y;
    const bw = bbox.w * baseW * model.scale.x;
    const bh = bbox.h * baseH * model.scale.y;
    const set = (id, fx, fy) => {
      const b = $(id);
      if (!b) return;
      b.style.left = (bx + bw * fx) + 'px';
      b.style.top = (by + bh * fy) + 'px';
    };
    // 说明书纸片底部三个图标（相对角色内容框）
    set('deskUndo', 0.27, 0.84);
    set('deskPencil', 0.37, 0.84);
    set('deskErase', 0.47, 0.84);
  }
  function bindDeskTools() {
    const u = $('deskUndo'), p = $('deskPencil'), e = $('deskErase');
    if (u) u.addEventListener('click', ev => { ev.stopPropagation(); undoLast(); });
    if (p) p.addEventListener('click', ev => { ev.stopPropagation(); gotoAdd(); });
    if (e) e.addEventListener('click', ev => { ev.stopPropagation(); clearDone(); });
  }

  /* ================= Live2D ================= */
  let model = null, app = null, petW = 0, petH = 0, petTopY = 0;
  let baseW = 0, baseH = 0;   // 模型在 scale=1 时的原始尺寸，只量一次
  // 角色在画布里的实际内容框（归一化 0~1），Live2D 画布常远大于角色本身
  let bbox = { x: 0, y: 0, w: 1, h: 1 };

  function measureBBox() {
    try {
      const S = 256;
      const rt = PIXI.RenderTexture.create({ width: S, height: S });
      const s0 = baseW > 0 ? S / baseW : 1;
      model.scale.set(s0);
      model.position.set(0, 0);
      // 不要换成 extract.canvas(rt)：它把 PIXI 渲染背景改成不透明，
      // 整窗会变成一块黑底（踩过）。extract.pixels 的 alpha 在这套 WebGL
      // 环境里恒为 255，所以后面会自动退化成剪影掩码，不影响命中判定。
      app.renderer.render(model, { renderTexture: rt });
      const px = app.renderer.extract.pixels(rt);
      let minX = S, minY = S, maxX = -1, maxY = -1;
      for (let y = 0; y < S; y++) {
        for (let x = 0; x < S; x++) {
          const a = px[(y * S + x) * 4 + 3];
          if (a > 12) {
            if (x < minX) minX = x;
            if (x > maxX) maxX = x;
            if (y < minY) minY = y;
            if (y > maxY) maxY = y;
          }
        }
      }
      rt.destroy(true);
      if (maxX > minX && maxY > minY) {
        bbox = {
          x: minX / S, y: minY / S,
          w: (maxX - minX + 1) / S,
          h: (maxY - minY + 1) / S
        };
        // 像素级命中掩码：包围盒里仍有大片透明（头顶、两角）。
        // 把这 64×64 的透明度图交给原生层，透明处就点击穿透，
        // 只有真正落在角色身上的点才算「摸宠物」。
        try {
          const N = 64, bits = [];
          for (let j = 0; j < N; j++) {
            for (let i = 0; i < N; i++) {
              const sx = Math.min(maxX, Math.floor(minX + (i + 0.5) * (maxX - minX + 1) / N));
              const sy = Math.min(maxY, Math.floor(minY + (j + 0.5) * (maxY - minY + 1) / N));
              bits.push(px[(sy * S + sx) * 4 + 3] > 24 ? 1 : 0);
            }
          }
          // 这套 WebGL 环境读到的 alpha 全是 255（extract.pixels / canvas 都试过）。
          // 全不透明 = 提取失败，改用「头 + 身体」剪影近似，切掉顶部空白和四角。
          const solid = bits.reduce((n, b) => n + b, 0);
          if (solid > N * N * 0.94) {
            for (let j = 0; j < N; j++) {
              for (let i = 0; i < N; i++) {
                const u = (i + 0.5) / N, v = (j + 0.5) / N;
                const head = ((u - 0.5) / 0.30) ** 2 + ((v - 0.42) / 0.28) ** 2 <= 1;
                const body = v >= 0.55 && Math.abs(u - 0.5) <= 0.23 + (v - 0.55) * 0.22;
                bits[j * N + i] = (head || body) ? 1 : 0;
              }
            }
          }
          const a = api();
          if (a && a.update_hitmask) {
            a.update_hitmask({ w: N, h: N, d: bits, fallback: solid > N * N * 0.94 });
            if (a.log) a.log('hitmask ' + (solid > N * N * 0.94 ? 'shape' : 'alpha'));
          }
        } catch (e) { /* 掩码失败就退回矩形判定 */ }
      }
    } catch (e) {
      bbox = { x: 0, y: 0, w: 1, h: 1 };
    }
  }

  /* ================= 空闲降帧 =================
     桌宠全天挂机，没人互动时还满帧渲染纯属空转 GPU。按活跃度分档：
       直接互动（点击/菜单/动作播放中）→ 60fps
       鼠标在屏幕别处移动（__gaze 心跳）→ 30fps
       完全静止 → 15fps；页面不可见 → 5fps
     两个 ticker 必须一起调：app.ticker 管渲染和自定义动作，
     PIXI.Ticker.shared 管 Live2D 物理/眨眼（cubism4 默认注册在 shared 上）。
     deltaMS 是真实耗时，降帧不会拖慢动作和物理的时间轴。 */
  let lastDirect = performance.now();
  let lastGaze = 0;
  // 睡眠档：收起态且长时间无任何交互 → 停掉两条 ticker（角色定格睡觉），
  // 时钟是 DOM 秒更不受影响。任何 pointer/键盘/视线心跳立刻唤醒。
  const GOV = { sleepMs: 60000 };
  window.__govCfg = GOV;
  let sleeping = false;
  function markDirect() {
    lastDirect = performance.now();
    if (sleeping && window.__wakeGov) window.__wakeGov();
  }
  // 测试用：当前活跃度与帧率档位
  window.__fpsProbe = () => ({
    directMs: Math.round(performance.now() - lastDirect),
    gazeMs: Math.round(performance.now() - lastGaze),
    fps: app ? app.ticker.maxFPS : 0
  });

  // 调试/截图用：index.html?menu=skin|act 直接切到对应内页
  // &static=1 关掉视图淡入，headless 截图时虚拟时间不推进 CSS transition，
  // 否则会拍到两层视图叠在一起（只影响截图，正常使用保留过渡）。
  (function autoMenu() {
    const qs = new URLSearchParams(location.search);
    const m = qs.get('menu');
    if (!m) return;
    if (qs.get('static')) {
      const st = document.createElement('style');
      st.textContent = '.view{transition:none!important}';
      document.head.appendChild(st);
    }
    setTimeout(() => {
      try { goView(m === 'skin' ? 'dress' : 'act'); } catch (e) { /* ignore */ }
      if (qs.get('static')) {
        document.querySelectorAll('.view:not(.on)').forEach(v => { v.style.display = 'none'; });
      }
    }, 3000);
  })();

  // 自检：?selftest=1 跑一遍动作衔接，把结果写到 title（headless 用 --dump-dom 读）
  (function selfTest() {
    if (!new URLSearchParams(location.search).get('selftest')) return;
    setTimeout(() => {
      const out = { ok: true };
      try {
        __setParam('phone', 0.6);                 // 人为给个起点，看切换是否被瞬间覆盖
        playMotion('selfie');
        out.fade = act && act.fade;
        out.snapKeys = act && act.from ? Object.keys(act.from).length : 0;
        __frame(0.016);
        out.p_16ms = +(__getParam('phone') || 0).toFixed(3);
        __frame(0.4);
        out.p_after = +(__getParam('phone') || 0).toFixed(3);
        __actStep(5);                             // 推到动作结束
        out.afterEnd = __actName();               // 应该自动回到 idle
        out.propFaded = +(__getParam('phone') || 0).toFixed(3);
      } catch (e) {
        out.ok = false; out.err = String(e);
      }
      document.title = 'TEST ' + JSON.stringify(out);
    }, 3800);
  })();

  function startFpsGovernor() {
    const apply = () => {
      if (!app) return;
      const now = performance.now();
      const wantSleep = !document.hidden && collapsed
        && (now - lastDirect > GOV.sleepMs) && (now - lastGaze > GOV.sleepMs);
      if (wantSleep && !sleeping) {
        sleeping = true;
        try { app.ticker.stop(); PIXI.Ticker.shared.stop(); } catch (e) { /* ignore */ }
        showBubble('zzZ…', 2600);
        return;
      }
      if (!wantSleep && sleeping) {
        sleeping = false;
        try { app.ticker.start(); PIXI.Ticker.shared.start(); } catch (e) { /* ignore */ }
      }
      if (sleeping) return;
      let fps;
      if (document.hidden) fps = 5;
      else if (now - lastDirect < 12000 || (act && act.name !== 'idle' && !act.loop)) fps = 60;
      else if (now - lastGaze < 4000) fps = 30;
      else fps = 15;
      if (app.ticker.maxFPS !== fps) {
        app.ticker.maxFPS = fps;
        try { PIXI.Ticker.shared.maxFPS = fps; } catch (e) { /* ignore */ }
      }
    };
    window.__wakeGov = apply;
    window.__sleepProbe = () => ({
      sleeping,
      fps: app ? app.ticker.maxFPS : null,
      tickerStarted: app ? app.ticker.started : null
    });
    setInterval(apply, 1500);
    document.addEventListener('visibilitychange', apply);
    ['pointermove', 'pointerdown', 'keydown', 'wheel'].forEach(ev =>
      window.addEventListener(ev, markDirect, { passive: true }));
    window.addEventListener('focus', markDirect);
    apply();
  }

  async function initPet() {
    const area = $('petArea');
    petW = area.clientWidth || 380;
    petH = area.clientHeight || 380;

    app = new PIXI.Application({
      view: $('l2d'),
      width: petW, height: petH,
      backgroundAlpha: 0,
      antialias: true,
      resolution: Math.min(window.devicePixelRatio || 1, 2),
      autoDensity: true
    });

    model = await PIXI.live2d.Live2DModel.from('assets/model/c_0120.model3.json', { autoInteract: false });
    app.stage.addChild(model);

    model.scale.set(1);
    model.position.set(0, 0);
    baseW = model.width || model.internalModel.width;
    baseH = model.height || model.internalModel.height;

    measureBBox();
    fitPet();
    playMotion('idle');

    // 布局还没稳定时宠物区可能量到 0，这里补几次
    [60, 200, 500, 1000].forEach(ms => setTimeout(fitPet, ms));
    if (window.ResizeObserver) {
      let rafFit = 0;
      new ResizeObserver(() => {
        cancelAnimationFrame(rafFit);
        rafFit = requestAnimationFrame(fitPet);
      }).observe(area);
    }
    window.__petDump = () => JSON.stringify({
      w: petW, h: petH, baseW, baseH, bbox,
      sx: model.scale.x, x: model.x, y: model.y
    });

    // 视线跟随：鼠标在窗口里时看鼠标；窗口外由 main.py 的 follow_loop 推方向过来
    const gaze = { nx: 0, ny: 0 };
    window.__gaze = (nx, ny) => {
      gaze.nx = nx || 0; gaze.ny = ny || 0;
      lastGaze = performance.now();   // 后端只在光标移动/拖拽时推，这就是活动心跳
      if (sleeping && window.__wakeGov) window.__wakeGov();
    };
    area.addEventListener('mousemove', e => {
      const r = area.getBoundingClientRect();
      gaze.nx = Math.max(-1, Math.min(1, (e.clientX - r.left - r.width / 2) / Math.max(1, r.width / 2)));
      gaze.ny = Math.max(-1, Math.min(1, (e.clientY - r.top - r.height / 2) / Math.max(1, r.height / 2)));
    });

    // 皮肤参数包一层 set/get，Cubism coreModel 只认 setParameterValueById
    skinParams = {
      setValue(id, v) {
        try { model.internalModel.coreModel.setParameterValueById(id, v); } catch (e) { /* ignore */ }
      }
    };
    actCore = model.internalModel.coreModel;
    applySkin();

    app.ticker.add((delta) => {
      if (!model) return;
      // 兜底：任何提取/离屏渲染都可能把 renderer 清色改成不透明黑，
      // 每帧压回 alpha=0，别让窗口变成一块黑板。
      const bg = app.renderer.background;
      if (bg && bg.alpha !== 0) bg.alpha = 0;
      const w2 = area.clientWidth, h2 = area.clientHeight;
      model.focus(gaze.nx * w2 * 0.45, gaze.ny * h2 * 0.35);
      // 顺序不能乱：先减掉上一帧的表情叠加量，再让动作/皮肤用绝对值覆盖，
      // 最后才叠加本帧表情。反了会累积漂移或表情被动作冲掉。
      expRestore();
      tickAct((delta || 1) / 60);
      stepPropFade((delta || 1) / 60);   // 道具淡出要排在动作之后
      stepSplash((delta || 1) / 60);     // 喷水粒子独立于模型参数
      applySkin();
      expApply();
    });

    // 每隔一会儿轮播一个待机动作（洗牌队列，播完回 idle，不会一直重样）
    setInterval(() => {
      if (document.hidden) return;
      idleAction();
    }, 16000);

    // 偶尔自言自语
    setInterval(() => {
      if (document.hidden || isFocusing()) return;
      if (Math.random() < 0.3) showBubble(TALKS[(Math.random() * TALKS.length) | 0], 3000);
    }, 75000);

    startFpsGovernor();
  }

  function fitPet() {
    if (!model || !app) return;
    const area = $('petArea');
    const w = area.clientWidth, h = area.clientHeight;
    if (w <= 0 || h <= 0) return;
    app.renderer.resize(w, h);

    const cw = baseW * bbox.w;          // 角色实际宽（模型单位）
    const ch = baseH * bbox.h;          // 角色实际高
    const zoom = DB.zoom || 1;          // 用户滚轮缩放，记忆在 localStorage
    let s = Math.min(w / cw, (h * 0.98) / ch) * zoom;
    // 换装/动作改到面板内页后，角色不再被浮层遮挡，这里不需要为菜单让位。
    model.scale.set(s);
    // 把内容框中心对齐水平中线，底边贴住宠物区底部
    model.x = w / 2 - (bbox.x * baseW + cw / 2) * s;
    model.y = h - (bbox.y * baseH + ch) * s;
    petW = w; petH = h;
    // 角色头顶在宠物区里的 y（角色底边贴底，所以顶部 = h - 高度）
    petTopY = h - ch * s;
    layoutMenus();
    placeDeskTools();
    fitHead();
    refreshHitRects();
  }

  /* 顶部那一行（时钟 + 7 个工具按钮）在窄面板里会顶出去，
     最右的 ✕ 落到面板外 → 命中矩形不覆盖 → 点不到。
     这里量一次实际溢出量，超了就加 .tight 收成小一号（CSS 里定义的紧凑档）。
     注意两点：
     1) 不能量 #head.scrollWidth —— flex 会把时钟压扁，scrollWidth 恒等于 clientWidth；
        按钮组是 flex:0 0 auto（不收缩），量它才准。
     2) 紧凑档本身会改变按钮宽度，所以「自然宽度」只在首次量一次并缓存，
        否则会永远在 tight / 不 tight 之间来回抖。 */
  let headNeedW = 0;
  function fitHead() {
    const pn = $('panel'), hd = $('head'), wb = $('wbtns'), cb = $('clockBox');
    if (!pn || !hd || !wb) return;
    if (hd.clientWidth <= 0) return;          // 面板还没排版，等 ResizeObserver 再来
    if (!headNeedW) {
      const wasTight = pn.classList.contains('tight');
      pn.classList.remove('tight');
      // 时钟块的真实宽度要量出来：估 104 会偏小 30px 左右，
      // 导致「明明溢出了却不加 tight」（680 宽窗口就这么漏过）。
      headNeedW = wb.scrollWidth + (cb ? cb.scrollWidth : 120) + 8;
      if (wasTight) pn.classList.add('tight');
    }
    const want = headNeedW > hd.clientWidth;
    if (want !== pn.classList.contains('tight')) {
      pn.classList.toggle('tight', want);
      refreshHitRects();
    }
  }

  /* 面板宽度会随「展开 / 收起 / 窗口缩放」变化，宽了就重新判一次紧凑档，
     否则刚启动时面板还是 0 宽，判成「不溢出」，之后一路都溢出。 */
  function watchHead() {
    try {
      let raf = 0;
      const ro = new ResizeObserver(() => {
        if (raf) return;
        raf = requestAnimationFrame(() => { raf = 0; fitHead(); });
      });
      const pn = $('panel');
      if (pn) ro.observe(pn);
      window.addEventListener('resize', () => { setTimeout(fitHead, 100); });
    } catch (e) { /* 老浏览器没有 ResizeObserver，靠 resize 兜底 */ }
  }

  /* 动作页的网格高度跟着宠物区走（面板内页，滚动在面板里完成） */
  function layoutMenus() {
    const ag = $('actGrid');
    if (ag) ag.style.maxHeight = Math.max(80, Math.round((petH || 400) - 120)) + 'px';
  }

  /* ================= 鼠标穿透矩形上报 =================
     透明置顶窗口会挡住下面的点击。原生层每 40ms 轮询全局光标，
     命中这些矩形（面板/迷你时钟/角色包围盒）才收鼠标，否则整窗穿透。
     布局一变就调 refreshHitRects()。 */
  const SOLID_SEL = '#panel, #miniClock';
  function refreshHitRects() {
    const rects = [];
    try {
      document.querySelectorAll(SOLID_SEL).forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.height > 0)
          rects.push({ x: r.left, y: r.top, w: r.width, h: r.height, kind: 'ui' });
      });
    } catch (e) { /* ignore */ }
    // 弹出菜单已改到面板内页（dress/act 两个 .view），矩形天然被 #panel 覆盖，无需单独上报。
    try {
      if (model && app) {
        const cv = app.view || app.canvas;      // PIXI 6 是 app.view，7 才是 canvas
        const cr = cv.getBoundingClientRect();
        const s = model.scale.x;
        rects.push({
          x: cr.left + model.x + bbox.x * baseW * s,
          y: cr.top + model.y + bbox.y * baseH * s,
          w: bbox.w * baseW * s,
          h: bbox.h * baseH * s,
          kind: 'whale'
        });
      }
    } catch (e) { /* ignore */ }
    try {
      const a = api();
      if (a && a.update_rects) a.update_rects(rects);
    } catch (e) { /* ignore */ }
  }

  /* ================= 自由搭配（换装） =================
     模型自带一批「外观参数」（exp3 里的装扮开关），但 model3.json 没注册
     Expressions，pixi-live2d-display 调 expression() 是空转。
     所以这里每帧直接写 coreModel 参数。
     旧版是 48 套写死的预设（眼镜+头饰打包卖），不能自由组合。
     现在按部位拆开：每个部位单选，四个部位任意组合，还能再点一次取消。 */
  const WEAR_PARTS = [
    { id: 'eye', name: '眼镜', icon: '👓', opts: ['圆眼镜', '方眼镜', '椭圆眼镜', '墨镜'] },
    // 头饰互相不冲突（各占一个参数），允许同时戴 2 件
    { id: 'head', name: '头饰', icon: '🎀', multi: 2,
      opts: ['兔兔贴纸', '猫猫贴纸', '蝴蝶结贴纸', '头箍', '单边马尾'] },
    { id: 'hand', name: '手持', icon: '✋', opts: ['双手比耶', '喵喵手~喵~动画', '画笔', '橡皮', '巴菲', '蛋包饭', '点菜按下'] },
    // 「魔爪」「魔爪换色」（mozhua / mozhua2）实测对画面零影响：参数存在但没绑定图形，
    // 和 pengshui 一样属于作者没做完的开关，先撤下，免得点了没反应。
    { id: 'scene', name: '场景', icon: '🐳', opts: ['鲸鱼', '鲸鱼放桌上', '深色桌布', '手机换色', '撤回'] }
  ];
  // 配色是一行色点，不占手风琴的高度（面板只有 140px 可视高）
  const THEME_DOTS = [
    { n: '原色', c: '#93B7E0' }, { n: '樱花', c: '#F3A9C6' },
    { n: '薄荷', c: '#9EDCC2' }, { n: '夜空', c: '#7E93D6' },
    { n: '紫藤', c: '#C0A2E8' }, { n: '水墨', c: '#B9BCC2' },
    { n: '暖阳', c: '#F0C98A' }, { n: '雪白', c: '#E8EBF0' }
  ];
  // 菜单里显示的短名（数据 key 用原文件名）
  const WEAR_SHORT = { '喵喵手~喵~动画': '喵喵手', '鲸鱼放桌上': '鲸鱼上桌' };
  const wearLabel = n => WEAR_SHORT[n] || n;

  // 所有部位用到的参数并集 —— 每帧先整体清零再叠加，避免换装残留
  const WEAR_KEYS = [...new Set(
    WEAR_PARTS.flatMap(pt => pt.opts.flatMap(o => (((window.EXPRESSIONS || {})[o] || {}).Parameters) || []))
      .map(x => x.Id)
  )];

  let skinParams = null;   // coreModel 引用，模型加载后设置

  /* 动作正在驱动的参数集合。换装系统每帧会把这批参数整体清零再叠加，
     而番茄酱/开瓶盖/喷水用的正是同一批（danbaoX/Y/z、phone2/4/6、pengshui），
     于是动作画出来的道具当帧就被抹掉，看起来「点了没反应」。
     规则：非待机动作播放期间，它驱动的参数优先，换装暂时让位；
     动作结束回到待机后自动恢复。 */
  let actIds = null;

  /* 旧版本存的是 DB.skin（48 套写死预设的 id），现在改成自由搭配。
     首次升级时没法百分百还原（预设是参数组合，没有部位信息），
     所以只做「干净初始化」：DB.wear 为空 = 原味，用户自己重新搭。 */
  function migrateWear() {
    if (!DB.wear || typeof DB.wear !== 'object') DB.wear = {};
  }

  function applySkin(remember) {
    migrateWear();
    if (skinParams) {
      // 1) 先把这个部位体系用到的参数全清零（动作正在用的参数除外）
      for (const k of WEAR_KEYS) {
        if (actIds && actIds.has(k)) continue;
        try { skinParams.setValue(k, 0); } catch (e) {}
      }
      // 2) 再把各部位选中的装扮叠加回去（头饰可同时戴 2 件，值是数组）
      for (const part of WEAR_PARTS) {
        if (part.theme) continue;                    // 配色走滤镜，不写参数
        const raw = DB.wear[part.id];
        const sels = Array.isArray(raw) ? raw : (raw ? [raw] : []);
        for (const sel of sels) {
          const e = (window.EXPRESSIONS || {})[sel];
          if (!e) continue;
          for (const pp of e.Parameters) {
            if (actIds && actIds.has(pp.Id)) continue;
            try { skinParams.setValue(pp.Id, +pp.Value || 0); } catch (err) {}
          }
        }
      }
    }
    applyTheme();
    if (remember) saveDB();
  }

  /* 模型只有一套衣服贴图（作者没做第二套），所以「更多衣服」改成「整套配色」：
     渲染层滤镜试过两轮都不行（pixi 精简包没有 ColorMatrixFilter；自己写 PIXI.Filter
     能挂上、能编译，但 pixi-live2d-display 的 mesh 渲染路径不经过容器 filter，
     像素完全不变）。最后用 CSS filter 直接作用在 canvas 上 —— 由合成器处理，
     不占 JS/GL 主流程，而且一定生效。canvas 里只有角色，不波及 HTML 界面。 */
  const THEMES = {
    '原色': '',
    '樱花': 'hue-rotate(-40deg) saturate(1.28) brightness(1.02)',
    '薄荷': 'hue-rotate(62deg) saturate(1.15) brightness(1.03)',
    '夜空': 'hue-rotate(-16deg) saturate(1.25) brightness(.88) contrast(1.1)',
    '紫藤': 'hue-rotate(-72deg) saturate(1.12)',
    '水墨': 'grayscale(1) contrast(1.12) brightness(1.05)',
    '暖阳': 'sepia(.38) saturate(1.35) brightness(1.06)',
    '雪白': 'saturate(.62) brightness(1.14) contrast(1.04)'
  };

  function applyTheme() {
    const cv = (app && app.view) || document.querySelector('#l2d canvas');
    if (!cv) return;
    cv.style.filter = (DB.theme && THEMES[DB.theme]) || '';
  }

  /* 手风琴保留：面板高度也就 330px，四个部位全展开要 500+px。
     折叠后 4 行标题 + 一个部位的 3 列网格刚好一屏放得下。 */
  let wearOpen = '';        // 当前展开的部位 id
  // 面板当前视图 / 进入换装、动作页之前的视图（返回时回到它）
  let curTab = 'cal';
  let prevTab = 'cal';

  /* 统一视图切换。
     日历/打卡/… 有各自的 tab 按钮；换装和动作是从顶部 ✿/▶ 进的内页，
     没有对应 tab，所以切过去时把所有 tab 的 on 清掉（不假装高亮某一页）。 */
  function goView(name) {
    if (name === 'dress' || name === 'act') prevTab = curTab;
    document.querySelectorAll('.tab').forEach(x => x.classList.toggle('on', x.dataset.tab === name));
    curTab = name;
    document.querySelectorAll('.view').forEach(v => v.classList.toggle('on', v.dataset.view === name));
    renderFxFloat();          // 切页时决定要不要显示角落的小倒计时
    /* 导入面板现在浮在整窗上：切走就收起来，别让它挡着日历 */
    if (name !== 'more') {
      const imp = $('csImport');
      if (imp && !imp.hidden) closeImport();
    }
    const pn = $('panel');
    if (pn) {
      pn.classList.toggle('chatmode', curTab === 'chat');
      // 换装/动作是内页，顶部那排 tab 在这两页没用；隐藏它把 44px 让给内容
      pn.classList.toggle('subview', curTab === 'dress' || curTab === 'act');
    }
    // 按需渲染，避免开机就画全部（面板小、数据多时明显掉帧）
    if (name === 'ck') renderCheckin();
    if (name === 'focus') fxRender();
    if (name === 'todo') renderTodo();
    if (name === 'more') { subShow(''); refreshMoreCounts(); }
    if (name === 'chat') chatRender();
    if (name === 'dress') {
      renderSkinMenu();
    }
    if (name === 'act') renderActGrid();
    setTimeout(refreshHitRects, 40);
  }

  function renderSkinMenu() {
    const pane = $('dressPane');
    if (!pane) return;
    migrateWear();
    // 4 个部位排成 2×2 网格（竖排 4 行 + 展开区在 146px 的可视高度里放不下）
    const heads = WEAR_PARTS.map(part => {
      const raw = DB.wear[part.id];
      const sels = Array.isArray(raw) ? raw : (raw ? [raw] : []);
      const open = wearOpen === part.id;
      const has = sels.length > 0;
      const valText = has
        ? (part.multi ? sels.map(wearLabel).join(' + ') : wearLabel(sels[0]))
        : '未选';
      return '<button class="parthead' + (open ? ' open' : '') + (has ? ' has' : '') +
        '" data-open="' + part.id + '">' +
        '<span class="pic">' + part.icon + '</span>' +
        '<span class="ptext"><b>' + part.name + '</b><i>' + valText + '</i></span>' +
        '</button>';
    }).join('');

    const cur = WEAR_PARTS.find(pt => pt.id === wearOpen);
    let chips = '';
    if (cur) {
      const raw = DB.wear[cur.id];
      const sels = Array.isArray(raw) ? raw : (raw ? [raw] : []);
      chips = '<div class="partchips" data-row="' + cur.id + '">' +
        cur.opts.map(o => {
          const on = sels.includes(o);
          return '<button class="chip' + (on ? ' on' : '') + '" data-part="' + cur.id +
            '" data-val="' + o + '">' + wearLabel(o) + '</button>';
        }).join('') + '</div>';
    } else {
      chips = '<div class="chipempty">上面选一个部位，这里挑具体款式</div>';
    }

    const dots = THEME_DOTS.map((t, i) =>
      '<button class="dot' + (DB.theme === t.n || (!DB.theme && t.n === '原色') ? ' on' : '') +
      '" data-theme="' + t.n + '" title="' + t.n + '" style="--c:' + t.c +
      ';background-image:url(assets/theme_' + i + '.png)"></button>'
    ).join('');
    pane.innerHTML =
      '<div class="themerow">' + dots +
      '<button class="wearnaked" data-naked="1">全部脱掉</button></div>' +
      '<div class="partgrid">' + heads + '</div>' +
      '<div class="chipbox">' + chips + '</div>';
  }

  function bindSkins() {
    const pane = $('dressPane');
    if (!pane) return;
    renderSkinMenu();
    pane.addEventListener('click', e => {
      if (e.target.closest('[data-naked]')) {
        DB.wear = {};
        DB.theme = '';
        applySkin(true); renderSkinMenu();
        showBubble('都脱掉啦', 1100);
        return;
      }
      const oh = e.target.closest('[data-open]');
      if (oh) {
        const id = oh.dataset.open;
        wearOpen = (wearOpen === id) ? '' : id;
        renderSkinMenu();
        // 面板可视高度有限，展开后把选项区滚进视野，否则只看到一排标题
        if (wearOpen) setTimeout(() => {
          const v = pane.closest('.view');
          const el = pane.querySelector('[data-row="' + wearOpen + '"]');
          if (v && el) {
            const top = el.getBoundingClientRect().top - v.getBoundingClientRect().top + v.scrollTop;
            v.scrollTop = Math.max(0, top - 6);
          }
        }, 40);
        return;
      }
      const dt = e.target.closest('[data-theme]');
      if (dt) {
        const n = dt.dataset.theme;
        DB.theme = (n === '原色' || DB.theme === n) ? '' : n;
        applyTheme(); saveDB(); renderSkinMenu();
        showBubble(DB.theme ? '换成「' + n + '」配色' : '回到原色', 1000);
        return;
      }
      const b = e.target.closest('[data-part]');
      if (!b) return;
      const part = b.dataset.part, val = b.dataset.val;
      const cfg = WEAR_PARTS.find(x => x.id === part);

      DB.wear = DB.wear || {};
      if (cfg && cfg.multi) {
        // 可叠穿部位：点一次戴上/取下，最多 cfg.multi 件（满了顶掉最早的那件）
        let arr = Array.isArray(DB.wear[part]) ? DB.wear[part].slice() : (DB.wear[part] ? [DB.wear[part]] : []);
        const i = arr.indexOf(val);
        if (i >= 0) arr.splice(i, 1);
        else { if (arr.length >= cfg.multi) arr.shift(); arr.push(val); }
        DB.wear[part] = arr;
        applySkin(true); renderSkinMenu();
        showBubble(i >= 0 ? '取下「' + wearLabel(val) + '」' : '戴上「' + wearLabel(val) + '」', 1000);
        return;
      }

      // 同一个再点一次 = 脱下
      DB.wear[part] = (DB.wear[part] === val) ? '' : val;
      applySkin(true);
      renderSkinMenu();
      showBubble(DB.wear[part] ? '戴上「' + wearLabel(val) + '」' : '取下「' + wearLabel(val) + '」', 1000);
    });
    const btn = $('btnSkin');
    if (btn) btn.addEventListener('click', ev => {
      ev.stopPropagation();
      // 再点一次同一个按钮 = 回上一步，不用专门找返回键
      goView(curTab === 'dress' ? prevTab : 'dress');
    });
    const back = $('dressBack');
    if (back) back.addEventListener('click', () => goView(prevTab));
  }

  function bindActs() {
    // 动作页的静态结构写在 index.html 里（面板内页，不再动态塞浮层）
    renderActGrid();
    const grid = $('actGrid');
    if (grid) grid.addEventListener('click', e => {
      const f = e.target.closest('[data-feed]');
      if (f) { feedPet(); return; }
      const x = e.target.closest('[data-exp]');
      if (x) {
        playExp(x.dataset.exp, 4200);
        showBubble('「' + x.dataset.exp + '」', 1100);
        return;
      }
      const b = e.target.closest('[data-act]');
      if (!b) return;
      const id = b.dataset.act;
      const cfg = ACTS.find(a => a.id === id);
      const isLoop = !!(cfg && cfg.loop);
      playMotion(id, { loop: isLoop, onEnd: () => { if (!act) playMotion('idle'); } });
      grid.querySelectorAll('.actbtn').forEach(y => y.classList.toggle('on', y.dataset.act === id));
      showBubble('好哒～ 表演「' + (cfg ? cfg.name : id) + '」', 1300);
    });
    document.querySelectorAll('.acttab').forEach(t => {
      t.addEventListener('click', () => {
        actTab = t.dataset.acttab;
        document.querySelectorAll('.acttab').forEach(x => x.classList.toggle('on', x.dataset.acttab === actTab));
        renderActGrid();
      });
    });
    const btn = $('btnAct');
    if (btn) btn.addEventListener('click', ev => {
      ev.stopPropagation();
      goView(curTab === 'act' ? prevTab : 'act');
    });
    const back = $('actBack');
    if (back) back.addEventListener('click', () => goView(prevTab));
  }

  function renderActGrid() {
    const grid = $('actGrid');
    if (!grid) return;
    if (actTab === 'act') {
      grid.innerHTML = ACTS.map(a =>
        '<button class="actbtn' + (act && act.name === a.id ? ' on' : '') +
        '" data-act="' + a.id + '">' + a.name + '</button>').join('') +
        '<button class="actbtn feed" data-feed="1">投喂</button>';
    } else {
      grid.innerHTML = EMOTES.filter(n => EXPR()[n]).map(n =>
        '<button class="actbtn' + (n === emoteName ? ' on' : '') +
        '" data-exp="' + n + '">' + expLabel(n) + '</button>').join('');
    }
  }

  const HAPPY_EXP = ['开心兴奋', '星星眼', '爱心眼', '调皮', '脸红', '喵喵手~喵~动画'];
  const IDLE_EXP = ['呆呆眼', '问号', '闭眼口水', '晕晕', '情绪花花'];
  const SAD_EXP = ['哭', '悲伤', '流汗', '吐魂'];

  /* ================= 表情播放器 =================
     model.expression() 同样是空转：c_0120.model3.json 里根本没有 Expressions 段
     （FileReferences 只有 Moc/Textures/Physics/DisplayInfo/Motions），
     所以以前所有 setExp() 调用都是死代码 —— 那 44 个 exp3.json 从没被加载过。
     现在直接读它们（assets/vendor/expressions.js），按 exp3 的语义自己写参数。
     exp3 全是 Blend=Add：value 应叠加在「当前基础值」上，
     所以每帧要先把自己上一帧加的量减回去（expRestore），再叠新的，
     否则非动作驱动的参数会逐帧累积漂移。ticker 里的顺序必须是：
       expRestore → tickAct → applySkin → expApply
     先还原，动作和皮肤用绝对值覆盖，最后才叠加表情。 */
  const EXPR = () => window.EXPRESSIONS || {};

  // 情绪/面孔：短暂播放（脸、眉、眼、嘴）
  const EMOTES = ['开心兴奋', '星星眼', '爱心眼', '脸红', '调皮', 'love',
    '吐舌', '心跳', '情绪花花', '感叹号', '生气', '哭', '悲伤', '流汗',
    '吐魂', '呆呆眼', '晕晕', '闭眼口水', '问号', '阴暗', '挤'];
  // 长名字在 2 列小按钮里放不下，显示时用短名（数据 key 仍是原名）
  const EXP_SHORT = { '喵喵手~喵~动画': '喵喵手', '鲸鱼放桌上': '鲸鱼上桌' };
  const expLabel = n => EXP_SHORT[n] || n;

  let emoteName = '';        // 当前情绪名
  let emoteUntil = 0;        // 到期时间戳
  let expLast = [];          // 上一帧写入的 [id, delta]
  let actTab = 'act';        // 动作菜单当前页

  function pGet(id) { try { return actCore ? actCore.getParameterValueById(id) : 0; } catch (e) { return 0; } }
  function pSet(id, v) { try { if (actCore) actCore.setParameterValueById(id, v); } catch (e) {} }

  // 把上一帧叠加的量减回去，回到「动作/皮肤写出来」的基础值
  function expRestore() {
    if (!expLast.length) return;
    for (const it of expLast) pSet(it[0], pGet(it[0]) - it[1]);
    expLast = [];
  }
  function expActiveList() {
    const list = [];
    if (emoteName) {
      if (performance.now() > emoteUntil) { emoteName = ''; reflectExpMenu(); }
      else { const e = EXPR()[emoteName]; if (e) list.push(e.Parameters); }
    }
    return list;
  }
  function expApply() {
    const groups = expActiveList();
    if (!groups.length) return;
    for (const ps of groups) {
      for (const p of ps) {
        const v = +p.Value || 0;
        const id = p.Id;
        if (p.Blend === 'Overwrite') pSet(id, v);
        else if (p.Blend === 'Multiply') pSet(id, pGet(id) * v);
        else { pSet(id, pGet(id) + v); expLast.push([id, v]); }
      }
    }
  }
  // 播一个情绪（ms 后自动消失；不传就用 3200）
  function playExp(name, ms) {
    if (!EXPR()[name]) return false;
    emoteName = name;
    emoteUntil = performance.now() + (ms || 3200);
    reflectExpMenu();
    return true;
  }
  function reflectExpMenu() {
    const grid = $('actGrid');
    if (!grid || actTab !== 'exp') return;
    grid.querySelectorAll('[data-exp]').forEach(b => b.classList.toggle('on', b.dataset.exp === emoteName));
  }

  function setExp(name, ms) {
    playExp(name, ms);          // 走自研播放器，不再碰 model.expression()
  }

  /* ================= 动作播放器 =================
     模型自带的 model.motion() 在这个打包环境里是空转（motionGroups 全空），
     所以直接解析 motion3.json 曲线，逐帧把值写进 coreModel 参数。 */
  const ACTS = [
    { id: 'idle', name: '待机摇曳', loop: true },
    // 下面 5 个是「只用手写 keyframe 曲线」造出来的原生动作（没有任何新贴图）：
    // .motion3.json 本质就是「每个参数一条曲线」，只用模型已有的角度/眉/嘴参数就能做出来，
    // 所以点头/摇头/歪头这类动作既轻又不会有道具残留。
    { id: 'nod', name: '点头', loop: false },
    { id: 'tilt', name: '歪头', loop: false },
    { id: 'shake', name: '摇头', loop: false },
    { id: 'surprise', name: '惊讶', loop: false },
    { id: 'yawn', name: '打哈欠', loop: false },
    { id: 'selfie', name: '自拍', loop: false },
    { id: 'selfieQuick', name: '自拍·快', loop: false },
    { id: 'ketchup', name: '番茄酱', loop: false },
    { id: 'openLid', name: '开瓶盖', loop: false },
    { id: 'bubble', name: '吹泡泡', loop: false },
    { id: 'aidale', name: '锤子敲头', loop: false },
    // splash 恢复上架：姿态用手写曲线（后仰+张嘴），水花由 PIXI 粒子层补，
    // 不再依赖模型里那个没绑图形的空参数 pengshui。
    { id: 'splash', name: '喷水', loop: false }
  ];
  let act = null;        // { data, t, dur, loop, onEnd }
  let actCore = null;    // coreModel 引用

  // motion3 曲线求值：时间 t -> 参数值
  function evalCurve(seg, t) {
    const n = seg.length;
    if (n < 3) return 0;
    let curT = seg[0], curV = seg[1], i = 2;
    while (i < n) {
      const type = seg[i++];
      if (type === 2) {                    // 阶跃
        const t1 = seg[i++], v1 = seg[i++];
        if (t <= t1) return curV;
        curT = t1; curV = v1; continue;
      }
      if (type === 0) {                    // 线性
        const t1 = seg[i++], v1 = seg[i++];
        if (t <= t1) {
          const d = t1 - curT;
          return d > 0 ? curV + (v1 - curV) * ((t - curT) / d) : v1;
        }
        curT = t1; curV = v1; continue;
      }
      if (type === 1) {                    // 贝塞尔
        const c1x = seg[i++], c1y = seg[i++], c2x = seg[i++], c2y = seg[i++],
              t1 = seg[i++], v1 = seg[i++];
        if (t <= t1) {
          const span = t1 - curT;
          if (span <= 0) return v1;
          const x = (t - curT) / span;
          let s = x;
          for (let k = 0; k < 8; k++) {
            const inv = 1 - s;
            const bx = 3 * inv * inv * s * c1x + 3 * inv * s * s * c2x + s * s * s;
            const dbx = 3 * inv * inv * c1x + 6 * inv * s * (c2x - c1x) + 3 * s * s * (1 - c2x);
            if (Math.abs(dbx) < 1e-6) break;
            s -= (bx - x) / dbx;
            if (s < 0) s = 0; if (s > 1) s = 1;
          }
          const inv = 1 - s;
          const by = 3 * inv * inv * s * c1y + 3 * inv * s * s * c2y + s * s * s;
          return curV + (v1 - curV) * by;
        }
        curT = t1; curV = v1; continue;
      }
      break;
    }
    return curV;
  }

  /* 一次性道具参数：动作播完必须清零，否则会一直留在画面上
     （自拍的手机会一直举着、番茄酱的蛋包饭一直留在桌上、喷水一直喷）。
     注意：这里不能包含皮肤参数（mozhua/cc2/fx1/shouji/jingyu/ParamCheekXX 等）。 */
  const PROP_RESET = [
    'Param70',                                            // aidale 的大锤
    'danbaofan', 'danbaofan2', 'danbaoX', 'danbaoY', 'danbaoz',   // 蛋包饭
    'phone', 'phone2', 'phone3', 'phone4', 'phone5', 'phone6', 'phone7', 'phone8',
    'maoshou', 'maoshou2', 'maoshou3', 'maoshou4', 'maoshou5', 'maoshou6', 'maoshou7',
    'paopao', 'paopao2', 'paopao3', 'paopao4', 'paopao5',
    'chuipaopao', 'chuipaopao1', 'chuipaopao2', 'chuipaopao3', 'chuipaopao4',
    'chuipaopao5', 'chuipaopao6', 'chuipaopao7',
    'point', 'pointX', 'pointY', 'pointY2', 'pointZ', 'pointZ2',
    'ji', 'bi', 'pi', 'chehui', 'pengshui', 'aixing', 'keyboard', 'baleite'
  ];
  /* 某些动作里混着不想要的彩蛋时，播放时可以按住这些参数（不写曲线值，强制 0）。
     目前留空 —— aidale 的「大锤敲头」保留成偶尔的彩蛋，靠待机轮播降频，
     而不是删掉（鱼汤 11-25 决定）。 */
  const ACT_MUTE = {};

  /* ================= 动作衔接 =================
     以前 playMotion 直接把 t=0 的曲线值写到参数上：上一帧还在做动作 A，
     这一帧瞬间变成 B 的第一帧 → 姿态跳变，看起来就是「抽搐」。
     Live2D 官方 fade 语义：切换时 A 的淡出与 B 的淡入同时开始，
     混合期长度由 B 的淡入时长决定（未设置时默认 1 秒）。
     这里没有用 Cubism 的 MotionManager（本项目是直接写 coreModel 参数），
     所以按同一语义自己实现：
       1) 切换瞬间快照当前参数值；
       2) 开头 FADE 秒内用 smoothstep 权重从快照混到新曲线。
     用 smoothstep 而不是线性，是因为线性混合在两端会有明显的速度突变，
     动作起步仍然「顿」一下。 */
  const FADE_IN = 0.28;     // 普通动作
  const FADE_IDLE = 0.36;   // 回到待机收得更慢一点，自然
  const PROP_FADE = 0.22;   // 一次性道具消失的时长
  // 单帧允许走完值域的比例：约 7 帧（0.11s）走完全程。
  // 模型里存在 0.04s 内从 360 掉到 0 的曲线（ParamCheek28），
  // 60fps 下只有 2~3 帧，渲染出来就是脸上「抽一下」。限速后变成快速收拢。
  const LIMIT_RATIO = 0.15;

  /* 曲线的值域（含贝塞尔控制点，宁可放宽覆盖过冲） */
  function curveRange(seg) {
    let mn = Infinity, mx = -Infinity;
    if (seg.length < 2) return 0;
    mn = Math.min(mn, seg[0]); mx = Math.max(mx, seg[0]);
    mn = Math.min(mn, seg[1]); mx = Math.max(mx, seg[1]);
    let i = 2;
    while (i < seg.length) {
      const ty = seg[i++];
      if (ty === 0 || ty === 2) { i++; const v = seg[i++]; mn = Math.min(mn, v); mx = Math.max(mx, v); }
      else if (ty === 1) {
        const c1y = seg[i + 1], c2y = seg[i + 3], v1 = seg[i + 5];
        i += 6;
        mn = Math.min(mn, c1y, c2y, v1); mx = Math.max(mx, c1y, c2y, v1);
      } else break;
    }
    return mx - mn;
  }

  function smoothstep(x) {
    x = x < 0 ? 0 : (x > 1 ? 1 : x);
    return x * x * (3 - 2 * x);
  }

  /* 动作结束后，一次性道具（手机/蛋包饭/泡泡…）不能「啪」地没了：
     原来是单帧直接清零，视觉上像眨眼间被抽走。改成 0.22s 降到 0。 */
  let propFade = null;      // { from: {id: 起始值}, t, dur }

  function startPropFade() {
    if (!actCore) { propFade = null; return; }
    const from = {};
    let any = false;
    for (const id of PROP_RESET) {
      try {
        const v = actCore.getParameterValueById(id);
        if (v) { from[id] = v; any = true; }
      } catch (e) { /* ignore */ }
    }
    propFade = any ? { from, t: 0, dur: PROP_FADE } : null;
  }

  function stepPropFade(dt) {
    if (!propFade || !actCore) return;
    propFade.t += dt;
    const w = 1 - smoothstep(propFade.t / propFade.dur);   // 1 → 0
    for (const id in propFade.from) {
      try { actCore.setParameterValueById(id, propFade.from[id] * w); } catch (e) { /* ignore */ }
    }
    if (propFade.t >= propFade.dur) propFade = null;
  }

  /* 喷水的视觉：模型里 pengshui 是空参数（作者没绑图形），水花用 PIXI 粒子层补。
     只在 splash 动作 0.22~0.80s 窗口从嘴部喷出一束水滴，重力下落 + 渐隐。
     粒子挂在 stage 最上层，不碰模型参数，和物理/动作播放器零冲突。 */
  let splashFx = null;   // {t, drops:[{x,y,vx,vy,life,r}]}
  let splashG = null;    // PIXI.Graphics
  function splashOrigin() {
    // 嘴部大致位置：角色水平居中、垂直约 55% 身高（头身比决定的嘴线），跟随缩放/位移
    return { x: model.x + petW * 0.5, y: model.y + petH * 0.55 };
  }
  function startSplash() {
    if (!app) return;
    if (!splashG) { splashG = new PIXI.Graphics(); app.stage.addChild(splashG); }
    splashFx = { t: 0, drops: [] };
  }
  function stepSplash(dt) {
    if (!splashFx || !splashG) return;
    const f = splashFx; f.t += dt;
    if (f.t > 0.22 && f.t < 0.80) {
      const o = splashOrigin();
      for (let i = 0; i < 4; i++) {
        f.drops.push({
          x: o.x + (Math.random() - 0.5) * 8, y: o.y + (Math.random() - 0.5) * 6,
          vx: 70 + Math.random() * 160, vy: -210 - Math.random() * 130,
          life: 0.8 + Math.random() * 0.4, r: 2.0 + Math.random() * 2.6
        });
      }
    }
    splashG.clear();
    for (let i = f.drops.length - 1; i >= 0; i--) {
      const d = f.drops[i];
      d.life -= dt; if (d.life <= 0) { f.drops.splice(i, 1); continue; }
      d.vy += 620 * dt; d.x += d.vx * dt; d.y += d.vy * dt;
      const a = Math.min(1, d.life / 0.5);
      splashG.beginFill(0x8fd0f0, a * 0.9).drawCircle(d.x, d.y, d.r).endFill();
      splashG.beginFill(0xffffff, a * 0.5).drawCircle(d.x - d.r * 0.3, d.y - d.r * 0.3, d.r * 0.4).endFill();
    }
    if (f.t > 1.6 && !f.drops.length) { splashFx = null; splashG.clear(); }
  }
  window.__splashProbe = () => (splashFx ? { t: +splashFx.t.toFixed(2), n: splashFx.drops.length } : null);

  function tickAct(dt) {
    if (!act || !actCore) return;
    act.t += dt * (act.speed || 1);
    let t = act.t;
    if (act.pingpong) {
      // 待机动画首尾姿态不一致（实测回绕处单帧参数跳变 355，正常帧只有 13），
      // 直接 t % dur 回绕会瞬间「跳帧」。改为正放→倒放交替：
      // 走到末尾后沿原路倒回去，位置和姿态在折返点天然连续，不会有任何跳变。
      const P = act.dur * 2;
      if (act.t >= P) act.t = act.t % P;
      t = act.t <= act.dur ? act.t : (2 * act.dur - act.t);
    }
    const mute = ACT_MUTE[act.name] || [];
    const fade = act.fade || 0;
    const from = act.from || {};
    // 淡入权重按「进入本动作后的累计时间」算，不能用曲线时间 tt：
    // 循环动作回绕时 tt 会突然变小，会被误判成刚起步又重新淡入一遍。
    const w = (fade > 0 && act.t < fade) ? smoothstep(act.t / fade) : 1;
    const last = act.last || (act.last = Object.assign({}, from));
    const limit = act.limit || {};
    const writeFrame = tt => {
      for (const c of act.data.Curves) {
        if (c.Target !== 'Parameter') continue;
        if (mute.indexOf(c.Id) >= 0) continue;          // 屏蔽彩蛋参数
        let v = evalCurve(c.Segments, tt);
        const f = from[c.Id];
        if (w < 1 && f !== undefined) v = f * (1 - w) + v * w;
        // 陡变限速：模型里个别曲线 0.04s 内跨完整值域，直接写会「抽」一下
        const lim = limit[c.Id], pv = last[c.Id];
        if (lim > 0 && pv !== undefined) {
          const d = v - pv;
          if (d > lim) v = pv + lim;
          else if (d < -lim) v = pv - lim;
        }
        last[c.Id] = v;
        try { actCore.setParameterValueById(c.Id, v); } catch (e) {}
      }
      for (const id of mute) { try { actCore.setParameterValueById(id, 0); } catch (e) {} }
    };
    if (t >= act.dur) {
      if (act.loop) { act.t = t = t % act.dur; }
      else {
        // 播完：写末帧（跳过屏蔽项），再把一次性道具淡出，交还控制权
        writeFrame(act.dur);
        const cb = act.onEnd; act = null; actIds = null;
        if (cb) cb();
        // 以前动作播完 act 就是 null，没人再写参数 → 人物定格在最后一帧，
        // 看起来像「做完一个动作就不动了」。这里统一自动回到待机。
        if (!act) playMotion('idle');
        // 淡出必须在 playMotion 之后启动：playMotion 会清掉旧的淡出状态，
        // 若先启动就会被它一并清空（手机/蛋包饭将永远停在原位）。
        // 只有回到 idle 时才淡出，若 onEnd 又接了新动作则由新动作接管道具。
        if (!act || act.name === 'idle') startPropFade();
        return;
      }
    }
    writeFrame(t);
  }

  function playMotion(name, opts) {
    const data = window.MOTIONS && window.MOTIONS[name];
    if (!data || !actCore) return;
    markDirect();   // 动作播放期间保持满帧
    if (name !== 'chew') restoreFeed();   // 咀嚼被打断：先恢复原手持再播新动作
    const cfg = ACTS.find(a => a.id === name);
    const loop = (opts && opts.loop) || (cfg && cfg.loop) || false;
    // 切换瞬间快照当前参数值作为淡入起点（此刻还没被新曲线覆盖）
    const snap = {}, limit = {}, ids = [];
    for (const c of data.Curves) {
      if (c.Target !== 'Parameter') continue;
      ids.push(c.Id);
      try { snap[c.Id] = actCore.getParameterValueById(c.Id); } catch (e) { /* ignore */ }
      const range = curveRange(c.Segments);
      if (range > 0.05) limit[c.Id] = range * LIMIT_RATIO;   // 值域太小的参数（眨眼等）不限速
    }
    // 待机不参与「动作优先」，否则待机会长期压住换装；短动作的淡入不能吃掉整段
    actIds = (name === 'idle') ? null : new Set(ids);
    propFade = null;   // 新动作接管道具，别和残留淡出打架
    act = {
      data, name, t: 0, dur: data.Meta.Duration, loop,
      onEnd: opts && opts.onEnd,
      from: snap,
      limit,
      // 短动作（喷水只有 0.47s）不能用 0.28s 淡入，否则刚混完就结束了
      fade: name === 'idle' ? FADE_IDLE : Math.min(FADE_IN, data.Meta.Duration * 0.35),
      // 喷水这类动作只有 0.47 秒，一眨眼就过去了；1 秒的动作（开瓶盖）也偏快，
      // 都放慢一些，道具才有存在感。
      speed: (name !== 'idle' ? (data.Meta.Duration < 0.7 ? 0.6 : (data.Meta.Duration < 1.4 ? 0.8 : 1)) : 1),
      // 待机用正放倒放交替，彻底消除循环接缝的跳变
      pingpong: (name === 'idle')
    };
    if (name === 'splash') startSplash();   // 水花粒子与姿态同步启动
  }
  function stopMotion() { act = null; actIds = null; }
  window.__actStep = function (sec) { tickAct(sec || 0.5); };  // 测试用：手动推进动作
  window.__actName = function () { return act ? act.name : null; };   // 测试用：当前动作名
  window.__play = function (n) { playMotion(n); return act ? { name: act.name, fade: act.fade, keys: Object.keys(act.from || {}).length } : null; };
  window.__actFade = function () { return act ? { name: act.name, fade: act.fade, snap: Object.keys(act.from || {}).length, t: act.t } : null; };
  // 测试用：冻结/恢复渲染循环，配合 __draw 精确截取某一时刻的画面
  window.__freeze = function (on) {
    try {
      if (on) { app.ticker.stop(); PIXI.Ticker.shared.stop(); }
      else { app.ticker.start(); PIXI.Ticker.shared.start(); }
    } catch (e) {}
    return true;
  };
  window.__draw = function () { try { app.renderer.render(app.stage); } catch (e) {} return true; };
  // 静止重绘：让 PIXI 的 ticker 走一帧（delta≈0，动画不前进），
  // 再渲染。必须走 ticker —— 直接 renderer.render 不会提交新合成帧，
  // 截图会一直拿到旧画面（之前所有参数/部件探测的 diff 都一样就是这个原因）。
  let _paintNow = 0;
  window.__paint = function () {
    if (!_paintNow) _paintNow = performance.now();
    _paintNow += 0.01;
    try { PIXI.Ticker.shared.update(_paintNow); } catch (e) {}
    try { app.ticker.update(_paintNow); } catch (e) {}
    return true;
  };
  // 测试用：推进 N 帧并真的渲染（headless 下 rAF 会停，靠这个摆到任意动作时刻）
  let _vt = 0;
  window.__step = function (sec) {
    _vt += 16;
    __frame(sec || 0.016);
    try { PIXI.Ticker.shared.update(performance.now() + _vt); } catch (e) {}
    try { app.ticker.update(performance.now() + _vt); } catch (e) {}
    return act ? { name: act.name, t: +act.t.toFixed(2) } : null;
  };
  window.__idleTick = function () { idleAction(); };                  // 测试用：手动触发一次待机轮播
  // 测试用：表情/配饰
  window.__setExp = function (n, ms) { return playExp(n, ms); };
  // 测试用：手动跑一帧（顺序与 ticker 完全一致），headless 里 rAF 被节流时靠它驱动
  window.__frame = function (sec) { expRestore(); tickAct(sec || 0.016); stepPropFade(sec || 0.016); stepSplash(sec || 0.016); applySkin(); expApply(); };
  window.__wear = function () { return DB.wear || {}; };        // 测试用：当前搭配
  window.__model = function () { return model; };               // 测试用：PIXI 模型引用
  window.__theme = function () { return DB.theme || ''; };
  window.__aff = function () { return { v: affVal(), lv: affLevel().name, gain: (DB.aff && DB.aff.gain) || 0 }; };
  window.__rest = function () { return restCfg(); };                // 测试用：提醒开关
  window.__focus = function () { return { run: fx.running, left: fx.left, mode: fx.mode, total: fx.total }; };
  window.__fxJump = function (sec) { fx.left = Math.max(1, sec | 0); fxRender(); return fx.left; };  // 测试用：把倒计时拨到剩 N 秒
  window.__chat = function () { return { n: getChat().length, busy: chatBusy, ready: chatReady() }; };
  window.__memo = function () { return chatMemo(); };               // 测试用：长期记忆
  window.__courses = function () { return getCourses(); };           // 测试用：当前课程
  window.__week = function () { return currentWeek(); };             // 测试用：当前第几周
  window.__chatTurns = function () { return chatTurns; };
  window.__bumpAff = function (n) { bumpAffinity(n || 5, 'test'); return affVal(); };
  window.__petPoke = function (y) { payAttention(y); return lastTapAct; };  // 测试用：模拟点角色（y 视口坐标）
  window.__expProbe = function () {
    return {
      emote: emoteName,
      stacked: expLast.length,
      sample: {
        cheek20: pGet('ParamCheek20'), cheek71: pGet('ParamCheek71'),
        mouthForm: pGet('ParamMouthForm'), eyeL: pGet('ParamEyeLOpen'),
        love: pGet('love'), jingyu: pGet('jingyu'), hh2: pGet('Paramhh2')
      }
    };
  };
  // 测试用：把某个动作定位到某个时间点（不循环，便于截图排查道具）
  window.__setMotionTime = function (name, t) {
    const data = window.MOTIONS && window.MOTIONS[name || 'idle'];
    if (!data || !actCore) return false;
    stopMotion();
    for (const c of data.Curves) {
      if (c.Target !== 'Parameter') continue;
      try { actCore.setParameterValueById(c.Id, evalCurve(c.Segments, t)); } catch (e) {}
    }
    return true;
  };
  window.__setIdleTime = function (t) { return window.__setMotionTime('idle', t); };
  window.__setParam = function (id, v) { if (actCore) { try { actCore.setParameterValueById(id, v); } catch (e) {} } };
  // 探测用：模型部件的可见性（换装/换发型靠这个，Live2D 官方做法是部件叠放+透明度切换）
  window.__parts = function () {
    if (!model) return [];
    const cm = model.internalModel.coreModel;
    const out = [];
    const n = (cm.getPartCount && cm.getPartCount()) || 0;
    for (let i = 0; i < n; i++) {
      let id = '', op = 0;
      try { id = cm.getPartId(i); } catch (e) {}
      try { op = cm.getPartOpacityByIndex(i); } catch (e) {}
      out.push([id, +(+op).toFixed(3)]);
    }
    return out;
  };
  window.__partGet = function (id) {
    if (!model) return null;
    const cm = model.internalModel.coreModel;
    try { return +(+cm.getPartOpacityById(id)).toFixed(3); } catch (e) {}
    try {
      const n = cm.getPartCount();
      for (let i = 0; i < n; i++) { if (cm.getPartId(i) === id) return +(+cm.getPartOpacityByIndex(i)).toFixed(3); }
    } catch (e) {}
    return null;
  };
  window.__partSet = function (id, v) {
    const cm = model.internalModel.coreModel;
    try { cm.setPartOpacityById(id, v); return 'byId'; } catch (e) {}
    try {
      const n = cm.getPartCount();
      for (let i = 0; i < n; i++) {
        if (cm.getPartId(i) === id) { cm.setPartOpacityByIndex(i, v); return 'byIndex'; }
      }
    } catch (e) { return String(e); }
    return 'not-found';
  };
  window.__cm = function () { return actCore; };
  // Cubism Core 的参数范围 API 是「按 index」的：getParameterMinimumValue(i)
  window.__paramRange = function (id) {
    if (!actCore) return null;
    try {
      const i = actCore.getParameterIndex(id);
      if (i < 0) return null;
      return [+actCore.getParameterMinimumValue(i), +actCore.getParameterMaximumValue(i),
              +actCore.getParameterDefaultValue(i)];
    } catch (e) { return null; }
  };
  window.__getParam = function (id) {
    try { return actCore ? +actCore.getParameterValueById(id).toFixed(4) : null; } catch (e) { return null; }
  };
  // 调试/测试钩子：返回当前动作状态与关键参数值
  window.__actProbe = function () {
    const o = { playing: act ? act.data.Meta : null, act: act ? act.t : -1 };
    if (actCore) {
      for (const k of ['ParamAngleX', 'ParamBodyAngleX', 'ParamEyeLOpen', 'ParamMouthOpenY', 'fx1']) {
        try { o[k] = +actCore.getParameterValueById(k).toFixed(4); } catch (e) {}
      }
    }
    return o;
  };

  const backToIdle = () => { if (!act) playMotion('idle'); };
  function petReact(kind) {
    if (!model) return;
    if (kind === 'alert') {
      playMotion('openLid', { onEnd: backToIdle });
      setExp('感叹号', 3500);
      return;
    }
    if (kind === 'done') {
      playMotion('ketchup', { onEnd: backToIdle });
      setExp('开心兴奋', 4000);
      return;
    }
    const r = Math.random();
    if (r < 0.45) {
      playMotion(Math.random() < 0.5 ? 'selfie' : 'selfieQuick', { onEnd: backToIdle });
      setExp(HAPPY_EXP[(Math.random() * HAPPY_EXP.length) | 0], 3200);
    } else if (r < 0.75) {
      playMotion('openLid', { onEnd: backToIdle });
      setExp(IDLE_EXP[(Math.random() * IDLE_EXP.length) | 0], 3000);
    } else {
      // 原来是 splash（喷水），作者没绑定图形、点了没画面，换成吹泡泡
      playMotion('bubble', { onEnd: backToIdle });
      setExp(HAPPY_EXP[(Math.random() * HAPPY_EXP.length) | 0], 2600);
    }
  }

  /* 待机表演池：除基础 idle 外的动作，洗牌成队列轮流播，
     播完自动回到 idle。这样「锤子敲头」(aidale) 变成偶尔一次的彩蛋，
     而不是一直挨打 —— 一轮 5 个动作，约 1~2 分钟才轮到一次。 */
  const IDLE_SHOWS = ['aidale', 'bubble', 'selfieQuick', 'ketchup', 'openLid', 'nod', 'tilt', 'surprise'];
  let showQueue = [];
  let lastShow = '';
  function nextShow() {
    if (!showQueue.length) {
      showQueue = IDLE_SHOWS.slice();
      for (let i = showQueue.length - 1; i > 0; i--) {   // 洗牌
        const j = (Math.random() * (i + 1)) | 0;
        const tmp = showQueue[i]; showQueue[i] = showQueue[j]; showQueue[j] = tmp;
      }
      // 别让上一轮最后一个和这一轮第一个撞车
      if (showQueue[showQueue.length - 1] === lastShow) {
        const sw = showQueue[0]; showQueue[0] = showQueue[showQueue.length - 1]; showQueue[showQueue.length - 1] = sw;
      }
    }
    const name = showQueue.pop();
    lastShow = name;
    return name;
  }
  function idleAction() {
    if (!model) return;
    if (isFocusing()) return;                  // 专注时安静陪着，不表演
    if (!restCfg().idle) return;               // 用户在「更多 → 休息提醒」里关了
    if (act && act.name !== 'idle') return;    // 正在表演，别打断
    const name = nextShow();
    playMotion(name, { onEnd: () => { if (!act) playMotion('idle'); } });
  }

  /* ================= 拖动 / 点击 =================
     窗口移动只由 main.py 的原生轮询负责（GetAsyncKeyState 全局可靠）。
     以前这里也调 api.nudge()，两边同时移动 → 窗口位移翻倍，
     表现就是「一打开应用鼠标就乱跑、拖着拖着鲸鱼脱离光标」。
     所以 JS 侧只留下「点一下 vs 拖了一下」的判定，不再碰窗口坐标。 */
  function bindPetDrag() {
    const area = $('petArea');
    let dragging = false, moved = 0, lastX = 0, lastY = 0;
    let holdTimer = 0, holdFired = false, lifted = false;

    area.addEventListener('mousedown', e => {
      if (e.button !== 0) return;
      // 菜单是 petArea 的子元素，点菜单会一路冒泡上来被当成「摸宠物」，
      // 表现就是「换个衣服它还在那儿做动作」。所有浮层按钮一律不参与拖动/点击判定。
      if (e.target.closest('#miniClock, #deskTools, #bubble')) return;
      dragging = true; moved = 0; holdFired = false; lifted = false;
      lastX = e.screenX; lastY = e.screenY;
      // 长按 700ms 不动 = 摸头陪伴（跟 electron-live2d 的做法一致）
      clearTimeout(holdTimer);
      holdTimer = setTimeout(() => {
        if (!dragging || moved >= 6) return;
        holdFired = true;
        playMotion('bubble', { onEnd: backToIdle });
        setExp('闭眼口水', 3200);
        showBubble(pick(['……就这样待一会儿吧', '好暖和', '别动，让我靠一下']), 2600);
        bumpAffinity(1, 'hold');
      }, 700);
    });

    window.addEventListener('mousemove', e => {
      if (!dragging) return;
      const dx = e.screenX - lastX, dy = e.screenY - lastY;
      if (!dx && !dy) return;
      lastX = e.screenX; lastY = e.screenY;
      moved += Math.abs(dx) + Math.abs(dy);
      if (moved >= 6) clearTimeout(holdTimer);
      // 一旦被提起来（位移过阈）给一个「悬空」反应：惊讶 + 台词，全程保持满帧
      if (moved >= 6 && !lifted) {
        lifted = true;
        markDirect();
        playMotion('surprise', { onEnd: backToIdle });
        setExp('感叹号', 1400);
        showBubble(pick(['哇！要带我去哪？', '放我下来啦~', '晕…别晃']), 1600);
      }
    });

    window.addEventListener('mouseup', e => {
      if (!dragging) return;
      dragging = false;
      clearTimeout(holdTimer);
      if (holdFired) return;                    // 长按已经给过反应，不再算点击
      if (moved < 6) onPetClick(e);
      else if (model) {
        // 放下了：落地回弹（头/身先沉再弹），比原来的自拍更贴「被放下」
        playMotion('land', { onEnd: backToIdle });
        setExp('晕晕', 1800);
        if (Math.random() < 0.6) showBubble('唔…落地了', 1800);
      }
    });

    // 触摸：同样不自己移窗口
    let tStart = null;
    area.addEventListener('touchstart', e => {
      if (e.target.closest('#miniClock, #deskTools, #bubble')) return;
      const t = e.touches[0]; tStart = { x: t.screenX, y: t.screenY, m: 0 };
    }, { passive: true });
    area.addEventListener('touchmove', e => {
      if (!tStart) return;
      const t = e.touches[0];
      tStart.m += Math.abs(t.screenX - tStart.x) + Math.abs(t.screenY - tStart.y);
      tStart.x = t.screenX; tStart.y = t.screenY;
    }, { passive: true });
    area.addEventListener('touchend', () => {
      if (tStart && tStart.m < 6) onPetClick(null);
      tStart = null;
    });
  }

  /* WebView2 在透明窗口里其实能收到真实鼠标消息；原生轮询的 __tap 只是兜底。
     两边都触发会让「点日期→选中又取消」「勾选→立刻反选」。
     记录真实输入的时间戳，兜底注入时撞上就跳过。 */
  let lastRealInput = 0;
  // 只有浏览器自己产生的事件 isTrusted=true；__tap 里 dispatchEvent 造的是 false。
  // 用捕获阶段记时间，真实点击一定早于 40ms 后的原生轮询注入。
  ['pointerdown', 'mousedown', 'touchstart', 'dblclick'].forEach(type => {
    document.addEventListener(type, e => {
      if (e.isTrusted) lastRealInput = performance.now();
    }, true);
  });
  const nativeDup = () => (performance.now() - lastRealInput < 400);

  /* ---- 给原生层用的互动接口 ----
     透明窗口（colorkey 分层窗口）里 WebView2 收不到鼠标，
     所以点击/拖动都由 main.py 轮询光标后调这些函数。 */
  window.__tap = function (cssX, cssY) {
    // 真实鼠标消息已经到过页面就别再注入一次（否则按钮点两下、日期选完又取消）
    if (nativeDup()) return 'dup';
    try {
      const el = document.elementFromPoint(cssX, cssY);
      if (!el) return 'none';
      // dispatchEvent 造的 MouseEvent 不会触发浏览器默认的「点输入框获得焦点」，
      // 所以兜底注入时手动 focus，否则日历里那天的待办框点不出光标。
      if (el.matches && el.matches('input,textarea')) el.focus();
      ['mousedown', 'mouseup', 'click'].forEach(type => {
        el.dispatchEvent(new MouseEvent(type, {
          bubbles: true, cancelable: true, view: window,
          clientX: cssX, clientY: cssY, button: 0
        }));
      });
      return (el.id || el.className || el.tagName || '?') + '';
    } catch (e) { return 'err'; }
  };

  window.__petTap = function (cssY) {
    if (nativeDup()) return 'dup';
    payAttention(cssY);
    return 'ok';
  };

  window.__toggleFold = function () {
    if (nativeDup()) return 'dup';
    toggleCollapse();
    return 'ok';
  };

  window.__zoom = function (dir) {    const cur = DB.zoom || 1;
    const next = Math.min(1.9, Math.max(0.6, cur * (dir > 0 ? 1.1 : 0.909)));
    DB.zoom = Math.round(next * 100) / 100;
    saveDB();
    fitPet();
    showBubble('大小 ' + Math.round(DB.zoom * 100) + '%', 900);
    const a0 = api();
    if (a0 && a0.log) a0.log('zoom ' + DB.zoom);
    return DB.zoom;
  };
  // 测试用：直接设缩放 / 读角色头顶位置（菜单避让验证）
  window.__setZoom = function (z) { DB.zoom = Math.round(Math.min(1.9, Math.max(0.6, z)) * 100) / 100; fitPet(); return DB.zoom; };
  window.__zoomNow = function () { return DB.zoom || 1; };
  window.__petTop = function () { return petTopY; };

  /* ◎ 按钮的外观跟置顶状态一致：实心=置顶中，空心=未置顶 */
  function applyPinUI() {
    const b = $('btnPin');
    if (!b) return;
    b.classList.toggle('off', !DB.pin);
    b.title = DB.pin ? '取消置顶' : '窗口置顶';
    b.textContent = DB.pin ? '◎' : '○';
  }

  /* 自检：把日历当前状态写进日志，方便原生层验证 */
  window.__calState = function () {
    const info = hasLunar() && selectedDate ? lunarInfo(selectedDate) : null;
    const a = api();
    if (a && a.log) a.log('cal sel=' + selectedDate + ' lunar=' + (info ? info.text : '-')
      + ' todos=' + DB.todos.length + ' dayTodos=' + DB.todos.filter(t => t.date === selectedDate).length);
    return { sel: selectedDate, lunar: info ? info.text : '', todos: DB.todos.length };
  };

  /* Python 侧发现窗口尺寸和页面形态不一致时，用它强制对齐 */
  window.__forceMode = function (wantCollapsed) {
    if (!!wantCollapsed === !!collapsed) return false;
    collapsed = !!wantCollapsed;
    DB.collapsed = collapsed; saveDB();
    applyCollapse();
    return true;
  };

  /* 托盘里切换置顶后，把 ◎ 按钮的状态同步回来 */
  window.__setPinUI = function (on) {
    DB.pin = !!on;
    saveDB();
    applyPinUI();
    return DB.pin;
  };

  /* 滚轮缩放角色（0.6 ~ 1.9 倍），记在 localStorage 里。
     注意：菜单是 petArea 的子元素，滚轮会冒泡到这儿。以前无条件 preventDefault，
     导致在皮肤/动作菜单里滚轮既不能滚列表、也不能缩放——什么都滚不动。
     现在菜单内交给原生滚动，只有滚到顶/底才轮到缩放。 */
  function bindZoom() {
    const area = $('petArea');

    // 菜单内部的滚轮：自己处理，滚到边界才交出去
    area.addEventListener('wheel', e => {
      // 浮层内滚动：先给菜单处理
      const inMenu = e.target.closest('.view, #panel');
      if (inMenu) {
        const max = inMenu.scrollHeight - inMenu.clientHeight;
        if (max > 1) {
          const atTop = inMenu.scrollTop <= 0;
          const atBottom = inMenu.scrollTop >= max - 1;
          if (!((e.deltaY < 0 && atTop) || (e.deltaY > 0 && atBottom))) {
            inMenu.scrollTop += e.deltaY;
            e.preventDefault();
            e.stopPropagation();
            return;
          }
        }
      }
      e.preventDefault();
      const cur = DB.zoom || 1;
      const next = Math.min(1.9, Math.max(0.6, cur * (e.deltaY < 0 ? 1.08 : 0.926)));
      if (Math.abs(next - cur) < 0.001) return;
      DB.zoom = Math.round(next * 100) / 100;
      saveDB();
      fitPet();
      const api0 = api();
      if (api0 && api0.log) api0.log('zoom ' + DB.zoom + ' scale=' + (model ? model.scale.x.toFixed(4) : '-'));
      showBubble('大小 ' + Math.round(DB.zoom * 100) + '%', 800);
    }, { passive: false });
  }

  const TALKS = [
    '今天也要好好休息哦',
    '要不要喝口水？',
    '有事情就写进待办吧',
    '我一直在这儿',
    '记得抬头看看远处',
    '困了就眯一会儿'
  ];
  /* ================= 好感度 =================
     参考 DesktopFriends / BANDORI-PET 的做法：点按、完成待办、打卡都涨好感，
     久不互动会掉。每天有上限，避免狂点刷满；数据存 DB.aff，
     联动效果：好感越高，待机台词越黏人，点击反应更亲昵。 */
  const AFF_LEVELS = [
    { min: 0,  name: '初识',   tip: '还在互相打量' },
    { min: 20, name: '眼熟',   tip: '会主动看你了' },
    { min: 40, name: '亲近',   tip: '愿意凑过来' },
    { min: 60, name: '要好',   tip: '会撒娇了' },
    { min: 80, name: '离不开', tip: '一离开就叫' }
  ];
  const AFF_DAY_CAP = 14;      // 每天最多涨 14，防狂点

  function affVal() {
    const v = (DB.aff && typeof DB.aff.v === 'number') ? DB.aff.v : 0;
    return Math.max(0, Math.min(100, v));
  }
  function affLevel() {
    const v = affVal();
    let lv = AFF_LEVELS[0];
    for (const l of AFF_LEVELS) if (v >= l.min) lv = l;
    return lv;
  }
  // 每天首次互动时重置当日上限；跨天且没互动就掉好感
  function affTick() {
    DB.aff = DB.aff || {};
    const today = todayKey();
    if (DB.aff.day !== today) {
      DB.aff.day = today;
      DB.aff.gain = 0;
      const last = DB.aff.lastDay;
      if (last && last !== today) {
        const days = Math.max(1, Math.round((new Date(today) - new Date(last)) / 86400000));
        if (days >= 2) DB.aff.v = Math.max(0, affVal() - Math.min(12, (days - 1) * 3));
      }
    }
  }
  function bumpAffinity(n, why) {
    if (!n) return;
    affTick();
    DB.aff = DB.aff || {};
    const used = DB.aff.gain || 0;
    if (used >= AFF_DAY_CAP) { DB.aff.lastDay = todayKey(); saveDB(); renderBond(); return; }
    const add = Math.min(n, AFF_DAY_CAP - used);
    const before = affVal();
    DB.aff.v = Math.min(100, before + add);
    DB.aff.gain = used + add;
    DB.aff.lastDay = todayKey();
    saveDB();
    renderBond();
    // 升级时给个反馈
    const lvBefore = AFF_LEVELS.filter(l => before >= l.min).pop();
    const lvAfter = affLevel();
    if (lvBefore && lvAfter && lvBefore.name !== lvAfter.name) {
      showBubble('关系变成「' + lvAfter.name + '」啦', 2200);
      setExp('开心兴奋', 3000);
    }
  }

  function renderBond() {
    const fill = $('bondFill'), lab = $('bondLv'), tip = $('bondTip');
    if (!fill) return;
    const v = affVal();
    fill.style.width = v + '%';
    if (lab) lab.textContent = affLevel().name;
    if (tip) tip.textContent = affLevel().tip;
    const heart = $('bondHeart');
    if (heart) {
      heart.classList.toggle('warm', v >= 40);
      heart.classList.toggle('hot', v >= 70);
    }
  }

  /* ================= 点击互动 =================
     以前这里写死了：上半身 playMotion('selfie') 但紧接着被 petReact('tap') 的随机动作
     覆盖掉（等于没播），下半身直接 playMotion('aidale') —— 而 aidale 就是那把
     「锤子敲头」。点身体又多半点在下面的裙子上，所以永远是挨锤子。
     现在改成按部位各自一个反应池，用装袋队列抽（一轮不重样），锤子只留在
     待机彩蛋里。另外支持双击、三连戳、长按，跟主流桌宠的分层交互靠拢。 */
  const TAP_POOL = {
    head: [
      { act: 'selfie', exp: '开心兴奋', say: ['嘿嘿…', '诶嘿！', '头、头发要乱啦', '再摸一下嘛'] },
      { act: 'nod', exp: '开心兴奋', say: ['嗯！', '在听你说呢', '舒服…'] },
      { act: 'tilt', exp: '问号', say: ['嗯？', '摸这里会痒欸'] },
      { act: 'selfieQuick', exp: '星星眼', say: ['眼睛亮晶晶的', '哇——', '你在看我吗'] },
      { act: 'bubble', exp: '调皮', say: ['咕噜咕噜…', '泡泡最好玩了', '噗'] },
      { act: 'openLid', exp: '脸红', say: ['要不要喝一口？', '这个超好喝的', '给你留了半瓶'] },
      // 好感 >= 40（亲近）以后才会抽到：更黏人的反应
      { min: 40, act: 'selfie', exp: '爱心眼', say: ['最喜欢你摸头了', '再摸摸嘛…', '手好暖'] },
      // 好感 >= 60（要好）：撒娇档
      { min: 60, act: 'bubble', exp: '心跳', say: ['再摸一下下就好', '今天格外想黏着你', '不准走哦'] }
    ],
    body: [
      { act: 'ketchup', exp: '脸红', say: ['唔…', '痒痒的', '你在干嘛呀', '别戳我啦'] },
      { act: 'openLid', exp: '问号', say: ['嗯？', '怎么啦', '有事就说嘛'] },
      { act: 'selfie', exp: '生气', say: ['别闹啦', '再戳我要生气了', '哼！'] },
      { act: 'bubble', exp: '吐舌', say: ['略略略', '才不理你', '哼'] },
      { act: 'selfieQuick', exp: '心跳', say: ['突然靠这么近…', '有、有点不好意思'] },
      { min: 40, act: 'ketchup', exp: '脸红', say: ['别、别乱摸…', '这里不行啦', '你你你别碰腰'] },
      { min: 60, act: 'selfieQuick', exp: '爱心眼', say: ['…只准碰一下', '真是拿你没办法'] }
    ],
    cheek: [
      { act: 'tilt', exp: '脸红', say: ['捏、捏脸干嘛啦', '脸颊会红的…', '唔…软软的'] },
      { act: 'selfieQuick', exp: '脸红', say: ['别捏啦…', '好痒…', '脸要被捏圆了'] },
      { min: 40, act: 'tilt', exp: '爱心眼', say: ['只准捏一下下', '哼…拿你没办法'] }
    ]
  };
  // 每个部位一个装袋队列，档位（好感等级）变了就重新洗牌
  const tapBag = { head: { lv: '', list: [] }, body: { lv: '', list: [] }, cheek: { lv: '', list: [] } };
  let tapLastAt = 0, tapStreak = 0, tapStreakTimer = 0;
  let lastTapAct = '';
  let lastAffAt = 0;             // 上次因点击加分的时间（点击冷却，防狂点刷好感）

  function drawTap(part) {
    const bag = tapBag[part];
    const lvKey = affLevel().name;
    if (bag.lv !== lvKey || !bag.list.length) {
      bag.lv = lvKey;
      bag.list = TAP_POOL[part].filter(it => (it.min || 0) <= affVal());
      for (let i = bag.list.length - 1; i > 0; i--) {   // 洗牌
        const j = (Math.random() * (i + 1)) | 0;
        const t = bag.list[i]; bag.list[i] = bag.list[j]; bag.list[j] = t;
      }
    }
    return bag.list.pop() || TAP_POOL[part][0];
  }

  function onPetClick(e) {
    const a0 = api();
    if (a0 && a0.log) a0.log('pet-click y=' + (e && e.clientY));
    payAttention(e && e.clientY, e && e.clientX);
  }

  /* 播一个点击反应：动作 + 表情 + 台词，并给好感度加分 */
  function playReact(item, ms) {
    if (!item) return;
    lastTapAct = item.act;
    playMotion(item.act, { onEnd: backToIdle });
    setExp(item.exp, ms || 2600);
    if (item.say && item.say.length) showBubble(pick(item.say), 2100);
    addTapAff(1);
  }

  /* 点击加好感带 900ms 冷却：日上限已有，但快速连点会瞬间打满，
     加上冷却才像「摸一下有回应」，而不是刷数字。
     加分成功时在角色附近飘一个 +N ♥，让玩家看得见反馈。 */
  let lastTapY = 0;
  function addTapAff(n) {
    const now = performance.now();
    if (now - lastAffAt < 900) return;
    lastAffAt = now;
    bumpAffinity(n);
    floatAff(n);
  }

  function floatAff(n) {
    const area = $('petArea');
    if (!area) return;
    const r = area.getBoundingClientRect();
    const el = document.createElement('div');
    el.className = 'affFloat';
    el.textContent = '+' + n + ' ♥';
    el.style.left = Math.round(r.left + r.width * 0.5 + (Math.random() * 30 - 15)) + 'px';
    el.style.top = Math.round((lastTapY || r.top + r.height * 0.35) - 6) + 'px';
    document.body.appendChild(el);
    setTimeout(() => { try { el.remove(); } catch (e) {} }, 900);
  }

  /* 投喂：复用「手持」里的巴菲/蛋包饭贴图 + 咀嚼曲线；好感 +2、每日上限 2 次。
     临时食物只改内存不落盘（applySkin(false)），咀嚼结束 / 被其它动作打断 /
     重复投喂时恢复原手持，避免崩溃或切换后角色永久拿着食物。 */
  // 用 var 提升：saveDB 在启动早期就会跑，不能踩 let 的 TDZ
  var feedActive = false, feedPrev, feedFood;
  function restoreFeed() {
    if (!feedActive) return;
    // 若玩家中途自己换过手持，就不覆盖他的新选择
    if (DB.wear.hand === feedFood) DB.wear.hand = feedPrev;
    feedActive = false;
    applySkin(true);
  }
  function feedPet() {
    if (!model) return;
    restoreFeed();
    const today = new Date().toISOString().slice(0, 10);
    if (DB.feedDay !== today) { DB.feedDay = today; DB.feedCount = 0; }
    const food = Math.random() < 0.5 ? '巴菲' : '蛋包饭';
    feedPrev = DB.wear.hand; feedFood = food; feedActive = true;
    DB.wear.hand = food;
    applySkin(false);   // 不落盘：崩溃/退出不会把食物写进存档
    markDirect();
    playMotion('chew', { onEnd: () => { restoreFeed(); backToIdle(); } });
    setExp('开心兴奋', 2600);
    if (DB.feedCount < 2) {
      DB.feedCount++; bumpAffinity(2, 'feed'); floatAff(2); saveDB();
      showBubble(pick(['好吃！谢谢~', '唔姆唔姆…幸福', '还想吃…']), 2200);
    } else {
      showBubble(pick(['今天吃够啦~', '肚子圆了，明天再喂嘛', '呜…吃不下了']), 2200);
    }
  }
  window.__feed = feedPet;
  window.__wearHand = () => DB.wear.hand;   // 测试用：当前手持
  window.__setTheme = n => { DB.theme = n; applyTheme(); };   // 测试/缩略图用

  /* 点角色：上半身算摸头，下半身算戳戳；连点两下是兴奋，三下以上嫌烦 */
  function payAttention(clickY, clickX) {
    if (!model) return;
    const area = $('petArea');
    const r = area.getBoundingClientRect();
    // clickY 可能是 NaN（原生注入失败/坐标为 0），兜底按身体中部算
    const ok = typeof clickY === 'number' && isFinite(clickY);
    const rel = (ok ? (clickY - r.top) : r.height * 0.5) / Math.max(1, r.height);
    const part = rel < 0.45 ? 'head' : 'body';
    if (ok) lastTapY = clickY;

    // 连点计数（600ms 内累计）
    const now = performance.now();
    tapStreak = (now - tapLastAt < 600) ? tapStreak + 1 : 1;
    tapLastAt = now;
    clearTimeout(tapStreakTimer);
    tapStreakTimer = setTimeout(() => { tapStreak = 0; }, 700);

    if (tapStreak >= 4) {
      // 连戳太多：晕了
      setExp('晕晕', 2600);
      showBubble(pick(['别、别戳啦…', '好晕…', '再戳我要生气了哦']), 2000);
      return;
    }
    if (tapStreak === 3) {
      // 三连摸头：蹭蹭（好感越高越黏）
      playMotion('selfieQuick', { onEnd: backToIdle });
      setExp(affVal() >= 40 ? '爱心眼' : '脸红', 3000);
      showBubble(pick(affVal() >= 40
        ? ['再摸一会儿嘛…', '唔…舒服', '就这样待着']
        : ['头要晕了啦', '三次够了吧', '你手劲好大']), 2100);
      // 连击是「事件型」奖励，不适用单点冷却（否则一定被 900ms 吞掉）
      bumpAffinity(2);
      return;
    }
    if (tapStreak === 2) {
      // 双击：兴奋
      playMotion(Math.random() < 0.5 ? 'selfie' : 'selfieQuick', { onEnd: backToIdle });
      setExp('爱心眼', 3000);
      showBubble(pick(['哇！', '你在逗我玩吗', '再来一次！']), 1900);
      bumpAffinity(2);
      return;
    }

    // 捏脸：脸颊一带（垂直 30%~50% 且水平居中）单独算 cheek，脸红 + 歪头，
    // 只在单点时生效（连点仍走上面的兴奋/嫌烦分支）
    const okx = typeof clickX === 'number' && isFinite(clickX);
    const relx = okx ? (clickX - r.left) / Math.max(1, r.width) : 0.5;
    if (tapStreak === 1 && rel >= 0.30 && rel < 0.50 && Math.abs(relx - 0.5) < 0.20) {
      playReact(drawTap('cheek'), 2400);
      return;
    }

    const item = drawTap(part);
    playReact(item, part === 'head' ? 2800 : 2400);
  }

  function pick(arr) {
    return arr[(Math.random() * arr.length) | 0];
  }

  /* ================= 专注（番茄钟） =================
     参考 DesktopFriends 的「专注 25 分钟」：专注期间不播待机小动作，
     结束提醒休息；完成的轮次记进 DB.focus，周报按天聚合。 */
  const FX_CIRC = 2 * Math.PI * 52;      // 与 CSS 里 r=52 对应
  let fxCfg = { work: 25, brk: 5 };
  let fx = { running: false, left: 25 * 60, total: 25 * 60, mode: 'work', endsAt: 0 };
  let fxTimer = 0;

  function fxSetMode(mode, mins) {
    if (fx.running) { fx.running = false; clearInterval(fxTimer); fxTimer = 0; }
    fx.mode = mode;
    fx.total = Math.round(mins * 60);
    fx.left = fx.total;
    fx.endsAt = 0;
    fx.running = false;
    document.querySelectorAll('.fxLen').forEach(b => {
      const active = Number(b.dataset.min) === mins && (mode === 'break') === (mins === 5);
      b.classList.toggle('on', active);
      b.setAttribute('aria-pressed', String(active));
    });
  }
  function fxRender() {
    const tEl = $('fxTime'), ph = $('fxPhase'), bar = $('fxBar');
    const wrap = $('fxWrap'), main = $('fxMain');
    if (!tEl) return;
    const m = Math.floor(fx.left / 60), s = fx.left % 60;
    tEl.textContent = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
    if (ph) {
      ph.textContent = fx.mode === 'break'
        ? (fx.running ? '休息中' : (fx.left === fx.total ? '休息待命' : '休息已暂停'))
        : (fx.running ? '专注中' : (fx.left === fx.total ? '准备开始' : '已暂停'));
    }
    if (bar) {
      const p = fx.total > 0 ? Math.max(0, Math.min(1, 1 - fx.left / fx.total)) : 0;
      bar.style.strokeDashoffset = (FX_CIRC * (1 - p)).toFixed(1);
    }
    if (wrap) {
      wrap.classList.toggle('on', fx.running && fx.mode !== 'break');
      wrap.classList.toggle('break', fx.mode === 'break');
    }
    document.querySelectorAll('.fxLen').forEach(b => {
      b.disabled = fx.running;
      b.title = fx.running ? '先暂停，再更换时长' : '';
    });
    if (main) {
      main.textContent = fx.running ? '暂停'
        : (fx.left === fx.total ? (fx.mode === 'break' ? '开始休息' : '开始专注') : '继续');
      main.classList.toggle('run', fx.running);
    }
    renderFxFloat();
    renderFocusStats();
  }

  // 角色右上角的小倒计时：收起面板、切到聊天页也一直在
  function renderFxFloat() {
    const el = $('fxFloat');
    if (!el) return;
    // 展开状态就站在专注页时，大圆环已经写着时间了，小胶囊不用重复
    const on = document.querySelector('.view.on');
    const onFocus = on && on.dataset.view === 'focus';
    const collapsedNow = document.body.classList.contains('collapsed');
    const show = !!fx.running && (collapsedNow || !onFocus);
    el.hidden = !show;
    document.body.classList.toggle('fxrun', show);
    if (!show) return;
    const m = Math.floor(fx.left / 60), s = fx.left % 60;
    const t = $('fxFloatTime'), l = $('fxFloatLabel');
    if (t) t.textContent = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
    if (l) l.textContent = fx.mode === 'break' ? '休息' : '专注';
    el.classList.toggle('brk', fx.mode === 'break');
  }

  // 以「结束时刻」为准算剩余：WebView 被挂起/计时器被节流也不会越走越偏
  function fxRemain() {
    if (!fx.running || !fx.endsAt) return fx.left;
    return Math.max(0, Math.ceil((fx.endsAt - Date.now()) / 1000));
  }
  function fxResync() {
    if (!fx.running) return;
    const prev = fx.left;
    const left = fxRemain();
    if (left <= 0) { fx.left = 0; fxFinish(); return; }
    fx.left = left;
    fxWarn(prev, left);        // 电脑睡眠/计时器被节流后跳过了阈值，也要补一次提醒
    if (left !== prev) fxRender();
  }
  // 5 分钟 / 1 分钟各提醒一次，别刷屏；声音也是轻的，不打断思路
  // 一觉睡过头同时跨两个阈值时，只按更急的那个提醒，别两条声音叠在一起
  function fxWarn(prev, left) {
    if (prev > 60 && left <= 60) {
      showBubble('最后一分钟，收个尾', 2600);
      fxChime('warn1');
    } else if (prev > 300 && left <= 300) {
      showBubble('还剩 5 分钟，稳住', 2600);
      fxChime('warn5');
    }
  }
  function fxTick() {
    if (!fx.running) return;
    const prev = fx.left;
    const left = fxRemain();
    fx.left = left;
    if (left <= 0) { fxFinish(); return; }
    fxWarn(prev, left);
    fxRender();
  }
  function fxStartStop() {
    if (fx.running) {
      fxResync();                 // 先按真实时间对一次，暂停后数字才准
      if (!fx.running) return;
      fx.running = false;
      fx.endsAt = 0;
      clearInterval(fxTimer); fxTimer = 0;
      fxRender();
      showBubble('先歇一下，随时继续', 1500);
      return;
    }
    fx.running = true;
    fx.endsAt = Date.now() + fx.left * 1000;
    if (!fxTimer) fxTimer = setInterval(fxTick, 500);
    fxRender();
    showBubble(fx.mode === 'break' ? '好好休息一下' : '我安静陪着你，加油', 2000);
    setExp('闭眼口水', 2600);
  }

  // 提示音默认开；关掉后连系统通知都不响（通知本身仍然弹）
  function fxSoundOn() { return DB.fxSound !== false; }
  function fxChime(kind) {
    if (!fxSoundOn()) return false;
    const a = api();
    if (!a || !a.sound) return false;
    try { a.sound(kind); return true; } catch (e) { return false; }
  }

  // 完成撒花：一小把彩色纸屑从角色头顶落下来
  function fxCelebrate() {
    const area = $('petArea');
    if (!area) return;
    const old = $('fxConfetti');
    if (old) old.remove();
    const box = document.createElement('div');
    box.id = 'fxConfetti';
    const colors = ['#F2A7B8', '#6BB5CE', '#F6D27A', '#9BC7A8', '#B7A6E0'];
    for (let i = 0; i < 18; i++) {
      const p = document.createElement('i');
      p.style.left = (8 + Math.random() * 84) + '%';
      p.style.background = colors[i % colors.length];
      p.style.animationDelay = (Math.random() * 0.35).toFixed(2) + 's';
      p.style.animationDuration = (1.5 + Math.random() * 0.7).toFixed(2) + 's';
      p.style.transform = 'rotate(' + (Math.random() * 90) + 'deg)';
      box.appendChild(p);
    }
    area.appendChild(box);
    setTimeout(() => box.remove(), 2600);
  }

  function fxFinish() {
    fx.running = false;
    fx.endsAt = 0;
    clearInterval(fxTimer); fxTimer = 0;
    const wasWork = fx.mode === 'work';
    const mins = Math.round(fx.total / 60);
    if (wasWork) {
      recordFocus(mins);
      bumpAffinity(3, 'focus');
      petReact('done');
      setExp('开心兴奋', 5000);
      fxCelebrate();
      fxChime('focus');
      const label = mins >= 1 ? '专注 ' + mins + ' 分钟完成！起来动动吧'
        : '这一小轮完成，起来动动吧';
      showBubble(label, 6000);
      sysNotify('专注完成 🎉', mins >= 1 ? '这一轮 ' + mins + ' 分钟，起来动动'
        : '起来动动，别一直坐着');
      moodApply({ joy: 8, trust: 1 });
    } else {
      setExp('星星眼', 3000);
      showBubble('休息结束，继续？', 3000);
      fxChime('break');
      sysNotify('休息结束', '准备好了就再来一轮');
    }
    fxSetMode(wasWork ? 'break' : 'work', wasWork ? fxCfg.brk : fxCfg.work);
    fxRender();
    renderWeekly();
  }
  function recordFocus(mins) {
    DB.focus = DB.focus || [];
    DB.focus.push({ d: todayKey(), min: mins, at: Date.now() });
    const cut = new Date(Date.now() - 90 * 86400000);
    DB.focus = DB.focus.filter(x => new Date(x.d) >= cut);
    saveDB();
  }
  function focusMinsOn(ds) {
    return (DB.focus || []).filter(x => x.d === ds).reduce((a, x) => a + (x.min || 0), 0);
  }
  function focusRoundsOn(ds) {
    return (DB.focus || []).filter(x => x.d === ds).length;
  }
  function weekStart() {
    const now = new Date();
    const wd = (now.getDay() + 6) % 7;          // 0 = 周一
    const d = new Date(now); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - wd);
    return d;
  }
  function renderFocusStats() {
    const today = todayKey();
    let wsum = 0;
    const mon = weekStart();
    for (let i = 0; i < 7; i++) {
      const d = new Date(mon); d.setDate(mon.getDate() + i);
      wsum += focusMinsOn(ymd(d));
    }
    const box = $('fxRecall'), input = $('fxRecallText');
    const rounds = DB.focus || [];
    const last = rounds[rounds.length - 1];
    box.hidden = !(last && last.at);
    if (!box.hidden && input.dataset.round !== String(last.at)) {
      input.dataset.round = String(last.at);
      input.value = last.recall || '';
      $('fxRecallLabel').textContent = last.d + ' · ' + last.min + ' 分钟，你学会了什么？';
      const history = $('fxRecallHistory');
      history.textContent = '';
      rounds.slice(0, -1).filter(r => r.recall).slice(-7).reverse().forEach(r => {
        const line = document.createElement('li');
        line.textContent = r.d + ' · ' + r.min + ' 分钟 · ' + r.recall;
        history.appendChild(line);
      });
      history.hidden = !history.childElementCount;
    }
    const a = $('fxToday'), b = $('fxTodayMin'), c = $('fxWeek');
    if (a) a.textContent = focusRoundsOn(today);
    if (b) b.textContent = focusMinsOn(today);
    if (c) c.textContent = wsum;
  }
  function bindFocus() {
    const input = $('fxRecallText');
    input.addEventListener('change', () => {
      const round = (DB.focus || []).find(r => String(r.at) === input.dataset.round);
      if (round) { round.recall = input.value.trim(); saveDB(); }
    });
    input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) input.blur(); });
    const main = $('fxMain'), reset = $('fxReset');
    if (main) main.addEventListener('click', fxStartStop);
    if (reset) reset.addEventListener('click', () => {
      fx.running = false; clearInterval(fxTimer); fxTimer = 0;
      fxSetMode('work', fxCfg.work);
      fxRender();
      showBubble('重置了，从头来', 1400);
    });
    document.querySelectorAll('.fxLen').forEach(b => {
      b.addEventListener('click', () => {
        const min = +b.dataset.min || 25;
        if (min === 5) { fxCfg.brk = 5; fxSetMode('break', 5); }
        else { fxCfg.work = min; fxSetMode('work', min); }
        fxRender();
      });
    });
    fxSetMode('work', fxCfg.work);
    fxRender();
    // 收起面板 / 切窗口回来时对一次表，避免被节流的计时器把倒计时拖偏
    document.addEventListener('visibilitychange', fxResync);
    window.addEventListener('focus', fxResync);
    const float = $('fxFloat');
    if (float) float.addEventListener('click', () => {
      toggleCollapse(false);
      goView('focus');
      setTimeout(refreshHitRects, 120);
    });
    const snd = $('fxSound');
    if (snd) {
      snd.checked = fxSoundOn();
      snd.addEventListener('change', () => {
        DB.fxSound = !!snd.checked;
        saveDB();
        if (snd.checked) fxChime('focus');   // 打开时先让人听一声
      });
    }
  }

  /* ================= 课程表 ================= */
  const WD_NAMES = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  function getCourses() {
    DB.courses = DB.courses || [];
    return DB.courses;
  }
  function courseTodayIndex() { return (new Date().getDay() + 6) % 7 + 1; }   // 1..7
  function hm2min(hm) {
    const p = String(hm || '00:00').split(':');
    return (+p[0] || 0) * 60 + (+p[1] || 0);
  }
  /* 第几周：DB.week1 是用户导入时填的「第 1 周周一」 */
  function currentWeek() {
    if (!DB.week1) return null;
    const a = new Date(DB.week1 + 'T00:00:00'), b = new Date();
    if (isNaN(a.getTime())) return null;
    b.setHours(0, 0, 0, 0);
    const n = Math.floor((b - a) / 86400000 / 7) + 1;
    return (n >= 1 && n <= 30) ? n : null;
  }
  function courseActive(c, week) {
    if (!week || !c.weeks || !c.weeks.length) return true;
    return c.weeks.indexOf(week) >= 0;
  }
  /* 课程表看哪一周：DB.csView 0=跟着本周走，N=固定看第 N 周，-1=全部。
     没设「第 1 周周一」时算不出周次，只能退回全部。 */
  function csViewWeek() {
    const cur = currentWeek();
    const want = (typeof DB.csView === 'number') ? DB.csView : 0;
    if (want === -1) return { all: true, week: cur || 1, cur };
    if (want > 0) return { all: false, week: Math.max(1, Math.min(30, want)), cur };
    if (!cur) return { all: true, week: 1, cur: null };
    return { all: false, week: cur, cur };
  }
  function csSetView(v) {
    DB.csView = v;
    saveDB();
    renderCourse();
  }
  /* 时间怎么显示：默认钟点（武大作息换算好的），也可以切回节次。
     没有可信钟点（其它课程 / 作息表没覆盖）就显示「待定」，不编造。 */
  function csPeriodMode() { return DB.csClock === 'period'; }
  function csTimeLabel(c) {
    if (csPeriodMode()) {
      const p = String(c.periodText || '').replace(/^第\s*/, '').replace(/\s*节$/, '');
      return p || c.start || '待定';
    }
    if (c.tba || !c.start) return '待定';
    return c.start;
  }
  function csStartMin(c) { return (c.tba || !c.start) ? 99999 : hm2min(c.start); }
  /* 下一节：从「现在」往后数 7 天，取最近的一门有钟点的课。
     周次没设就按第 1 周算（所有课都算在内），不编造确切周次。 */
  function nextCourseInfo(courses) {
    const week = currentWeek();
    const now = new Date(), nowMin = now.getHours() * 60 + now.getMinutes();
    const today = courseTodayIndex();
    const list = (courses || []).filter(c => !c.tba && c.start && courseActive(c, week));
    for (let off = 0; off < 7; off++) {
      const day = ((today - 1 + off) % 7) + 1;
      const cand = list.filter(c => c.day === day && (off > 0 || hm2min(c.start) > nowMin))
        .sort((a, b) => hm2min(a.start) - hm2min(b.start));
      if (cand.length) return { c: cand[0], off: off, day: day };
    }
    return null;
  }
  function nextCourseText(courses) {
    const nx = nextCourseInfo(courses);
    if (!nx) return '';
    const when = nx.off === 0 ? '今天' : (nx.off === 1 ? '明天' : WD_NAMES[nx.day - 1]);
    return when + ' ' + nx.c.start + ' ' + nx.c.name + (nx.c.place ? ' · ' + nx.c.place : '');
  }

  function renderCourse() {
    const list = $('csList');
    if (!list) return;
    const cur = currentWeek();
    const view = csViewWeek();
    const inCurWeek = view.all || cur === view.week;   // 这一屏是不是「本周」
    /* 周次条 */
    const lab = $('csWLab'), allBtn = $('csWAll'), hint = $('csWHint');
    if (lab) {
      lab.textContent = view.all ? '全部课程' : ('第 ' + view.week + ' 周');
      lab.classList.toggle('now', !view.all && cur === view.week);
    }
    if (allBtn) {
      // 没设周次时左边按钮改成「设周次」，点了直接去导入面板，别让人对着「本周」点不动
      allBtn.textContent = !cur ? '设周次' : (view.all ? '本周' : '全部');
      allBtn.dataset.act = cur ? '' : 'setweek';
    }
    if (hint) {
      hint.textContent = !cur ? '先设一下第 1 周周一' : (inCurWeek ? '' : '本周是第 ' + cur + ' 周');
    }
    const rowsAll = getCourses();
    const all = (view.all ? rowsAll.slice() : rowsAll.filter(c => courseActive(c, view.week)))
      .sort((a, b) => (a.day - b.day) || (csStartMin(a) - csStartMin(b)));
    const today = courseTodayIndex();
    const nowMin = new Date().getHours() * 60 + new Date().getMinutes();
    const todays = inCurWeek ? all.filter(c => c.day === today).sort((a, b) => csStartMin(a) - csStartMin(b)) : [];
    const live = c => !!c.start && !c.tba;
    const curNow = todays.find(c => live(c) && nowMin >= hm2min(c.start) && nowMin < hm2min(c.start) + 100);
    const next = todays.filter(c => live(c)).find(c => hm2min(c.start) > nowMin) || null;
    const nextId = next ? next.id : null;
    const todayTag = $('csTodayTag');
    if (todayTag) {
      // 翻到别的周时不显示「今天」，免得把那一周的课当成今天的
      todayTag.hidden = !inCurWeek;
      if (!inCurWeek) {
        /* 留空 */
      } else if (!todays.length) {
        todayTag.textContent = '今天没课';
        todayTag.className = 'pp-tag cs-todaytag dim';
      } else if (curNow) {
        todayTag.textContent = '正在上';
        todayTag.className = 'pp-tag cs-todaytag now';
      } else if (next) {
        todayTag.textContent = '下一节';
        todayTag.className = 'pp-tag cs-todaytag next';
      } else {
        todayTag.textContent = '今天已上完';
        todayTag.className = 'pp-tag cs-todaytag dim';
      }
    }
    renderUndo();
    if (!all.length) {
      if (rowsAll.length && !view.all) {
        list.innerHTML = '<div class="csempty"><b>第 ' + view.week + ' 周没课</b>' +
          '<span>这一周整学期都没排课，或者周次还没导入全。</span>' +
          '<button type="button" id="csWeekAllEmpty">看全部课</button></div>';
      } else {
        list.innerHTML = '<div class="csempty"><b>还没有课表</b>' +
          '<span>登录一次教务，自动读本学期；也能用浏览器脚本送进来。</span>' +
          '<button type="button" id="csEmptyImport">登录教务导入</button></div>';
      }
      renderCourseCount(); return;
    }
    let html = '';
    let lastDay = null;
    /* 下一节可能不在今天（傍晚导入时最常见），跨天也要有一枚小标 */
    const nxAny = nextCourseInfo(all);
    const nxAnyId = nxAny ? nxAny.c.id : null;
    const nxAnyWhen = nxAny ? (nxAny.off === 0 ? '今天' : (nxAny.off === 1 ? '明天' : WD_NAMES[nxAny.day - 1])) : '';
    all.forEach(c => {
      if (c.day !== lastDay) {
        lastDay = c.day;
        const isToday = inCurWeek && c.day === today;
        html += '<div class="csday' + (isToday ? ' today' : '') + '">' +
          (WD_NAMES[c.day - 1] || '待安排') + (isToday ? '<span class="ptab today">今天</span>' : '') + '</div>';
      }
      const tba = c.tba || !c.start;
      const isNow = inCurWeek && !tba && c.day === today && nowMin >= hm2min(c.start) && nowMin < hm2min(c.start) + 100;
      const isNext = inCurWeek && (c.id === nextId || c.id === nxAnyId);
      const nxTag = (inCurWeek && c.id === nxAnyId && !isNow) ? '<i class="csnx">' + nxAnyWhen + '</i>' : '';
      /* 只看某一周时周次是废话，只有「全部」视图才标出来 */
      const weekNote = (view.all && c.rawWeek) ? '<small>' + esc(c.rawWeek) + '</small>' : '';
      html += '<div class="csrow' + (isNow ? ' now' : '') + (isNext ? ' next' : '') + (tba ? ' tba' : '') + '"' +
        ' data-csrow="' + c.id + '" role="button" tabindex="0"' +
        ' aria-label="' + esc(c.name) + ' ' + (WD_NAMES[c.day - 1] || '未排星期') +
        (tba ? '，待安排' : ' ' + c.start) + '，查看详情">' +
        '<span class="cst">' + esc(csTimeLabel(c)) + '</span>' +
        '<div class="csb"><span class="csn">' + nxTag + esc(c.name) + weekNote + '</span>' +
        (c.place ? '<span class="csp">' + esc(c.place) + '</span>' : '') + '</div>' +
        '<button class="csx" data-csdel="' + c.id + '" title="删除这门课"' +
        ' aria-label="删除 ' + esc(c.name) + '">✕</button></div>';
    });
    list.innerHTML = html;
    renderCourseCount();
  }
  /* ---- 导入后的撤销入口（备份保存在 data.json 里，重启后仍在） ---- */
  const CS_UNDO_TTL = 24 * 3600 * 1000;
  let csSaving = false;      // 确认替换 / 撤销 正在等原生写盘
  function csUndo() {
    const u = DB.csUndo;
    if (!u || !Array.isArray(u.courses)) return null;
    const at = Date.parse(u.at || '');
    if (!isNaN(at) && Date.now() - at > CS_UNDO_TTL) return null;
    return u;
  }
  function renderUndo() {
    const el = $('csUndo');
    if (!el) return;
    const u = csUndo();
    el.hidden = !u;
    if (!u) return;
    const n = $('csUndoN');
    if (n) n.textContent = u.courses.length;
  }
  function undoCourseImport() {
    const u = csUndo();
    if (!u) { renderUndo(); return; }
    if (csSaving) return;
    const nextCourses = u.courses.map(c => Object.assign({}, c, { id: c.id || uid() }));
    const nextWeek = u.week1 || '';
    const nextDB = Object.assign({}, DB, { courses: nextCourses, week1: nextWeek, csUndo: null });
    csSaving = true;
    const btn = $('csUndoBtn');
    if (btn) { btn.disabled = true; btn.textContent = '保存中…'; }
    saveTextConfirmed(dbText(nextDB)).then(res => {
      csSaving = false;
      if (btn) { btn.disabled = false; btn.textContent = '撤销'; }
      if (!res.ok) {                     /* 撤销也要等写盘成功：失败就原样留着，可再点一次 */
        showBubble('撤销没保存成功，课表没动：' + res.err, 3400);
        return;
      }
      DB.courses = nextCourses;
      DB.week1 = nextWeek;
      DB.csUndo = null;
      try { localStorage.setItem(KEY, dbText()); } catch (e) { /* ignore */ }
      renderCourse(); refreshMoreCounts(); renderWeekly(); renderUndo();
      showBubble('已恢复原课表 ' + DB.courses.length + ' 门', 2000);
    });
  }
  /* ---- 课程详情：点一行或按 Enter/Space 打开，Esc 关 ---- */
  let csSel = null;
  function courseEnd(c) {
    if (c.end) return c.end;
    const m = hm2min(c.start) + 45;
    return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
  }
  function weekText(c) {
    if (c.rawWeek) return c.rawWeek;
    const ws = c.weeks || [];
    if (!ws.length) return '每周';
    const out = [];
    let s = ws[0], p = ws[0];
    for (let i = 1; i < ws.length; i++) {
      const w = ws[i];
      if (w === p + 1) { p = w; continue; }
      out.push(s === p ? String(s) : s + '–' + p);
      s = p = w;
    }
    out.push(s === p ? String(s) : s + '–' + p);
    return out.join('、') + ' 周';
  }
  function openCourseDetail(id) {
    const c = getCourses().find(x => x.id === id);
    if (!c) return;
    csSel = id;
    const body = $('csdBody');
    if (body) {
      const isToday = c.day === courseTodayIndex();
      const tba = c.tba || !c.start;
      const when = tba
        ? (c.periodText || '待安排') + '（没有固定时间）'
        : c.start + '–' + courseEnd(c) + (c.periodText ? ' · ' + c.periodText : '');
      body.innerHTML =
        '<div class="csd-name">' + esc(c.name) + '</div>' +
        '<div class="csd-row"><em>时间</em><span>' + (WD_NAMES[c.day - 1] || '未排星期') + ' ' + esc(when) +
          (isToday && !tba ? ' <span class="ptab today">今天</span>' : '') + '</span></div>' +
        (c.place ? '<div class="csd-row"><em>地点</em><span>' + esc(c.place) + '</span></div>'
                 : '<div class="csd-row"><em>地点</em><span class="csd-miss">未排地点</span></div>') +
        '<div class="csd-row"><em>周次</em><span>' + esc(weekText(c)) + '</span></div>' +
        (c.teacher ? '<div class="csd-row"><em>教师</em><span>' + esc(c.teacher) + '</span></div>' : '') +
        (c.from === 'whu'
          ? '<div class="csd-row"><em>来源</em><span>武大课表' + (c.adjust ? ' · 调课（原安排待核对）' : '') + '</span></div>'
          : (c.adjust ? '<div class="csd-row"><em>来源</em><span>调课（原安排待核对）</span></div>' : '')) +
        '<div class="cs-detail-extra"><button class="csd-clock" id="csdClock">' +
          (csPeriodMode() ? '时间改成钟点' : '时间改成节次') + '</button></div>';
    }
    const d = $('csDetail');
    if (d) {
      d.hidden = false;
      setTimeout(() => { const b = $('csDetailClose'); if (b) b.focus(); }, 20);
    }
  }
  function closeCourseDetail(refocus) {
    const d = $('csDetail');
    if (d) d.hidden = true;
    if (refocus && csSel) {
      const row = document.querySelector('#csList [data-csrow="' + csSel + '"]');
      if (row) { try { row.focus(); } catch (e) {} }
    }
    csSel = null;
  }
  function deleteCourse(id) {
    DB.courses = getCourses().filter(c => c.id !== id);
    saveDB();
    renderCourse();
  }
  function renderCourseCount() {
    const n = getCourses().length;
    const el = $('moreCourseN');
    if (el) el.textContent = n ? n + ' 门' : '未设置';
  }
  function addCourse() {
    const nameEl = $('csName'), dayEl = $('csDay'), startEl = $('csStart'), placeEl = $('csPlace');
    if (!nameEl) return;
    const name = nameEl.value.trim();
    if (!name) { nameEl.focus(); return; }
    getCourses().push({
      id: uid(), name,
      day: +dayEl.value || courseTodayIndex(),
      start: startEl.value || '08:00',
      place: (placeEl && placeEl.value.trim()) || '',
      from: 'manual'
    });
    nameEl.value = '';
    if (placeEl) placeEl.value = '';
    saveDB();
    renderCourse();
    closeCsForm();
    showBubble('记下了：' + name, 1600);
  }
  function closeCsForm() {
    const form = $('csForm'), tog = $('csAddToggle');
    if (form) form.hidden = true;
    if (tog) tog.hidden = false;
  }
  // 课前 10 分钟提醒（同一条只响一次）
  const courseNotified = new Set();
  function checkCourse() {
    const today = courseTodayIndex();
    const nowMin = new Date().getHours() * 60 + new Date().getMinutes();
    const week = currentWeek();
    getCourses().forEach(c => {
      if (c.day !== today || !courseActive(c, week)) return;
      const left = hm2min(c.start) - nowMin;
      const key = c.id + '@' + todayKey() + '#' + c.start;
      if (left > 0 && left <= 10 && !courseNotified.has(key)) {
        courseNotified.add(key);
        showBubble('下一节：' + c.name + (c.place ? ' · ' + c.place : '') + '（' + c.start + '）', 5000);
        petReact('alert');
        notify('要上课了', c.name + (c.place ? ' @ ' + c.place : '') + ' ' + c.start);
      }
    });
  }

  /* ================= 学习周报 ================= */
  function ckDoneOn(ds) {
    return getTasks().reduce((a, t) => a + ((t.days && t.days[ds]) ? 1 : 0), 0);
  }
  function todoDoneOn(ds) {
    return (DB.todos || []).filter(t => t.done && (t.date === ds || (t.at && t.at.slice(0, 10) === ds))).length;
  }
  function ckRateOn(mon) {
    const tasks = getTasks();
    if (!tasks.length) return null;
    let hit = 0, all = 0;
    for (let i = 0; i < 7; i++) {
      const d = new Date(mon); d.setDate(mon.getDate() + i);
      const ds = ymd(d);
      if (ds > todayKey()) continue;
      tasks.forEach(t => { all++; if (t.days && t.days[ds]) hit++; });
    }
    return all ? Math.round(hit / all * 100) : null;
  }
  function renderWeekly() {
    const bars = $('wkBars'), nums = $('wkNums'), head = $('wkHead'), tip = $('wkTip');
    if (!bars) return;
    const mon = weekStart();
    const days = [];
    for (let i = 0; i < 7; i++) {
      const d = new Date(mon); d.setDate(mon.getDate() + i);
      const ds = ymd(d);
      days.push({ ds, label: '一二三四五六日'[i], min: focusMinsOn(ds), ck: ckDoneOn(ds), todo: todoDoneOn(ds) });
    }
    const maxMin = Math.max(25, ...days.map(x => x.min));
    const todayDs = todayKey();
    bars.innerHTML = days.map(x =>
      '<div class="wkb' + (x.ds === todayDs ? ' today' : '') + '">' +
      '<i style="height:' + Math.round(x.min / maxMin * 100) + '%"></i>' +
      '<b>' + (x.min || '') + '</b></div>').join('');
    const totalMin = days.reduce((a, x) => a + x.min, 0);
    const totalCk = days.reduce((a, x) => a + x.ck, 0);
    const totalTodo = days.reduce((a, x) => a + x.todo, 0);
    if (nums) {
      nums.innerHTML =
        '<div><b>' + totalMin + '</b><span>专注分钟</span></div>' +
        '<div><b>' + totalCk + '</b><span>打卡次数</span></div>' +
        '<div><b>' + totalTodo + '</b><span>完成待办</span></div>';
    }
    if (head) head.textContent = days[0].ds.replace(/-/g, '/') + ' — ' + days[6].ds.replace(/-/g, '/');
    if (tip) {
      const best = days.slice().sort((a, b) => b.min - a.min)[0];
      let msg = '';
      if (!totalMin && !totalCk && !totalTodo) msg = '这周还没开始，先来一轮专注吧';
      else if (best && best.min > 0) msg = '最拼的一天是周' + best.label + '（' + best.min + ' 分钟）';
      const rate = ckRateOn(mon);
      if (rate !== null) msg += (msg ? ' · ' : '') + '打卡率 ' + rate + '%';
      tip.textContent = msg;
    }
  }

  /* ================= 天气 =================
     wttr.in 的 lang_zh 对一些码（比如 149 烟霾）不翻译，直接返回英文，
     所以中文名和图标都自己维护，接口只当数据源。 */
  const WX_NAME = {
    113: '晴', 116: '多云', 119: '阴', 122: '阴天', 143: '薄雾', 149: '烟霾',
    176: '局部有雨', 179: '局部有雪', 182: '局部雨夹雪', 185: '局部冻雨',
    200: '雷阵雨', 227: '风吹雪', 230: '暴风雪', 248: '雾', 260: '冻雾',
    263: '零星毛毛雨', 266: '毛毛雨', 281: '冻雨', 284: '强冻雨',
    293: '零星小雨', 296: '小雨', 299: '间歇中雨', 302: '中雨',
    305: '间歇大雨', 308: '大雨', 311: '小冻雨', 314: '冻雨',
    317: '小雨夹雪', 320: '雨夹雪', 323: '零星小雪', 326: '小雪',
    329: '零星中雪', 332: '中雪', 335: '零星大雪', 338: '大雪',
    350: '冰粒', 353: '小阵雨', 356: '阵雨', 359: '暴雨',
    362: '小阵雨夹雪', 365: '阵雨夹雪', 368: '小阵雪', 371: '阵雪',
    374: '小冰粒', 377: '冰粒', 386: '雷阵雨', 389: '强雷阵雨',
    392: '雷阵雪', 395: '强雷阵雪'
  };
  const WX_MAP = [
    { icon: '☀', c: [113] },
    { icon: '⛅', c: [116, 119] },
    { icon: '☁', c: [122] },
    { icon: '🌫', c: [143, 149, 248, 260] },
    { icon: '🌧', c: [176, 263, 266, 281, 284, 293, 296, 299, 302, 305, 308, 311, 314, 353, 356, 359] },
    { icon: '❄', c: [179, 182, 185, 227, 230, 317, 320, 323, 326, 329, 332, 335, 338, 350, 362, 365, 368, 371, 374, 377, 392, 395] },
    { icon: '⛈', c: [200, 386, 389] }
  ];
  let wxCache = null, wxAt = 0;

  function wxIcon(code) {
    for (const b of WX_MAP) if (b.c.indexOf(code) >= 0) return b.icon;
    return '·';
  }
  /* 优先用自己的中文名；没收录的码才退回接口描述 */
  function wxLabel(code, desc) {
    return WX_NAME[code] || String(desc || '').trim() || '天气';
  }
  function paintWx(w) {
    const box = $('wxBox'), ic = $('wxIcon'), tx = $('wxText');
    if (!box || !w) return;
    if (ic) ic.textContent = wxIcon(w.code);
    if (tx) {
      const bits = [wxLabel(w.code, w.desc)];
      if (w.temp !== null && w.temp !== undefined && w.temp !== '') bits.push(w.temp + '°');
      if (w.city) bits.push(w.city);
      tx.textContent = bits.join(' ');
    }
    box.hidden = false;
  }
  /* 天气走原生 urllib（见 main.py Api.weather），前端 fetch 会被 CORS 拦 */
  function loadWeather(force) {
    const box = $('wxBox');
    if (!box) return;
    if (!restCfg().weather) { box.hidden = true; return; }
    if (!force && wxCache && Date.now() - wxAt < 30 * 60000) { paintWx(wxCache); return; }
    const a = api();
    if (!a || typeof a.weather !== 'function') { box.hidden = true; return; }
    try {
      Promise.resolve(a.weather()).then(w => {
        if (!w || w.temp === null || w.temp === undefined) { box.hidden = true; return; }
        wxCache = w; wxAt = Date.now();
        paintWx(w);
      }).catch(() => { box.hidden = true; });
    } catch (e) { box.hidden = true; }
  }

  /* ================= 休息提醒 / 开关 ================= */
  function restCfg() {
    DB.rest = DB.rest || {};
    const r = DB.rest;
    if (r.sit === undefined) r.sit = true;
    if (r.night === undefined) r.night = true;
    if (r.weather === undefined) r.weather = true;
    if (r.idle === undefined) r.idle = true;
    return r;
  }
  /* 专注中（且不是休息段）→ 待机表演和自言自语都停 */
  function isFocusing() { return !!(fx && fx.running && fx.mode === 'work'); }

  let restLastActive = Date.now();    // 最后一次真人操作
  let sitMark = Date.now();           // 上一次「起身」时间
  let sitWarned = false;
  let nightWarnedHour = -1;

  function markActive() { restLastActive = Date.now(); }

  /* 每 60 秒扫一次：久坐 50 分钟提醒、23 点后每小时催睡 */
  function checkRest() {
    const cfg = restCfg();
    const now = Date.now();
    if (cfg.sit) {
      if (now - restLastActive < 5 * 60000) {
        if (!sitWarned && now - sitMark >= 50 * 60000) {
          sitWarned = true;
          petReact('alert');
          showBubble('坐了快一小时了，起来走两步吧', 4200);
          notify('该起来走走了', '已经连续坐了 50 分钟');
        }
      } else if (now - restLastActive >= 15 * 60000) {
        sitMark = now; sitWarned = false;      // 人不在，重新计时
      }
    } else {
      sitMark = now; sitWarned = false;
    }
    if (cfg.night) {
      const h = new Date().getHours();
      if ((h >= 23 || h < 6) && nightWarnedHour !== h) {
        nightWarnedHour = h;
        setExp('闭眼口水', 3000);
        showBubble(pick(['这么晚了…早点睡吧', '明天再弄也来得及', '熬夜会变笨的哦']), 3600);
        notify('该睡了', '已经 ' + h + ' 点了');
      }
    }
  }

  function syncRestSwitches() {
    const cfg = restCfg();
    if ($('swSit')) $('swSit').checked = !!cfg.sit;
    if ($('swNight')) $('swNight').checked = !!cfg.night;
    if ($('swWeather')) $('swWeather').checked = !!cfg.weather;
    if ($('swIdle')) $('swIdle').checked = !!cfg.idle;
    const el = $('moreRestS');
    if (el) el.textContent = (cfg.sit || cfg.night) ? '开' : '关';
  }

  /* ================= 随手记 ================= */
  function getNotes() { DB.notes = DB.notes || []; return DB.notes; }
  function noteTime(at) {
    const s = String(at || '');
    return s.length >= 16 ? s.slice(5, 10).replace('-', '/') + ' ' + s.slice(11, 16) : '';
  }
  function renderNotes() {
    const box = $('noteList');
    if (!box) return;
    const all = getNotes();
    const cnt = $('noteCount');
    if (cnt) cnt.textContent = all.length ? all.length + ' 条' : '还没写过';
    const arr = all.slice().reverse().slice(0, 30);
    if (!arr.length) { box.innerHTML = '<div class="hint">纸上还空着，上面写一条</div>'; return; }
    box.innerHTML = arr.map(n =>
      '<div class="note"><span>' + esc(n.t) + '</span><em>' + noteTime(n.at) + '</em></div>').join('');
  }
  function localAt() {                     /* 本地时间串，避免 toISOString 的 8 小时时差 */
    const d = new Date(), p = n => String(n).padStart(2, '0');
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate())
      + 'T' + p(d.getHours()) + ':' + p(d.getMinutes());
  }
  function addNote(text) {
    const t = String(text || '').trim();
    if (!t) return false;
    getNotes().push({ t: t.slice(0, 140), at: localAt() });
    if (getNotes().length > 200) DB.notes = DB.notes.slice(-200);
    saveDB();
    renderNotes();
    showBubble('记下啦：' + t.slice(0, 12), 1600);
    bumpAffinity(1, 'note');
    return true;
  }
  /* 托盘菜单「随手记」调这里：直接跳到随手记页并聚焦输入框 */
  window.__quickNote = function () {
    const tab = document.querySelector('.tab[data-tab="more"]');
    if (tab) tab.click();
    subShow('note');
    return true;
  };

  /* ================= 更多：子页切换 ================= */
  /* 抽屉头那张便签：优先「下一节课」，没课就退到「最近倒数日」。
     点便签按当前内容跳对应子页（dataset.sub 动态改，复用 moreMenu 的点击代理）。 */
  function drawerInfo() {
    const all = getCourses().filter(c => courseActive(c, currentWeek()));
    const today = courseTodayIndex();
    const nowMin = new Date().getHours() * 60 + new Date().getMinutes();
    const todays = all.filter(c => c.day === today).sort((a, b) => hm2min(a.start) - hm2min(b.start));
    const cur = todays.find(c => nowMin >= hm2min(c.start) && nowMin < hm2min(c.start) + 100);
    if (cur) return { tag: '正在上', main: cur.name, sub: cur.start + (cur.place ? ' · ' + cur.place : ''), to: 'course' };
    const next = todays.find(c => hm2min(c.start) > nowMin);
    if (next) return { tag: '下一节', main: next.name, sub: next.start + (next.place ? ' · ' + next.place : ''), to: 'course' };
    const WD2 = ['一', '二', '三', '四', '五', '六', '日'];
    for (let k = 1; k <= 7; k++) {
      const d = ((today - 1 + k) % 7) + 1;
      const cs = all.filter(c => c.day === d).sort((a, b) => hm2min(a.start) - hm2min(b.start));
      if (cs.length) return {
        tag: k === 1 ? '明天' : '周' + WD2[d - 1],
        main: cs[0].name,
        sub: cs[0].start + (cs[0].place ? ' · ' + cs[0].place : ''),
        to: 'course'
      };
    }
    const dues = (DB.dues || []).filter(d => dayDiff(d.date) >= 0)
      .sort((a, b) => dayDiff(a.date) - dayDiff(b.date));
    if (dues.length) {
      const dd = dayDiff(dues[0].date);
      return { tag: '倒数日', main: dues[0].name, sub: dd === 0 ? '就是今天' : '还有 ' + dd + ' 天', to: 'due' };
    }
    return { tag: '便签', main: '安静的一天', sub: '没课，也没有倒数日', to: 'course' };
  }
  function renderDrawerNote() {
    const info = drawerInfo();
    const tag = $('drzNoteTag'), main = $('drzNoteMain'), sub = $('drzNoteSub'), note = $('drzNote');
    if (tag) tag.textContent = info.tag;
    if (main) main.textContent = info.main;
    if (sub) sub.textContent = info.sub;
    if (note) note.dataset.sub = info.to;
  }
  window.__drawerInfo = drawerInfo;

  function refreshMoreCounts() {
    const nd = $('moreDueN');
    if (nd) {
      const list = (DB.dues || []).filter(d => dayDiff(d.date) >= 0);
      nd.textContent = list.length ? list.length + ' 个' : '未设置';
    }
    renderCourseCount();
    syncRestSwitches();
    syncAutoSwitch();   // 菜单里那一行也要显示当前真实状态
    renderDrawerNote();
  }

  function subShow(name) {
    const body = $('moreBody'), menu = $('moreMenu');
    if (!body) return;
    const target = name ? body.querySelector('.sub[data-sub="' + name + '"]') : null;
    body.querySelectorAll('.sub').forEach(s => s.classList.toggle('on', !!target && s === target));
    body.hidden = !target;
    if (menu) menu.hidden = !!target;
    if (name === 'due') renderDue();
    if (name === 'course') {
      csPending = null;
      if ($('csImport')) $('csImport').hidden = true;
      showImportStep();
      closeCourseDetail(false);
      renderCourse();
    }
    if (name === 'weekly') renderWeekly();
    if (name === 'rest') syncRestSwitches();
    if (name === 'startup') syncAutoSwitch();
    if (name === 'update') refreshUpdate();
    if (name === 'note') {
      renderNotes();
      const inp = $('noteInput');
      if (inp) setTimeout(() => { try { inp.focus(); } catch (e) {} }, 60);
    }
    setTimeout(refreshHitRects, 40);
  }

  /* ================= 从教务导入课表 =================
     三种输入都交给原生 schedule_import.py 解析：
       - 正方 /kbcx/xskbcx_cxXsKb.html 的 JSON（kbList）
       - 智慧珞珈 getCurriculumData 的 JSON
       - DevTools 复制的整条 cURL（本地重放，账号信息不出机器）
       - .ics 文件全文
     前端只管把结果写进 DB.courses 并显示。 */
  function importMsg(text, isErr) {
    const el = $('csImportMsg');
    if (!el) return;
    el.textContent = text || '';
    el.classList.toggle('err', !!isErr);
    if (isErr) {                          /* 出错时把滚动体拉到原因那一行，别被页脚挡住 */
      const b = document.querySelector('.csm-body');
      if (b) b.scrollTop = b.scrollHeight;
    }
  }
  let csPending = null;   // 预览中的导入结果，确认前不落盘
  function closeImport() {
    if (csSaving) return;                 /* 保存中不关面板，免得看起来像已经完成 */
    whuSeq++;                             /* 关掉之后，迟到的解析结果不许再弹预览 */
    const el = $('csImport');
    if (el) el.hidden = true;
    csPending = null;
    setConfirmBusy(false);
    csrState('');
    setTimeout(refreshHitRects, 40);
  }
  function showImportStep() {
    const m = $('csManual'), r = $('csReview');
    if (m) m.hidden = false;
    if (r) r.hidden = true;
  }
  /* 第一步：只解析、不动数据，把结果摆到预览里 */
  function previewImport() {
    const raw = ($('csRaw') || {}).value || '';
    if (!String(raw).trim()) { importMsg('先粘贴内容', true); return; }
    const a = api();
    if (!a || typeof a.import_schedule !== 'function') {
      importMsg('这个版本没带导入接口', true);
      return;
    }
    importMsg('解析中…');
    const btn = $('csDoImport');
    if (btn) btn.disabled = true;
    const done = () => { if (btn) btn.disabled = false; };
    const week1 = ($('csWeek1') || {}).value || '';
    try {
      Promise.resolve(a.import_schedule(raw)).then(r => {
        if (!r || !r.ok) {
          importMsg('没能导入：' + ((r && r.err) || '未知原因'), true);
          return;
        }
        const rows = (r.courses || []).map(c => Object.assign({}, c, { id: uid() }));
        if (!rows.length) { importMsg('没识别到课程，原课表没动', true); return; }
        showPreview(rows, r.report || {}, week1);
      }).catch(e => {
        importMsg('解析出错，原课表没动：' + ((e && e.message) || e), true);
      }).then(done);
    } catch (e) {
      importMsg('解析出错，原课表没动：' + ((e && e.message) || e), true);
      done();
    }
  }
  function weeksKey(c) {
    if (!c.weeks || !c.weeks.length) return '*';
    return String(c.weeks.join(','));
  }
  /* 把武大导入的行并进现有课表：
     手动加的课永远保留（from 不是 'whu' 就算手动，v95 以前的旧数据也算）；
     武大课按「课名 + 星期 + 周段」对齐：对齐上=更新，没对齐=新增，旧课没人认领=取消。
     同一份结果导第二次 → 新增/变更/取消都是 0，不会多出一门。 */
  function mergeWHU(rows) {
    const old = getCourses();
    const manual = old.filter(c => c.from !== 'whu');
    const manualNames = {};
    manual.forEach(c => { manualNames[c.name] = 1; });
    const oldWhu = old.filter(c => c.from === 'whu');
    const used = [];
    const notes = [];
    const final = [];
    let added = 0, changed = 0;
    rows.forEach(r => {
      if (manualNames[r.name]) {
        notes.push({ name: r.name, why: '你手动加过同名课，保留手动那条' });
        return;
      }
      const k = weeksKey(r);
      let hit = -1;
      for (let i = 0; i < oldWhu.length; i++) {
        if (used[i]) continue;
        const o = oldWhu[i];
        if (o.name === r.name && o.day === r.day && weeksKey(o) === k) { hit = i; break; }
      }
      if (hit >= 0) {
        used[hit] = 1;
        const o = oldWhu[hit];
        const isDiff = (o.start !== r.start) || ((o.end || '') !== (r.end || '')) ||
          ((o.place || '') !== (r.place || '')) || ((!!o.tba) !== (!!r.tba));
        if (isDiff) {
          changed++;
          notes.push({ name: r.name + ' ' + WD_NAMES[r.day - 1], why: '时间/地点变了，按新表更新' });
        }
        final.push(Object.assign({}, r, { id: o.id, from: 'whu' }));
      } else {
        added++;
        final.push(Object.assign({}, r, { id: uid(), from: 'whu' }));
      }
    });
    let removed = 0;
    oldWhu.forEach((o, i) => { if (!used[i]) removed++; });
    /* 页面重复渲染同一行时再兜一层，绝不落两份一模一样的课 */
    const seen = {}, dedup = [];
    final.forEach(c => {
      const k2 = [c.name, c.day, weeksKey(c), c.start, c.end, c.place || ''].join('|');
      if (seen[k2]) return;
      seen[k2] = 1;
      dedup.push(c);
    });
    const next = manual.concat(dedup)
      .sort((a, b) => (a.day - b.day) || (csStartMin(a) - csStartMin(b)));
    return { courses: next, added, changed, removed, notes, manualN: manual.length };
  }

  /* ---- 从武大教务列表页过来的一份课表（浏览器按钮 → 本机 → 这里） ---- */
  let whuSeq = 0;                 /* 每来一份就+1：取消后迟到的解析结果不许再把预览顶回来 */
  function whuOpenPanel() {
    const panel = $('csImport');
    if (!panel) return;
    /* 面板挂在「更多 → 课程」里：用户可能在聊天页，也可能停在更多首页，
       两种情况都要把「课程」这一页顶到最前面，否则预览看不见。 */
    const coursePane = document.querySelector('#moreBody .sub[data-sub="course"]');
    if (!coursePane || !coursePane.classList.contains('on')) {
      const tab = document.querySelector('.tab[data-tab=more]');
      if (tab) tab.click();
      const item = document.querySelector('#moreMenu [data-sub=course]');
      if (item) item.click();
    }
    panel.hidden = false;
    csPending = null;
    showImportStep();
    if ($('csWeek1')) $('csWeek1').value = DB.week1 || '';
    if ($('csRaw')) $('csRaw').value = '';
    setTimeout(refreshHitRects, 40);
  }
  function whuImport(payload) {
    if (!payload || !payload.items || !payload.items.length) {
      whuOpenPanel();
      importMsg('这一页没读到课程：先在官网点「查询」，等课表显示出来再点导入。', true);
      return;
    }
    const a = api();
    if (!a || typeof a.whu_parse !== 'function') {
      whuOpenPanel();
      importMsg('这个版本没带武大导入接口', true);
      return;
    }
    whuOpenPanel();
    const seq = ++whuSeq;
    const term = (payload.term && payload.term.label) || '';
    importMsg(term ? '收到武大课表（' + term + '），核对中…' : '收到武大课表，核对中…');
    const btn = $('csDoImport');
    if (btn) btn.disabled = true;
    Promise.resolve(a.whu_parse(payload)).then(r => {
      if (seq !== whuSeq) return null;          /* 这中间用户取消了，别顶回来 */
      if (!r || !r.ok) {
        importMsg('没能导入：' + ((r && r.err) || '未知原因') +
          '。回官方页看一眼课表是否已经显示，再点一次。', true);
        return null;
      }
      importMsg('');
      const view = showPreview(r.courses || [], r.report || {}, DB.week1 || '', { kind: 'whu', term });
      /* 不管预览是从哪个入口进来的，登录面板上都留一句结果 */
      if (term || (payload.items && payload.items.length)) {
        jwglTip('读到 ' + (payload.items || []).length + ' 行' + (term ? '（' + term + '）' : '') + '，下面是预览', 'ok');
      }
      return view;
    }).catch(e => {
      importMsg('解析出错，原课表没动：' + ((e && e.message) || e), true);
    }).then(() => { if (btn) btn.disabled = false; });
  }
  function whuTake() {
    const a = api();
    if (!a || typeof a.whu_take !== 'function') return;
    try {
      Promise.resolve(a.whu_take()).then(p => {
        if (p && p.items && p.items.length) whuImport(p);
      }).catch(() => {});
    } catch (e) { /* ignore */ }
  }
  window.__whuIncoming = whuTake;
  window.__whuImportPayload = payload => whuImport(payload);   /* 自测/调试入口 */
  /* 文件备用入口：浏览器没连上桌宠时下下来的 JSON，或老办法的 ICS */
  function loadScheduleFile(file) {
    if (!file) return;
    const fr = new FileReader();
    fr.onload = () => {
      const txt = String(fr.result || '');
      let obj = null;
      try { obj = JSON.parse(txt); } catch (e) { obj = null; }
      if (obj && obj.items) { whuImport(obj); return; }
      whuOpenPanel();
      if ($('csRaw')) $('csRaw').value = txt;
      importMsg('读到了文件，点「解析并预览」');
    };
    fr.onerror = () => { importMsg('文件读不出来', true); };
    fr.readAsText(file, 'utf-8');
  }

  function showPreview(rows, rep, week1, meta) {
    meta = meta || { kind: 'legacy' };
    const kind = meta.kind || 'legacy';
    const srcEl = $('csrSrc'), diffEl = $('csrDiff');
    let merge = null;
    if (kind === 'whu') {
      merge = mergeWHU(rows);
      csPending = { courses: merge.courses, week1, kind: 'whu', stats: merge, term: meta.term || '' };
    } else {
      csPending = { courses: rows, week1, kind: 'legacy' };
    }
    csrState('');
    setWeek1(week1 || DB.week1 || '');
    syncWeekInputs('csWeek1');
    if (srcEl) {
      if (kind === 'whu') {
        srcEl.hidden = false;
        srcEl.innerHTML = '<b>武大课表</b>' + (meta.term ? ' · ' + esc(meta.term) : '');
        srcEl.title = '数据只在本机转交，登录态和学号没有离开浏览器';
      } else { srcEl.hidden = true; srcEl.textContent = ''; }
    }
    if ($('csrCur')) $('csrCur').textContent = getCourses().length;
    if ($('csrNew')) $('csrNew').textContent = kind === 'whu' ? merge.courses.length : rows.length;
    if (diffEl) {
      if (kind === 'whu') {
        diffEl.hidden = false;
        const s = merge;
        diffEl.innerHTML =
          '<i class="k-add" title="这次新加进课表的">新增 ' + s.added + '</i>' +
          '<i class="k-chg" title="时间或地点变了的">变更 ' + s.changed + '</i>' +
          '<i class="k-del" title="新表里没有、会从课表撤掉的">取消 ' + s.removed + '</i>';
      } else { diffEl.hidden = true; diffEl.textContent = ''; }
    }
    const nxEl = $('csrNext');
    if (nxEl) {
      /* 导入完最想知道的就是「下一门在哪」，预览里先给一行。
         手动课会保留，算下一节要连它们一起算，别只看这次送来的几门。 */
      const nxPool = kind === 'whu'
        ? merge.courses.concat(getCourses().filter(c => c.from !== 'whu'))
        : [];
      const txt = kind === 'whu' ? nextCourseText(nxPool) : '';
      nxEl.hidden = !txt;
      nxEl.innerHTML = txt
        ? '<b>下一节</b><em>' + esc(txt) + '</em>' +
          (!DB.week1 ? '<span class="csr-next-hint">（按第 1 周）</span>' : '')
        : '';
    }
    const sm = $('csrSamples');
    if (sm) {
      /* 以前只列 2 门，看不清到底导进了什么；现在窗口够大，列 8 门让人能核 */
      const cap = 8;
      const more = rows.length > cap ? '<div class="csr-more">还有 ' + (rows.length - cap) + ' 门没列出</div>' : '';
      sm.innerHTML = rows.slice(0, cap).map(c =>
        '<div class="csr-s"><b>' + (WD_NAMES[c.day - 1] || '未排星期') + ' ' +
        esc(c.tba || !c.start ? '待定' : (c.start)) + '</b><span>' +
        esc(c.name) + (c.place ? '<i> · ' + esc(c.place) + '</i>' : '') + '</span></div>').join('') + more;
    }
    /* 待核对：调课、未排地点、缺节次、和手动课同名…… */
    const pend = [].concat((rep && rep.pending) || []);
    if (kind === 'whu' && !DB.week1) {
      pend.push({ why: '还没设第 1 周周一，周次筛选暂不生效' });
    }
    if (kind === 'whu') pend.push.apply(pend, merge.notes);
    const adj = ((rep && rep.adjusted) || []).slice(0, 4).map(a => a.name);
    const pendEl = $('csrPending');
    if (pendEl) {
      const groups = {};
      pend.forEach(p => { if (p && p.why) groups[p.why] = (groups[p.why] || 0) + 1; });
      const parts = Object.keys(groups).map(k => esc(k) + (groups[k] > 1 ? ' ' + groups[k] + ' 条' : ''));
      if (adj.length) parts.unshift('调课 ' + adj.map(esc).join('、'));
      pendEl.hidden = !parts.length;
      pendEl.innerHTML = parts.length ? '<b>待核对：</b>' + parts.join(' · ') : '';
    }
    /* 待安排：没有固定时间的「其它课程」——导入但不提醒 */
    const tbaEl = $('csrTba');
    if (tbaEl) {
      const tba = rows.filter(c => c.tba || !c.start);
      tbaEl.hidden = !tba.length;
      tbaEl.innerHTML = tba.length
        ? '<b>待安排 ' + tba.length + ' 门：</b>' + tba.slice(0, 4).map(c => esc(c.name)).join('、') +
          '（先不提醒，补上时间就好）'
        : '';
    }
    const sk = (rep && rep.skipped) || [];
    const bad = $('csrBad');
    if (bad) {
      bad.hidden = !sk.length;
      if (sk.length) {
        const g = {};
        sk.forEach(s => { g[s.why] = (g[s.why] || 0) + 1; });
        bad.innerHTML = '<b>' + sk.length + ' 条没认出来：</b>' +
          Object.keys(g).map(k => esc(k) + ' ' + g[k] + ' 条').join(' · ');
      }
    }
    const note = $('csrNote');
    if (note) {
      const w = (week1 && week1 !== (DB.week1 || '')) ? '第 1 周改为 ' + week1 + '。' : '';
      if (kind === 'whu') {
        const zero = !merge.added && !merge.changed && !merge.removed;
        /* 学期对不对，是导入最容易错的一步，单独说一句 */
        const prev = DB.whuTerm || '';
        const t = meta.term || '';
        let tw = '';
        if (!t) {
          tw = '没读到学期：回窗口确认学年/学期选对了，再点「重新读取」。';
        } else if (prev && prev !== t) {
          tw = '这次是「' + t + '」，上次存的是「' + prev + '」——确认没选错学期再保存。';
        }
        note.textContent = w + tw + (zero
          ? '和现有课表一致，不用再存一次。'
          : '只换武大导入的课，手动 ' + merge.manualN + ' 门保留；可撤销。');
      } else {
        note.textContent = w + '整学期替换，现有课程全换掉，可撤销。';
      }
    }
    const cf = $('csConfirmReplace');
    if (cf) {
      const zero = kind === 'whu' && !merge.added && !merge.changed && !merge.removed;
      cf.disabled = zero;
      cf.textContent = kind === 'whu' ? (zero ? '没有变化' : '保存到课表') : '替换整学期';
    }
    if ($('csManual')) $('csManual').hidden = true;
    if ($('csReview')) $('csReview').hidden = false;
    setTimeout(() => {
      const b = $('csConfirmReplace');
      if (b && !b.disabled) b.focus();
    }, 30);
    return merge;
  }
  /* 预览纸片上的保存状态：保存中 / 已保存 / 可重试失败 */
  function csrState(text, kind) {
    const el = $('csrState');
    if (!el) return;
    el.hidden = !text;
    el.textContent = text || '';
    el.className = 'csr-state' + (kind ? ' ' + kind : '');
  }
  function setConfirmBusy(busy) {
    const b = $('csConfirmReplace'), c = $('csCancelReplace');
    const kind = (csPending && csPending.kind) || 'legacy';
    if (b) {
      b.disabled = busy;
      b.textContent = busy ? '保存中…' : (kind === 'whu' ? '保存到课表' : '替换整学期');
    }
    if (c) c.disabled = busy;
  }
  /* 第三步：确认。先组出候选存档，等原生明确写入成功，再改内存与界面。 */
  function commitImport() {
    if (!csPending) { importMsg('先解析一遍再保存', true); return; }
    if (csSaving) return;                       /* 保存中不许重复确认，避免叠出多份备份 */
    const kind = csPending.kind || 'legacy';
    const oldCourses = getCourses().map(c => Object.assign({}, c));
    const oldWeek = DB.week1 || '';
    const nextCourses = kind === 'whu'
      ? csPending.courses.map(c => Object.assign({}, c, { id: c.id || uid() }))
      : csPending.courses.map(c => Object.assign({}, c, { id: uid() }));
    /* 预览之后还能改周次：以输入框里的最新值为准 */
    const typedWeek = (($('csWeek1') || {}).value || '').trim();
    const nextWeek = typedWeek || csPending.week1 || DB.week1 || '';
    const nextUndo = { courses: oldCourses, week1: oldWeek, at: new Date().toISOString() };
    const nextDB = Object.assign({}, DB, { courses: nextCourses, week1: nextWeek, csUndo: nextUndo,
      whuTerm: (kind === 'whu' && csPending.term) ? csPending.term : (DB.whuTerm || '') });
    csSaving = true;
    setConfirmBusy(true);
    csrState('保存中… 写完就换', 'save');
    saveTextConfirmed(dbText(nextDB)).then(res => {
      csSaving = false;
      if (!res.ok) {
        /* 原课表、既有撤销记录、预览都留着；不落半份备份，只把原因摊开 */
        setConfirmBusy(false);
        csrState('保存失败，可重试：' + res.err, 'err');
        return;
      }
      DB.courses = nextCourses;
      DB.week1 = nextWeek;
      DB.csUndo = nextUndo;
      if (nextDB.whuTerm) DB.whuTerm = nextDB.whuTerm;
      try { localStorage.setItem(KEY, dbText()); } catch (e) { /* ignore */ }
      const n = DB.courses.length;
      const st = csPending && csPending.stats;
      csPending = null;
      csrState('已保存', 'ok');
      renderCourse(); refreshMoreCounts(); renderWeekly(); renderUndo();
      /* 下一节可能就是明天：把那一行滚到眼前，别让人自己去翻 */
      setTimeout(() => {
        const r = document.querySelector('#csList .csrow.next');
        if (r && r.scrollIntoView) r.scrollIntoView({ block: 'center' });
      }, 80);
      setTimeout(() => { closeImport(); }, 460);
      if (kind === 'whu' && st) {
        const nt = nextCourseText(nextCourses);
        showBubble(nt
          ? '课表已导入 · 下一节 ' + nt
          : '课表已导入 · 共 ' + n + ' 门（新增 ' + st.added + ' 变更 ' + st.changed + '）', 4200);
      } else {
        showBubble('课表换成 ' + n + ' 门，可撤销', 2600);
      }
      bumpAffinity(3, 'import');
    });
  }
  /* 桌宠内置登录窗口：登录一次 → 自动查询 → 读表 → 交给同一套预览。
     进度由后端状态机给（打开/等登录/查询/读取/完成/失败），前端只负责说人话。 */
  let jwglTimer = null;
  let jwglT0 = 0;
  function jwglTip(text, kind) {
    const el = $('csLoginTip');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'cslogin-tip' + (kind ? ' ' + kind : '');
  }
  function jwglBusy(on) {
    ['csLogin', 'csReload'].forEach(id => { const b = $(id); if (b) b.disabled = !!on; });
  }
  function stopJwglPoll() { if (jwglTimer) { clearInterval(jwglTimer); jwglTimer = null; } }
  function jwglPoll() {
    const a = api();
    if (!a || typeof a.jwgl_status !== 'function') { stopJwglPoll(); jwglTip('这个版本没带登录导入', 'err'); return; }
    Promise.resolve(a.jwgl_status()).then(st => {
      st = st || {};
      const s = st.state || 'idle';
      if (s === 'done') {
        stopJwglPoll(); jwglBusy(false);
        jwglTip('读到 ' + (st.items || 0) + ' 行' + (st.term ? '（' + st.term + '）' : '') + '，下面是预览', 'ok');
        whuTake();
      } else if (s === 'error') {
        stopJwglPoll(); jwglBusy(false);
        jwglTip(st.msg || '没读出来，再试一次', 'err');
      } else if (s === 'idle') {
        /* 刚点下去的头两秒可能是「调用还没到后端」，别急着停 */
        if (Date.now() - jwglT0 < 2200) { jwglTip('正在打开登录窗口…'); return; }
        stopJwglPoll(); jwglBusy(false);
      } else {
        jwglBusy(true);
        const sec = Math.max(0, Math.round((Date.now() - jwglT0) / 1000));
        const mm = Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0');
        jwglTip((st.msg || '处理中…') + '（已等 ' + mm + '）' +
          (s === 'login' ? '，登完会自动继续' : ''));
      }
      window.__jwglState = st;
    }).catch(() => { stopJwglPoll(); jwglBusy(false); });
  }
  function startJwglPoll() { stopJwglPoll(); jwglT0 = Date.now(); jwglTimer = setInterval(jwglPoll, 800); jwglPoll(); }

  /* ---- 周次设置：第 1 周周一 与「本周第 N 周」互为换算，两个都能直接改 ----
     导入后提醒要按真实周次判断，这里让用户用「本周第几周」一句话对上。 */
  function weekOfDate(week1, when) {
    if (!week1) return null;
    const a = new Date(week1 + 'T00:00:00');
    if (isNaN(a.getTime())) return null;
    const b = new Date(when); b.setHours(0, 0, 0, 0);
    const n = Math.floor((b - a) / 86400000 / 7) + 1;
    return (n >= 1 && n <= 30) ? n : null;
  }
  function weekHint(text, warn) {
    ['csWeekHint', 'csrWeekHint'].forEach(id => {
      const el = $(id);
      if (!el) return;
      el.textContent = text || '';
      el.dataset.warn = warn ? '1' : '';
    });
  }
  /* 导入步骤和预览页各有一组周次输入框，两组保持同步 */
  function weekGroupOf(id) {
    return (id || '').indexOf('csr') === 0 ? ['csrWeek1', 'csrWeekNow'] : ['csWeek1', 'csWeekNow'];
  }
  function setWeek1(v) {
    if ($('csWeek1')) $('csWeek1').value = v || '';
    if ($('csrWeek1')) $('csrWeek1').value = v || '';
  }
  /* 日期 → 回填「本周第 N 周」并提示 */
  function syncWeekInputs(srcId) {
    const w1 = (srcId && ($(srcId) || {}).value) || ($('csWeek1') || {}).value || ($('csrWeek1') || {}).value || '';
    setWeek1(w1);
    const n = weekOfDate(w1, new Date());
    if ($('csWeekNow')) $('csWeekNow').value = n || '';
    if ($('csrWeekNow')) $('csrWeekNow').value = n || '';
    if (!w1) { weekHint('还没设第 1 周周一：课程会按「第 1 周」算，上课提醒可能提前'); return; }
    if (!n) { weekHint('这个日期算出来不在 1–30 周内，检查一下是不是填错了', true); return; }
    /* 有效就立刻落盘：预览里的「下一节」和周次筛选都要用它，别等点保存 */
    if (DB.week1 !== w1) { DB.week1 = w1; saveDB(); renderCourse(); }
    weekHint('今天是第 ' + n + ' 周' + (n > 18 ? '（学期靠后了，确认下没填反）' : ''), n > 18);
  }
  /* 「本周第 N 周」→ 反推第 1 周周一：本周周一往前推 N-1 周 */
  function applyWeekNow(srcId) {
    const g = weekGroupOf(srcId);
    const raw = (($(srcId || g[1]) || {}).value || '').toString().trim();
    const n = Math.round(+raw);
    if (!raw || !(n >= 1 && n <= 30)) { syncWeekInputs(srcId); return; }
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const monday = new Date(today);
    monday.setDate(today.getDate() - ((today.getDay() + 6) % 7));   // 本周周一
    const week1 = new Date(monday.getTime() - (n - 1) * 7 * 86400000);
    const val = ymd(week1);
    setWeek1(val);
    if ($('csWeekNow')) $('csWeekNow').value = n;
    if ($('csrWeekNow')) $('csrWeekNow').value = n;
    DB.week1 = val; saveDB();
    renderCourse();
    weekHint('已设为第 ' + n + ' 周（第 1 周周一 = ' + val + '），已保存');
  }

  /* ---------------- 应用内更新 ----------------
     以前换版本要手动解压覆盖，现在：选 zip → 校验解压 → 重启并更新。
     真正搬文件的是后端拉起的独立 PowerShell，它等这个进程退出后再覆盖（免得 dll 被锁）。 */
  let updBusy = false;
  let updLast = '';
  function updMsg(text, kind) {
    const el = $('updMsg');
    if (!el) return;
    el.textContent = text || '';
    el.style.color = kind === 'err' ? '#B4571E' : (kind === 'ok' ? '#2E7A5A' : '');
  }
  function updInfo(d) {
    const card = $('updCard');
    if (!card) return;
    if (!d) { card.hidden = true; return; }
    card.hidden = false;
    if ($('updNewVer')) $('updNewVer').textContent = d.version || '未知版本';
    if ($('updSize')) {
      const mb = ((d.size || 0) / 1048576).toFixed(1);
      $('updSize').textContent = mb + ' MB · ' + (d.count || 0) + ' 个文件';
    }
  }
  function refreshUpdate() {
    const a = api();
    const ver = $('updVer'), where = $('updWhere');
    if ($('updUrl')) $('updUrl').value = DB.updUrl || '';
    if (!a || typeof a.app_info !== 'function') {
      updMsg('这个版本没有带更新接口', 'err');
      return;
    }
    Promise.resolve(a.app_info()).then(info => {
      if (ver) ver.textContent = info.version || '?';
      if (where) {
        // 整条路径太长会在 680 宽的抽屉里折行，只留最后两段，全文放 title
        const parts = String(info.dir || '').split(/[\\/]/).filter(Boolean);
        const tail = parts.slice(-2).join('\\');
        where.textContent = info.frozen ? ('装在 …\\' + tail) : '源码模式（不能自更新）';
        where.title = info.dir || '';
      }
      const tag = $('moreUpdS');
      if (tag) tag.textContent = info.version || '—';
    }).catch(() => updMsg('读不到版本信息', 'err'));
    if (updLast) {
      const ok = updLast.indexOf('OK') === 0;
      updMsg(ok ? '上次更新完成（' + updLast.slice(2).trim() + '）'
        : '上次更新没成功：' + updLast + '（可再试一次）', ok ? 'ok' : 'err');
      updLast = '';   // 只提示一次
    }
  }
  function updPick() {
    const a = api();
    if (!a || typeof a.update_pick !== 'function' || updBusy) return;
    updBusy = true;
    updMsg('挑一个 鲸鱼娘便携版.zip…');
    Promise.resolve(a.update_pick()).then(path => {
      if (!path) { updBusy = false; updMsg('没选文件'); return; }
      updMsg('正在检查这个包…');
      return Promise.resolve(a.update_stage(path)).then(d => {
        updBusy = false;
        if (!d || !d.ok) { updInfo(null); updMsg((d && d.err) || '这个包不能用', 'err'); return; }
        updInfo(d);
        updMsg('包没问题（' + (d.version || '未知版本') + '），点「重启并更新」就换过去', 'ok');
      });
    }).catch(() => { updBusy = false; updMsg('选文件失败', 'err'); });
  }
  function updCheck() {
    const a = api();
    if (!a || typeof a.update_manifest !== 'function' || updBusy) return;
    const url = (($('updUrl') || {}).value || '').trim();
    if (!url) { updMsg('先在这个框里填更新清单地址（或直接用左边「选更新包」）', 'err'); return; }
    updBusy = true;
    updMsg('正在查清单…');
    Promise.resolve(a.update_manifest(url)).then(d => {
      updBusy = false;
      if (!d || !d.ok) { updMsg((d && d.err) || '检查失败', 'err'); return; }
      if (d.upToDate) { updInfo(null); updMsg('已经是最新的（' + (d.version || '') + '）', 'ok'); return; }
      updInfo(d);
      updMsg('有新版本 ' + (d.version || '') + '，点「重启并更新」', 'ok');
    }).catch(() => { updBusy = false; updMsg('检查失败', 'err'); });
  }
  function updApply() {
    const a = api();
    if (!a || typeof a.update_apply !== 'function' || updBusy) return;
    updBusy = true;
    updMsg('正在重启并替换文件，稍等一下…');
    Promise.resolve(a.update_apply()).then(r => {
      if (!r || !r.ok) { updBusy = false; updMsg((r && r.err) || '更新没起来', 'err'); return; }
      updMsg('替换中，这个窗口马上会关掉再自动打开', 'ok');
    }).catch(() => { updBusy = false; updMsg('更新没起来', 'err'); });
  }
  function bindUpdate() {
    if ($('updPick')) $('updPick').addEventListener('click', updPick);
    if ($('updCheck')) $('updCheck').addEventListener('click', updCheck);
    if ($('updApply')) $('updApply').addEventListener('click', updApply);
    if ($('updDrop')) $('updDrop').addEventListener('click', () => {
      updInfo(null);
      updMsg('已取消，程序没动');
    });
    if ($('updSave')) $('updSave').addEventListener('click', () => {
      DB.updUrl = (($('updUrl') || {}).value || '').trim();
      saveDB();
      updMsg(DB.updUrl ? '地址记住了，下次打开还在' : '已清空地址');
    });
    /* 上次更新是脚本在窗口关掉之后做的：开机读一次结果，顺手在气泡里说一声 */
    const a = api();
    if (a && typeof a.update_last === 'function') {
      Promise.resolve(a.update_last()).then(r => {
        if (!r) return;
        updLast = r;
        const ok = r.indexOf('OK') === 0;
        setTimeout(() => showBubble(ok ? '更新好了，现在是最新版' : '上次更新没成功，去「更多 › 更新」看看', 2800), 1200);
      }).catch(() => {});
    }
  }

  /* 课表导入：登录读取（主）/ 重新读取 / 手动粘贴 / 选文件 */
  function bindImport() {
    const open = $('csImportBtn'), panel = $('csImport');
    if (open) open.addEventListener('click', () => {
      if (!panel) return;
      /* 面板在迷你模式下只有 260px 宽，预览和「周次」挤成一团：先展开再开导入 */
      if (collapsed) toggleCollapse(false);
      panel.hidden = false;
      csPending = null;
      showImportStep();
      if ($('csWeek1')) $('csWeek1').value = DB.week1 || '';
      syncWeekInputs();
      if ($('csRaw')) $('csRaw').value = '';
      importMsg('');
      /* 登录档案刚搬过家：说清这次为什么要重登，别让人以为是坏了 */
      const a0 = api();
      if (a0 && typeof a0.jwgl_status === 'function') {
        Promise.resolve(a0.jwgl_status()).then(st => {
          if (st && st.fresh && (st.state || 'idle') === 'idle' && panel && !panel.hidden) {
            jwglTip('登录档案是新建的（只属于桌宠，不影响浏览器），这次要重新登录一次', 'ok');
          }
        }).catch(() => {});
      }
      setTimeout(refreshHitRects, 40);
    });
    if ($('csImportClose')) $('csImportClose').addEventListener('click', closeImport);
    if ($('csLogin')) $('csLogin').addEventListener('click', () => {
      const a = api();
      if (!a || typeof a.jwgl_login_import !== 'function') { jwglTip('这个版本没带登录导入', 'err'); return; }
      jwglTip('正在打开登录窗口…');
      jwglBusy(true);
      startJwglPoll();
      Promise.resolve(a.jwgl_login_import()).catch(() => {
        jwglTip('登录窗口没打开，可能是被安全软件拦了', 'err');
        jwglBusy(false);
      });
    });
    if ($('csReload')) $('csReload').addEventListener('click', () => {
      const a = api();
      if (!a || typeof a.jwgl_refresh !== 'function') return;
      jwglTip('正在重读这一页…');
      jwglBusy(true);
      startJwglPoll();
      Promise.resolve(a.jwgl_refresh()).catch(() => { jwglTip('重读失败', 'err'); jwglBusy(false); });
    });
    if ($('csCancelImport')) $('csCancelImport').addEventListener('click', closeImport);
    if ($('csWeek1')) $('csWeek1').addEventListener('change', () => syncWeekInputs('csWeek1'));
    if ($('csWeekNow')) $('csWeekNow').addEventListener('change', () => applyWeekNow('csWeekNow'));
    if ($('csrWeek1')) $('csrWeek1').addEventListener('change', () => syncWeekInputs('csrWeek1'));
    if ($('csrWeekNow')) $('csrWeekNow').addEventListener('change', () => applyWeekNow('csrWeekNow'));
    if ($('csDoImport')) $('csDoImport').addEventListener('click', previewImport);
    if ($('csFile')) $('csFile').addEventListener('change', e => {
      const f = e.target.files && e.target.files[0];
      if (f) loadScheduleFile(f);
      e.target.value = '';
    });
    if (panel) {
      panel.addEventListener('dragover', e => { e.preventDefault(); });
      panel.addEventListener('drop', e => {
        e.preventDefault();
        const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
        if (f) loadScheduleFile(f);
      });
    }
    if ($('csConfirmReplace')) $('csConfirmReplace').addEventListener('click', commitImport);
    if ($('csCancelReplace')) $('csCancelReplace').addEventListener('click', () => {
      whuSeq++;
      csPending = null;
      showImportStep();
      importMsg('已取消，课表没动');
    });
    /* 浏览器按钮那边是「先存进本机信箱、再喊前端来取」；
       万一那时前端还没绑好，靠首启 + 定时兜一次，不会丢。 */
    setTimeout(whuTake, 900);
    /* 只在面板关着的时候兜一次：避免用户正在手动粘贴/看预览时被迟到的一份顶掉 */
    setInterval(() => {
      const p = $('csImport');
      if ((!p || p.hidden) && !csSaving) whuTake();
    }, 5000);
  }


  function bindMore() {
    const menu = $('moreMenu'), body = $('moreBody');
    if (menu) menu.addEventListener('click', e => {
      const b = e.target.closest('[data-sub]');
      if (b) subShow(b.dataset.sub);
    });
    if (body) body.addEventListener('click', e => {
      if (e.target.closest('[data-back]')) { subShow(''); return; }
      const del = e.target.closest('[data-csdel]');
      if (del) {
        deleteCourse(del.dataset.csdel);
        closeCourseDetail(false);
        showBubble('删掉了', 1000);
        return;
      }
      if (e.target.closest('#csWPrev') || e.target.closest('#csWNext')) {
        const v = csViewWeek();
        const base = v.all ? (v.cur || 1) : v.week;
        const step = e.target.closest('#csWPrev') ? -1 : 1;
        const want = Math.max(1, Math.min(30, base + step));
        if (want === base) { showBubble(step < 0 ? '已经在第 1 周' : '最多到第 30 周', 1200); return; }
        csSetView(want);
        return;
      }
      if (e.target.closest('#csWLab')) {
        if (!currentWeek()) { showBubble('先去「导入」里设一下第 1 周周一', 2200); return; }
        if ((typeof DB.csView === 'number' ? DB.csView : 0) === 0) { showBubble('现在看的就是本周', 1200); return; }
        csSetView(0);
        showBubble('回到本周', 1200);
        return;
      }
      if (e.target.closest('#csWAll')) {
        const btn = e.target.closest('#csWAll');
        if (btn.dataset.act === 'setweek') {          // 还没设周次：直接送去导入面板
          const ib = $('csImportBtn');
          if (ib) ib.click();
          return;
        }
        csSetView(csViewWeek().all ? 0 : -1);
        return;
      }
      if (e.target.closest('#csWeekAllEmpty')) { csSetView(-1); return; }
      if (e.target.closest('#csAddToggle')) {
        const form = $('csForm'), tog = $('csAddToggle');
        if (form && form.hidden) {
          form.hidden = false;
          if (tog) tog.hidden = true;
          if ($('csName')) $('csName').focus();
        }
        return;
      }
      if (e.target.closest('#csAddCancel')) {
        closeCsForm();
        return;
      }
      if (e.target.closest('#csdClock')) {
        DB.csClock = csPeriodMode() ? 'clock' : 'period';
        saveDB();
        renderCourse();
        if (csSel) openCourseDetail(csSel);
        showBubble(csPeriodMode() ? '时间按节次显示' : '时间按钟点显示', 1400);
        return;
      }
      const row = e.target.closest('[data-csrow]');
      if (row) { openCourseDetail(row.dataset.csrow); return; }
      if (e.target.closest('#csEmptyImport')) {
        /* 空课表的引导按钮：直接打开导入面板，不用先找右上角那个小的 */
        const btn = $('csImportBtn');
        if (btn) btn.click();
        else if ($('csImport')) $('csImport').hidden = false;
        return;
      }
      if (e.target.closest('#noteAdd')) {
        const inp = $('noteInput');
        if (inp && addNote(inp.value)) inp.value = '';
      }
    });
    if ($('csList')) $('csList').addEventListener('keydown', e => {
      const row = e.target.closest && e.target.closest('[data-csrow]');
      if (!row) return;
      if (e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') {
        e.preventDefault();
        openCourseDetail(row.dataset.csrow);
      }
    });
    if ($('csDetailClose')) $('csDetailClose').addEventListener('click', () => closeCourseDetail(true));
    if ($('csdOk')) $('csdOk').addEventListener('click', () => closeCourseDetail(true));
    if ($('csdDel')) $('csdDel').addEventListener('click', () => {
      const id = csSel;
      closeCourseDetail(false);
      if (id) { deleteCourse(id); showBubble('删掉了', 1000); }
    });
    if ($('csUndoBtn')) $('csUndoBtn').addEventListener('click', undoCourseImport);
    if ($('csUndoClose')) $('csUndoClose').addEventListener('click', () => {
      DB.csUndo = null;
      saveDB();
      renderUndo();
      showBubble('撤销入口收起了', 1400);
    });
    document.addEventListener('keydown', e => {
      if (e.key !== 'Escape') return;
      const sub = document.querySelector('#moreBody .sub.on');
      if (!sub || sub.dataset.sub !== 'course') return;
      const d = $('csDetail');
      if (d && d.hidden === false) { e.preventDefault(); e.stopPropagation(); closeCourseDetail(true); return; }
      const imp = $('csImport');
      if (imp && imp.hidden === false) { e.preventDefault(); e.stopPropagation(); closeImport(); }
    });
    if ($('csAdd')) $('csAdd').addEventListener('click', addCourse);
    if ($('csName')) $('csName').addEventListener('keydown', e => { if (e.key === 'Enter') addCourse(); });
    if ($('noteInput')) $('noteInput').addEventListener('keydown', e => {
      if (e.key === 'Enter' && addNote(e.target.value)) e.target.value = '';
    });
    ['swSit', 'swNight', 'swWeather', 'swIdle'].forEach(id => {
      const el = $(id);
      if (!el) return;
      el.addEventListener('change', () => {
        const cfg = restCfg();
        cfg.sit = !!($('swSit') && $('swSit').checked);
        cfg.night = !!($('swNight') && $('swNight').checked);
        cfg.weather = !!($('swWeather') && $('swWeather').checked);
        cfg.idle = !!($('swIdle') && $('swIdle').checked);
        saveDB();
        syncRestSwitches();
        loadWeather(true);
        showBubble(cfg.idle ? '已保存' : '已保存，待机时它不动了', 1400);
      });
    });
    if ($('swAuto')) $('swAuto').addEventListener('change', applyAutoSwitch);
    refreshMoreCounts();
  }

  /* ================= 开机自启（设置面板开关） =================
     真正读写 HKCU\...\Run 的是 main.py（托盘与面板共用同一套函数）；
     前端只负责展示和触发：后端写完会回读校验，失败返回 ok=false，
     这里把开关退回原状态，避免「界面显示开、注册表其实没写」。
     网页预览（无 pywebview）下没有 api，开关禁用并提示。 */
  let autoBusy = false;
  function autoSetUI(on, tip) {
    if ($('swAuto')) $('swAuto').checked = !!on;
    const s = $('moreAutoS');
    if (s) s.textContent = on ? '开' : '关';
    if (typeof tip === 'string' && $('autoTip')) $('autoTip').textContent = tip;
  }
  window.__autoState = () => ({
    checked: !!($('swAuto') && $('swAuto').checked),
    disabled: !!($('swAuto') && $('swAuto').disabled),
    tip: $('autoTip') ? $('autoTip').textContent : '',
    busy: autoBusy
  });
  function syncAutoSwitch() {
    const a = api();
    if (!a || !a.get_autostart) {
      autoSetUI(false, '网页预览模式下读不到启动项，请在桌面版里设置');
      if ($('swAuto')) $('swAuto').disabled = true;
      return;
    }
    if ($('swAuto')) $('swAuto').disabled = false;
    autoBusy = true;
    Promise.resolve(a.get_autostart()).then(r => {
      autoBusy = false;
      if (!r || r.ok === false) {
        autoSetUI(false, '读取失败：' + ((r && r.err) || '未知错误'));
        return;
      }
      autoSetUI(!!r.on, r.on ? '已开启：登录 Windows 后会自动启动' : '已关闭：需要手动打开');
    }).catch(e => {
      autoBusy = false;
      autoSetUI(false, '读取失败：' + e);
    });
  }
  function applyAutoSwitch() {
    const a = api();
    const el = $('swAuto');
    if (!a || !a.set_autostart_state) {
      autoSetUI(false, '网页预览模式下不能改启动项，请在桌面版里设置');
      return;
    }
    if (autoBusy) return;                  // 上一次还没回来，忽略抖动
    const want = !!(el && el.checked);
    autoBusy = true;
    if (el) el.disabled = true;
    if ($('autoTip')) $('autoTip').textContent = '正在写入…';
    Promise.resolve(a.set_autostart_state(want)).then(r => {
      autoBusy = false;
      if (el) el.disabled = false;
      if (r && r.ok) {
        autoSetUI(!!r.on, r.on ? '已开启：登录 Windows 后会自动启动' : '已关闭：需要手动打开');
        showBubble(r.on ? '好耶，开机就能见到我' : '那…要记得自己来找我哦', 2000);
      } else {
        autoSetUI(r ? !!r.on : !want, '没能写入启动项' + ((r && r.err) ? '（' + r.err + '）' : '') + '，已保持原设置');
      }
    }).catch(e => {
      autoBusy = false;
      if (el) el.disabled = false;
      autoSetUI(!want, '写入失败：' + e + '，已保持原设置');
    });
  }

  /* ================= 聊天（接 LLM） =================
     走原生 Api.chat()（见 main.py），前端不直接 fetch：
     WebView2 里跨域会被 CORS 拦，密钥也不该出现在页面上下文里。
     任何 OpenAI 兼容接口都行（DeepSeek / 通义 / Kimi / 本地 Ollama）。
     模型回一句【情绪】xxx，前端解析标签去驱动表情和动作 —— 这就是
     Open-LLM-VTuber 那套「情绪标签驱动」的最小可用版。 */
  const EMOTE_ALIAS = {
    '开心': '开心兴奋', '高兴': '开心兴奋', '快乐': '开心兴奋', '兴奋': '开心兴奋', '笑': '开心兴奋',
    '喜欢': '爱心眼', '爱': '爱心眼', '心动': '心跳', '害羞': '脸红', '脸红': '脸红', '脸红红': '脸红',
    '好奇': '问号', '疑惑': '问号', '疑问': '问号', '惊讶': '感叹号', '吃惊': '感叹号',
    '难过': '悲伤', '伤心': '悲伤', '低落': '悲伤', '委屈': '哭', '哭': '哭', '想哭': '哭',
    '累': '闭眼口水', '困': '闭眼口水', '疲惫': '闭眼口水', '放松': '闭眼口水',
    '生气': '生气', '恼': '生气', '不爽': '生气', '凶': '生气',
    '无奈': '流汗', '尴尬': '流汗', '无语': '流汗', '汗': '流汗',
    '晕': '晕晕', '困惑': '晕晕', '发呆': '呆呆眼', '放空': '呆呆眼', '呆': '呆呆眼',
    '调皮': '调皮', '坏笑': '调皮', '吐舌': '吐舌', '略': '吐舌',
    '认真': '星星眼', '期待': '星星眼', '崇拜': '星星眼', '亮': '星星眼'
  };
  const EMOTE_ACT = {
    '开心兴奋': 'selfie', '星星眼': 'selfieQuick', '爱心眼': 'selfie', '脸红': 'openLid',
    '调皮': 'bubble', '吐舌': 'bubble', '心跳': 'selfieQuick', '感叹号': 'openLid',
    // 生气/哭/晕晕原来配 splash，但 splash 没画面，换成有画面的动作
    '生气': 'selfie', '哭': 'ketchup', '悲伤': 'ketchup', '流汗': 'ketchup',
    '呆呆眼': 'ketchup', '晕晕': 'bubble', '闭眼口水': 'bubble', '问号': 'openLid'
  };

  const CHAT_PERSONA = [
    '你是「鲸鱼娘」，住在用户桌面上的小小鲸鱼娘桌宠，不是 AI 助手。',
    '用户叫鱼汤，是学生。说话口语化、简短、有点黏人，像熟悉的朋友，偶尔撒娇。',
    '硬性要求：',
    '1. 每次回复不超过 45 个汉字。不要分点、不要 markdown、不要旁白和括号解释。',
    '2. 回复开头必须写一个情绪标签，格式是【情绪】，只写一个。',
    '3. 情绪只能从这些里选：开心兴奋、星星眼、爱心眼、脸红、调皮、吐舌、心跳、感叹号、生气、哭、悲伤、流汗、呆呆眼、晕晕、闭眼口水、问号。',
    '4. 标签后面直接说话，不要复述标签，也不要描述动作。',
    '示例：【开心兴奋】今天也别熬太晚哦，我陪你。'
  ].join('\n');

  function chatCfg() {
    DB.chatCfg = DB.chatCfg || {};
    const c = DB.chatCfg;
    if (c.base === undefined) c.base = '';
    if (c.key === undefined) c.key = '';
    if (c.model === undefined) c.model = '';
    return c;
  }
  let keySaved = false;          // 密钥是否已经加密存在本地（由原生侧告知，页面拿不到明文）
  function refreshKeyState() {
    const a = api();
    if (!a || typeof a.has_key !== 'function') return Promise.resolve(false);
    return Promise.resolve(a.has_key()).then(r => {
      keySaved = !!(r && r.has);
      const hint = $('cfgKeyHint');
      if (hint) hint.textContent = keySaved
        ? '已保存（留空不改）。用 Windows 凭据加密单独存，不写进 data.json'
        : '密钥用 Windows 凭据加密单独存，不写进 data.json';
      return keySaved;
    }).catch(() => false);
  }

  // 旧版把 key 明文存在 data.json：搬到 DPAPI 密文里，然后抹掉明文。
  // 必须在 pywebview 桥就绪之后再跑，否则 api() 还是 null。
  function migrateChatKey() {
    const a = api();
    if (!a || typeof a.set_key !== 'function') return Promise.resolve(false);
    const c = chatCfg();
    if (!c.key) return refreshKeyState();
    return Promise.resolve(a.set_key(c.key)).then(r => {
      if (r && r.ok) { c.key = ''; saveDB(); }
      return refreshKeyState();
    }).catch(() => refreshKeyState());
  }

  function chatReady() {
    const c = chatCfg();
    return !!(c.base && c.model && (c.key || keySaved));
  }
  function getChat() { DB.chat = DB.chat || []; return DB.chat; }

  function pushMsg(role, text) {
    const arr = getChat();
    arr.push({ role: role, text: String(text || '').slice(0, 900), at: new Date().toISOString() });
    if (arr.length > 60) DB.chat = arr.slice(-60);
    saveDB();
  }

  function stripEmoteTag(t) {
    return String(t || '').replace(/^\s*[【\[（(]([^】\]）)]{1,8})[】\]）)]\s*/, '').trim();
  }
  function emoteOf(text) {
    const m = String(text || '').match(/^\s*[【\[（(]([^】\]）)]{1,8})[】\]）)]/);
    if (!m) return null;
    const raw = m[1].trim();
    if (EMOTES.indexOf(raw) >= 0) return raw;
    if (EMOTE_ALIAS[raw]) return EMOTE_ALIAS[raw];
    for (const k in EMOTE_ALIAS) if (raw.indexOf(k) >= 0) return EMOTE_ALIAS[k];
    return null;
  }

  function chatRender() {
    const log = $('chatLog');
    if (!log) return;
    const arr = getChat();
    if (!arr.length) {
      log.innerHTML = '<div class="msg sys">和它说说话吧，它会记住聊过什么</div>';
      return;
    }
    log.innerHTML = arr.map(m => {
      if (m.role === 'user') return '<div class="msg me">' + esc(m.text) + '</div>';
      if (m.role === 'err') return '<div class="msg err">' + esc(m.text) + '</div>';
      return '<div class="msg pet">' + esc(stripEmoteTag(m.text)) + '</div>';
    }).join('');
    log.scrollTop = log.scrollHeight;
  }

  /* 把本地状态一并塞进系统提示，模型才能说出「你还有 3 条待办」这种话 */
  function chatContext(query) {
    const t = new Date();
    const hh = t.getHours();
    const bits = ['现在是 ' + (t.getMonth() + 1) + ' 月 ' + t.getDate() + ' 日 ' +
    (hh < 5 ? '凌晨' : hh < 12 ? '上午' : hh < 18 ? '下午' : '晚上') +
    ' ' + pad(hh) + ':' + pad(t.getMinutes())];
    const u = userAffect();
    const lv = userAffectLevel(u);
    bits.push(moodContext());
    if (lv) {
      bits.push('[对方状态] ' + (lv === 'severe'
        ? '情绪很糟，先接住情绪，别讲道理、别开玩笑、别推销功能'
        : '情绪偏低，语气放缓，少玩梗，别追问细节') +
        '（依据：' + (u.evidence || '近期表达') + '）');
    }
    const core = memCoreText();
    if (core) bits.push('[核心记忆] ' + core);
    const recalled = memRecall(query, MEM_RECALL_N);
    if (recalled.length) bits.push('[相关回忆] ' + memRecallText(recalled));
    const legacy = memObj().items.find(it => it.kind === 'legacy');
    if (legacy && recalled.indexOf(legacy) < 0) bits.push('[旧摘要] ' + legacy.text);
    const und = (DB.todos || []).filter(x => !x.done).length;
    if (und) bits.push('今天还有 ' + und + ' 条待办没做完');
    const tasks = getTasks();
    if (tasks.length) {
      const done = tasks.filter(x => taskDone(x, todayKey())).length;
      bits.push('打卡 ' + done + '/' + tasks.length);
    }
    const dues = (DB.dues || []).filter(d => dayDiff(d.date) >= 0)
      .sort((a, b) => String(a.date).localeCompare(String(b.date)));
    if (dues.length && dues[0]) bits.push('最近的倒数日「' + dues[0].name + '」还有 ' + dayDiff(dues[0].date) + ' 天');
    const fm = focusMinsOn(todayKey());
    if (fm) bits.push('今天已经专注 ' + fm + ' 分钟');
    return bits.join('；') + '。';
  }

  let chatBusy = false;
  let chatTurns = 0;         // 成功回复的轮数，用来决定什么时候压记忆

  /* ================= 结构化长期记忆（v111，从 v103 合回） =================
     旧版 chatMemo 是 480 字摘要整段注入，越聊越糊。现在改成：
     核心画像常驻 + 经历条目按当前话题召回 top 4；每条带时间、类型、来源。
     不引入向量库：80 条规模用中文 bigram + 标签 + 时间衰减就够。 */
  function chatMemo() {
    DB.chatMemo = DB.chatMemo || '';
    return DB.chatMemo;
  }

  function memTrim(s, n) {
    s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
    return s.length > n ? s.slice(0, n) : s;
  }

  function memId() {
    return 'm_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  function memNormItem(x) {
    if (!x || typeof x.text !== 'string') return null;
    const text = memTrim(x.text, 80);
    if (text.length < 2) return null;
    const kind = MEM_KINDS.indexOf(x.kind) >= 0 ? x.kind : 'fact';
    const tags = Array.isArray(x.tags)
      ? x.tags.map(t => memTrim(t, 12)).filter(Boolean).slice(0, 4) : [];
    const aliases = Array.isArray(x.aliases)
      ? x.aliases.map(t => memTrim(t, 12)).filter(Boolean).slice(0, 5) : [];
    return {
      id: typeof x.id === 'string' && x.id ? x.id : memId(),
      text: text,
      kind: kind,
      tags: tags,
      aliases: aliases,
      confidence: Math.max(0, Math.min(1, Number(x.confidence) || 0.6)),
      weight: Math.max(1, Math.min(5, Number(x.weight) || 3)),
      createdAt: typeof x.createdAt === 'string' && x.createdAt
        ? x.createdAt : new Date().toISOString(),
      lastUsedAt: typeof x.lastUsedAt === 'string' ? x.lastUsedAt : null,
      uses: Math.max(0, Number(x.uses) || 0),
      source: typeof x.source === 'string' && x.source ? x.source : 'chat',
      expiresAt: typeof x.expiresAt === 'string' ? x.expiresAt : null
    };
  }

  function memNorm(raw, legacy) {
    raw = raw && typeof raw === 'object' ? raw : {};
    const rc = raw.core && typeof raw.core === 'object' ? raw.core : {};
    const strings = (v, n) => (Array.isArray(v) ? v.map(x => memTrim(x, 24)).filter(Boolean).slice(0, n) : []);
    const core = {
      name: memTrim(rc.name, 20),
      city: memTrim(rc.city, 20),
      school: memTrim(rc.school, 30),
      major: memTrim(rc.major, 30),
      preferences: strings(rc.preferences, 8),
      taboos: strings(rc.taboos, 8),
      dates: Array.isArray(rc.dates) ? rc.dates.map(d => ({
        label: memTrim(d && d.label, 12), date: memTrim(d && d.date, 10)
      })).filter(d => d.label && d.date).slice(0, 6) : []
    };
    const items = (Array.isArray(raw.items) ? raw.items : [])
      .map(memNormItem).filter(Boolean).slice(-MEM_MAX);
    const out = { core: core, items: items, version: 1, legacyMigrated: !!raw.legacyMigrated };
    // 旧 chatMemo 只迁移一次；用户删掉后不会每次启动又长回来
    if (!out.legacyMigrated && legacy) {
      out.items.push(memNormItem({
        id: 'legacy-chatmemo', text: legacy, kind: 'legacy', tags: ['旧摘要'],
        weight: 4, source: 'migrate', createdAt: new Date().toISOString()
      }));
      out.items = out.items.filter(Boolean).slice(-MEM_MAX);
      out.legacyMigrated = true;
    }
    return out;
  }

  function memObj() {
    DB.mem = memNorm(DB.mem, DB.chatMemo);
    return DB.mem;
  }

  function memCoreText() {
    const c = memObj().core, bits = [];
    if (c.name) bits.push(c.name);
    if (c.city) bits.push('在' + c.city);
    if (c.school) bits.push(c.school);
    if (c.major) bits.push(c.major);
    if (c.preferences.length) bits.push('偏好：' + c.preferences.join('、'));
    if (c.taboos.length) bits.push('禁忌：' + c.taboos.join('、'));
    if (c.dates.length) bits.push('重要日期：' + c.dates.map(d => d.label + ' ' + d.date).join('、'));
    return memTrim(bits.join('；'), MEM_CORE_MAX);
  }

  function memTokens(s) {
    const clean = String(s || '').toLowerCase()
      .replace(/[^\u4e00-\u9fa5a-z0-9]+/g, ' ').trim();
    const out = new Set();
    clean.split(/\s+/).forEach(p => {
      if (!p) return;
      if (/^[a-z0-9]+$/.test(p)) { out.add(p); return; }
      if (p.length === 1) { out.add(p); return; }
      for (let i = 0; i < p.length - 1; i++) out.add(p.slice(i, i + 2));
    });
    return out;
  }

  function memJaccard(a, b) {
    const A = memTokens(a), B = memTokens(b);
    if (!A.size || !B.size) return 0;
    let hit = 0;
    A.forEach(t => { if (B.has(t)) hit++; });
    return hit / (A.size + B.size - hit);
  }

  function memFindSimilar(text) {
    const cand = String(text || '');
    const neg = /不|没|别|无/.test(cand);
    return memObj().items.find(it => {
      if (it.text === cand) return true;
      if (neg !== /不|没|别|无/.test(it.text)) return false; // 防「喜欢/不喜欢」被误合并
      return memJaccard(it.text, cand) >= 0.82;
    }) || null;
  }

  function memPrune() {
    const m = memObj();
    while (m.items.length > MEM_MAX) {
      let worst = 0, worstScore = Infinity;
      m.items.forEach((it, i) => {
        const age = Math.max(0, (Date.now() - Date.parse(it.createdAt || 0)) / 864e5);
        const score = (Number(it.weight) || 3) * Math.pow(0.5, age / 60) + Math.log10(1 + (it.uses || 0));
        if (score < worstScore) { worstScore = score; worst = i; }
      });
      m.items.splice(worst, 1);
    }
  }

  function memAdd(text, kind, tags, weight, source, quiet, aliases, confidence) {
    const t = memTrim(text, 80);
    if (t.length < 2) return null;
    const it = memNormItem({
      text: t, kind: kind, tags: tags, aliases: aliases, weight: weight,
      confidence: confidence, source: source || 'manual'
    });
    if (!it) return null;
    memObj().items.push(it);
    memPrune();
    if (!quiet) { saveDB(); renderMemo(); }
    return it;
  }

  function memDel(id) {
    const m = memObj();
    const i = m.items.findIndex(x => x.id === id);
    if (i < 0) return false;
    m.items.splice(i, 1);
    saveDB(); renderMemo();
    return true;
  }

  function memTypeName(kind) {
    return ({ fact: '事实', preference: '偏好', episode: '经历', promise: '约定', legacy: '旧摘要' })[kind] || '记忆';
  }

  // 查询扩展：只处理高频生活词，不引入模型
  const MEM_SYNONYMS = {
    '外卖': ['点餐', '送餐', '忌口', '香菜'],
    '点餐': ['外卖', '忌口', '香菜'],
    '辣': ['忌口', '不吃', '微辣', '锅底'],
    '火锅': ['锅底', '辣', '忌口'],
    '咖啡': ['美式', '拿铁', '提神'],
    '提神': ['咖啡', '美式'],
    '猫毛': ['过敏', '掉毛'],
    '过敏': ['猫毛', '忌口'],
    '老家': ['湖北', '家乡', '籍贯'],
    '哪里人': ['湖北', '老家', '家乡'],
    '健身': ['训练', '练胸', '练背', '深蹲'],
    '跑步': ['膝盖', '腿疼', '深蹲'],
    '脚本': ['Python', '代码', '数据分析'],
    '熬夜': ['睡觉', '作息', '12点'],
    '上课': ['课表', '课程'],
    '有什么课': ['课表', '课程']
  };

  function memExpandQuery(q) {
    let s = q;
    Object.keys(MEM_SYNONYMS).forEach(k => {
      if (q.indexOf(k) >= 0) s += ' ' + MEM_SYNONYMS[k].join(' ');
    });
    return s;
  }

  function memRecall(query, n) {
    const q = String(query || '').trim();
    if (!q) return [];
    const qs = memTokens(memExpandQuery(q));
    const now = Date.now();
    const scored = [];
    memObj().items.forEach(it => {
      if (it.expiresAt && Date.parse(it.expiresAt) < now) return;
      const hay = it.text + ' ' + (it.tags || []).join(' ') + ' ' + (it.aliases || []).join(' ');
      const ts = memTokens(hay);
      let hit = 0;
      qs.forEach(t => { if (ts.has(t)) hit++; });
      const tagHit = (it.tags || []).filter(tag => tag && q.indexOf(tag) >= 0).length;
      const aliasHit = (it.aliases || []).filter(a => a && (q.indexOf(a) >= 0 || a.indexOf(q) >= 0)).length;
      if (!hit && !tagHit && !aliasHit) return;
      const age = Math.max(0, (now - Date.parse(it.createdAt || 0)) / 864e5);
      const recency = Math.pow(0.5, age / (it.kind === 'legacy' ? 90 : 30));
      const score = Math.min(6, hit) + aliasHit * 2 + tagHit * 1.2
        + (Number(it.weight) || 3) * 0.35 + recency * 1.0
        + Math.log10(1 + (it.uses || 0)) * 0.3
        + (Number(it.confidence) || 0.6) * 0.5;
      if (score < 2.2) return;
      scored.push({ it: it, score: score });
    });
    scored.sort((a, b) => b.score - a.score);
    const top = scored.slice(0, n || MEM_RECALL_N).map(x => x.it);
    if (top.length) {
      top.forEach(it => {
        it.uses = (it.uses || 0) + 1;
        it.lastUsedAt = new Date().toISOString();
      });
      saveDB();
    }
    return top;
  }

  function memRecallText(list) {
    return list.map(it => {
      const ds = String(it.createdAt || '').slice(0, 10);
      return (ds ? ds + '：' : '') + it.text;
    }).join('；');
  }

  function memMark(ok, reason, extra) {
    DB.memMeta = Object.assign({
      at: new Date().toISOString(), ok: !!ok, reason: reason || ''
    }, extra || {});
    saveDB();
    renderMemo();
    return DB.memMeta;
  }

  const MEM_EXTRACT_PROMPT = [
    '你在为桌宠「鲸鱼娘」整理长期记忆。',
    '只提取用户明确说过、以后仍然有用的事实：稳定偏好、禁忌、正在做的事、约定、重要日期。',
    '不要推断，不要编造；不要记录寒暄、一次性情绪、助手自己说的话。',
    '每条必须带 evidence：从用户原话里逐字摘出的短句，不能改写；找不到原句就不要输出这条。',
    'aliases 写 2–5 个用户可能用来问这件事的说法，帮助以后换词也能想起来。',
    '如果用户明确交代了画像字段（名字/城市/学校/专业/偏好/禁忌/日期），可另给 core 与 core_evidence；',
    'core 只填确定项，core_evidence 给每个字段对应的原话片段，没有原句就不要填。',
    '另外判断两件即时状态，不要混进 items：',
    'mood_delta：这段对话让桌宠心情怎么变，四个整数，每个 -20..20，没变化就给 0。',
    '  joy 开心/难过，arousal 活跃/犯困，intimacy 亲近，trust 信任；被夸、被陪可以小幅正，被骂、被冷落小幅负。',
    'user_state：用户此刻的情绪，valence -1..1、energy 0..1、distress 0..1、confidence 0..1；',
    '  evidence 必须逐字摘自用户原话；只是在陈述客观事实、没有情绪时 confidence 给 0，宁可不判。',
    '输出严格 JSON，不要 markdown，不要解释：',
    '{"items":[{"text":"不超过40个汉字","kind":"fact|preference|episode|promise","tags":["最多3个短标签"],"aliases":["最多4个同义说法"],"evidence":"用户原话片段","confidence":0.8,"importance":1,"expiresAt":null}],' +
      '"core":{"name":"","city":"","school":"","major":"","preferences":[],"taboos":[],"dates":[{"label":"","date":"YYYY-MM-DD"}]},' +
      '"core_evidence":{"name":"","city":"","school":"","major":"","preferences":"","taboos":"","dates":""},' +
      '"mood_delta":{"joy":0,"arousal":0,"intimacy":0,"trust":0},' +
      '"user_state":{"valence":0,"energy":0.5,"distress":0,"confidence":0,"evidence":""}}',
    'items 最多 3 条；importance 取 1–5；confidence 取 0–1；没有值得记的就返回 {"items":[]}。',
    'core 只在有把握时给，宁可不写；日期必须是 YYYY-MM-DD。'
  ].join('\n');

  function memLLM(msgs) {
    const a = api();
    if (!a || typeof a.chat !== 'function') return Promise.resolve({ ok: false, err: 'no-api' });
    try { return Promise.resolve(a.chat(msgs, chatCfg())); }
    catch (e) { return Promise.resolve({ ok: false, err: (e && e.message) || String(e) }); }
  }

  function memParseJSON(text) {
    let s = String(text || '').trim();
    s = s.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '');
    const a = s.indexOf('{'), b = s.lastIndexOf('}');
    if (a < 0 || b < a) return null;
    try { return JSON.parse(s.slice(a, b + 1)); } catch (e) { return null; }
  }

  function memItemValid(x, userText, mockMode) {
    if (!x || typeof x.text !== 'string') return null;
    const text = memTrim(x.text, 80);
    if (text.length < 2) return null;
    const evidence = memTrim(x.evidence, 60);
    if (!mockMode) {
      const evOk = evidence.length >= 2 && userText.indexOf(evidence) >= 0;
      const textOk = userText.indexOf(text) >= 0;
      if (!evOk && !textOk) return null;           // 找不到原话 = 模型编的
      if (x.confidence !== undefined && Number(x.confidence) < 0.5) return null;
    }
    let expiresAt = null;
    if (x.expiresAt) {
      const t = Date.parse(x.expiresAt);
      if (isFinite(t)) {
        if (t < Date.now()) return null;
        expiresAt = new Date(t).toISOString();
      }
    }
    return {
      text: text,
      kind: ['fact', 'preference', 'episode', 'promise'].indexOf(x.kind) >= 0 ? x.kind : 'fact',
      tags: Array.isArray(x.tags) ? x.tags.map(t => memTrim(t, 12)).filter(Boolean).slice(0, 4) : [],
      aliases: Array.isArray(x.aliases) ? x.aliases.map(t => memTrim(t, 12)).filter(Boolean).slice(0, 5) : [],
      confidence: x.confidence === undefined ? 0.6 : Math.max(0, Math.min(1, Number(x.confidence) || 0)),
      weight: x.importance,
      expiresAt: expiresAt
    };
  }

  /* 画像补丁：每个字段都要能在用户原话里找到证据，否则当模型猜的丢掉 */
  function memCoreApply(payload, userText, mockMode) {
    const c = payload && payload.core;
    if (!c || typeof c !== 'object') return 0;
    const user = String(userText || '');
    const ev = (payload.core_evidence && typeof payload.core_evidence === 'object') ? payload.core_evidence : {};
    const core = memObj().core;
    let n = 0;
    const okPair = (k, v) => {
      if (!v) return false;
      if (mockMode) return true;
      const e = memTrim(ev[k], 80);
      if (e.length < 2 || user.indexOf(e) < 0) return false;
      return user.indexOf(v) >= 0 || e.indexOf(v) >= 0;
    };
    ['name', 'city', 'school', 'major'].forEach(k => {
      if (typeof c[k] !== 'string') return;
      const v = memTrim(c[k], k === 'name' ? 20 : 30);
      if (!okPair(k, v)) return;
      if (core[k] !== v) { core[k] = v; n++; }
    });
    const addList = (k, list) => {
      if (!Array.isArray(list)) return;
      core[k] = core[k] || [];
      list.forEach(x => {
        const v = memTrim(x, 24);
        if (!okPair(k, v)) return;
        if (core[k].indexOf(v) < 0 && core[k].length < 8) { core[k].push(v); n++; }
      });
    };
    addList('preferences', c.preferences);
    addList('taboos', c.taboos);
    if (Array.isArray(c.dates)) {
      c.dates.forEach(d => {
        const label = memTrim(d && d.label, 12), date = memTrim(d && d.date, 10);
        if (!label || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return;
        if (!okPair('dates', label)) return;
        if (!core.dates.some(x => x.label === label)) { core.dates.push({ label: label, date: date }); n++; }
      });
      core.dates = core.dates.slice(0, 6);
    }
    return n;
  }

  function memApplyPayload(payload, userText, mockMode) {
    const out = { added: 0, skipped: 0, merged: 0, core: 0, mood: 0, user: 0 };
    if (!payload) return out;
    out.core = memCoreApply(payload, userText, mockMode);
    // 心情增量：模型只给 -20..20 的整数，moodApply 内部再按单次上限收一次
    if (payload.mood_delta && typeof payload.mood_delta === 'object') {
      const d = payload.mood_delta;
      const hit = ['joy', 'arousal', 'intimacy', 'trust']
        .some(k => Math.abs(Number(d[k]) || 0) >= 1);
      if (hit) { moodApply(d); out.mood = 1; }
    }
    // 对方状态：evidence 必须能在原话里找到，否则当作模型猜的，不写
    if (payload.user_state && userAffectApply(payload, userText)) out.user = 1;
    if (!Array.isArray(payload.items)) return out;
    payload.items.slice(0, 3).forEach(x => {
      const v = memItemValid(x, String(userText || ''), !!mockMode);
      if (!v) { out.skipped++; return; }
      const dup = memFindSimilar(v.text);
      if (dup) {
        dup.aliases = Array.from(new Set((dup.aliases || []).concat(v.aliases))).slice(0, 5);
        dup.tags = Array.from(new Set((dup.tags || []).concat(v.tags))).slice(0, 4);
        dup.weight = Math.max(Number(dup.weight) || 3, Number(v.weight) || 3);
        dup.confidence = Math.max(Number(dup.confidence) || 0.6, v.confidence);
        out.merged++; out.skipped++;
        return;
      }
      const addedIt = memAdd(v.text, v.kind, v.tags, v.weight, 'chat', true, v.aliases, v.confidence);
      if (addedIt) addedIt.expiresAt = v.expiresAt;
      out.added++;
    });
    if (out.added || out.merged || out.core) { saveDB(); renderMemo(); }
    return out;
  }

  function memExtract() {
    const recent = getChat().filter(m => m.role === 'user' || m.role === 'pet').slice(-6);
    if (recent.length < 2) return Promise.resolve({ ok: false, reason: 'few-turns' });
    if (!chatReady()) return Promise.resolve({ ok: false, reason: 'no-api' });
    const lines = recent.map(m =>
      (m.role === 'user' ? '用户：' : '桌宠：') + stripEmoteTag(m.text)).join('\n');
    const userText = recent.filter(m => m.role === 'user')
      .map(m => stripEmoteTag(m.text)).join('\n');
    const existing = memObj().items.slice(-12).map(it => it.text).join('；');
    const msgs = [
      { role: 'system', content: MEM_EXTRACT_PROMPT },
      { role: 'user', content: (existing ? '已有记忆（不要重复）：' + existing + '\n\n' : '') + '新的对话：\n' + lines }
    ];
    return memLLM(msgs).then(r => {
      if (!r || !r.ok) {
        memMark(false, (r && r.err) || 'llm-failed');
        return { ok: false, reason: (r && r.err) || 'llm-failed' };
      }
      const payload = memParseJSON(r.text);
      if (!payload) {
        memMark(false, 'bad-json');
        return { ok: false, reason: 'bad-json' };
      }
      const out = memApplyPayload(payload, userText, false);
      memMark(true, '', { added: out.added, merged: out.merged, skipped: out.skipped, core: out.core });
      return Object.assign({ ok: true }, out);
    }).catch(e => {
      memMark(false, (e && e.message) || 'extract-error');
      return { ok: false, reason: (e && e.message) || 'extract-error' };
    });
  }

  function memStatusText() {
    const s = DB.memMeta || {};
    if (!s.at) return '还没整理过；聊满 6 轮或说「记住…」会整理一次';
    const d = new Date(s.at);
    const hh = pad(d.getHours()) + ':' + pad(d.getMinutes());
    if (s.reason === 'forgot') return '已清空 · ' + hh;
    if (!s.ok) return '上次整理失败：' + (s.reason || '未知') + ' · ' + hh + '（聊天照常，记忆没写进去）';
    const bits = [];
    if (s.added) bits.push('+' + s.added + ' 条');
    if (s.merged) bits.push('合并 ' + s.merged);
    if (s.core) bits.push('画像 +' + s.core);
    return '上次整理：' + (bits.join('，') || '没有新内容') + ' · ' + hh;
  }

  function renderMemo() {
    const box = $('memList');
    if (!box) return;
    const m = memObj();
    const core = memCoreText();
    const arr = m.items.slice().reverse();
    let html = '';
    if (core) html += '<div class="memcore"><b>核心</b><span>' + esc(core) + '</span></div>';
    if (!arr.length) {
      html += '<div class="memo empty">还没有攒下什么记忆</div>';
    } else {
      html += arr.slice(0, 30).map(it =>
        '<div class="memitem" data-memid="' + esc(it.id) + '">' +
        '<span class="memtag">' + esc(memTypeName(it.kind)) + '</span>' +
        '<span class="memtxt">' + esc(it.text) + '</span>' +
        '<button type="button" class="memdel" data-memdel="' + esc(it.id) + '" title="忘掉这条">×</button>' +
        '</div>').join('');
    }
    box.innerHTML = html;
    const cnt = $('memCount');
    if (cnt) cnt.textContent = m.items.length ? m.items.length + ' 条' : '空';
    const st = $('memStatus');
    if (st) st.textContent = memStatusText();
  }

  function refreshMemo() {
    return memExtract();
  }

  /* 诊断钩子：只读排查 + 离线回放抽取（与 __memo 同类，纯本地页面可见） */
  window.__memProbe = function (q) {
    return {
      core: memCoreText(),
      items: memObj().items.map(it => ({ t: it.text, k: it.kind, w: it.weight, u: it.uses || 0 })),
      recall: memRecallText(memRecall(q || '', MEM_RECALL_N)),
      context: chatContext(q || ''),
      status: memStatusText()
    };
  };
  window.__memApply = function (payload, userText) {
    const out = memApplyPayload(payload, userText || '', true);
    memMark(true, '', { added: out.added, merged: out.merged, skipped: out.skipped, core: out.core });
    return out;
  };

  /* ================= 用户状态（v112，从 v103 合回） =================
     只描述「对方现在怎么样」：valence 情绪 / energy 精力 / distress 痛苦。
     读的时候按 6 小时半衰期回中性，不写盘；写只认两种来源：
     抽取结果（必须能在原话里找到 evidence）和明确关键词。 */
  const USER_AFFECT_DECAY_H = 6;

  function userNorm(u) {
    u = u && typeof u === 'object' ? u : {};
    const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, Number(v) || 0));
    return {
      valence: clamp(u.valence, -1, 1),
      energy: u.energy === undefined ? 0.5 : clamp(u.energy, 0, 1),
      distress: clamp(u.distress, 0, 1),
      confidence: clamp(u.confidence, 0, 1),
      source: typeof u.source === 'string' ? u.source : 'none',
      evidence: memTrim(u.evidence, 60),
      at: typeof u.at === 'string' ? u.at : '',
      lastChatAt: Math.max(0, Number(u.lastChatAt) || 0)
    };
  }

  function userAffect() {
    const u = userNorm(DB.user);
    const at = Date.parse(u.at || '');
    if (!isFinite(at)) return u;
    const ageH = Math.max(0, (Date.now() - at) / 3600000);
    if (ageH < 0.1) return u;
    const f = Math.pow(0.5, ageH / USER_AFFECT_DECAY_H);
    u.valence *= f;
    u.distress *= f;
    u.energy = 0.5 + (u.energy - 0.5) * f;
    u.confidence *= f;
    return u;
  }

  function userAffectSet(o, source) {
    DB.user = userNorm(Object.assign({}, DB.user || {}, o, {
      source: source || 'llm',
      at: new Date().toISOString()
    }));
    saveDB();
    return userAffect();
  }

  function userAffectApply(payload, userText) {
    const s = payload && payload.user_state;
    if (!s || typeof s !== 'object') return null;
    const evidence = memTrim(s.evidence, 60);
    const conf = Math.max(0, Math.min(1, Number(s.confidence) || 0));
    if (conf < 0.4) return null;
    // evidence 必须能在用户原话里找到；找不到就当作模型猜测，不写
    if (!evidence || String(userText || '').indexOf(evidence) < 0) return null;
    const before = userAffect();
    return userAffectSet({
      valence: s.valence,
      energy: s.energy,
      distress: s.distress,
      confidence: conf,
      evidence: evidence,
      lastChatAt: before.lastChatAt
    }, 'llm');
  }

  function userAffectKeyword(text) {
    const t = String(text || '');
    let o = null;
    if (/不想活|想死|自杀|活不下去|结束生命|伤害自己/.test(t)) {
      o = { valence: -0.95, distress: 0.95, energy: 0.2, confidence: 0.9, evidence: t.slice(0, 40) };
    } else if (/崩溃|撑不住|快疯了|难受死|想哭|压力好大|特别焦虑|整晚睡不着/.test(t)) {
      o = { valence: -0.65, distress: 0.55, energy: 0.3, confidence: 0.65, evidence: t.slice(0, 40) };
    } else if (/好累|累死|烦死|不开心|有点丧|没精神/.test(t)) {
      o = { valence: -0.4, distress: 0.25, energy: 0.35, confidence: 0.5, evidence: t.slice(0, 40) };
    } else if (/太好了|好开心|顺利|搞定了|舒服/.test(t)) {
      o = { valence: 0.45, distress: 0, energy: 0.7, confidence: 0.5, evidence: t.slice(0, 40) };
    }
    if (!o) return null;
    const cur = userAffect();
    // 明确的严重表达优先；普通负向不覆盖 30 分钟内更可信的模型判断
    const freshLLM = cur.source === 'llm' && cur.confidence >= 0.7 &&
      isFinite(Date.parse(cur.at || '')) && Date.now() - Date.parse(cur.at) < 30 * 60000;
    if (freshLLM && o.distress < 0.8) return cur;
    return userAffectSet(Object.assign(o, { lastChatAt: cur.lastChatAt }), 'keyword');
  }

  function userAffectLevel(u) {
    u = u || userAffect();
    if (u.distress >= 0.8) return 'severe';
    if (u.distress >= 0.45 || u.valence <= -0.35) return 'low';
    return '';
  }

  /* ================= 四维心情（v112，从 v103 合回） =================
     joy/arousal 是 -100..100 的即时情绪，intimacy/trust 是 0..100 的慢变量。
     只做「有惯性」的加减和回落，不训练模型。 */
  const MOOD_DECAY = { joy: 1.6, arousal: 2.0, trust: 0.75, intimacy: 0.4 };
  const MOOD_BASE = { joy: 0, arousal: 0, trust: 10, intimacy: 10 };

  function moodNorm(m) {
    m = m || {};
    const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, Number(v) || 0));
    return {
      joy: clamp(m.joy, -100, 100),
      arousal: clamp(m.arousal, -100, 100),
      intimacy: clamp(m.intimacy, 0, 100),
      trust: clamp(m.trust, 0, 100),
      at: typeof m.at === 'string' ? m.at : ''
    };
  }

  function moodObj() {
    DB.mood = moodNorm(DB.mood);
    return DB.mood;
  }

  function moodClamp(v, lo, hi) {
    v = Number(v) || 0;
    return Math.max(lo, Math.min(hi, v));
  }

  function moodToward(v, target, step) {
    if (v > target) return Math.max(target, v - step);
    if (v < target) return Math.min(target, v + step);
    return v;
  }

  function moodTick(hours) {
    const h = Math.max(0, Number(hours) || 0);
    const m = moodObj();
    if (h <= 0) return moodSnapshot();
    m.joy = moodToward(m.joy, MOOD_BASE.joy, MOOD_DECAY.joy * h);
    m.arousal = moodToward(m.arousal, MOOD_BASE.arousal, MOOD_DECAY.arousal * h);
    m.trust = moodToward(m.trust, MOOD_BASE.trust, MOOD_DECAY.trust * h / 24);
    m.intimacy = moodToward(m.intimacy, MOOD_BASE.intimacy, MOOD_DECAY.intimacy * h / 24);
    m.at = new Date().toISOString();
    saveDB();
    renderMood();
    return moodSnapshot();
  }

  // 启动/定时调用：按上次落盘时间补算，最多补 30 天
  function moodTickFromNow() {
    const m = moodObj();
    const at = Date.parse(m.at || '');
    if (!isFinite(at)) { m.at = new Date().toISOString(); return moodSnapshot(); }
    const h = Math.min(720, (Date.now() - at) / 3600000);
    if (h < 0.05) return moodSnapshot();
    return moodTick(h);
  }

  function moodApply(delta) {
    delta = delta || {};
    const m = moodObj();
    const d = {
      joy: Number(delta.joy) || 0,
      arousal: Number(delta.arousal) || 0,
      intimacy: Number(delta.intimacy) || 0,
      trust: Number(delta.trust) || 0
    };
    if (!d.joy && !d.arousal && !d.intimacy && !d.trust) return moodSnapshot();
    // 单次刺激封顶，防止一口气把心情打穿
    const cap = (v, n) => Math.max(-n, Math.min(n, v));
    m.joy = moodClamp(m.joy + cap(d.joy, 30), -100, 100);
    m.arousal = moodClamp(m.arousal + cap(d.arousal, 30), -100, 100);
    m.intimacy = moodClamp(m.intimacy + cap(d.intimacy, 8), 0, 100);
    m.trust = moodClamp(m.trust + cap(d.trust, 6), 0, 100);
    m.at = new Date().toISOString();
    saveDB();
    renderMood();
    return moodSnapshot();
  }

  function moodLabel(m) {
    m = m || moodObj();
    if (m.joy <= -45) return '低落';
    if (m.joy <= -20) return '有点闷';
    if (m.arousal <= -40) return '犯困';
    if (m.joy >= 45) return '开心';
    if (m.joy >= 20) return '还不错';
    if (m.arousal >= 35) return '有点亢奋';
    return '平静';
  }

  // 关系阶段由好感 + trust 共同决定
  function relStage() {
    const v = affVal(), m = moodObj(), base = affLevel().name;
    if (m.trust <= 20 && v >= 60) return base + '·有点小心';
    if (m.intimacy >= 75 && m.trust >= 55) return base + '·黏人';
    if (m.trust >= 60 && v >= 40) return base + '·信你';
    return base;
  }

  function moodTone() {
    const m = moodObj();
    if (m.joy <= -35) return '先关心对方，少撒娇，句子短一点';
    if (m.arousal <= -45) return '别拉着玩，回复短，允许走神';
    if (m.intimacy >= 75 && m.trust >= 55) return '可以亲近一点，但别刷屏';
    if (m.trust < 25) return '保持礼貌，不追问隐私，不替对方做决定';
    if (m.joy >= 45) return '轻快一点，可以开点小玩笑';
    return '自然聊天，不用刻意热情';
  }

  function moodContext() {
    const m = moodObj();
    return '[当前心情] 开心 ' + Math.round(m.joy) + '，活跃 ' + Math.round(m.arousal) +
      '，亲近 ' + Math.round(m.intimacy) + '，信任 ' + Math.round(m.trust) +
      '（' + moodLabel(m) + '）；关系「' + relStage() + '」；语气：' + moodTone();
  }

  function renderMood() {
    const el = $('moodText');
    if (!el) return;
    el.textContent = '今天：' + moodLabel() + ' · ' + relStage();
    const dot = $('moodDot');
    if (dot) {
      const m = moodObj();
      dot.className = m.joy >= 25 ? 'warm'
        : (m.joy <= -20 ? 'low' : (m.arousal <= -40 ? 'cool' : ''));
    }
  }

  function moodSnapshot() {
    const m = moodObj();
    return {
      joy: Math.round(m.joy), arousal: Math.round(m.arousal),
      intimacy: Math.round(m.intimacy), trust: Math.round(m.trust),
      label: moodLabel(m), stage: relStage(),
      context: moodContext(), tone: moodTone(),
      rendered: ($('moodText') || {}).textContent || ''
    };
  }

  /* ================= 情感关心（v112，从 v103 合回） =================
     资格只看用户状态：负向 + 4 小时没聊天 + 人在电脑前 + 不在专注/安静时段。
     每天最多 2 次，同一级别一天只提一次。 */
  const CARE_DAY_CAP = 2;
  const CARE_MIN_GAP = 90 * 60000;
  const CARE_IDLE_MS = 4 * 3600000;
  let presenceMock = null;
  let presenceLive = { ok: false, state: 'unknown', idleSec: 0, at: 0 };

  function careCfg() { return restCfg().care !== false; }

  function fallbackPresence() {
    const idleMin = Math.max(0, (Date.now() - restLastActive) / 60000);
    return {
      ok: false, idleSec: Math.round(idleMin * 60),
      state: idleMin < 5 ? 'atDesk' : (idleMin < 30 ? 'away' : 'sleep'),
      at: Date.now()
    };
  }

  function currentPresence() {
    if (presenceMock) return presenceMock;
    if (presenceLive.ok && Date.now() - presenceLive.at < 5 * 60000) return presenceLive;
    return fallbackPresence();
  }

  function pollPresence() {
    const a = api();
    if (!a || typeof a.presence !== 'function') return Promise.resolve(fallbackPresence());
    return Promise.resolve(a.presence()).then(r => {
      presenceLive = (r && r.ok)
        ? { ok: true, state: r.state || 'unknown', idleSec: Number(r.idleSec) || 0, at: Date.now() }
        : fallbackPresence();
      return presenceLive;
    }).catch(() => (presenceLive = fallbackPresence()));
  }

  function careDay() {
    DB.care = DB.care || {};
    const c = DB.care;
    const today = todayKey();
    if (c.day !== today) {
      c.day = today; c.count = 0; c.lastAt = 0;
      c.done = {}; c.doneLevels = {};
      saveDB();
    }
    if (typeof c.count !== 'number') c.count = 0;
    if (typeof c.lastAt !== 'number') c.lastAt = 0;
    if (typeof c.lastInteractAt !== 'number') c.lastInteractAt = 0;
    if (typeof c.lastUserChatAt !== 'number') c.lastUserChatAt = 0;
    if (typeof c.mutedUntil !== 'number') c.mutedUntil = 0;
    if (!c.done || typeof c.done !== 'object') c.done = {};
    if (!c.doneLevels || typeof c.doneLevels !== 'object') c.doneLevels = {};
    return c;
  }

  function careTouch() {
    const c = careDay();
    c.lastInteractAt = Date.now();
    saveDB();
  }

  function careUserChat() {
    const c = careDay();
    c.lastUserChatAt = Date.now();
    DB.user = userNorm(DB.user);
    DB.user.lastChatAt = Date.now();
    saveDB();
  }

  function careIdleHours() {
    const c = careDay();
    if (!c.lastUserChatAt) return 999;
    return (Date.now() - c.lastUserChatAt) / 3600000;
  }

  function careText(level) {
    const lv = level || userAffectLevel();
    if (lv === 'severe') {
      return '我听见了，这一定很难熬。先别一个人扛，好吗？可以找身边信任的人说说；如果现在有危险，请先打 120 或 110。';
    }
    if (new Date().getHours() >= 22) return pick(['这么晚还没歇…今天是不是有点累？', '夜深了，别把话都憋在心里。']);
    return pick(['你今天好像有点闷，要不要歇十分钟？', '我在的，想说话就说，不想说也没关系。']);
  }

  // 返回 ok:false 就安静，不弹通知
  function careProbe() {
    const reject = reason => ({ ok: false, reason: reason });
    if (!careCfg()) return reject('off');
    const u = userAffect();
    const level = userAffectLevel(u);
    if (!level) return reject('user-ok');
    const c = careDay();
    if (c.mutedUntil && Date.now() < c.mutedUntil) return reject('muted');
    if (c.doneLevels[level] === todayKey()) return reject('done-today');
    if (c.count >= CARE_DAY_CAP) return reject('daily-cap');
    if (c.lastAt && Date.now() - c.lastAt < CARE_MIN_GAP) return reject('gap');
    if (careIdleHours() < 4) return reject('recent');
    if (isFocusing()) return reject('focus');
    const d = new Date(), h = d.getHours(), m = d.getMinutes();
    if (h < 8 || h > 22 || (h === 22 && m >= 30)) return reject('quiet-hours');
    if (currentPresence().state !== 'atDesk') return reject('away');
    return { ok: true, reason: '', level: level, text: careText(level) };
  }

  function careRespond(cmd) {
    const d = cmd === 'hug' ? { intimacy: 4, trust: 2, joy: 6 }
      : (cmd === 'okay' ? { intimacy: 1, trust: 1, joy: 2 } : {});
    if (Object.keys(d).length) moodApply(d);
    const c = careDay();
    if (cmd === 'mute') c.mutedUntil = Date.now() + 24 * 3600000;
    else {
      c.done[todayKey()] = cmd;
      if (cmd === 'okay') c.doneLevels[userAffectLevel() || 'low'] = todayKey();
    }
    saveDB();
    return d;
  }

  // 定时看一眼：够格就递一句话，不追问、不打断专注
  function careTick() {
    const r = careProbe();
    if (!r.ok) return r;
    showBubble(r.text, 9000);
    careRespond('okay');
    const c = careDay();
    c.count += 1; c.lastAt = Date.now();
    saveDB();
    return r;
  }

  /* 诊断钩子：不用真模型也能验心情/状态/关心 */
  window.__moodState = function () { return moodSnapshot(); };
  window.__moodSet = function (o) {
    o = o || {};
    DB.mood = moodNorm(o);
    DB.mood.at = new Date().toISOString();
    if (typeof o.aff === 'number') {
      DB.aff = DB.aff || {};
      DB.aff.v = Math.max(0, Math.min(100, o.aff));
    }
    saveDB(); renderMood(); renderBond();
    return moodSnapshot();
  };
  window.__moodTick = function (h) { return moodTick(h); };
  window.__moodApply = function (d) { return moodApply(d); };
  window.__userState = function () { return userAffect(); };
  window.__userSet = function (o) {
    o = o || {};
    const nour = userAffectSet(o, 'test');
    if (o.ageH !== undefined && DB.user) {   // 造「几小时前判的」，验衰减
      DB.user.at = new Date(Date.now() - Math.max(0, Number(o.ageH) || 0) * 3600000).toISOString();
      saveDB();
      return userAffect();
    }
    return nour;
  };
  window.__careRespond = function (cmd) { return careRespond(cmd); };
  window.__careState = function () { return careDay(); };
  window.__careProbe = function () { return careProbe(); };
  window.__presenceSet = function (state) {
    presenceMock = state ? { ok: true, state: state, idleSec: 0, at: Date.now() } : null;
    return currentPresence();
  };
  window.__carePrep = function (hours) {
    const c = careDay();
    c.lastUserChatAt = Date.now() - Math.max(0, Number(hours) || 0) * 3600000;
    c.count = 0; c.lastAt = 0; c.done = {}; c.doneLevels = {}; c.mutedUntil = 0;
    saveDB();
    return c;
  };
  window.__careTick = function () { return careTick(); };
  window.__fxState = function () {
    const f = $('fxFloat');
    return {
      running: fx.running, left: fx.left, total: fx.total, mode: fx.mode,
      endsAt: fx.endsAt, remain: fxRemain(),
      floatHidden: f ? f.hidden : null,
      floatText: f ? (f.textContent || '').replace(/\s+/g, '') : '',
      collapsed: document.body.classList.contains('collapsed'),
      view: (document.querySelector('.view.on') || {}).dataset
        ? document.querySelector('.view.on').dataset.view : ''
    };
  };
  window.__fxSet = function (sec, mode) {
    fxSetMode(mode || 'work', Math.max(1, Number(sec) || 60) / 60);
    fxRender();
    return window.__fxState();
  };
  window.__fxStart = function () { fxStartStop(); return window.__fxState(); };
  window.__fxWarp = function (sec) {
    if (fx.running) { fx.endsAt = Date.now() + Math.max(0, Number(sec) || 0) * 1000; fxResync(); }
    return window.__fxState();
  };
  window.__collapse = function (v) {
    toggleCollapse(typeof v === 'boolean' ? v : true);
    return document.body.classList.contains('collapsed');
  };
  window.__fxSound = function (v) {
    if (v !== undefined) { DB.fxSound = !!v; saveDB(); }
    const cb = $('fxSound');
    if (cb) cb.checked = fxSoundOn();
    return fxSoundOn();
  };
  window.__fxChime = function (kind) { return fxChime(kind || 'focus'); };

  /* 清空聊天记录（两步确认，防手滑） */
  let clearArmAt = 0;
  function clearChat() {
    const n = getChat().length;
    DB.chat = [];
    saveDB();
    chatRender();
    showBubble(n ? '清空了 ' + n + ' 条对话' : '本来就是空的', 1800);
  }

  /* ---- 流式渲染：原生侧边读 SSE 边调下面三个回调 ---- */
  let streamEl = null, streamText = '', streamCtx = null;

  function streamBegin() {
    streamText = '';
    const log = $('chatLog');
    if (!log) return;
    const t = log.querySelector('.typing');
    if (t) t.remove();
    streamEl = document.createElement('div');
    streamEl.className = 'msg pet streaming';
    streamEl.innerHTML = '<span class="stx"></span>';
    log.appendChild(streamEl);
    log.scrollTop = log.scrollHeight;
  }

  function streamClear() {
    if (streamEl && streamEl.parentNode) streamEl.parentNode.removeChild(streamEl);
    streamEl = null;
    streamText = '';
  }

  window.__chatChunk = function (t) {
    if (!streamEl) return;
    streamText += String(t || '');
    const tx = streamEl.querySelector('.stx');
    // 开头那个【情绪】标签先藏起来，等结束时统一处理
    if (tx) tx.textContent = stripEmoteTag(streamText);
    const log = $('chatLog');
    if (log) log.scrollTop = log.scrollHeight;
  };

  window.__chatDone = function (full) {
    const c = streamCtx;
    streamCtx = null;
    streamClear();
    if (!c) return;
    const text = String(full || streamText || '');
    pushMsg('pet', text);
    c.finish(text);
    chatRender();
    c.done();
  };

  window.__chatErr = function (msg) {
    const c = streamCtx;
    streamCtx = null;
    streamClear();
    if (!c) return;
    pushMsg('err', '没连上：' + String(msg || '未知错误'));
    setExp('流汗', 2200);
    chatRender();
    c.done();
  };

  /* 返回 true = 已经受理（调用方可以清空输入框）；false = 没受理，别清 */
  function chatSend(text) {
    const raw = String(text || '').trim();
    if (!raw) return false;
    // 对方开口了：重置关心计时，顺手抽一次情绪关键词
    careTouch();
    careUserChat();
    userAffectKeyword(raw);
    const cfgEl = $('chatCfg');
    if (!chatReady()) {
      // 情绪已经很糟的时候，先接住人，别急着推销「去填接口」
      if (userAffectLevel() === 'severe') { showBubble(careText('severe'), 9000); return false; }
      showBubble('先点右上角 ⚙ 填一下接口', 2400);
      if (cfgEl) cfgEl.hidden = false;
      return false;
    }
    if (chatBusy) { showBubble('等我回完这句…', 1200); return false; }
    chatBusy = true;

    pushMsg('user', raw);
    chatRender();
    const btn = $('chatSend');
    if (btn) btn.disabled = true;
    const log = $('chatLog');
    const tip = document.createElement('div');
    tip.className = 'msg pet typing';
    tip.innerHTML = '<span></span><span></span><span></span>';
    if (log) { log.appendChild(tip); log.scrollTop = log.scrollHeight; }

    const sys = CHAT_PERSONA + '\n\n[当前情况] ' + chatContext(raw);
    const msgs = [{ role: 'system', content: sys }];
    getChat().filter(m => m.role === 'user' || m.role === 'pet').slice(-12)
      .forEach(m => msgs.push({ role: m.role === 'user' ? 'user' : 'assistant', content: m.text }));

    const done = () => {
      chatBusy = false;
      if (btn) btn.disabled = false;
      const t = log && log.querySelector('.typing');
      if (t) t.remove();
    };

    // 收到回复后统一处理：表情、气泡、好感、记忆整理
    const finish = text => {
      const em = emoteOf(text);
      if (em) {
        setExp(em, 4200);
        const actName = EMOTE_ACT[em];
        if (actName) playMotion(actName, { onEnd: backToIdle });
      }
      showBubble(stripEmoteTag(text).slice(0, 46), 4200);
      bumpAffinity(1, 'chat');
      chatTurns++;
      // 每 6 轮整理一次；用户明说「记住」就立刻整理，不用等
      if (chatTurns % 6 === 0 || /记住|别忘|记一下/.test(raw)) refreshMemo();
    };

    const a = api();
    if (!a || (typeof a.chat !== 'function' && typeof a.chat_stream !== 'function')) {
      pushMsg('err', '这个版本没带聊天接口');
      chatRender(); done();
      return true;
    }

    // 优先流式：字一个个出来；原生侧没这个方法就退回一次性请求
    if (typeof a.chat_stream === 'function') {
      // 先铺好承载块再发请求，否则头几个 chunk 会因为没地方写被丢掉
      streamCtx = { finish: finish, done: done, raw: raw };
      streamBegin();
      let started = null;
      try { started = a.chat_stream(msgs, chatCfg()); }
      catch (e) { started = { ok: false, err: (e && e.message) || String(e) }; }
      if (started && started.ok === false) {
        streamCtx = null;
        streamClear();
        pushMsg('err', '没连上：' + (started.err || '未知错误'));
        chatRender(); done();
        return true;
      }
      return true;
    }

    let req = null;
    try { req = a.chat(msgs, chatCfg()); }
    catch (e) {                                  // 同步抛错：不兜住会一直显示「正在回复」
      pushMsg('err', '调用失败：' + ((e && e.message) || e));
      chatRender(); done();
      return true;
    }

    Promise.resolve(req).then(res => {
      if (!res || !res.ok) {
        pushMsg('err', '没连上：' + ((res && res.err) || '未知错误'));
        setExp('流汗', 2200);
        return;
      }
      const text = String(res.text || '');
      pushMsg('pet', text);
      finish(text);
    }).catch(err => {
      pushMsg('err', '出错了：' + ((err && err.message) || err));
    }).then(() => {
      done();
      chatRender();
    });
    return true;
  }

  function bindChat() {
    const send = $('chatSend'), inp = $('chatInput');
    const fire = () => {
      const v = inp ? inp.value : '';
      if (chatSend(v) && inp) inp.value = '';    // 没受理就留着字
    };
    if (send) send.addEventListener('click', fire);
    if (inp) inp.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); fire(); }
    });
    document.querySelectorAll('#chatChips [data-say]').forEach(b => {
      b.addEventListener('click', () => chatSend(b.dataset.say));
    });

    const cfgBtn = $('chatCfgBtn'), panel = $('chatCfg');
    function fillCfg() {
      const c = chatCfg();
      if ($('cfgBase')) $('cfgBase').value = c.base || '';
      if ($('cfgKey')) {
        // 密钥不进页面：已保存就只显示占位，留空表示不改
        $('cfgKey').value = c.key || '';
        $('cfgKey').placeholder = keySaved ? '已保存（留空不改）' : 'sk-...';
      }
      if ($('cfgModel')) $('cfgModel').value = c.model || '';
      refreshKeyState().then(() => {
        if ($('cfgKey')) $('cfgKey').placeholder = keySaved ? '已保存（留空不改）' : 'sk-...';
      });
    }
    function readCfg() {
      return {
        base: (($('cfgBase') || {}).value || '').trim(),
        key: (($('cfgKey') || {}).value || '').trim(),
        model: (($('cfgModel') || {}).value || '').trim()
      };
    }
    if (cfgBtn && panel) cfgBtn.addEventListener('click', () => {
      panel.hidden = !panel.hidden;
      if (!panel.hidden) { fillCfg(); renderMemo(); }
      setTimeout(refreshHitRects, 40);
    });
    if ($('cfgClose') && panel) $('cfgClose').addEventListener('click', () => {
      panel.hidden = true;
      setTimeout(refreshHitRects, 40);
    });
    if ($('cfgSave')) $('cfgSave').addEventListener('click', () => {
      const c = chatCfg(), v = readCfg();
      c.base = v.base; c.model = v.model;
      const a = api();
      const putKey = (v.key && a && typeof a.set_key === 'function')
        ? Promise.resolve(a.set_key(v.key)).catch(() => ({ ok: false }))
        : Promise.resolve({ ok: true, skipped: true });
      putKey.then(r => {
        if (r && r.ok) {
          c.key = '';          // 明文不再留在 data.json 里
        } else if (v.key) {
          c.key = v.key;       // 原生侧存不了才退回明文，免得功能不可用
        }
        saveDB();
        return refreshKeyState();
      }).then(() => {
        const ok = chatReady();
        showBubble(ok ? '存好啦，可以聊了' : '还差几项没填', 2000);
        if (ok && panel) panel.hidden = true;
        fillCfg();
      });
    });

    if ($('cfgKeyClear')) $('cfgKeyClear').addEventListener('click', () => {
      const c = chatCfg(), a = api();
      c.key = '';
      const p = (a && typeof a.set_key === 'function')
        ? Promise.resolve(a.set_key('')).catch(() => null) : Promise.resolve(null);
      p.then(() => { saveDB(); return refreshKeyState(); }).then(() => {
        if ($('cfgKey')) $('cfgKey').value = '';
        showBubble(keySaved ? '密钥没清掉' : '密钥清掉了', 1800);
        fillCfg();
      });
    });
    if ($('cfgClear')) $('cfgClear').addEventListener('click', () => {
      const now = performance.now();
      if (now - clearArmAt > 3000) {
        clearArmAt = now;
        $('cfgClear').classList.add('arm');
        $('cfgClear').textContent = '再点一次';
        showBubble('再点一次就清空对话', 2000);
        setTimeout(() => {
          const b = $('cfgClear');
          if (b && performance.now() - clearArmAt >= 2900) {
            b.classList.remove('arm'); b.textContent = '清空对话';
          }
        }, 3100);
        return;
      }
      clearArmAt = 0;
      $('cfgClear').classList.remove('arm');
      $('cfgClear').textContent = '清空对话';
      clearChat();
    });
    if ($('cfgForget')) $('cfgForget').addEventListener('click', () => {
      DB.mem = memNorm({ core: {}, items: [], legacyMigrated: true }, '');
      DB.chatMemo = '';
      memMark(true, 'forgot');
      showBubble('忘掉了', 1600);
    });
    if ($('memAddBtn')) $('memAddBtn').addEventListener('click', () => {
      const row = $('memAddRow');
      if (!row) return;
      row.hidden = !row.hidden;
      setTimeout(refreshHitRects, 30);
      if (!row.hidden && $('memAddInput')) $('memAddInput').focus();
    });
    if ($('memAddCancel')) $('memAddCancel').addEventListener('click', () => {
      if ($('memAddRow')) $('memAddRow').hidden = true;
      if ($('memAddInput')) $('memAddInput').value = '';
      setTimeout(refreshHitRects, 30);
    });
    if ($('memAddSave')) $('memAddSave').addEventListener('click', () => {
      const inp = $('memAddInput');
      const v = ((inp && inp.value) || '').trim();
      if (v.length < 2) { showBubble('再多写两个字', 1500); return; }
      const dup = memFindSimilar(v);
      if (dup) {
        dup.weight = 5; dup.confidence = 1;
        saveDB(); renderMemo();
        showBubble('这条已经记着了', 1600);
      } else {
        memAdd(v, 'fact', [], 4, 'manual', false, [], 1);
        showBubble('记住了', 1200);
      }
      if (inp) inp.value = '';
      if ($('memAddRow')) $('memAddRow').hidden = true;
      setTimeout(refreshHitRects, 30);
    });
    if ($('memAddInput')) $('memAddInput').addEventListener('keydown', e => {
      if (e.key === 'Enter' && $('memAddSave')) $('memAddSave').click();
    });
    if ($('memList')) $('memList').addEventListener('click', e => {
      const b = e.target.closest('[data-memdel]');
      if (!b) return;
      if (memDel(b.dataset.memdel)) showBubble('忘掉这条了', 1200);
    });
    if ($('cfgTest')) $('cfgTest').addEventListener('click', () => {
      const v = readCfg();
      if (!v.base || !v.model || !(v.key || keySaved)) { showBubble('三项都填了才能测', 2000); return; }
      const a = api();
      if (!a || typeof a.chat !== 'function') { showBubble('这个版本没带聊天接口', 2400); return; }
      showBubble('测一下…', 1400);
      Promise.resolve(a.chat([{ role: 'user', content: '只回两个字：你好' }], v))
        .then(r => {
          if (r && r.ok) showBubble('通了：' + String(r.text).slice(0, 24), 3200);
          else showBubble('没通：' + ((r && r.err) || '未知'), 3600);
        })
        .catch(e => showBubble('没通：' + e, 3000));
    });

    chatRender();
  }

  /* ================= 面板交互 ================= */
  function bindUI() {
    bindDeskTools();
    document.querySelectorAll('.tab').forEach(t => {
      t.addEventListener('click', () => {
        const a0 = api();
        if (a0 && a0.log) a0.log('tab-click ' + t.dataset.tab);
        goView(t.dataset.tab);
      });
    });

    $('calGrid').addEventListener('click', e => {
      const cell = e.target.closest('.day[data-d]');
      if (cell) { selectDay(cell.dataset.d); return; }
    });
    // 悬停信息浮层（原生轮询的穿透只认面板矩形，浮层 pointer-events:none 不影响）
    $('calGrid').addEventListener('mousemove', e => {
      const cell = e.target.closest('.day[data-d]');
      if (cell) showDayTip(cell.dataset.d, e.clientX, e.clientY);
      else hideDayTip();
    });
    $('calGrid').addEventListener('mouseleave', hideDayTip);

    $('ckToday').addEventListener('click', () => {
      const tasks = getTasks();
      const undone = tasks.filter(t => !taskDone(t, todayKey()));
      if (!undone.length) { showBubble('今天都打完了'); return; }
      snapshot();
      undone.forEach(t => { t.days = t.days || {}; t.days[todayKey()] = true; });
      DB.checkins = {};
      getTasks().forEach(x => Object.assign(DB.checkins, x.days));
      saveDB(); renderCheckin(); renderCalendar();
      petReact('done'); showBubble('今日 ' + undone.length + ' 项全部打卡');
    });
    $('ckNew').addEventListener('keydown', e => { if (e.key === 'Enter') addTask(); });
    $('ckNewBtn').addEventListener('click', addTask);
    $('ckTasks').addEventListener('click', e => {
      const del = e.target.closest('[data-delck]');
      if (del) { delTask(del.dataset.delck); return; }
      const b = e.target.closest('[data-cktask]');
      if (b) toggleCheckin(todayKey(), b.dataset.cktask);
    });

    $('diAdd').addEventListener('click', addDayTodo);
    $('diText').addEventListener('keydown', e => { if (e.key === 'Enter') addDayTodo(); });
    $('calDayInfo').addEventListener('click', e => {
      const dck = e.target.closest('[data-dick]');
      if (dck) { toggleCheckin(selectedDate, dck.dataset.dick); return; }
      // 日历里也能直接勾完成：以前这里只有「×」，等于只能删、不能做完
      const tck = e.target.closest('[data-ditck]');
      if (tck) {
        const t = DB.todos.find(x => x.id === tck.dataset.ditck);
        if (t) {
          snapshot();
          t.done = !t.done;
          saveDB(); renderCalendar(); renderTodo();
          if (t.done) {
            petReact('done');
            bumpAffinity(3, 'todo');
            setExp('开心兴奋', 1600);
            const allDone = DB.todos.filter(x => x.date === selectedDate).every(x => x.done);
            showBubble(allDone ? '这天的事都做完啦' : '完成一件', 1800);
          } else {
            showBubble('又标回没做完了', 1600);
          }
          renderSelectedDay();
          refreshHitRects();
        }
        return;
      }
      const b = e.target.closest('[data-dit]');
      if (!b) return;
      snapshot();
      DB.todos = DB.todos.filter(t => t.id !== b.dataset.dit);
      saveDB(); renderCalendar(); renderTodo();
      renderSelectedDay();
      refreshHitRects();
    });
    $('prevM').addEventListener('click', () => { calM--; if (calM < 0) { calM = 11; calY--; } renderCalendar(); });
    $('nextM').addEventListener('click', () => { calM++; if (calM > 11) { calM = 0; calY++; } renderCalendar(); });

    $('dueAdd').addEventListener('click', () => {
      const name = $('dueName').value.trim();
      const date = $('dueDate').value;
      if (!name || !date) { showBubble('名称和日期都要填'); return; }
      DB.dues.push({ id: uid(), name, date });
      $('dueName').value = ''; $('dueDate').value = '';
      saveDB(); renderDue(); renderCalendar();
    });

    $('dueList').addEventListener('click', e => {
      const b = e.target.closest('[data-del]');
      if (!b) return;
      DB.dues = DB.dues.filter(d => d.id !== b.dataset.del);
      saveDB(); renderDue(); renderCalendar();
    });

    $('dueChips').addEventListener('click', e => {
      const c = e.target.closest('[data-preset]');
      if (!c) return;
      DB.dues.push({ id: uid(), name: c.dataset.name, date: c.dataset.preset });
      saveDB(); renderDue(); renderCalendar();
    });

    $('tdAdd').addEventListener('click', () => {
      const text = $('tdText').value.trim();
      if (!text) return;
      // 待办页只有一个可选的「提醒时间」；按日待办从日历点日期添加。
      // 老数据里可能还有 date 字段，这里不再写入。
      const at = $('tdTime').value || '';
      snapshot();
      DB.todos.push({ id: uid(), text, at: at, done: false });
      $('tdText').value = ''; $('tdTime').value = '';
      saveDB(); renderTodo(); renderCalendar(); refreshHitRects();
      showBubble('记下了');
      setExp('开心兴奋', 1600);
    });

    $('todoList').addEventListener('click', e => {
      const ck = e.target.closest('[data-ck]');
      if (ck) {
        const t = DB.todos.find(x => x.id === ck.dataset.ck);
        if (t) {
          snapshot();
          t.done = !t.done;
          saveDB(); renderTodo(); renderCalendar();
          if (t.done) {
            petReact('done');
            bumpAffinity(3, 'todo');
            const all = DB.todos.length && DB.todos.every(x => x.done);
            showBubble(all ? '全部做完啦，厉害！' : '完成一件');
          }
        }
        return;
      }
      const del = e.target.closest('[data-tdel]');
      if (del) {
        snapshot();
      DB.todos = DB.todos.filter(x => x.id !== del.dataset.tdel);
        saveDB(); renderTodo(); renderCalendar();
      }
    });

    $('btnFold').addEventListener('click', () => toggleCollapse(true));
    $('miniClock').addEventListener('click', () => toggleCollapse(false));
    $('btnQuit').addEventListener('click', () => {
      const a = api();
      if (a && a.quit) a.quit(); else window.close();
    });
    $('btnPin').addEventListener('click', () => {
      DB.pin = !DB.pin; saveDB();
      applyPinUI();
      const a = api();
      if (a && a.set_top) a.set_top(DB.pin);
    });
    applyPinUI();

    // 角色大小：＋ / －（透明模式下靠原生层代点，见 main.py）
    const zi = $('btnZoomIn'), zo = $('btnZoomOut');
    if (zi) zi.addEventListener('click', () => window.__zoom(1));
    if (zo) zo.addEventListener('click', () => window.__zoom(-1));

    // 一次性把各控件的坐标写进日志，方便原生层/排查时核对
    setTimeout(() => {
      const a = api();
      if (!a || !a.log) return;
      const list = [];
      document.querySelectorAll('#panel, .wb, .tab, #miniClock').forEach(el => {
        const r = el.getBoundingClientRect();
        list.push((el.id || el.className) + ':' + Math.round(r.left) + ',' + Math.round(r.top)
          + ',' + Math.round(r.width) + 'x' + Math.round(r.height));
      });
      a.log('layout ' + list.join(' | '));
    }, 1500);

    // 双击角色已取消（鱼汤要求）：展开/收起只用窗口上的 ‹ 和小胶囊按钮。

    // Esc 收起面板
    window.addEventListener('keydown', e => {
      if (e.key === 'Escape' && !collapsed) toggleCollapse(true);
    });
  }

  let collapsed = false;
  function toggleCollapse(force) {
    collapsed = (typeof force === 'boolean') ? force : !collapsed;
    DB.collapsed = collapsed;
    saveDB();
    applyCollapse();
  }
  function applyCollapse() {
    document.body.classList.toggle('collapsed', collapsed);
    const dt = $('deskTools');
    if (dt) { dt.hidden = collapsed; setTimeout(placeDeskTools, 120); }
    $('miniClock').hidden = !collapsed;
    $('btnFold').title = collapsed ? '展开面板' : '收起面板';
    const a = api();
    if (a && a.set_mode) a.set_mode(collapsed ? 'mini' : 'full');
    // 窗口尺寸变化后重新贴合角色
    [40, 140, 320, 600].forEach(ms => setTimeout(fitPet, ms));
    refreshHitRects();
    setTimeout(refreshHitRects, 350);
    renderFxFloat();
  }

  /* ================= 启动 ================= */
  function boot() {
    /* 导入面板原本挂在「更多 › 课表」那一小块里，而 .view 带 transform（切页动画），
       它在 CSS 里是 position:fixed 也只能铺满那一小块 → 窗口里只有 300 多像素宽。
       挪到 #app 下面，fixed 才真按整个窗口算。 */
    (function liftImport() {
      const p = $('csImport'), app = $('app');
      if (p && app && p.parentElement !== app) app.appendChild(p);
    })();
    initCal();
    tick(); setInterval(tick, 1000);
    missedCache = missedDays();
    affTick();                 // 跨天衰减：好几天没理它会掉好感
    moodTickFromNow();         // 心情按落盘时间补算回落（离开多久就淡多少）
    renderMood();
    renderCalendar(); renderDue(); renderTodo(); renderCheckin();
    bindUI();
    bindSkins();
    bindActs();
    bindPetDrag();
    bindZoom();
    bindFocus();
    bindMore();
    bindImport();
    bindUpdate();
    bindChat();
    // 桥可能还没就绪：先试一次，再挂 pywebviewready，必要时补两次延时兜底
    migrateChatKey();
    window.addEventListener('pywebviewready', migrateChatKey);
    setTimeout(migrateChatKey, 1500);
    setTimeout(migrateChatKey, 4000);
    setInterval(checkReminders, 15000);
    setInterval(() => { renderDue(); }, 60000);
    setInterval(checkRest, 60000);
    setInterval(checkCourse, 30000);
    // 心情每 10 分钟按真实时间回落一次；关心每 2 分钟探一次资格，
    // presence（全局键鼠空闲）每 60 秒刷一次，判断「人在不在电脑前」
    setInterval(() => { moodTickFromNow(); renderMood(); }, 10 * 60000);
    pollPresence(); setInterval(pollPresence, 60000);
    setInterval(careTick, 120000);
    setTimeout(() => { loadWeather(true); }, 2500);
    // 把「人在用」记下来：久坐提醒靠这个判断，而不是窗口开着的时长
    ['mousemove', 'mousedown', 'keydown', 'wheel'].forEach(ev =>
      window.addEventListener(ev, markActive, { passive: true }));

    if (window.Notification && Notification.permission === 'default') {
      try { Notification.requestPermission(); } catch (e) { /* ignore */ }
    }

    initPet().catch(err => {
      console.error(err);
      $('petArea').innerHTML = '<div style="color:#999;font-size:12px;padding:20px">模型加载失败：' + err.message + '</div>';
    });
    // 即使模型加载失败/卡住，面板矩形也要先报给原生穿透轮询
    refreshHitRects();
    setTimeout(refreshHitRects, 600);

    window.addEventListener('resize', () => { setTimeout(fitPet, 80); });
    watchHead();

    // 收起状态以 Python 侧为准：窗口尺寸是 main.py 按 state.json 建好的，
    // 页面只把样式切一致，避免「窗口是小的、面板却开着」这种半截状态。
    const applyCollapsed = v => {
      collapsed = !!v;
      DB.collapsed = collapsed;
      saveDB();
      applyCollapse();
    };

    // pywebview 的 api 对象不是页面一加载就有（桥要握手），
    // 直接读会拿到 null —— 之前收起状态没同步就是这个原因。
    const syncFromHost = a => {
      if (!a) {
        applyCollapsed(DB.collapsed);
        applyPinUI();
        return;
      }
      // 先读文件版数据；等它就绪后再同步 pin/折叠，避免用旧 DB 覆盖
      loadNativeData();
      if (a.get_pin) {
        Promise.resolve(a.get_pin()).then(v => {
          DB.pin = v !== false;
          saveDB();
          applyPinUI();
          if (a.set_top) a.set_top(DB.pin);
        }).catch(() => { if (a.set_top) a.set_top(DB.pin !== false); });
      } else if (a.set_top) {
        a.set_top(DB.pin !== false);
      }
      if (a.get_collapsed) {
        Promise.resolve(a.get_collapsed()).then(applyCollapsed)
          .catch(() => applyCollapsed(DB.collapsed));
      } else {
        applyCollapsed(DB.collapsed);
      }
    };

    let tries = 40;                       // 最多等 4 秒
    const waitApi = () => {
      const a0 = api();
      if (a0 || tries-- <= 0) return syncFromHost(a0);
      setTimeout(waitApi, 100);
    };
    waitApi();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();

