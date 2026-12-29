// The zooming flowchart, as approved in experiment/dashboard_mockups/chapter3_demo_layout.html.
// It only moves the canvas: what is inside each card comes from the page (views.ts).

const W = 1000, H = 560, ROW = 780;

export function makeChart({ nodes, edges, frames, columns, colNames, labels, onEnter, onPause }) {
  const $ = id => document.getElementById(id);
  const world = $('world');
  let small = false, at = 'live', out = false, everything = false, picked = null, zooming = true, history_ = [], entered = null;
  let view = { x: 0, y: 0, s: 1 }, manual = false, drag = null, held = 0, busy = 0, last = 0, touch = null;

  const box = id => ({ x: columns[nodes[id][0]], y: nodes[id][1] * (small ? 350 : ROW), w: W, h: small ? 250 : H });
  const slide = id => world.querySelector(`[data-node="${id}"]`);
  const outs = id => edges.filter(e => e[0] === id);
  /* The next boxes from this one. The last box leads back to the start. */
  const nexts = id => outs(id).length ? outs(id).map(e => e[1]) : ['live'];

  function path([a, b]) {
    const p = box(a), q = box(b), h = p.h, mid = p.y + h / 2, end = q.y + h / 2, right = q.x + W + 12, left = q.x - 12;
    if (a === 'auc' && b === 'grid') return `M${p.x + W / 2} ${p.y} C${p.x + W / 2} ${p.y - 1500} ${q.x - 900} ${end} ${left} ${end}`;
    if (a === 'grid' && b === 'outer') return `M${p.x + W} ${mid} C${p.x + 2300} ${mid} ${q.x - 900} ${end} ${left} ${end}`;
    if (a === 'fpr') return `M${p.x} ${mid} L${right} ${end}`;
    if (a === 'thr' && b === 'tpr') return `M${p.x} ${mid} C${p.x - 330} ${mid} ${q.x - 330} ${end} ${left} ${end}`;
    if (a === 'thr' && b === 'cmp') return `M${p.x} ${mid} C${p.x - 450} ${p.y + 900} ${q.x + W + 450} ${q.y - 700} ${right} ${end}`;
    if (a === 'final' && b === 'score') return `M${p.x} ${mid} C${p.x - 280} ${mid} ${q.x + W + 280} ${end} ${right} ${end}`;
    if (a === 'ifeat') return `M${p.x + W / 2} ${p.y + h} C${p.x + W / 2} ${p.y + h + 400} ${q.x + W + 500} ${end} ${right} ${end}`;
    const ax = p.x + W / 2, ay = p.y + h, bx = q.x + W / 2, by = q.y;
    return `M${ax} ${ay} C${ax} ${ay + 110} ${bx} ${by - 110} ${bx} ${by - 10}`;
  }

  world.innerHTML = frames.map(f => `<div class="frame"><h2>${f[0]}</h2></div>`).join('') +
    '<svg id="edges" width="1" height="1"><defs><marker id="tip" viewBox="0 0 10 10" refX="7" refY="5" markerUnits="userSpaceOnUse" markerWidth="44" markerHeight="44" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>' +
    edges.map((e, i) => `<path class="e ${e[0] === 'auc' ? 'loop' : ''}" id="e${i}"/><path class="hit" data-edge="${i}"/>${e[2] ? `<text dy="-18"><textPath href="#e${i}" startOffset="42%">${e[2]}</textPath></text>` : ''}`).join('') + '</svg>' +
    colNames.map(([c, r, t]) => `<div class="col-name" data-row="${r}" style="left:${columns[c]}px">${t}</div>`).join('') +
    Object.entries(nodes).map(([id, n]) => `<section class="slide ${n[0] === 'live' ? 'live' : ''}" data-node="${id}"><header><h2>${n[2]}</h2><p class="note">${n[3]}</p></header><div class="body"></div><div class="big">${n[2]}</div></section>`).join('');

  function layout() {
    world.querySelectorAll('[data-node]').forEach(el => { const r = box(el.dataset.node); Object.assign(el.style, { left: r.x + 'px', top: r.y + 'px', height: r.h + 'px' }); });
    edges.forEach((e, i) => { const d = path(e); world.querySelector('#e' + i).setAttribute('d', d); world.querySelector(`[data-edge="${i}"]`).setAttribute('d', d); });
    world.querySelectorAll('.frame').forEach((el, i) => {
      const [, ids, pad] = frames[i], b = ids.map(box), k = small ? .35 : 1;
      const x = Math.min(...b.map(r => r.x)) - pad, y = Math.min(...b.map(r => r.y)) - pad * k * .6;
      Object.assign(el.style, { left: x + 'px', top: y + 'px', width: Math.max(...b.map(r => r.x + r.w)) + pad - x + 'px', height: Math.max(...b.map(r => r.y + r.h)) + pad * k - y + 'px' });
    });
    world.querySelectorAll('.col-name').forEach(el => el.style.top = el.dataset.row * (small ? 350 : ROW) - 150 + 'px');
  }
  /* Where the canvas sits now. A button or a click frames it again. */
  function place(x, y, s) { view = { x, y, s }; world.style.transform = `translate(${x}px, ${y}px) scale(${s})`; }
  function camera(ids, most = 1.5) {
    manual = false; world.querySelectorAll('.near').forEach(el => el.classList.remove('near'));
    world.style.transition = '';
    const b = ids.map(box), x0 = Math.min(...b.map(r => r.x)), y0 = Math.min(...b.map(r => r.y)) - (ids.length > 6 ? 200 : 0),
      x1 = Math.max(...b.map(r => r.x + r.w)), y1 = Math.max(...b.map(r => r.y + r.h));
    const vw = innerWidth - 40, vh = innerHeight - 130, s = Math.min(vw / (x1 - x0), vh / (y1 - y0), most);
    place(20 + (vw - (x1 - x0) * s) / 2 - x0 * s, 64 + (vh - (y1 - y0) * s) / 2 - y0 * s, s);
    world.classList.toggle('far', small);
  }
  function render() {
    const whole = out || !zooming;
    if (whole) picked ??= nexts(at)[0];
    /* Neighbouring boxes keep their full size and content; long jumps and the whole chart show names only. */
    small = whole && (everything || !zooming || nexts(at).some(id => Math.abs(nodes[id][1] - nodes[at][1]) > 1 || Math.abs(columns[nodes[id][0]] - columns[nodes[at][0]]) > 1600));
    layout();
    if (whole && (everything || !zooming)) camera(Object.keys(nodes));
    else if (whole) camera([at, ...nexts(at)], .6);
    else camera([at]);
    const choosing = whole && nexts(at).length > 1;
    world.querySelectorAll('.slide').forEach(s => { const id = s.dataset.node; s.classList.toggle('on', id === at); s.classList.toggle('pick', whole && (id === at || id === picked)); s.inert = !whole && id !== at; });
    world.querySelectorAll('.e').forEach((p, i) => p.classList.toggle('pick', whole && edges[i][0] === at && edges[i][1] === picked));
    $('choices').innerHTML = choosing ? nexts(at).map(id => `<button class="btn" data-pick="${id}" aria-pressed="${id === picked}">${labels[id] ?? nodes[id][2]}</button>`).join('') : '';
    $('hint').textContent = choosing ? 'Two or more paths: point at one, then scroll' : 'Scroll for the next card, Ctrl + scroll to zoom';
    $('all').setAttribute('aria-pressed', out && everything);
    if (!whole || !zooming) { if (entered !== at) { entered = at; onEnter(at); } } else entered = null;
  }
  function go(id) { history_.push(at); at = id; out = false; everything = false; picked = null; entered = null; render(); }
  /* Next and back (scroll, buttons, keys, swipe) go straight to the next or previous card, at the same size: no zoom
     out and back in. Only where the path splits does the view step back first, so that one can be picked. */
  const stepBack = () => { out = true; everything = false; picked = null; render(); };
  function next() {
    if (out || !zooming || nexts(at).length === 1) return go(out && picked || nexts(at)[0]);
    stepBack();
  }
  function back() {
    if (out && zooming) { out = false; everything = false; picked = null; return render(); }
    if (!history_.length) return;
    at = history_.pop(); out = false; everything = false; picked = null; entered = null; render();
  }
  /* Auto-play shows the way to every next card, split or not. */
  const peek = () => zooming ? stepBack() : go(picked || nexts(at)[0]);
  function point(id) {
    if (drag || manual || id === picked || !(out || !zooming) || !nexts(at).includes(id)) return;
    picked = id; render();
  }
  /* As when the page was opened: the first card, no history, zoom on. */
  function reset() { history_ = []; at = 'live'; out = false; everything = false; picked = null; zooming = true; manual = false; entered = null; zoomLabel(); render(); }
  function overview() { out = true; everything = true; picked = null; render(); }
  const zoomLabel = () => { $('zoom').textContent = 'Zoom: ' + (zooming ? 'on' : 'off'); $('zoom').setAttribute('aria-pressed', zooming); };
  function into(id) {
    zooming = true; zoomLabel();
    if (id !== at) return go(id);
    out = false; everything = false; picked = null; entered = null; render();
  }
  /* After moving or zooming by hand, the card nearest the pointer is marked. */
  function nearest(px, py) {
    const x = (px - view.x) / view.s, y = (py - view.y) / view.s;
    const far = id => { const r = box(id); return Math.hypot(Math.max(r.x - x, 0, x - r.x - r.w), Math.max(r.y - y, 0, y - r.y - r.h)); };
    return Object.keys(nodes).reduce((a, b) => far(b) < far(a) ? b : a);
  }
  function byHand(px, py) {
    if (!manual) { manual = true; world.querySelectorAll('.slide').forEach(el => el.inert = false); $('hint').textContent = 'Click a card, or scroll up to open the one by your pointer'; }
    const near = nearest(px, py);
    world.querySelectorAll('.slide').forEach(el => el.classList.toggle('near', el.dataset.node === near));
    return near;
  }
  /* Ctrl + scroll zooms towards the pointer; past 70% of a card's framed size that card opens. */
  function zoomAt(px, py, by) {
    if (performance.now() < held) return void (held = performance.now() + 250);
    const limit = .7 * Math.min((innerWidth - 40) / W, (innerHeight - 130) / H, 1.5), before = view.s;
    const s = Math.min(3, Math.max(.05, view.s * by)), k = s / view.s;
    world.style.transition = 'none';
    place(px - (px - view.x) * k, py - (py - view.y) * k, s);
    const near = byHand(px, py);
    if (before < limit && s >= limit) { held = performance.now() + 900; into(near); }
  }

  world.addEventListener('pointerover', e => {
    const edge = e.target.closest?.('[data-edge]'), card = e.target.closest?.('[data-node]');
    if (edge) { const [a, b] = edges[edge.dataset.edge]; if (a === at) point(b); }
    else if (card) point(card.dataset.node);
  });
  world.addEventListener('click', e => {
    if (e.target.closest('button, input, select, label')) return; // a control inside a card
    const edge = e.target.closest('[data-edge]'), card = e.target.closest('[data-node]');
    if (edge && edges[edge.dataset.edge][0] === at) return go(edges[edge.dataset.edge][1]);
    if (card && (out || !zooming || manual)) into(card.dataset.node);
  });
  $('choices').addEventListener('pointerover', e => { const b = e.target.closest('[data-pick]'); if (b && b.dataset.pick !== picked) { picked = b.dataset.pick; render(); } });
  $('choices').addEventListener('click', e => { const b = e.target.closest('[data-pick]'); if (b) go(b.dataset.pick); });

  /* Hold the right or the middle button and drag to move the canvas. */
  addEventListener('mousedown', e => { if (e.button === 1 && e.target.closest?.('#view')) e.preventDefault(); });
  addEventListener('contextmenu', e => { if (e.target.closest?.('#view')) e.preventDefault(); });
  addEventListener('pointerdown', e => {
    if ((e.button !== 1 && e.button !== 2) || !e.target.closest?.('#view')) return;
    drag = { x: e.clientX - view.x, y: e.clientY - view.y };
    world.style.transition = 'none'; document.body.style.cursor = 'grabbing';
  });
  addEventListener('pointermove', e => {
    if (drag) place(e.clientX - drag.x, e.clientY - drag.y, view.s);
    if (drag || (manual && e.target.closest?.('#view'))) byHand(e.clientX, e.clientY);
  });
  const drop = () => { if (!drag) return; drag = null; world.style.transition = ''; document.body.style.cursor = ''; };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop); addEventListener('blur', drop);

  /* One scroll gesture is one step: wait for the move, and for a trackpad to stop coasting.
     Ctrl + scroll (and a trackpad pinch) zooms the chart and must never reach the browser: it would enlarge the whole page. */
  addEventListener('wheel', e => {
    if (e.ctrlKey) {
      e.preventDefault();
      if (!document.querySelector('dialog[open]')) zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * .0015));
      return;
    }
    if (e.target.closest?.('dialog, .scroll')) return;
    e.preventDefault();
    world.style.transition = '';
    const now = performance.now(), fresh = now - last > 200;
    last = now;
    if (now < busy || !fresh || Math.abs(e.deltaY) < 4) return;
    busy = now + 700;
    if (manual) return e.deltaY < 0 ? into(nearest(e.clientX, e.clientY)) : render();
    e.deltaY > 0 ? next() : back();
  }, { passive: false });
  addEventListener('touchstart', e => touch = e.touches[0].clientY, { passive: true });
  addEventListener('touchend', e => { if (e.target.closest?.('dialog, .scroll, input')) return; const d = touch - e.changedTouches[0].clientY; if (Math.abs(d) > 60) d > 0 ? next() : back(); }, { passive: true });
  const typing = e => document.querySelector('dialog[open]') || e.target.matches?.('input, select, textarea');
  addEventListener('keyup', e => { if (e.code === 'Space' && !typing(e)) e.preventDefault(); });
  addEventListener('keydown', e => {
    /* The browser's zoom keys zoom the chart instead. */
    if ((e.ctrlKey || e.metaKey) && ['+', '=', '-', '0'].includes(e.key)) {
      e.preventDefault();
      if (document.querySelector('dialog[open]')) return;
      return e.key === '0' ? render() : zoomAt(innerWidth / 2, innerHeight / 2, e.key === '-' ? 1 / 1.2 : 1.2);
    }
    if (typing(e)) return;
    if (e.code === 'Space') { e.preventDefault(); if (!e.repeat) onPause(); return; }
    if (['ArrowRight', 'ArrowDown', 'PageDown'].includes(e.key)) { e.preventDefault(); next(); }
    if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.key)) { e.preventDefault(); back(); }
    if (e.key === 'Escape') overview();
  });
  $('zoom').onclick = () => { zooming = !zooming; out = false; picked = null; zoomLabel(); render(); };
  $('next').onclick = next; $('back').onclick = back; $('all').onclick = overview;
  addEventListener('resize', render);

  return {
    go, next, back, peek, overview, render, reset,
    at: () => at, isOut: () => out,
    body: id => slide(id).querySelector('.body'),
    subtitle: (id, text) => slide(id).querySelector('header p').textContent = text,
  };
}
