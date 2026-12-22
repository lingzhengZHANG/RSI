/* RSI 论文图谱 · 交互层 */
(function () {
  'use strict';
  const D = window.ATLAS;
  const P = D.P;
  const byId = {};
  P.forEach(p => byId[p.id] = p);
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pad = n => String(n).padStart(2, '0');
  const CC = { 1: 'var(--t1)', 2: 'var(--t2)', 3: 'var(--t3)' };
  const CCS = { 1: 'var(--t1-soft)', 2: 'var(--t2-soft)', 3: 'var(--t3-soft)' };
  const TNAME = { 1: '定位', 2: '优化', 3: '架构' };
  const VENUES = ['ICLR', 'ICML', 'NeurIPS', 'ACL', 'AAAI', 'KDD', 'TACL', 'ARXIV'];
  const YEARS = [2024, 2025, 2026];
  const KEY = 'rsi-atlas-v1';

  /* ── state ── */
  const S = {
    q: '', threads: new Set(), years: new Set(), venues: new Set(),
    stage: 0, stars: 'all', sort: 'read', unread: false, fav: false, fresh: false,
    view: 'grid', kw: null, dens: 1, scale: 1, glow: 1, motion: true, contrast: false,
    read: new Set(), favs: new Set(), sel: new Set(), views: [], round: 1
  };

  function load() {
    try {
      const raw = localStorage.getItem(KEY);
      if (!raw) return;
      const o = JSON.parse(raw);
      (o.read || []).forEach(id => byId[id] && S.read.add(id));
      (o.favs || []).forEach(id => byId[id] && S.favs.add(id));
      S.views = Array.isArray(o.views) ? o.views.slice(0, 8) : [];
      ['dens', 'scale', 'glow'].forEach(k => { if (typeof o[k] === 'number') S[k] = o[k]; });
      if (typeof o.motion === 'boolean') S.motion = o.motion;
      if (typeof o.contrast === 'boolean') S.contrast = o.contrast;
      if (o.view) S.view = o.view;
    } catch (e) { /* 本机存储不可用时静默降级 */ }
  }
  function save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({
        read: [...S.read], favs: [...S.favs], views: S.views,
        dens: S.dens, scale: S.scale, glow: S.glow, motion: S.motion, contrast: S.contrast, view: S.view
      }));
    } catch (e) { /* 忽略配额/隐私模式错误 */ }
  }

  /* ── filtering ── */
  function matches(p) {
    if (S.threads.size && !S.threads.has(p.t)) return false;
    if (S.years.size && !S.years.has(p.year)) return false;
    if (S.venues.size && !S.venues.has(p.venue)) return false;
    if (S.stage && !p.stages.includes(S.stage)) return false;
    if (S.stars === '3' && p.stars !== 3) return false;
    if (S.stars === '2' && p.stars < 2) return false;
    if (S.stars === '1' && p.stars !== 1) return false;
    if (S.kw && !p.kw.includes(S.kw)) return false;
    if (S.fresh && !p.fresh) return false;
    if (S.unread && S.read.has(p.id)) return false;
    if (S.fav && !S.favs.has(p.id)) return false;
    if (S.q) {
      const hay = (p.name + ' ' + p.title + ' ' + p.gist + ' ' + p.detail + ' ' + p.kw.join(' ') + ' ' + p.arxiv + ' ' + p.venue + ' ' + p.role).toLowerCase();
      if (!hay.includes(S.q.toLowerCase())) return false;
    }
    return true;
  }
  function filtered() {
    const out = P.filter(matches);
    const vOrder = v => VENUES.indexOf(v);
    const cmp = {
      read: (a, b) => a.t - b.t || a.n - b.n,
      yearAsc: (a, b) => a.year - b.year || a.t - b.t || a.n - b.n,
      yearDesc: (a, b) => b.year - a.year || a.t - b.t || a.n - b.n,
      venue: (a, b) => vOrder(a.venue) - vOrder(b.venue) || a.year - b.year || a.n - b.n,
      stars: (a, b) => b.stars - a.stars || a.t - b.t || a.n - b.n,
      name: (a, b) => a.name.localeCompare(b.name)
    }[S.sort];
    return out.sort(cmp);
  }
  const stars = n => n === 1 ? '★' : '★'.repeat(n);

  /* ── toast ── */
  function toast(msg, opts) {
    opts = opts || {};
    const el = document.createElement('div');
    el.className = 'toast' + (opts.warn ? ' warn' : '');
    el.innerHTML = '<span class="ic"></span><span>' + esc(msg) + '</span>';
    if (opts.action) {
      const b = document.createElement('button');
      b.className = 'btn tiny'; b.textContent = opts.action;
      b.onclick = () => { opts.onAction && opts.onAction(); kill(); };
      el.appendChild(b);
    }
    const host = $('#toasts');
    while (host.children.length >= 3) host.firstChild.remove();
    host.appendChild(el);
    const t = setTimeout(kill, opts.ms || 4200);
    function kill() { clearTimeout(t); el.classList.add('out'); setTimeout(() => el.remove(), 300); }
    return kill;
  }

  /* ── hero stats ── */
  function venueBreak(arr) {
    const m = {};
    arr.forEach(p => { m[p.venue] = (m[p.venue] || 0) + 1; });
    return Object.keys(m).sort((a, b) => m[b] - m[a]).map(v => v + ' ' + m[v]).join(' · ');
  }
  function renderStats() {
    const n26 = P.filter(p => p.year === 2026).length;
    const aClass = P.filter(p => p.stars >= 2).length;
    const fresh = P.filter(p => p.fresh).length;
    const items = [
      { num: P.length, cap: '篇论文 · 三个文件夹', sub: D.THREADS.map(t => t.count + ' ' + t.short).join(' / '), c: 'var(--t1)' },
      { num: n26, cap: '篇 2026 已出版', sub: venueBreak(P.filter(p => p.year === 2026)), c: 'var(--t3)' },
      { num: fresh, cap: '篇本轮新增（2026）', sub: 'NeurIPS 13 · KDD 1 · TACL 2', c: 'var(--mint)' },
      { num: aClass, cap: '篇核到 CCF-A 录用', sub: '其余 ' + (P.length - aClass) + ' 篇标 ★，勿当 A 类引用', c: 'var(--t2)' },
      { num: D.CONCEPTS.length, cap: '个公共关键词', sub: '点击即筛选整张图谱', c: 'var(--violet)' },
      { num: 7, cap: '个因果链环节', sub: '从意图解析到自检验证', c: 'var(--amber)' }
    ];
    $('#heroStats').innerHTML = items.map((s, i) =>
      '<div class="stat rv" style="--sc:' + s.c + ';--i:' + (i + 2) + '"><div class="num" data-to="' + s.num + '">0</div><div class="cap">' + esc(s.cap) + '</div><div class="sub">' + esc(s.sub) + '</div></div>'
    ).join('');
    $$('#heroStats .num').forEach(el => {
      const to = +el.dataset.to; el.textContent = to;
      if (!S.motion || document.hidden) return;
      const t0 = performance.now();
      const tick = now => {
        const q = Math.min(1, (now - t0) / 520);
        const e = 1 - Math.pow(1 - q, 3);
        el.textContent = q < 1 ? Math.round(to * e) : to;
        if (q < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }
  function renderHeroDist() {
    const host = $('#heroDist'); if (!host) return;
    const total = P.length;
    const years = [2024, 2025, 2026];
    const colors = { 2024: 'var(--blue)', 2025: 'var(--violet)', 2026: 'var(--t3)' };
    const bar = years.map(y => {
      const n = P.filter(p => p.year === y).length;
      return '<button class="seg' + (S.years.has(y) ? ' on' : '') + '" data-y="' + y + '" style="width:' + (n / total * 100).toFixed(2) + '%;--sc:' + colors[y] + '" title="' + y + ' 年 · ' + n + ' 篇（点击筛选）">' + y + ' · ' + n + '</button>';
    }).join('');
    const vhtml = VENUES.map(v => {
      const n = P.filter(p => p.venue === v).length; if (!n) return '';
      return '<button class="vchip' + (S.venues.has(v) ? ' on' : '') + '" data-v="' + v + '">' + v + ' <b>' + n + '</b></button>';
    }).join('');
    host.innerHTML = '<div class="cap">年份分布 · 点击年份或会议直接筛选</div><div class="ybar">' + bar + '</div><div class="vchips">' + vhtml + '</div>';
    $$('#heroDist .seg').forEach(b => b.onclick = () => { const y = +b.dataset.y; S.years.has(y) ? S.years.delete(y) : S.years.add(y); renderAll(); });
    $$('#heroDist .vchip').forEach(b => b.onclick = () => { const v = b.dataset.v; S.venues.has(v) ? S.venues.delete(v) : S.venues.add(v); renderAll(); });
  }

  /* ── pipeline ── */
  function renderPipe() {
    $('#pipe').innerHTML = D.STAGES.map((s, i) => {
      const hits = P.filter(p => p.stages.includes(s.id));
      const per = [1, 2, 3].map(t => hits.filter(p => p.t === t).length);
      return '<button class="stage rv' + (S.stage === s.id ? ' on' : '') + '" data-stage="' + s.id + '" style="--i:' + i + '">' +
        '<span class="no">' + pad(s.id) + '</span>' +
        '<span><span class="nm">' + esc(s.name) + '</span><span class="fl">' + esc(s.fail) + '</span></span>' +
        '<span class="hits">' + per.map((c, t) => c ? '<i data-t="' + (t + 1) + '" title="' + TNAME[t + 1] + ' ' + c + ' 篇"></i>' : '').join('') +
        '<span>' + hits.length + '</span></span><span class="arrow"></span></button>';
    }).join('');
    $$('#pipe .stage').forEach(b => b.onclick = () => {
      const id = +b.dataset.stage;
      S.stage = S.stage === id ? 0 : id;
      renderPipe(); renderSide(); renderAll();
      if (S.stage) toast('已按环节 ' + pad(S.stage) + ' 筛选：' + filtered().length + ' 篇', { action: '去看论文库', onAction: () => $('#library').scrollIntoView({ behavior: S.motion ? 'smooth' : 'auto' }) });
    });
    renderSide();
  }
  function renderSide() {
    const el = $('#pipeSide');
    if (!S.stage) {
      const top = D.STAGES.map(s => ({ s, n: P.filter(p => p.stages.includes(s.id)).length })).sort((a, b) => b.n - a.n);
      el.innerHTML = '<div class="sub">stage inspector</div><h3>选一个环节开始</h3>' +
        '<div class="fail">错配不是单点：MAST 的标注里含"多环节累积"。先定位卡在哪一层，再选方法。</div>' +
        '<div class="plist">' + top.map(o =>
          '<button class="mini" data-stage="' + o.s.id + '" style="--mc:var(--amber)"><span class="tag">' + pad(o.s.id) + '</span><span><span class="t">' + esc(o.s.name) + '</span><span class="g">' + o.n + ' 篇命中 · ' + esc(o.s.fail) + '</span></span></button>'
        ).join('') + '</div>';
      $$('#pipeSide .mini').forEach(b => b.onclick = () => { S.stage = +b.dataset.stage; renderPipe(); renderAll(); });
      return;
    }
    const s = D.STAGES[S.stage - 1];
    const list = filtered().filter(p => p.stages.includes(s.id));
    const all = P.filter(p => p.stages.includes(s.id));
    el.innerHTML = '<div class="sub">stage ' + pad(s.id) + ' / 07</div><h3>' + esc(s.name) + '</h3>' +
      '<div class="fail"><b>典型错配：</b>' + esc(s.fail) + '</div>' +
      '<div class="sub" style="margin-top:6px">' + list.length + ' / ' + all.length + ' 篇（受当前筛选影响）</div>' +
      '<div class="plist">' + (list.length ? list.map(p =>
        '<button class="mini" data-id="' + p.id + '" style="--mc:' + CC[p.t] + '"><span class="tag">' + p.t + '/' + pad(p.n) + '</span><span><span class="t">' + esc(p.name) + '</span><span class="g">' + esc(p.gist) + '</span></span></button>'
      ).join('') : '<div class="empty">当前筛选下没有命中该环节的论文。放宽筛选或点上方环节列表。</div>') + '</div>';
    $$('#pipeSide .mini[data-id]').forEach(b => b.onclick = () => openDrawer(b.dataset.id));
  }

  /* ── lanes ── */
  function buildLanes(host, onlyFiltered) {
    const keep = new Set(filtered().map(p => p.id));
    host.innerHTML = D.THREADS.map(th => {
      const groups = D.GROUPS[th.id].map(g => {
        const ids = onlyFiltered ? g.ids.filter(id => keep.has(id)) : g.ids;
        if (!ids.length) return '';
        return '<div class="lgroup"><div class="gh"><b>' + esc(g.name) + '</b><span>' + esc(g.note) + '</span></div>' +
          ids.map(id => {
            const p = byId[id];
            const dim = !onlyFiltered && !keep.has(id);
            return '<button class="station' + (dim ? ' dim' : '') + (S.read.has(id) ? ' read' : '') + (p.fresh ? ' fresh' : '') + '" data-id="' + id + '">' +
              '<span class="top"><span class="nn">' + pad(p.n) + '</span><span class="sn">' + esc(p.name) + '</span>' + (p.fresh ? '<span class="nb">NEW</span>' : '') + '<span class="yr">' + p.year + '</span></span>' +
              '<span class="gg">' + esc(p.gist) + '</span>' +
              '<span class="kws">' + p.kw.slice(0, 3).map(k => '<i>' + esc(k) + '</i>').join('') +
              '<i class="stars" style="border:0;color:' + (p.stars === 1 ? 'var(--red)' : 'var(--amber)') + '">' + stars(p.stars) + '</i></span></button>';
          }).join('') + '</div>';
      }).join('');
      const cnt = onlyFiltered ? D.GROUPS[th.id].reduce((a, g) => a + g.ids.filter(id => keep.has(id)).length, 0) : th.count;
      const allIds = D.GROUPS[th.id].flatMap(g => g.ids);
      const rd = allIds.filter(id => S.read.has(id)).length;
      const pct = allIds.length ? Math.round(rd / allIds.length * 100) : 0;
      return '<div class="lane rv" style="--lc:' + CC[th.id] + ';--lcs:' + CCS[th.id] + '">' +
        '<div class="lane-head"><div class="th"><span class="b">' + th.id + '</span><h3>' + esc(th.name) + '</h3></div>' +
        '<div class="q">' + esc(th.q) + '</div><div class="thesis">' + esc(th.thesis) + '</div>' +
        '<div class="q" style="margin-top:8px;font-family:var(--mono)">' + cnt + ' 篇 · 序号即阅读顺序</div>' +
        '<div class="lane-prog"><i style="width:' + pct + '%"></i></div><div class="lane-pc"><span>已读 ' + rd + ' / ' + allIds.length + '</span><span>' + pct + '%</span></div></div>' +
        '<div class="lane-body">' + (groups || '<div class="empty-state" style="padding:24px"><b>该线程被筛空</b>放宽左侧条件即可恢复</div>') + '</div></div>';
    }).join('');
    $$('.station', host).forEach(b => b.onclick = () => openDrawer(b.dataset.id));
    observe(host);
  }
  function renderSeams() {
    $('#seams').innerHTML = D.SEAMS.map((s, i) => {
      const a = byId[s.from], b = byId[s.to];
      return '<div class="seam rv" style="--i:' + i + '"><div class="lab">' +
        '<svg width="26" height="12" viewBox="0 0 26 12"><path d="M1 6h20" stroke="currentColor" stroke-width="1.6" class="flowline"/><path d="M18 2l5 4-5 4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>' +
        esc(s.label) + '</div><p>' + esc(s.body) + '</p><div class="ends">' +
        '<button class="chip" data-id="' + a.id + '" data-t="' + a.t + '"><span class="dot"></span>' + a.t + '/' + pad(a.n) + ' ' + esc(a.name) + '</button>' +
        '<span style="color:var(--violet);font-family:var(--mono)">→</span>' +
        '<button class="chip" data-id="' + b.id + '" data-t="' + b.t + '"><span class="dot"></span>' + b.t + '/' + pad(b.n) + ' ' + esc(b.name) + '</button>' +
        '</div></div>';
    }).join('');
    $$('#seams .chip').forEach(c => c.onclick = () => openDrawer(c.dataset.id));
  }

  /* ── evolution ── */
  function renderEvo() {
    $('#evo').innerHTML = D.EVOLUTION.map((row, ri) => {
      const th = D.THREADS[row.t - 1];
      return '<div class="evo-row rv" style="--lc:' + CC[row.t] + ';--lcs:' + CCS[row.t] + ';--i:' + ri + '">' +
        '<div class="rh"><span class="b">' + row.t + '</span><h3>' + esc(th.name) + '</h3><span class="cnt">' + th.count + ' 篇 · ' + esc(th.short) + '线</span></div>' +
        '<div class="eras">' + row.eras.map((e, ei) =>
          '<div class="era"><div class="yr">' + e.year + '</div><div class="hd">' + esc(e.head) + '</div><div class="bd">' + esc(e.body) + '</div>' +
          '<div class="ids">' + e.ids.map(id => { const p = byId[id]; return '<button class="chip" data-id="' + id + '" data-t="' + p.t + '">' + p.t + '/' + pad(p.n) + ' ' + esc(p.name) + '</button>'; }).join('') + '</div>' +
          '<div class="trend">' + (ei === 0 ? '起点 · 问题被命名' : ei === 1 ? '方法化 · 成本被压低' : '前沿 · 用法有理论 / 预算对齐') + '</div></div>'
        ).join('') + '</div></div>';
    }).join('');
    $$('#evo .chip').forEach(c => c.onclick = () => openDrawer(c.dataset.id));
  }

  /* ── library ── */
  function cardHTML(p, i) {
    const isRead = S.read.has(p.id), isFav = S.favs.has(p.id), isSel = S.sel.has(p.id);
    return '<article class="card rv' + (isRead ? ' read' : '') + (p.fresh ? ' fresh' : '') + '" data-id="' + p.id + '" style="--cc:' + CC[p.t] + ';--ccs:' + CCS[p.t] + ';--i:' + (i % 12) + '" tabindex="0" role="button" aria-label="' + esc(p.name) + ' 详情">' +
      '<div class="head"><span class="num">' + p.t + '/' + pad(p.n) + '</span><span class="th">' + TNAME[p.t] + '线</span>' + (p.fresh ? '<span class="newbadge">NEW</span>' : '') +
      '<button class="sel btn tiny" data-act="sel" aria-pressed="' + isSel + '" title="选择">' + (isSel ? '✓' : '□') + '</button>' +
      '<button class="fav' + (isFav ? ' on' : '') + '" data-act="fav" title="收藏" aria-pressed="' + isFav + '">' + (isFav ? '★' : '☆') + '</button></div>' +
      '<div class="cname">' + esc(p.name) + '</div>' +
      '<div class="meta"><span class="v v-' + esc(p.venue) + '">' + p.year + ' · ' + esc(p.venue) + '</span><span class="st' + (p.stars === 1 ? ' unv' : '') + '">' + stars(p.stars) + '</span><span>' + esc(p.arxiv) + '</span></div>' +
      '<div class="role">' + esc(p.role) + '</div>' +
      '<div class="gist">' + esc(p.gist) + '</div>' +
      '<div class="kws">' + p.kw.map(k => '<button data-act="kw" data-k="' + esc(k) + '">' + esc(k) + '</button>').join('') + '</div>' +
      '<div class="foot"><span class="stg" title="命中环节">' + D.STAGES.map(s => '<i class="' + (p.stages.includes(s.id) ? 'hit' : '') + '"></i>').join('') + '</span>' +
      '<button class="rd' + (isRead ? ' on' : '') + '" data-act="read">' + (isRead ? '已读' : '标记已读') + '</button></div></article>';
  }
  function rowHTML(p, i) {
    const isRead = S.read.has(p.id), isSel = S.sel.has(p.id);
    return '<div class="lrow rv' + (isRead ? ' read' : '') + (p.fresh ? ' fresh' : '') + '" data-id="' + p.id + '" style="--cc:' + CC[p.t] + ';--i:' + (i % 14) + '" tabindex="0" role="button">' +
      '<span class="nn">' + p.t + '/' + pad(p.n) + '</span>' +
      '<span class="nm">' + esc(p.name) + (p.fresh ? '<i class="nb">NEW</i>' : '') + '<small>' + p.year + ' · ' + esc(p.venue) + ' · ' + stars(p.stars) + '</small></span>' +
      '<span class="gs">' + esc(p.gist) + '</span>' +
      '<span class="mt">' + esc(p.role) + '</span>' +
      '<button class="sel btn tiny" data-act="sel" aria-pressed="' + isSel + '" title="选择">' + (isSel ? '✓' : '□') + '</button>' +
      '<button class="rd' + (isRead ? ' on' : '') + '" data-act="read">' + (isRead ? '已读' : '未读') + '</button></div>';
  }
  function renderLibrary() {
    const list = filtered();
    $('#libRes').innerHTML = '命中 <b>' + list.length + '</b> / ' + P.length + ' 篇' + (S.kw ? ' · 关键词「' + esc(S.kw) + '」' : '') + (S.stage ? ' · 环节 ' + pad(S.stage) : '');
    $('#railCount').innerHTML = '命中 <b>' + list.length + '</b> / ' + P.length + ' 篇';
    const host = $('#libBody');
    if (!list.length) {
      host.innerHTML = '<div class="empty-state"><b>没有命中的论文</b>当前条件太窄。点「重置筛选」或取消某个关键词 / 环节。</div>';
      return;
    }
    if (S.view === 'route') { host.className = 'lanes'; buildLanes(host, true); return; }
    host.className = S.view === 'list' ? 'list' : 'grid';
    host.innerHTML = list.map((p, i) => S.view === 'list' ? rowHTML(p, i) : cardHTML(p, i)).join('');
    const sel = S.view === 'list' ? '.lrow' : '.card';
    $$(sel, host).forEach(el => {
      el.addEventListener('click', e => {
        const act = e.target.closest('[data-act]');
        if (act) {
          e.stopPropagation();
          const id = el.dataset.id, p = byId[id];
          if (act.dataset.act === 'read') toggleRead(id);
          else if (act.dataset.act === 'fav') toggleFav(id);
          else if (act.dataset.act === 'sel') toggleSel(id);
          else if (act.dataset.act === 'kw') { S.kw = S.kw === act.dataset.k ? null : act.dataset.k; renderAll(); $('#library').scrollIntoView({ behavior: S.motion ? 'smooth' : 'auto' }); }
          return;
        }
        openDrawer(el.dataset.id);
      });
      el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openDrawer(el.dataset.id); } });
    });
    observe(host);
  }

  /* ── concepts ── */
  function renderConcepts() {
    $('#conceptGrid').innerHTML = D.CONCEPTS.map((c, i) => {
      const n = P.filter(p => p.kw.includes(c.k)).length;
      return '<button class="concept rv' + (S.kw === c.k ? ' on' : '') + '" data-k="' + esc(c.k) + '" style="--cc:' + CC[c.t] + ';--ccs:' + CCS[c.t] + ';--i:' + (i % 10) + '">' +
        '<span class="k">' + esc(c.k) + '<span class="n">' + n + '</span></span><span class="d">' + esc(c.d) + '</span></button>';
    }).join('');
    $$('#conceptGrid .concept').forEach(b => b.onclick = () => {
      S.kw = S.kw === b.dataset.k ? null : b.dataset.k;
      renderAll();
      $('#library').scrollIntoView({ behavior: S.motion ? 'smooth' : 'auto' });
      if (S.kw) toast('关键词「' + S.kw + '」：' + filtered().length + ' 篇');
    });
  }

  /* ── rounds ── */
  function renderRounds() {
    $('#rounds').innerHTML = D.ROUNDS.map((r, i) => {
      const done = r.ids.filter(id => S.read.has(id)).length;
      const pc = Math.round(done / r.ids.length * 100);
      const rc = [ 'var(--t1)', 'var(--blue)', 'var(--t2)', 'var(--t3)' ][i];
      return '<div class="round rv" style="--rc:' + rc + ';--i:' + i + '"><div class="rn">' + pad(r.n) + '</div>' +
        '<h3>' + esc(r.name) + '</h3><div class="sp">' + esc(r.span) + ' · 约 ' + r.mins + ' 分钟</div>' +
        '<div class="why">' + esc(r.why) + '</div>' +
        '<div class="seq">' + r.ids.map(id => { const p = byId[id]; return '<button data-id="' + id + '" class="' + (S.read.has(id) ? 'done' : '') + '" title="' + esc(p.name) + '">' + p.t + '/' + pad(p.n) + '</button>'; }).join('') + '</div>' +
        '<div class="bar"><i style="width:' + pc + '%"></i></div><div class="pc"><span>' + done + ' / ' + r.ids.length + ' 已读</span><span>' + pc + '%</span></div></div>';
    }).join('');
    $$('#rounds .seq button').forEach(b => b.onclick = () => openDrawer(b.dataset.id));
    $('#halfday').innerHTML = D.HALFDAY.map((id, i) => {
      const p = byId[id];
      return (i ? '<span class="ar">→</span>' : '') + '<button class="chip" data-id="' + id + '" data-t="' + p.t + '"><span class="dot"></span>' + p.t + '/' + pad(p.n) + ' ' + esc(p.name) + '</button>';
    }).join('');
    $$('#halfday .chip').forEach(c => c.onclick = () => openDrawer(c.dataset.id));
  }

  /* ── verification ── */
  function renderVerify() {
    $('#exTable tbody').innerHTML = D.EXCLUDED.map(e => {
      const vf = e.verified === true ? '<span class="vf y">✅ 已核</span>' : e.verified === 'partial' ? '<span class="vf p">⚠️ 部分</span>' : '<span class="vf n">❌ 未核</span>';
      return '<tr><td><b style="color:var(--warm)">' + esc(e.name) + '</b></td><td><a href="https://arxiv.org/abs/' + esc(e.arxiv) + '" target="_blank" rel="noopener">' + esc(e.arxiv) + '</a></td><td>' + esc(e.state) + '</td><td>' + vf + '</td><td>' + esc(e.note) + '</td></tr>';
    }).join('');
    $('#leadList').innerHTML = D.LEADS.map(l =>
      '<div class="lead" style="--cc:' + CC[l.t] + '"><span class="b">' + l.t + '</span><span><span class="nm">' + esc(l.name) + '</span><br><span class="cl">' + esc(l.claim) + '</span></span></div>'
    ).join('');
  }

  /* ── rail ── */
  function renderRail() {
    $('#fThread').innerHTML = D.THREADS.map(t =>
      '<button class="chip' + (S.threads.has(t.id) ? ' on' : '') + '" data-t="' + t.id + '"><span class="dot" style="background:' + CC[t.id] + '"></span>' + t.id + ' ' + esc(t.short) + ' · ' + t.count + '</button>'
    ).join('');
    $('#fYear').innerHTML = YEARS.map(y => '<button class="chip' + (S.years.has(y) ? ' on' : '') + '" data-y="' + y + '" data-t="0">' + y + '</button>').join('');
    $('#fVenue').innerHTML = VENUES.map(v => '<button class="chip' + (S.venues.has(v) ? ' on' : '') + '" data-v="' + v + '" data-t="0">' + v + '</button>').join('');
    $('#fStage').innerHTML = '<option value="0">全部环节</option>' + D.STAGES.map(s => '<option value="' + s.id + '"' + (S.stage === s.id ? ' selected' : '') + '>' + pad(s.id) + ' · ' + esc(s.name) + '</option>').join('');
    $$('#fThread .chip').forEach(c => c.onclick = () => { const t = +c.dataset.t; S.threads.has(t) ? S.threads.delete(t) : S.threads.add(t); renderAll(); });
    $$('#fYear .chip').forEach(c => c.onclick = () => { const y = +c.dataset.y; S.years.has(y) ? S.years.delete(y) : S.years.add(y); renderAll(); });
    $$('#fVenue .chip').forEach(c => c.onclick = () => { const v = c.dataset.v; S.venues.has(v) ? S.venues.delete(v) : S.venues.add(v); renderAll(); });
    const ff = $('#fFresh'); if (ff) ff.checked = S.fresh;
    syncFreshBtn();

    const af = [];
    if (S.q) af.push(['q', '搜索: ' + S.q]);
    S.threads.forEach(t => af.push(['t' + t, TNAME[t] + '线']));
    S.years.forEach(y => af.push(['y' + y, String(y)]));
    S.venues.forEach(v => af.push(['v' + v, v]));
    if (S.stage) af.push(['stage', '环节 ' + pad(S.stage)]);
    if (S.kw) af.push(['kw', '关键词: ' + S.kw]);
    if (S.stars !== 'all') af.push(['stars', '核验 ' + S.stars]);
    if (S.unread) af.push(['unread', '只看未读']);
    if (S.fav) af.push(['fav', '只看收藏']);
    if (S.fresh) af.push(['fresh', '本轮新增']);
    $('#activeFilters').innerHTML = af.length
      ? af.map(a => '<button class="chip on" data-t="0" data-clear="' + a[0] + '">' + esc(a[1]) + ' ✕</button>').join('')
      : '<span style="font-size:11px;color:var(--warm-3);font-family:var(--mono)">无筛选 · 显示全部 ' + P.length + ' 篇</span>';
    $$('#activeFilters .chip').forEach(c => c.onclick = () => {
      const k = c.dataset.clear;
      if (k === 'q') { S.q = ''; $('#q').value = ''; }
      else if (k[0] === 't') S.threads.delete(+k.slice(1));
      else if (k[0] === 'y') S.years.delete(+k.slice(1));
      else if (k[0] === 'v') S.venues.delete(k.slice(1));
      else if (k === 'stage') S.stage = 0;
      else if (k === 'kw') S.kw = null;
      else if (k === 'stars') { S.stars = 'all'; $('#fStars').value = 'all'; }
      else if (k === 'unread') { S.unread = false; $('#fUnread').checked = false; }
      else if (k === 'fav') { S.fav = false; $('#fFav').checked = false; }
      else if (k === 'fresh') { S.fresh = false; syncFreshBtn(); }
      renderAll();
    });
    renderViews();
  }
  function syncFreshBtn() {
    const b = $('#btnFresh'); if (!b) return;
    b.classList.toggle('on', S.fresh);
    b.setAttribute('aria-pressed', String(S.fresh));
    b.textContent = S.fresh ? '取消新增筛选' : '只看本轮新增';
    const ff = $('#fFresh'); if (ff) ff.checked = S.fresh;
  }
  function renderViews() {
    $('#savedViews').innerHTML = S.views.length
      ? S.views.map((v, i) => '<div class="sv"><span class="nm" data-i="' + i + '" title="应用该视图">' + esc(v.name) + '</span><button data-del="' + i + '" title="删除">✕</button></div>').join('')
      : '<span style="font-size:11px;color:var(--warm-3);font-family:var(--mono)">保存当前筛选组合，便于反复回到同一视角</span>';
    $$('#savedViews .nm').forEach(n => n.onclick = () => applyView(+n.dataset.i));
    $$('#savedViews [data-del]').forEach(b => b.onclick = () => {
      const i = +b.dataset.del, removed = S.views[i];
      S.views.splice(i, 1); save(); renderViews();
      toast('已删除视图「' + removed.name + '」', { warn: true, action: '撤销', onAction: () => { S.views.splice(i, 0, removed); save(); renderViews(); } });
    });
  }
  function snapshot() {
    return { q: S.q, threads: [...S.threads], years: [...S.years], venues: [...S.venues], stage: S.stage, stars: S.stars, sort: S.sort, unread: S.unread, fav: S.fav, fresh: S.fresh, kw: S.kw, view: S.view };
  }
  function applySnap(o) {
    S.q = o.q || ''; S.threads = new Set(o.threads || []); S.years = new Set(o.years || []);
    S.venues = new Set(o.venues || []); S.stage = o.stage || 0; S.stars = o.stars || 'all';
    S.sort = o.sort || 'read'; S.unread = !!o.unread; S.fav = !!o.fav; S.fresh = !!o.fresh; S.kw = o.kw || null; S.view = o.view || 'grid';
    $('#q').value = S.q; $('#fStars').value = S.stars; $('#fSort').value = S.sort;
    $('#fUnread').checked = S.unread; $('#fFav').checked = S.fav; syncFreshBtn();
    $$('#viewtabs button').forEach(b => { const on = b.dataset.v === S.view; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
  }
  function applyView(i) {
    const v = S.views[i]; if (!v) return;
    applySnap(v.snap); renderAll(); toast('已应用视图「' + v.name + '」');
  }

  /* ── mutations ── */
  function toggleRead(id) {
    const was = S.read.has(id);
    was ? S.read.delete(id) : S.read.add(id);
    save(); renderAll();
    if (!was) toast('已读：' + byId[id].name + '（' + S.read.size + '/' + P.length + '）');
  }
  function toggleFav(id) {
    const was = S.favs.has(id);
    was ? S.favs.delete(id) : S.favs.add(id);
    save(); renderAll();
    toast((was ? '取消收藏：' : '已收藏：') + byId[id].name);
    if (drawerId === id) paintDrawer(id);
  }
  function toggleSel(id) {
    S.sel.has(id) ? S.sel.delete(id) : S.sel.add(id);
    renderLibrary();
  }
  function bulkRead() {
    const list = filtered();
    if (!list.length) return toast('当前没有可标记的论文', { warn: true });
    const before = new Set(S.read);
    list.forEach(p => S.read.add(p.id));
    save(); renderAll();
    toast('已标记 ' + list.length + ' 篇为已读', { action: '撤销', onAction: () => { S.read = before; save(); renderAll(); } });
  }
  function clearRead() {
    if (!S.read.size) return toast('还没有阅读记录', { warn: true });
    const before = new Set(S.read);
    S.read.clear(); save(); renderAll();
    toast('已清空 ' + before.size + ' 条阅读记录', { warn: true, ms: 7000, action: '撤销', onAction: () => { S.read = before; save(); renderAll(); } });
  }
  function markRound() {
    const r = D.ROUNDS[S.round - 1];
    const before = new Set(S.read);
    const added = r.ids.filter(id => !S.read.has(id));
    if (!added.length) { S.round = S.round % D.ROUNDS.length + 1; renderProgress(); return toast('第 ' + r.n + ' 轮已全部已读，切到第 ' + S.round + ' 轮'); }
    added.forEach(id => S.read.add(id));
    S.round = S.round % D.ROUNDS.length + 1;
    save(); renderAll();
    toast('第 ' + r.n + ' 轮「' + r.name + '」标记 ' + added.length + ' 篇', { action: '撤销', onAction: () => { S.read = before; save(); renderAll(); } });
  }

  /* ── drawer ── */
  let drawerId = null, lastFocus = null;
  function related(p) {
    const scored = P.filter(o => o.id !== p.id)
      .map(o => ({ o, s: o.stages.filter(s => p.stages.includes(s)).length * 2 + o.kw.filter(k => p.kw.includes(k)).length * 3 + (o.t === p.t ? 1 : 0) }))
      .filter(x => x.s > 2).sort((a, b) => b.s - a.s).slice(0, 5).map(x => x.o);
    if (scored.length) return scored;
    const same = P.filter(o => o.t === p.t && o.id !== p.id);
    const i = same.findIndex(o => o.n > p.n);
    return (i >= 0 ? same.slice(i, i + 3) : same.slice(0, 3));
  }
  function paintDrawer(id) {
    const p = byId[id]; if (!p) return;
    const th = D.THREADS[p.t - 1];
    const grp = D.GROUPS[p.t].find(g => g.ids.includes(id));
    const isRead = S.read.has(id), isFav = S.favs.has(id);
    const label = p.t === 1 ? '在做什么' : p.t === 2 ? '比旧办法好在哪' : '设计贡献';
    $('#drawer').style.setProperty('--cc', CC[p.t]);
    $('#drawer').style.setProperty('--ccs', CCS[p.t]);
    $('#drawerHead').innerHTML =
      '<div class="top"><span class="num">' + p.t + '/' + pad(p.n) + '</span><span class="th">' + esc(th.name) + '</span>' +
      '<button class="x" id="dClose" aria-label="关闭">✕</button></div>' +
      '<h2>' + esc(p.name) + '</h2><div class="full">' + esc(p.title) + '</div>' +
      '<div class="meta"><span>' + p.year + ' · ' + esc(p.venue) + '</span><span>' + esc(p.vd) + '</span>' +
      '<span class="st' + (p.stars === 1 ? ' unv' : '') + '">' + stars(p.stars) + ' ' + (p.stars === 3 ? 'OpenReview 直查' : p.stars === 2 ? 'arXiv 自述' : '未核到 A 类') + '</span>' +
      (p.fresh ? '<span class="newbadge">NEW · 本轮新增</span>' : '') + '<span>arXiv ' + esc(p.arxiv) + '</span></div>';
    $('#drawerBody').innerHTML =
      '<div class="blk"><div class="gistbox">' + esc(p.gist) + '</div></div>' +
      '<div class="blk"><h4>' + label + '</h4><p>' + esc(p.detail) + '</p></div>' +
      '<div class="blk"><h4>' + (p.t === 1 ? '粒度' : p.t === 2 ? '修哪个环节' : '设计维度') + '</h4><p style="color:var(--cc);font-family:var(--mono);font-size:12.5px">' + esc(p.role) + '</p>' +
      '<div class="stg-row" style="margin-top:10px">' + D.STAGES.map(s => '<span class="s' + (p.stages.includes(s.id) ? ' hit' : '') + '">' + pad(s.id) + ' ' + esc(s.name) + '</span>').join('') + '</div></div>' +
      '<div class="blk"><h4>关键词</h4><div class="stg-row">' + p.kw.map(k => '<button class="chip" data-k="' + esc(k) + '" data-t="' + p.t + '"><span class="dot"></span>' + esc(k) + '</button>').join('') + '</div></div>' +
      '<div class="blk"><h4>阅读位置</h4><p style="font-size:12.5px">' + esc(th.name) + ' / 第 ' + p.n + ' 篇（共 ' + th.count + ' 篇）· 分组「' + esc(grp ? grp.name : '—') + '」</p></div>' +
      (p.stars === 1 ? '<div class="warnbox"><b>出处提醒：</b>' + esc(p.vd) + '。工具性价值高，但引用时不要写成 CCF-A 主会。</div>' : '') +
      '<div class="blk" style="margin-top:16px"><h4>动作</h4><div class="acts">' +
      '<a class="btn primary" href="' + esc(p.url) + '" target="_blank" rel="noopener">arXiv 原文</a>' +
      (p.proof ? '<a class="btn" href="' + esc(p.proof) + '" target="_blank" rel="noopener">' + (p.venue === 'TACL' ? '期刊出版页' : p.venue === 'KDD' ? 'arXiv 录用说明' : 'OpenReview 录用记录') + '</a>' : '') +
      '<button class="btn" id="dRead" aria-pressed="' + isRead + '">' + (isRead ? '✓ 已读' : '标记已读') + '</button>' +
      '<button class="btn" id="dFav" aria-pressed="' + isFav + '">' + (isFav ? '★ 已收藏' : '☆ 收藏') + '</button>' +
      '<button class="btn ghost" id="dCite">复制引用</button></div></div>' +
      '<div class="blk"><h4>顺着读（共享环节 / 关键词）</h4><div class="rel">' +
      related(p).map(o => '<button class="mini" data-id="' + o.id + '" style="--mc:' + CC[o.t] + '"><span class="tag">' + o.t + '/' + pad(o.n) + '</span><span><span class="t">' + esc(o.name) + '</span><span class="g">' + esc(o.gist) + '</span></span></button>').join('') +
      '</div></div>';
    $('#dClose').onclick = closeDrawer;
    $('#dRead').onclick = () => { toggleRead(id); paintDrawer(id); };
    $('#dFav').onclick = () => toggleFav(id);
    $('#dCite').onclick = () => {
      const cite = p.name + ' (' + p.year + '). ' + p.title + '. ' + p.venue + ' ' + p.year + '. arXiv:' + p.arxiv + (p.stars === 1 ? ' [未核到 A 类录用]' : '');
      copyText(cite);
    };
    $$('#drawerBody .chip[data-k]').forEach(c => c.onclick = () => { S.kw = S.kw === c.dataset.k ? null : c.dataset.k; closeDrawer(); renderAll(); $('#library').scrollIntoView({ behavior: S.motion ? 'smooth' : 'auto' }); });
    $$('#drawerBody .mini').forEach(m => m.onclick = () => openDrawer(m.dataset.id));
    const list = filtered();
    const idx = list.findIndex(x => x.id === id);
    $('#dPrev').disabled = list.length < 2;
    $('#dNext').disabled = list.length < 2;
    $('#dPrev').onclick = () => { if (list.length > 1) openDrawer(list[(idx - 1 + list.length) % list.length].id); };
    $('#dNext').onclick = () => { if (list.length > 1) openDrawer(list[(idx + 1) % list.length].id); };
    $('#dPrev').textContent = idx > 0 ? '← ' + list[idx - 1].name : '← 上一篇';
    $('#dNext').textContent = idx >= 0 && idx < list.length - 1 ? list[idx + 1].name + ' →' : '下一篇 →';
  }
  function openDrawer(id) {
    if (!byId[id]) return;
    if (!drawerId) lastFocus = document.activeElement;
    drawerId = id; paintDrawer(id);
    $('#drawer').classList.add('on'); $('#drawer').setAttribute('aria-hidden', 'false');
    $('#scrim').classList.add('on');
    document.body.style.overflow = 'hidden';
    $('#drawerBody').scrollTop = 0;
    setTimeout(() => { const c = $('#dClose'); c && c.focus(); }, 60);
  }
  function closeDrawer() {
    drawerId = null;
    $('#drawer').classList.remove('on'); $('#drawer').setAttribute('aria-hidden', 'true');
    $('#scrim').classList.remove('on');
    document.body.style.overflow = '';
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  function copyText(t) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(() => toast('引用已复制到剪贴板'), () => fallbackCopy(t));
    } else fallbackCopy(t);
  }
  function fallbackCopy(t) {
    const ta = document.createElement('textarea');
    ta.value = t; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('引用已复制到剪贴板'); }
    catch (e) { toast('复制失败，请手动选择文本', { warn: true }); }
    ta.remove();
  }

  /* ── export ── */
  function exportMD() {
    const list = filtered();
    if (!list.length) return toast('当前筛选为空，无可导出内容', { warn: true });
    let md = '# RSI 阅读清单（' + list.length + ' 篇）\n\n';
    md += '> 导出时间 ' + new Date().toISOString().slice(0, 10) + ' · 排序：' + $('#fSort').selectedOptions[0].textContent + '\n';
    const f = [];
    if (S.q) f.push('搜索=' + S.q);
    if (S.threads.size) f.push('线程=' + [...S.threads].join('/'));
    if (S.years.size) f.push('年份=' + [...S.years].join('/'));
    if (S.venues.size) f.push('会议=' + [...S.venues].join('/'));
    if (S.stage) f.push('环节=' + D.STAGES[S.stage - 1].name);
    if (S.kw) f.push('关键词=' + S.kw);
    if (S.stars !== 'all') f.push('核验=' + S.stars);
    if (S.unread) f.push('只看未读');
    if (S.fav) f.push('只看收藏');
    md += '> 筛选：' + (f.length ? f.join(' · ') : '无') + '\n\n';
    D.THREADS.forEach(th => {
      const sub = list.filter(p => p.t === th.id);
      if (!sub.length) return;
      md += '## ' + th.id + '. ' + th.name + '（' + sub.length + ' 篇）\n\n';
      sub.forEach(p => {
        md += '### ' + pad(p.n) + ' · ' + p.name + '  \n';
        md += '- **标题**：' + p.title + '\n';
        md += '- **出处**：' + p.year + ' · ' + p.venue + '（' + p.vd + '）· 核验 ' + stars(p.stars) + '\n';
        md += '- **arXiv**：' + p.arxiv + ' · https://arxiv.org/abs/' + p.arxiv + '\n';
        md += '- **一句话**：' + p.gist + '\n';
        md += '- **要点**：' + p.detail + '\n';
        md += '- **环节**：' + p.stages.map(s => pad(s) + D.STAGES[s - 1].name).join('、') + '\n';
        md += '- **关键词**：' + p.kw.join('、') + '\n';
        md += '- **状态**：' + (S.read.has(p.id) ? '已读' : '未读') + (S.favs.has(p.id) ? ' · 已收藏' : '') + '\n\n';
      });
    });
    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'RSI-阅读清单-' + list.length + '篇.md';
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    toast('已导出 ' + list.length + ' 篇为 Markdown');
  }

  /* ── progress ── */
  function renderProgress() {
    const pc = S.read.size / P.length;
    $('#ring').style.strokeDashoffset = String(97.4 * (1 - pc));
    $('#ringval').textContent = Math.round(pc * 100) + '%';
    $('#sigRead').textContent = '已读 ' + S.read.size + ' / ' + P.length;
    const n26 = P.filter(p => p.year === 2026).length;
    if ($('#sigTotal')) $('#sigTotal').textContent = 'RSI · ' + P.length + ' 篇论文';
    if ($('#sig2026')) $('#sig2026').textContent = '2026: ' + n26 + ' 篇';
    if ($('#sigOld')) $('#sigOld').textContent = '2024–2025: ' + (P.length - n26) + ' 篇';
    if ($('#sigStar')) $('#sigStar').textContent = '★ 未核验: ' + P.filter(p => p.stars === 1).length + ' 篇';
    if ($('#conceptCount')) $('#conceptCount').textContent = D.CONCEPTS.length;
    $('#btnMarkRound').textContent = '标记第 ' + S.round + ' 轮已读';
  }

  /* ── reveal / nav / tint ── */
  let io = null;
  function observe(root) {
    if (!io) return;
    (root || document).querySelectorAll('.rv:not(.in)').forEach(el => io.observe(el));
  }
  function initObservers() {
    if (!('IntersectionObserver' in window)) { $$('.rv').forEach(e => e.classList.add('in')); return; }
    io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px', threshold: .06 });
    observe(document);
    const secs = $$('main section[id]');
    const tint = { chain: 'rgba(53,208,255,.07)', routes: 'rgba(139,123,255,.07)', evolution: 'rgba(255,176,46,.06)', library: 'rgba(168,240,42,.05)', concepts: 'rgba(46,230,168,.06)', plan: 'rgba(255,61,154,.06)', verify: 'rgba(255,90,95,.05)', top: 'transparent' };
    const so = new IntersectionObserver(es => {
      es.forEach(e => {
        if (!e.isIntersecting) return;
        const id = e.target.id;
        $$('#navlinks a').forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + id));
        $('#tint').style.background = 'radial-gradient(80% 60% at 50% 0%, ' + (tint[id] || 'transparent') + ', transparent 70%)';
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    secs.forEach(s => so.observe(s));
  }
  function onScroll() {
    const h = document.documentElement;
    const max = h.scrollHeight - h.clientHeight;
    $('#navprog').style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + '%';
    const tt = $('#toTop'); if (tt) tt.classList.toggle('on', h.scrollTop > 620);
  }

  /* ── starfield canvas (single rAF loop) ── */
  function initCanvas() {
    const cv = $('#stars'), ctx = cv.getContext('2d');
    if (!ctx) return;
    let w = 0, h = 0, dpr = 1, parts = [], raf = 0, running = false;
    const HUES = ['53,208,255', '168,240,42', '255,61,154', '139,123,255', '255,176,46'];
    function size() {
      dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      w = cv.clientWidth; h = cv.clientHeight;
      cv.width = Math.max(1, Math.floor(w * dpr)); cv.height = Math.max(1, Math.floor(h * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = Math.max(28, Math.min(78, Math.round(w * h / 22000)));
      parts = Array.from({ length: n }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - .5) * .16, vy: -.06 - Math.random() * .18,
        r: .7 + Math.random() * 1.9, a: .18 + Math.random() * .5,
        tw: Math.random() * Math.PI * 2, c: HUES[(Math.random() * HUES.length) | 0]
      }));
    }
    function frame(t) {
      raf = requestAnimationFrame(frame);
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < parts.length; i++) {
        const p = parts[i];
        p.x += p.vx; p.y += p.vy; p.tw += .02;
        if (p.y < -8) { p.y = h + 8; p.x = Math.random() * w; }
        if (p.x < -8) p.x = w + 8; else if (p.x > w + 8) p.x = -8;
        const a = p.a * (.6 + .4 * Math.sin(p.tw));
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.2832);
        ctx.fillStyle = 'rgba(' + p.c + ',' + a.toFixed(3) + ')'; ctx.fill();
        for (let j = i + 1; j < parts.length; j++) {
          const q = parts[j], dx = p.x - q.x, dy = p.y - q.y, d2 = dx * dx + dy * dy;
          if (d2 < 12100) {
            ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y);
            ctx.strokeStyle = 'rgba(143,166,216,' + ((1 - d2 / 12100) * .13).toFixed(3) + ')';
            ctx.lineWidth = .6; ctx.stroke();
          }
        }
      }
    }
    function start() { if (running || !S.motion || document.hidden) return; running = true; raf = requestAnimationFrame(frame); }
    function stop() { running = false; cancelAnimationFrame(raf); ctx.clearRect(0, 0, w, h); }
    size(); start();
    let rt = 0;
    window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { size(); if (!S.motion) { ctx.clearRect(0, 0, w, h); } }, 180); });
    document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());
    window.__atlasCanvas = { start, stop, resize: size };
  }

  /* ── display prefs ── */
  function applyDisplay() {
    const r = document.documentElement.style;
    r.setProperty('--dens', S.dens); r.setProperty('--scale', S.scale); r.setProperty('--glow', S.glow);
    document.body.classList.toggle('no-motion', !S.motion);
    document.body.classList.toggle('hi-contrast', S.contrast);
    $('#vDens').textContent = S.dens.toFixed(2) + '×';
    $('#vScale').textContent = S.scale.toFixed(2) + '×';
    $('#vGlow').textContent = S.glow.toFixed(2) + '×';
    if (window.__atlasCanvas) S.motion ? window.__atlasCanvas.start() : window.__atlasCanvas.stop();
  }

  /* ── master render ── */
  function renderAll() {
    renderRail(); renderLibrary(); renderConcepts(); renderRounds(); renderProgress(); renderSide(); renderHeroDist();
    buildLanes($('#lanes'), false);
    observe(document);
  }

  /* ── wire up ── */
  function init() {
    load();
    renderStats(); renderPipe(); renderSeams(); renderEvo(); renderVerify();
    $('#q').value = S.q; $('#fStars').value = S.stars; $('#fSort').value = S.sort;
    $('#fUnread').checked = S.unread; $('#fFav').checked = S.fav;
    if ($('#fFresh')) $('#fFresh').checked = S.fresh;
    syncFreshBtn();
    $('#rDens').value = S.dens; $('#rScale').value = S.scale; $('#rGlow').value = S.glow;
    $('#fMotion').checked = S.motion; $('#fContrast').checked = S.contrast;
    $$('#viewtabs button').forEach(b => { const on = b.dataset.v === S.view; b.classList.toggle('on', on); b.setAttribute('aria-selected', String(on)); });
    applyDisplay();
    renderAll();
    initObservers(); initCanvas(); onScroll();

    let qt = 0;
    $('#q').addEventListener('input', e => { clearTimeout(qt); const v = e.target.value; qt = setTimeout(() => { S.q = v.trim(); renderAll(); }, 160); });
    $('#fStage').addEventListener('change', e => { S.stage = +e.target.value; renderPipe(); renderAll(); });
    $('#fStars').addEventListener('change', e => { S.stars = e.target.value; renderAll(); });
    $('#fSort').addEventListener('change', e => { S.sort = e.target.value; renderAll(); });
    $('#fUnread').addEventListener('change', e => { S.unread = e.target.checked; renderAll(); });
    $('#fFav').addEventListener('change', e => { S.fav = e.target.checked; renderAll(); });
    $('#fFresh').addEventListener('change', e => { S.fresh = e.target.checked; syncFreshBtn(); renderAll(); });
    $('#btnFresh').onclick = () => {
      S.fresh = !S.fresh; syncFreshBtn(); renderAll();
      if (S.fresh) { $('#library').scrollIntoView({ behavior: S.motion ? 'smooth' : 'auto' }); toast('只看本轮新增：' + P.filter(p => p.fresh).length + ' 篇'); }
      else toast('已显示全部 ' + P.length + ' 篇');
    };
    $('#toTop').onclick = () => window.scrollTo({ top: 0, behavior: S.motion ? 'smooth' : 'auto' });
    $('#rDens').addEventListener('input', e => { S.dens = +e.target.value; applyDisplay(); save(); });
    $('#rScale').addEventListener('input', e => { S.scale = +e.target.value; applyDisplay(); save(); });
    $('#rGlow').addEventListener('input', e => { S.glow = +e.target.value; applyDisplay(); save(); });
    $('#fMotion').addEventListener('change', e => { S.motion = e.target.checked; applyDisplay(); save(); });
    $('#fContrast').addEventListener('change', e => { S.contrast = e.target.checked; applyDisplay(); save(); });

    $$('#viewtabs button').forEach(b => b.onclick = () => {
      S.view = b.dataset.v;
      $$('#viewtabs button').forEach(x => { const on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-selected', String(on)); });
      save(); renderLibrary();
    });

    $('#btnReset').onclick = () => {
      applySnap({}); S.sel.clear(); renderPipe(); renderAll(); toast('已重置全部筛选');
    };
    $('#btnRandom').onclick = () => {
      const list = filtered();
      if (!list.length) return toast('当前筛选为空', { warn: true });
      const p = list[(Math.random() * list.length) | 0];
      openDrawer(p.id); toast('随机深读：' + p.t + '/' + pad(p.n) + ' ' + p.name);
    };
    $('#btnSaveView').onclick = () => {
      const bits = [];
      if (S.kw) bits.push(S.kw);
      if (S.stage) bits.push('环节' + pad(S.stage));
      S.threads.forEach(t => bits.push(TNAME[t]));
      S.years.forEach(y => bits.push(y));
      S.venues.forEach(v => bits.push(v));
      if (S.q) bits.push('“' + S.q + '”');
      if (S.unread) bits.push('未读');
      if (S.fav) bits.push('收藏');
      const name = (bits.length ? bits.join(' · ') : '全部 ' + P.length + ' 篇') + '（' + filtered().length + '）';
      S.views.unshift({ name, snap: snapshot() });
      S.views = S.views.slice(0, 8); save(); renderViews();
      toast('已保存视图「' + name + '」');
    };
    $('#btnExport').onclick = exportMD;
    $('#btnExportTop').onclick = exportMD;
    $('#btnMarkRound').onclick = markRound;
    $('#btnClearRead').onclick = clearRead;
    $('#btnSelectAll').onclick = () => {
      const list = filtered();
      const allSel = list.every(p => S.sel.has(p.id));
      list.forEach(p => allSel ? S.sel.delete(p.id) : S.sel.add(p.id));
      renderLibrary();
      toast(allSel ? '已取消选择' : '已选择 ' + list.length + ' 篇');
    };
    $('#btnReadSel').onclick = () => {
      if (!S.sel.size) return bulkRead();
      const before = new Set(S.read);
      const ids = [...S.sel];
      ids.forEach(id => S.read.add(id)); S.sel.clear(); save(); renderAll();
      toast('已标记所选 ' + ids.length + ' 篇为已读', { action: '撤销', onAction: () => { S.read = before; save(); renderAll(); } });
    };

    $('#scrim').onclick = closeDrawer;
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('keydown', e => {
      if (e.key === 'Escape' && drawerId) { closeDrawer(); return; }
      if (drawerId && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
        const list = filtered(), idx = list.findIndex(x => x.id === drawerId);
        if (list.length > 1 && idx >= 0) { e.preventDefault(); openDrawer(list[(idx + (e.key === 'ArrowRight' ? 1 : -1) + list.length) % list.length].id); }
        return;
      }
      if (e.key === '/' && document.activeElement !== $('#q') && !drawerId) { e.preventDefault(); $('#q').focus(); }
    });
    $$('#navlinks a').forEach(a => a.addEventListener('click', () => {
      setTimeout(() => { const t = document.querySelector(a.getAttribute('href')); if (t) t.scrollIntoView({ behavior: S.motion ? 'smooth' : 'auto' }); }, 0);
    }));
    setTimeout(() => toast('提示：按 / 聚焦搜索，点卡片看详情，← → 在详情里翻篇', { ms: 6000 }), 900);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
