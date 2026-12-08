/* Nhặt Nắng — app.js
   Trang đọc toàn bộ sản phẩm từ data/products.json (do tools/build_product.py ghi ra).
   Thêm sản phẩm  : chạy công cụ, không cần sửa tệp này.
   Thêm LOẠI PHẦN mới (ví dụ "tool"): thêm một mục vào PARTS bên dưới.
   Thêm NHÓM sản phẩm mới (công cụ, khoá học): thêm vào "categories" trong products.json; bộ lọc tự hiện. */
(() => {
'use strict';

const CONFIG = {
  zalo: '0773314025',
  zaloLabel: '0773 314 025',
  dataUrl: 'data/products.json',
  leadEndpoint: 'https://script.google.com/macros/s/AKfycbwkSQuCCtBIuNXhmnOt24rxiiv9AG3rhgt5eRiMIOsSA-Km_BKM76AQnA8bQYKvZZ0J/exec',           // Google Apps Script "Nhặt Nắng - Khách hỏi mua" (tools/google-sheet.gs): lưu form và lượt bấm vào Google Sheet
  // Ảnh xem thử, trailer (thư mục p/) nằm trên Cloudflare R2. Khi chạy ở tên miền thật thì lấy từ R2,
  // còn khi mở thử trên máy hoặc bản xem trước thì lấy từ thư mục p/ đi kèm.
  mediaBase: 'https://media-nhatnang.ketdoannguyen.io.vn/',
  siteUrl: 'https://nhatnang.ketdoannguyen.io.vn',   // link chia sẻ từng bài: <siteUrl>/bai/<id>/
  mediaHosts: /(^|\.)ketdoannguyen\.io\.vn$|\.pages\.dev$/,
  // Con số ở khối "đã làm" và ô thống kê: Nhặt Nắng tự khai, sửa tại đây khi thay đổi (để '' thì ẩn ô đó)
  stats: { done: '200+', slides: '4.000+', pages: '1.500+' },
};
const media = o => {                                  // đổi mọi đường dẫn "p/..." trong dữ liệu sang địa chỉ R2
  if (typeof o === 'string') return o.startsWith('p/') ? CONFIG.mediaBase + o : o;
  if (Array.isArray(o)) return o.map(media);
  if (o && typeof o === 'object') { for (const k in o) o[k] = media(o[k]); }
  return o;
};
const NOTE = 'Bài có sẵn để mua. Muốn sửa hoặc thêm theo ý thầy cô, Nhặt Nắng hỗ trợ.';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const plain = s => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
const reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;
const canHover = matchMedia('(hover:hover) and (pointer:fine)').matches;
const ZALO = 'https://zalo.me/' + CONFIG.zalo;
let DB = { categories: [], products: [] };

const I = {
  video: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h13v12H3zM16 10l5-3v10l-5-3M8 10v4l3.5-2z"/></svg>',
  slide: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h18v12H3zM12 16v4M8 20h8"/></svg>',
  word: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6"/></svg>',
  pdf: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3zM9.5 19h5M10.5 21.5h3"/></svg>',
  go: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  back: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
  find: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/></svg>',
  lock: '<svg class="k" viewBox="0 0 48 48" aria-hidden="true"><rect x="9" y="21" width="30" height="21" rx="6" fill="#FFC42E"/><path d="M15 21v-6a9 9 0 0 1 18 0v6" fill="none" stroke="#16205C" stroke-width="4" stroke-linecap="round"/><circle cx="24" cy="31" r="3.5" fill="#16205C"/></svg>',
  sun: '<svg viewBox="0 0 32 32" aria-hidden="true"><g stroke="#F7861C" stroke-width="2.6" stroke-linecap="round"><path d="M16 2v4M16 26v4M2 16h4M26 16h4M6 6l3 3M23 23l3 3M26 6l-3 3M9 23l-3 3"/></g><circle cx="16" cy="16" r="6.5" fill="#FFC42E"/></svg>'
};

/* ---------- các loại phần của một sản phẩm ---------- */
const lockCard = (title, inside, p, cta) => `<div class="lock-card">${I.lock}<b>${esc(title)}</b>
  <ul>${(inside || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
  <a class="btn b-sun" href="${ZALO}" target="_blank" rel="noopener" data-zalo="${esc(p.code)}">${esc(cta)}</a></div>`;

const reel = (part, cls, size) => `<ol class="reel ${cls} protect">${part.pages.map((src, i) => `<li class="pg" data-n="${i + 1}" data-of="${part.total}" data-unit="${esc(part.unit)}">
    <span class="pg-n">${i + 1} / ${part.total}</span>
    <div class="pg-f"><img src="${esc(src)}" alt="${esc(part.label)}, ${esc(part.unit)} ${i + 1}" loading="lazy" decoding="async" draggable="false" ${size}></div></li>`).join('')}</ol>`;
const rest = (part, p, cta, cls = '') => part.total > part.shown
  ? `<div class="lock ${cls}"${part.locked ? ` style="background-image:url('${esc(part.locked)}')"` : ''}>${lockCard(`Còn ${part.total - part.shown} ${part.unit} nữa`, part.inside, p, cta)}</div>` : '';

const PARTS = {
  video: {
    tab: 'Video', icon: I.video,
    line: part => ({ t: part.label + ', ' + part.total, s: `Xem thử ${part.seconds} giây đầu` }),
    chip: part => 'Video ' + part.total,
    head: part => `Xem thử ${part.seconds} giây đầu của video dài ${part.total}.`,
    body: (part, p) => `<div class="vid protect"><video playsinline preload="none" poster="${esc(part.poster)}" src="${esc(part.src)}" controlslist="nodownload noplaybackrate noremoteplayback" disablepictureinpicture disableremoteplayback></video>
      <button class="vid-play" type="button" aria-label="Phát trailer"><span><i></i>Xem trailer ${part.seconds} giây</span></button>
      <div class="vid-end" hidden><div>${lockCard('Hết phần xem thử', part.inside, p, 'Nhận video đầy đủ qua Zalo')}<button class="again-btn" type="button">Xem lại trailer</button></div></div></div>`
  },
  slide: {
    tab: 'Slide', icon: I.slide,
    line: part => ({ t: `${part.label}: ${part.total} slide`, s: `Xem thử ${part.shown} slide đầu` }),
    chip: part => part.total + ' slide',
    head: part => `Xem thử ${part.shown} trên ${part.total} slide. Cuộn xuống để xem lần lượt.`,
    body: (part, p) => reel(part, 'deck', 'width="1280" height="720"') + rest(part, p, 'Nhận bản đầy đủ qua Zalo')
  },
  word: {
    tab: 'Giáo án', icon: I.word,
    line: part => ({ t: `${part.label}: ${part.total} trang`, s: `Xem thử ${part.shown} trang đầu` }),
    chip: part => `Giáo án ${part.total} trang`,
    head: part => `Xem thử ${part.shown} trên ${part.total} trang. Thông tin lớp, ngày dạy và giáo viên để trống cho thầy cô điền.`,
    body: (part, p) => reel(part, 'word', 'width="1000" height="1414"') + rest(part, p, 'Nhận giáo án đầy đủ qua Zalo', 'paper')
  },
  pdf: {
    tab: 'Tài liệu', icon: I.pdf,
    line: part => ({ t: `${part.label}: ${part.total} trang`, s: `Xem thử ${part.shown} trang đầu` }),
    chip: part => part.tab || part.label,
    head: part => `Xem thử ${part.shown} trên ${part.total} trang.`,
    body: (part, p) => reel(part, 'doc', '') + rest(part, p, 'Nhận bản đầy đủ qua Zalo', 'paper')
  }
};
const known = p => p.parts.filter(x => PARTS[x.type]);
const has = (p, type) => p.parts.some(x => x.type === type);
const meta = p => [[p.subject, (p.grade || '').toLowerCase()].filter(Boolean).join(' '), p.book, p.lesson].filter(Boolean).join(', ');
const tagline = p => [p.grade || p.level, p.subject].filter(Boolean).join(' · ');
const catLabel = id => (DB.categories.find(c => c.id === id) || {}).label || '';
const themeVars = p => `--accent:${esc(p.theme?.accent || '#EF3F6B')};--soft:${esc(p.theme?.soft || '#FFF6E3')}`;
const byId = id => DB.products.find(p => p.id === id);
const PAGE_ID = decodeURIComponent((location.pathname.match(/\/bai\/([^/]+)/) || [])[1] || '');   // đang ở trang riêng của một bài
const shareUrl = p => `${CONFIG.siteUrl}/bai/${p.id}/`;

/* ---------- thẻ sản phẩm ---------- */
function stage(p, cls = 'pc-stage') {
  // Ảnh bìa giữ nguyên khung 16:9; nhân vật 3D đứng ở dải trống bên phải, chỉ chạm mép ảnh (không che ảnh).
  const h = p.hero || {}, fig = h.char || (h.props || [])[0];
  return `<div class="${cls}${fig ? ' has-fig' : ''}">
      <div class="pc-bg"><i style="background-image:url('${esc(p.cover)}')"></i>${!fig && has(p, 'video') ? '<span class="pc-play"></span>' : ''}</div>
      <div class="tag"><span class="ok">${esc(p.status || 'Có sẵn')}</span><span>${esc(catLabel(p.category))}</span></div>
      ${fig ? `<img class="pc-char${h.char ? '' : ' prop'}" src="${esc(fig)}" alt="" loading="lazy">` : ''}
    </div>`;
}
function card(p, i = 0) {
  return `<a class="pc rv" href="bai/${esc(p.id)}/" data-sp="${esc(p.id)}" style="${themeVars(p)};--d:${(i % 3) * .08}s">
    ${stage(p)}
    <div class="pc-body">
      <p class="pc-meta">${esc(meta(p))}</p>
      <h3>${esc(p.title)}</h3>
      ${p.concept ? `<p class="pc-concept script">${esc(p.concept)}</p>` : ''}
      <ul class="parts">${known(p).map(x => `<li>${esc(PARTS[x.type].chip(x))}</li>`).join('')}</ul>
      <span class="pc-go">Xem thử và nhận báo giá<i>${I.go}</i></span>
    </div></a>`;
}

/* ---------- tìm kiếm và bộ lọc ---------- */
const F = { q: '', type: '', level: '', subject: '', kind: '', sort: 'moi' };
const TYPES = [['', 'Tất cả'], ['full', 'Trọn bộ'], ['word', 'Giáo án'], ['slide', 'Slide'], ['video', 'Video']];
const hay = p => plain([p.title, p.concept, p.subject, p.grade, p.level, p.book, p.lesson, p.code, p.summary, ...(p.kinds || []), ...(p.highlights || [])].join(' '));
function matches(p) {
  if (F.q && !(phrase ? p._hay.includes(plain(F.q)) : plain(F.q).split(/\s+/).every(w => p._hay.includes(w)))) return false;
  if (F.type === 'full' ? new Set(known(p).map(x => x.type)).size < 2 : F.type && !has(p, F.type)) return false;
  if (F.level && p.level !== F.level) return false;
  if (F.subject && p.subject !== F.subject) return false;
  if (F.kind && !(p.kinds || []).includes(F.kind)) return false;
  return true;
}
const gradeNo = p => +(String(p.grade || '').match(/\d+/) || [99])[0];
function drawFinder() {
  const P = DB.products, uniq = a => [...new Set(a.filter(Boolean))];
  const levels = ['Tiểu học', 'THCS', 'THPT'].filter(l => P.some(p => p.level === l));
  const subjects = uniq(P.map(p => p.subject)), kinds = uniq(P.flatMap(p => p.kinds || []));
  const row = (g, name, items) => items.length > 1 ? `<div class="frow"><b>${name}</b><div class="fchips">${items.map(([v, l]) => `<button class="chip" type="button" data-g="${g}" data-v="${esc(v)}" aria-pressed="${F[g] === v}">${esc(l)}</button>`).join('')}</div></div>` : '';
  const all = a => [['', 'Tất cả'], ...a.map(x => [x, x])];
  $('#filters').innerHTML = row('type', 'Gồm', TYPES) + row('level', 'Cấp học', all(levels)) + row('subject', 'Môn', all(subjects)) + row('kind', 'Loại tiết', all(kinds));
}
let SHOW = 6;            // số bài hiện lúc đầu; bấm "Xem thêm" thì hiện hết
let phrase = false;   // ưu tiên khớp nguyên cụm từ; không có bài nào khớp cụm thì khớp từng từ
function drawCatalog() {
  phrase = !!F.q && DB.products.some(p => p._hay.includes(plain(F.q)));
  let L = DB.products.filter(matches);
  L = F.sort === 'lop' ? [...L].sort((a, b) => gradeNo(a) - gradeNo(b)) : F.sort === 'ten' ? [...L].sort((a, b) => a.title.localeCompare(b.title, 'vi')) : L;
  const active = F.q || F.type || F.level || F.subject || F.kind;
  const nF = ['type', 'level', 'subject', 'kind'].filter(k => F[k]).length;
  $('#count').innerHTML = active ? `<b>${L.length}</b> / ${DB.products.length} bài <button class="clear" type="button" id="clear">Xoá lọc</button>` : `<b>${DB.products.length}</b> bài đang mở xem thử`;
  $('#ftog').querySelector('span').textContent = nF ? `Bộ lọc (${nF})` : 'Bộ lọc';
  const shown = active ? L : L.slice(0, SHOW), left = L.length - shown.length;
  const fresh = `<a class="pc new rv" href="#lienhe">${I.sun}<b>Đặt làm bài mới</b><span>Chưa có bài thầy cô cần? Nhặt Nắng làm mới theo đúng bài, đúng lớp của thầy cô.</span></a>`;
  $('#grid').innerHTML = (L.length ? shown.map(card).join('') : '<p class="empty">Chưa có bài phù hợp với lựa chọn này. Thầy cô thử từ khoá khác hoặc đặt làm mới.</p>') + (left ? '' : fresh);
  $('#morerow').innerHTML = left ? `<button class="btn b-navy" type="button" id="more">Xem thêm ${left} bài</button><p>Chưa có bài thầy cô cần? <a href="#lienhe">Đặt làm bài mới</a></p>` : '';
  $$('#filters .chip').forEach(c => c.setAttribute('aria-pressed', String(F[c.dataset.g] === c.dataset.v)));
  watch($('#grid')); tilt($('#grid'));
}
function drawStats() {
  const st = CONFIG.stats || {};
  const S = [[st.done, 'bài đã làm cho thầy cô'], [st.slides, 'slide đã thiết kế'], [st.pages, 'trang giáo án đã soạn'], [String(DB.products.length), 'bài mở xem thử tại đây']].filter(x => x[0]);
  $('#stats').innerHTML = S.map(([n, l]) => { const num = String(n).replace(/\D/g, ''), suf = String(n).replace(/[\d.]/g, ''); return `<div><b data-count="${num}" data-suf="${esc(suf)}">${esc(n)}</b><span>${l}</span></div>`; }).join('');
  $$('#stats [data-count]').forEach(el => cntIO.observe(el));
}

/* ---------- hàng sản phẩm trôi theo vòng cung ở đầu trang ---------- */
const ARC = { off: 0, want: 1, speed: 1, vel: 0, target: null, cards: [], place() {} };
function drawHero() {
  const P = DB.products;
  $('#cast').innerHTML = P.filter(p => p.hero?.char).slice(0, 2).map(p => `<img src="${esc(p.hero.char)}" alt="">`).join('');
  const items = [...P];
  while (items.length && items.length < 7) items.push(...P.slice(0, 7 - items.length));
  const arc = $('#arc');
  arc.innerHTML = items.map((p, i) => `<button class="ac" type="button" data-id="${esc(p.id)}" style="--i:${i};${themeVars(p)}" aria-label="Xem nhanh: ${esc(p.title)}, ${esc(tagline(p))}">
      <img src="${esc(p.cover)}" alt="" draggable="false"><span class="ac-cap"><small>${esc(tagline(p))}</small><b>${esc(p.title)}</b></span></button>`).join('');
  const cards = ARC.cards = [...arc.children], n = cards.length;
  if (!n) return;
  let last = 0, sy = scrollY, geo = {};
  const measure = () => { const w = cards[0].offsetWidth, gap = w + Math.max(16, w * .08); geo = { w, gap, span: gap * n, vw: arc.offsetWidth }; };
  const xOf = i => ((i * geo.gap + ARC.off) % geo.span + geo.span) % geo.span - geo.span / 2;
  const prev = cards.map(() => ({ t: '', v: '', z: '' })), counter = $('#arc-count');
  let near = -1;
  const place = ARC.place = () => {                   // chỉ ghi lại thuộc tính nào thật sự đổi để trình duyệt đỡ phải vẽ lại
    const small = geo.vw < 700;
    let best = 1e9, bi = 0;
    cards.forEach((c, i) => {
      const x = xOf(i), u = x / (geo.vw / 2), o = prev[i];
      const t = `translate3d(${x.toFixed(1)}px,${(u * u * (small ? 26 : 64)).toFixed(1)}px,0) rotate(${(u * (small ? 4.5 : 7)).toFixed(2)}deg)`;
      const v = Math.abs(x) > geo.vw / 2 + geo.w ? 'hidden' : 'visible', z = String(100 - Math.round(Math.abs(u) * 10));
      if (t !== o.t) { c.style.transform = t; o.t = t; }
      if (v !== o.v) { c.style.visibility = v; o.v = v; }
      if (z !== o.z) { c.style.zIndex = z; o.z = z; }
      if (Math.abs(x) < best) { best = Math.abs(x); bi = i; }
    });
    if (counter && bi !== near) { near = bi; counter.textContent = `${(bi % P.length) + 1} / ${P.length}`; }
  };
  ARC.center = i => { const x = xOf(i); ARC.target = ARC.off - x; };
  ARC.step = d => { ARC.target = (ARC.target ?? ARC.off) - d * geo.gap; };
  let onScreen = true, running = false;
  new IntersectionObserver(es => { onScreen = es[0].isIntersecting; if (onScreen && !running && !reduce) { running = true; last = 0; requestAnimationFrame(tick); } }).observe(arc);
  const tick = t => {
    if (!onScreen || document.hidden) { running = false; return; }   // hàng bài khuất màn hình thì dừng hẳn, đỡ tốn máy
    const dt = Math.min(50, t - (last || t)); last = t;
    const dy = scrollY - sy; sy = scrollY;
    if (ARC.target != null) {                         // đang trượt tới một thẻ được chọn
      ARC.off += (ARC.target - ARC.off) * .16;
      if (Math.abs(ARC.target - ARC.off) < 1.5) { ARC.off = ARC.target; if (!ARC.hold) ARC.target = null; }
    } else if (!ARC.drag) {
      ARC.speed += (ARC.want - ARC.speed) * .06;
      ARC.off -= dt * .03 * ARC.speed + dy * .2;
      if (Math.abs(ARC.vel) > .01) { ARC.off += ARC.vel * dt; ARC.vel *= .94; }
    }
    place();
    requestAnimationFrame(tick);
  };
  document.addEventListener('visibilitychange', () => { if (!document.hidden && onScreen && !running && !reduce) { running = true; last = 0; requestAnimationFrame(tick); } });
  measure(); place();
  addEventListener('resize', () => { measure(); place(); });
  /* kéo để xem, bấm để mở xem nhanh */
  let sx = 0, lx = 0, lt = 0, moved = 0, downCard = null;
  arc.addEventListener('pointerdown', e => {
    if (e.button) return;
    ARC.drag = true; ARC.target = null; ARC.hold = false; ARC.vel = 0; sx = lx = e.clientX; lt = e.timeStamp; moved = 0; downCard = e.target.closest('.ac');
    arc.setPointerCapture(e.pointerId); arc.classList.add('grab');
  });
  arc.addEventListener('pointermove', e => {
    if (!ARC.drag) return;
    const dx = e.clientX - lx, dt = Math.max(1, e.timeStamp - lt);
    ARC.off += dx; ARC.vel = dx / dt; moved += Math.abs(dx); lx = e.clientX; lt = e.timeStamp;
    if (reduce) place();
  });
  const up = e => {
    if (!ARC.drag) return;
    ARC.drag = false; arc.classList.remove('grab');
    if (moved < 7 && downCard) { ARC.vel = 0; openQuick(downCard.dataset.id, cards.indexOf(downCard)); }
    else if (reduce) place();
  };
  arc.addEventListener('pointerup', up); arc.addEventListener('pointercancel', up);
  arc.addEventListener('keydown', e => { const c = e.target.closest('.ac'); if (c && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openQuick(c.dataset.id, cards.indexOf(c)); } });
  $$('.arc-btn').forEach(b => b.addEventListener('click', () => { ARC.step(+b.dataset.d); if (reduce) { ARC.off = ARC.target; ARC.target = null; place(); } }));
  if (canHover) { arc.addEventListener('pointerenter', () => ARC.want = 0); arc.addEventListener('pointerleave', () => ARC.want = 1); }
  if (!reduce) { running = true; requestAnimationFrame(tick); }
}

/* ---------- video giới thiệu 30 giây (ghép từ các bài, tools/make_showreel.py) ---------- */
function drawReel() {
  const r = DB.showreel, sec = $('#gioithieu');
  if (!r || !sec) return;
  const v = $('#showreel'), btn = $('.reel-play');
  v.poster = r.poster; v.src = r.src; sec.hidden = false; watch(sec);
  const play = () => v.play().then(() => sec.classList.add('playing')).catch(() => sec.classList.remove('playing'));
  btn.addEventListener('click', () => { if (v.paused) { play(); track('showreel_play', {}); } else { v.pause(); sec.classList.remove('playing'); } });
  v.addEventListener('click', () => { v.pause(); sec.classList.remove('playing'); });
  if (!reduce) new IntersectionObserver(es => es.forEach(e => {   // tự chạy (không tiếng) khi lướt tới, dừng khi lướt qua
    if (e.isIntersecting) play(); else { v.pause(); sec.classList.remove('playing'); }
  }), { threshold: .45 }).observe(v);
}

/* ---------- hộp xem nhanh ---------- */
function openQuick(id, idx) {
  const p = byId(id), d = $('#quick');
  if (!p) return;
  if (idx != null && ARC.center) { ARC.hold = true; ARC.center(idx); if (reduce) { ARC.off = ARC.target; ARC.place(); } }
  ARC.cards.forEach((c, i) => c.classList.toggle('picked', i === idx));
  d.style.cssText = themeVars(p);
  d.innerHTML = `<button class="q-x" type="button" aria-label="Đóng" data-close>×</button>
    ${stage(p, 'pc-stage q-stage')}
    <div class="q-body">
      <p class="pc-meta">${esc(meta(p))}</p>
      <h3 id="q-title">${esc(p.title)}</h3>
      ${p.concept ? `<p class="pc-concept script">${esc(p.concept)}</p>` : ''}
      <p class="q-sum">${esc(p.summary)}</p>
      <ul class="parts">${known(p).map(x => `<li>${esc(PARTS[x.type].chip(x))}</li>`).join('')}</ul>
      <p class="q-note">${NOTE}</p>
      <div class="q-cta"><a class="btn b-navy" href="#sp-${esc(p.id)}" data-close>Xem chi tiết và xem thử</a><a class="btn b-sun" href="${ZALO}" target="_blank" rel="noopener" data-zalo="${esc(p.code)}">Nhận báo giá qua Zalo</a></div>
    </div>`;
  if (!d.open) d.showModal();
  track('quick_view', { code: p.code });
}
function closeQuick() { const d = $('#quick'); if (d.open) d.close(); }

/* ---------- trang sản phẩm ---------- */
function productHTML(p) {
  const h = p.hero || {}, parts = known(p);
  const others = DB.products.filter(x => x.id !== p.id && (x.subject === p.subject || x.level === p.level)).concat(DB.products.filter(x => x.id !== p.id)).filter((x, i, a) => a.indexOf(x) === i).slice(0, 3);
  const tabName = (x, i) => x.tab || PARTS[x.type].tab;
  return `<article class="pv" style="${themeVars(p)}">
  <section class="pv-hero" id="pv-top">
    <div class="pv-bg" style="background-image:url('${esc(h.bg || p.cover)}');background-position:${esc(h.bgPos || '50% 50%')}"></div>
    <div class="wrap pv-grid${h.char ? '' : ' solo'}">
      <div>
        <a class="back" href="#kho">${I.back}Tất cả sản phẩm</a>
        <p class="pv-meta">${esc(meta(p))}</p>
        <h1>${esc(p.title)}</h1>
        ${p.concept ? `<p class="pv-concept script">${esc(p.concept)}</p>` : ''}
        <p class="pv-sum">${esc(p.summary)}</p>
        <ul class="chips"><li class="ok">${esc(p.status || 'Có sẵn')}</li>${[catLabel(p.category), p.duration, ...(p.kinds || [])].filter(Boolean).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
        <div class="cta"><a class="btn b-sun" href="${ZALO}" target="_blank" rel="noopener" data-zalo="${esc(p.code)}">Nhận báo giá qua Zalo</a><button class="btn b-ghost" type="button" data-to="part-1">Xem thử bên dưới</button></div>
        <p class="pv-code">Mã bài<b>${esc(p.code)}</b></p>
      </div>
      ${h.char ? `<div class="pv-cast" style="--r:${h.charRatio || .47}">${(h.props || []).slice(0, 3).map((s, k) => `<img class="p p${k + 1}" src="${esc(s)}" alt="">`).join('')}<img class="c" src="${esc(h.char)}" alt=""></div>` : ''}
    </div>
  </section>
  <div class="tabs"><div class="wrap">
    <button type="button" class="on" data-to="pv-over">Tổng quan</button>
    ${parts.map((x, i) => `<button type="button" data-to="part-${i + 1}">${esc(tabName(x, i))}</button>`).join('')}
    <button type="button" data-to="lienhe">Hỏi mua</button><span class="now" id="now" aria-live="polite"></span>
  </div></div>
  <div class="wrap over" id="pv-over">
    <div class="box rv"><h2>Bộ sản phẩm gồm</h2><ul class="inc">${parts.map(x => { const l = PARTS[x.type].line(x); return `<li><i>${PARTS[x.type].icon}</i><div><b>${esc(l.t)}</b><span>${esc(l.s)}</span></div></li>`; }).join('')}</ul>
      ${p.extras?.length ? `<p class="extra">Kèm theo: ${p.extras.map(esc).join('; ')}.</p>` : ''}
      <p class="custom">${NOTE}</p></div>
    <div class="box rv" style="--d:.1s"><h2>Điểm nổi bật</h2><ul class="ticks">${(p.highlights || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
    <div class="box share rv" style="--d:.15s">
      <img class="qr" src="bai/${esc(p.id)}/qr.svg" alt="Mã QR mở bài ${esc(p.title)}" width="132" height="132" loading="lazy">
      <div><h2>Gửi bài này cho đồng nghiệp</h2>
        <p>Quét mã để mở bài trên điện thoại, hoặc gửi link vào nhóm Zalo của tổ. Link có sẵn ảnh bìa và tên bài.</p>
        <div class="share-btns">
          <button class="btn b-zalo" type="button" data-share="zalo" data-id="${esc(p.id)}">Gửi bài này qua Zalo</button>
          <button class="btn b-line" type="button" data-share="copy" data-id="${esc(p.id)}">Sao chép link</button>
          <a class="btn b-line" href="https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl(p))}" target="_blank" rel="noopener" data-share="fb" data-id="${esc(p.id)}">Facebook</a>
        </div></div>
    </div>
  </div>
  ${parts.map((x, i) => `<section class="part" id="part-${i + 1}" data-type="${esc(x.type)}"><div class="wrap">
    <header class="part-h rv"><h2>${esc(x.label)}</h2><p>${esc(PARTS[x.type].head(x))}</p></header>
    ${PARTS[x.type].body(x, p)}</div></section>`).join('')}
  <section class="pv-proof"><div class="wrap">
    <figure class="rv protect"><img src="assets/img/fb5.jpg" alt="Tin nhắn của thầy cô: tiết dự giờ xếp loại giỏi, bài chiếu rất đẹp, lần sau ghé tiếp" loading="lazy" width="480" height="344"></figure>
    <div class="rv" style="--d:.1s"><b>${esc((CONFIG.stats || {}).done || 'Nhiều')} bài đã theo thầy cô lên lớp</b>
      <p>Tiết dự giờ xếp loại giỏi, hội đồng khen bài giảng sáng tạo và ấn tượng: đó là lời thầy cô nhắn lại sau tiết dạy.</p>
      <a href="#camnhan">Đọc thêm lời nhắn của thầy cô</a></div>
  </div></section>
  <section class="end"><div class="wrap"><div class="rv"><h2>Thầy cô muốn dùng bài này?</h2>
    <p>Nhắn Zalo kèm mã <b>${esc(p.code)}</b>. Nhặt Nắng gửi báo giá, bàn giao file gốc, và sửa hoặc thêm theo ý thầy cô.</p>
    <div class="cta"><a class="btn b-sun" href="${ZALO}" target="_blank" rel="noopener" data-zalo="${esc(p.code)}">Nhắn Zalo ${CONFIG.zaloLabel}</a><button class="btn b-ghost" type="button" data-to="lienhe">Để lại thông tin</button></div></div>
    ${h.char ? `<img src="${esc(h.char)}" alt="">` : ''}</div></section>
  ${others.length ? `<section class="more"><div class="wrap"><h2 class="rv">Bài khác của Nhặt Nắng</h2><div class="grid">${others.map(card).join('')}</div></div></section>` : ''}
  </article>`;
}

function bindProduct(p, root) {
  const now = $('#now', root), tabs = $$('.tabs button', root);
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    now.textContent = `Đang xem ${e.target.dataset.unit} ${e.target.dataset.n}/${e.target.dataset.of}`;
  }), { rootMargin: '-35% 0px -35% 0px' });
  const first = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); first.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px' });
  $$('.pg', root).forEach(el => { io.observe(el); first.observe(el); });
  const secIO = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    tabs.forEach(b => b.classList.toggle('on', b.dataset.to === e.target.id));
    const on = tabs.find(b => b.classList.contains('on')), bx = on && on.parentElement;   // chỉ cuộn ngang hàng tab, không làm gián đoạn cuộn trang
    if (bx && bx.scrollWidth > bx.clientWidth) bx.scrollTo({ left: on.offsetLeft - bx.clientWidth / 2 + on.offsetWidth / 2, behavior: 'smooth' });
    if (e.target.dataset.type === 'video' || e.target.id === 'pv-over') now.textContent = '';
  }), { rootMargin: '-45% 0px -50% 0px' });
  $$('#pv-over,.part', root).forEach(el => secIO.observe(el));
  bound.push(io, first, secIO);
  $$('.vid', root).forEach(box => {
    const v = $('video', box), play = $('.vid-play', box), end = $('.vid-end', box);
    const run = () => { $$('video', root).forEach(o => o !== v && o.pause()); play.hidden = true; end.hidden = true; v.controls = true; v.currentTime = 0; v.play().catch(() => { play.hidden = false; v.controls = false; }); };
    play.addEventListener('click', () => { run(); track('trailer_play', { code: p.code }); });
    $('.again-btn', box).addEventListener('click', run);
    v.addEventListener('ended', () => { v.controls = false; end.hidden = false; });
  });
  const cast = $('.pv-cast', root);
  if (cast && canHover && !reduce) {
    let tx = 0, ty = 0, x = 0, y = 0;
    $('.pv-hero', root).addEventListener('pointermove', e => { tx = e.clientX / innerWidth - .5; ty = e.clientY / innerHeight - .5; });
    const loop = () => {
      if (!cast.isConnected) return;
      x += (tx - x) * .08; y += (ty - y) * .08;
      $('.c', cast).style.translate = `${(-x * 16).toFixed(1)}px ${(-y * 8).toFixed(1)}px`;
      $$('.p', cast).forEach((el, i) => el.style.translate = `${(x * (26 + i * 14)).toFixed(1)}px ${(y * (20 + i * 10)).toFixed(1)}px`);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
  tilt(root);
}

/* ---------- điều hướng (theo #sp-<id>) ---------- */
let bound = [], view = '';
const swap = fn => (!reduce && document.startViewTransition) ? document.startViewTransition(fn) : fn();
function route() {
  const h = decodeURIComponent(location.hash.slice(1));
  const p = (h.startsWith('sp-') && byId(h.slice(3))) || byId(PAGE_ID);
  closeQuick();
  if (p) {
    if (view === p.id) return;
    swap(() => {
      bound.forEach(o => o.disconnect()); bound = [];
      $('#home').hidden = true;
      const root = $('#product'); root.hidden = false; root.innerHTML = productHTML(p);
      document.body.classList.add('pv-on'); $('#nav').classList.add('solid');
      $('#bartitle').textContent = p.title; $('#barbtn').dataset.zalo = p.code; $('#sp').value = p.code;
      if (!PAGE_ID) document.title = p.title + ' | Nhặt Nắng'; view = p.id;
      scrollTo({ top: 0, behavior: 'instant' });
      bindProduct(p, root); watch(root);
    });
    track('view_product', { code: p.code });
    return;
  }
  const was = view; view = '';
  const go = () => {
    if (was) {
      bound.forEach(o => o.disconnect()); bound = [];
      $('#product').hidden = true; $('#product').innerHTML = ''; $('#home').hidden = false;
      document.body.classList.remove('pv-on'); document.title = 'Nhặt Nắng'; onScroll();
    }
    const el = h && document.getElementById(h);
    if (el) el.scrollIntoView({ behavior: was ? 'instant' : 'smooth' }); else if (was) scrollTo({ top: 0, behavior: 'instant' });
  };
  was ? swap(go) : go();
}

/* ---------- chuyển động chung ---------- */
const rvIO = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); rvIO.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px' });
const watch = root => $$('.rv:not(.in)', root).forEach(el => rvIO.observe(el));
const cntIO = new IntersectionObserver(es => es.forEach(e => {
  if (!e.isIntersecting) return; cntIO.unobserve(e.target);
  const el = e.target, to = +el.dataset.count, suf = el.dataset.suf || '', t0 = performance.now();
  if (reduce) return;
  const step = t => { const k = Math.min(1, (t - t0) / 1300); el.textContent = Math.round(to * (1 - Math.pow(1 - k, 3))).toLocaleString('vi-VN') + suf; if (k < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}), { threshold: .6 });
function tilt(root) {                     // thẻ sản phẩm nghiêng nhẹ theo con trỏ (chỉ trên máy có chuột)
  if (!canHover || reduce) return;
  $$('.pc:not(.new):not([data-tilt])', root).forEach(c => {
    c.dataset.tilt = 1;
    let ev = null;
    c.addEventListener('pointermove', e => {
      if (!ev) requestAnimationFrame(() => { const r = c.getBoundingClientRect(); c.style.setProperty('--rx', ((.5 - (ev.clientY - r.top) / r.height) * 5).toFixed(2) + 'deg'); c.style.setProperty('--ry', (((ev.clientX - r.left) / r.width - .5) * 6).toFixed(2) + 'deg'); ev = null; });
      ev = e;
    });
    c.addEventListener('pointerleave', () => { c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ry', '0deg'); });
  });
}
let scrolling = false, PAR = null;
function onScroll() {                      // gom mọi việc khi cuộn vào một khung hình
  if (scrolling) return;
  scrolling = true;
  requestAnimationFrame(() => {
    scrolling = false;
    const y = scrollY;
    $('#nav').classList.toggle('solid', y > 24 || !!view);
    $('#fab').classList.toggle('on', y > 520);
    const max = document.documentElement.scrollHeight - innerHeight;
    $('#bar-top').style.transform = `scaleX(${max > 0 ? Math.min(1, y / max) : 0})`;
    if (!view && !reduce && y < innerHeight) {
      PAR = PAR || [['.sun', .14], ['.rays', .14], ['.hero-cast', -.05], ['.hero-copy', .06]].map(([s, k]) => [$(s), k]).filter(a => a[0]);
      PAR.forEach(([el, k]) => { el.style.translate = `0 ${(y * k).toFixed(1)}px`; });
    }
  });
}

/* ---------- liên hệ: Zalo, form, ghi nhận ---------- */
function track(event, data) {            // chỉ gửi khi đã cấu hình nơi lưu (Google Sheet)
  if (!CONFIG.leadEndpoint) return;
  // không dùng sendBeacon: Apps Script bỏ qua yêu cầu beacon (đã thử 08/12/2026), fetch keepalive thì ghi được
  try { fetch(CONFIG.leadEndpoint, { method: 'POST', mode: 'no-cors', keepalive: true, credentials: 'omit', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify({ event, at: new Date().toISOString(), page: PAGE_ID ? location.pathname : location.hash, ...data }) }).catch(() => {}); } catch (e) { /* bỏ qua */ }
}
const copy = async s => { try { await navigator.clipboard.writeText(s); return true; } catch (e) { return false; } };
let toastT;
function toast(html) { const t = $('#toast'); t.innerHTML = html; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 6000); }

document.addEventListener('click', async e => {
  if (e.target.closest('[data-close]') || e.target.id === 'quick') closeQuick();
  const tog = e.target.closest('#navtog'), nav = $('#nav');
  if (tog || nav.classList.contains('open')) {                // menu điện thoại: bấm nút để mở, bấm chỗ khác hoặc chọn mục thì đóng
    const open = tog ? !nav.classList.contains('open') : false;
    nav.classList.toggle('open', open); $('#navtog').setAttribute('aria-expanded', String(open)); $('#navtog').setAttribute('aria-label', open ? 'Đóng menu' : 'Mở menu');
    if (tog) return;
  }
  const sp = e.target.closest('a[data-sp]');                   // thẻ bài: ở trang chủ mở ngay trong trang; phím giữa/Ctrl vẫn mở link thật /bai/<id>/
  if (sp && !PAGE_ID && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); location.hash = '#sp-' + sp.dataset.sp; return; }
  if (e.target.closest('#ftog')) { const o = $('.finder').classList.toggle('open'); $('#ftog').setAttribute('aria-expanded', String(o)); return; }
  if (e.target.closest('#more')) { SHOW = Infinity; drawCatalog(); return; }
  const sh = e.target.closest('[data-share]');
  if (sh) {
    const p = byId(sh.dataset.id), how = sh.dataset.share;
    if (!p) return;
    track('share_' + how, { code: p.code });
    if (how === 'fb') return;
    const url = shareUrl(p), text = `${p.title} (${tagline(p)}) – bài có sẵn của Nhặt Nắng`;
    if (how === 'zalo' && navigator.share && matchMedia('(pointer:coarse)').matches) {   // điện thoại: mở bảng chia sẻ, chọn Zalo
      try { await navigator.share({ title: p.title, text, url }); } catch (err) { /* người dùng đóng bảng chia sẻ */ }
      return;
    }
    const ok = await copy(url);
    toast(ok ? (how === 'zalo' ? 'Đã sao chép link bài. Mở Zalo, dán vào nhóm tổ để gửi (link có ảnh bìa).' : 'Đã sao chép link bài.') : `Link bài: <b>${esc(url)}</b>`);
    if (how === 'zalo' && ok) window.open('https://chat.zalo.me/', '_blank', 'noopener');
    return;
  }
  const z = e.target.closest('[data-zalo]');
  if (z) {
    const code = z.dataset.zalo, p = DB.products.find(x => x.code === code);
    track('zalo_click', { code });
    if (p) {
      const ok = await copy(`Nhặt Nắng ơi, tôi muốn nhận báo giá bài "${p.title}" (mã ${p.code}).`);
      toast(ok ? `Đã sao chép lời nhắn kèm mã <b>${esc(p.code)}</b>. Thầy cô dán vào ô chat Zalo ${CONFIG.zaloLabel}.` : `Khi nhắn Zalo ${CONFIG.zaloLabel}, thầy cô gửi kèm mã <b>${esc(p.code)}</b>.`);
    }
    return;
  }
  const to = e.target.closest('[data-to]');
  if (to) { const el = document.getElementById(to.dataset.to); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
  const a = e.target.closest('a[href^="#"]');                // form liên hệ và hỏi đáp dùng chung cho mọi trang, không đổi địa chỉ
  if (a) {
    const id = a.getAttribute('href').slice(1), el = id && document.getElementById(id);
    if (el && (id === 'lienhe' || id === 'hoidap' || (PAGE_ID && el.offsetParent))) { e.preventDefault(); el.scrollIntoView({ behavior: 'smooth' }); return; }
  }
  const c = e.target.closest('#filters .chip');
  if (c) { F[c.dataset.g] = c.dataset.v; drawCatalog(); return; }
  if (e.target.id === 'clear') { Object.assign(F, { q: '', type: '', level: '', subject: '', kind: '' }); $('#q').value = ''; drawCatalog(); }
});
['contextmenu', 'dragstart'].forEach(ev => document.addEventListener(ev, e => { if (e.target.closest && e.target.closest('.protect,.pc,.hero,.pv-hero,#quick')) e.preventDefault(); }));

function bindFinder() {
  let t;
  if ($('#q')) $('#q').addEventListener('input', e => { clearTimeout(t); t = setTimeout(() => { F.q = e.target.value.trim(); drawCatalog(); }, 120); });
  if ($('#sort')) $('#sort').addEventListener('change', e => { F.sort = e.target.value; drawCatalog(); });
  $('#quick').addEventListener('close', () => { ARC.hold = false; ARC.target = null; ARC.cards.forEach(c => c.classList.remove('picked')); });
}
function bindForm() {
  const f = $('#lead'), out = $('#out');
  $('#leadnote').textContent = CONFIG.leadEndpoint ? '' : 'Bấm gửi, trang soạn sẵn tin nhắn để thầy cô dán vào Zalo Nhặt Nắng.';
  f.addEventListener('submit', async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(f)), say = (t, link) => { out.hidden = false; out.textContent = t; if (link) { const a = document.createElement('a'); a.href = ZALO; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Mở Zalo ' + CONFIG.zaloLabel; a.style.cssText = 'display:block;margin-top:8px;font-weight:700'; out.append(a); } };
    if (!d.ten.trim() || !d.zalo.trim()) return say('Thầy cô điền giúp tên và số Zalo.');
    if (!d.dy) return say('Thầy cô tick ô đồng ý để Nhặt Nắng được phép liên hệ.');
    const p = DB.products.find(x => x.code === d.sp);
    const payload = { event: 'lead', at: new Date().toISOString(), page: PAGE_ID ? location.pathname : location.hash, ten: d.ten.trim(), zalo: d.zalo.trim(), code: d.sp, bai: p ? p.title : '', nhucau: d.nc, ngayday: d.ngay, ghichu: d.gc.trim(), dongy: 'Có' };
    if (CONFIG.leadEndpoint) {
      try { await fetch(CONFIG.leadEndpoint, { method: 'POST', mode: 'no-cors', credentials: 'omit', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify(payload) }); f.reset(); return say('Đã gửi. Nhặt Nắng sẽ nhắn Zalo cho thầy cô sớm.'); } catch (err) { /* rơi xuống cách dán tin nhắn */ }
    }
    const msg = `Nhặt Nắng ơi, tôi là ${payload.ten} (Zalo ${payload.zalo}).\nBài quan tâm: ${p ? `${p.title} (mã ${p.code})` : 'chưa chọn'}\nNhu cầu: ${payload.nhucau}\nNgày dạy: ${payload.ngayday || 'chưa có'}\nGhi chú: ${payload.ghichu || 'không'}`;
    const ok = await copy(msg);
    say(msg + '\n\n' + (ok ? 'Đã sao chép tin nhắn này. ' : 'Thầy cô sao chép tin nhắn này. ') + 'Mở Zalo và dán để gửi.', true);
  });
}

/* ---------- khởi động ---------- */
async function start() {
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  new IntersectionObserver(es => $('#fab').classList.toggle('off', es[0].isIntersecting), { rootMargin: '0px 0px -12% 0px' }).observe($('#lienhe'));
  watch(document); $$('[data-count]').forEach(el => cntIO.observe(el)); bindForm(); bindFinder();
  requestAnimationFrame(() => requestAnimationFrame(() => document.documentElement.classList.add('ready')));
  try {
    const r = await fetch(CONFIG.dataUrl, { cache: 'no-cache' });
    if (!r.ok) throw new Error(r.status);
    DB = await r.json();
  } catch (e) {
    if ($('#grid')) $('#grid').innerHTML = '<p class="empty">Chưa tải được danh sách sản phẩm. Thầy cô nhắn Zalo ' + CONFIG.zaloLabel + ' để xem bài nhé.</p>';
    return;
  }
  if (CONFIG.mediaHosts.test(location.hostname)) { media(DB.products); if (DB.showreel) media(DB.showreel); }
  DB.products.sort((a, b) => (a.order ?? 99) - (b.order ?? 99));
  DB.products.forEach(p => p._hay = hay(p));
  $('#sp').innerHTML = '<option value="">Chưa chọn</option>' + DB.products.map(p => `<option value="${esc(p.code)}">${esc(p.title)}</option>`).join('');
  if (!PAGE_ID) { drawHero(); drawStats(); drawFinder(); drawCatalog(); drawReel(); }   // trang riêng từng bài không có phần trang chủ
  if ((CONFIG.stats || {}).done) $$('[data-stat="done"]').forEach(el => { el.textContent = CONFIG.stats.done; });
  addEventListener('hashchange', route); route();
}
start();
})();
