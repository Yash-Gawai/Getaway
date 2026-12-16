// Builds preview.html: runs the canvas prototype in a plain browser, side by side with an earlier version.
// The Claude Design canvas runtime (support.js) isn't in the repo, so this ships a small stand-in:
// it renders <sc-if>, <sc-for> and {{bindings}}, wires onClick/onChange/onKeyDown, and patches the DOM in place
// so focus and scroll survive each update. It's for looking at the design, not a copy of the canvas runtime.
//
// Usage: node design/prototype/build_preview.js [before-ref]   (default before-ref: HEAD)
// Output: design/prototype/preview.html (open it in any browser; no server needed)
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const dir = __dirname;
const ref = process.argv[2] || 'HEAD';
const after = fs.readFileSync(path.join(dir, 'Prototype.dc.html'), 'utf8');
let before = null;
try { before = execSync(`git show ${ref}:design/prototype/Prototype.dc.html`, { cwd: dir, encoding: 'utf8', maxBuffer: 64 << 20 }); } catch (e) { console.warn('No "before" version at ' + ref + '; building the current version only.'); }

const parts = src => {
  const helmet = src.split('<helmet>')[1].split('</helmet>')[0];
  const style = (helmet.match(/<style>([\s\S]*?)<\/style>/) || [, ''])[1];
  const fonts = (helmet.match(/<link[^>]+fonts\.googleapis[^>]+>/) || [''])[0];
  const template = src.split('</helmet>')[1].split('</x-dc>')[0].trim();
  const js = src.split('data-dc-script')[1].split("}}'>").slice(1).join("}}'>").split('</script>')[0];
  return { style, fonts, template, js };
};
const A = parts(after), B = before ? parts(before) : null;
const esc = s => s.replace(/<\/script/gi, '<\\/script');
const tpl = (id, t) => `<template id="${id}">${t}</template>`;
const commit = (() => { try { return execSync(`git log -1 --format=%h%x20%cs ${ref}`, { cwd: dir, encoding: 'utf8' }).trim(); } catch (e) { return ref; } })();

const runtime = String.raw`
// ---- Minimal stand-in for the canvas runtime ----
const EVENTS = { onclick: 'click', onkeydown: 'keydown', onscroll: 'scroll', onchange: null };
const SAVED = {};
const get = (scope, expr) => {
  expr = expr.trim();
  if (expr === 'true') return true; if (expr === 'false') return false;
  return expr.split('.').reduce((o, k) => (o == null ? undefined : o[k]), scope);
};
const interp = (s, scope) => {
  const whole = s.match(/^\{\{([^}]+)\}\}$/);
  if (whole) return get(scope, whole[1]);
  return s.replace(/\{\{([^}]+)\}\}/g, (m, e) => { const v = get(scope, e); return v == null ? '' : String(v); });
};
// Build a fresh DOM tree (not attached) from the template for the current values.
function build(node, scope, out) {
  if (node.nodeType === 3) { out.appendChild(document.createTextNode(interp(node.nodeValue, scope))); return; }
  if (node.nodeType !== 1) return;
  const tag = node.localName;
  if (tag === 'sc-if') { if (get(scope, node.getAttribute('value').replace(/[{}]/g, ''))) node.childNodes.forEach(c => build(c, scope, out)); return; }
  if (tag === 'sc-for') {
    const list = get(scope, node.getAttribute('list').replace(/[{}]/g, '')) || [];
    const as = node.getAttribute('as');
    list.forEach(item => { const s = Object.create(scope); s[as] = item; node.childNodes.forEach(c => build(c, s, out)); });
    return;
  }
  const el = document.createElementNS(node.namespaceURI, tag);
  el._h = {}; el._props = {};
  for (const { name, value } of node.attributes) {
    if (name.startsWith('hint-')) continue;
    const reactName = name.toLowerCase();
    if (reactName in EVENTS) {
      const fn = interp(value, scope);
      if (typeof fn !== 'function') continue;
      let ev = EVENTS[reactName];
      if (!ev) ev = (tag === 'select' || node.getAttribute('type') === 'checkbox') ? 'change' : 'input';
      el._h[ev] = fn; continue;
    }
    const v = interp(value, scope);
    if ((name === 'value' && /^(input|select|textarea)$/.test(tag)) || name === 'checked') { el._props[name] = v; continue; }
    if (v === false && name.startsWith('aria-')) { el.setAttribute(name, 'false'); continue; } // aria-expanded="false" etc. carry meaning
    if (v === false || v == null) continue;
    el.setAttribute(name, v === true ? 'true' : String(v));
  }
  out.appendChild(el);
  const kids = tag === 'template' ? [] : node.childNodes;
  kids.forEach(c => build(c, scope, el));
}
const dispatch = e => { const fn = e.currentTarget._h && e.currentTarget._h[e.type]; if (fn) fn(e); };
function wire(el) {
  for (const ev of ['click', 'input', 'change', 'keydown', 'scroll']) {
    if (el._h && el._h[ev]) { if (!el._w) el._w = {}; if (!el._w[ev]) { el.addEventListener(ev, dispatch); el._w[ev] = 1; } }
  }
  if (el._props) {
    if ('value' in el._props) { const v = el._props.value == null ? '' : String(el._props.value); if (el.value !== v) el.value = v; }
    if ('checked' in el._props) el.checked = !!el._props.checked;
  }
}
// Patch live DOM to match the fresh tree, node by node, so focus, caret and scroll stay put.
function patch(live, next) {
  const a = [...live.childNodes], b = [...next.childNodes];
  b.forEach((n, i) => {
    const o = a[i];
    if (!o) { live.appendChild(n); walk(n); return; }
    if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName) { live.replaceChild(n, o); walk(n); return; }
    if (n.nodeType === 3) { if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue; return; }
    if (n.nodeType !== 1) return;
    for (const { name } of [...o.attributes]) if (!n.hasAttribute(name)) o.removeAttribute(name);
    for (const { name, value } of n.attributes) if (o.getAttribute(name) !== value) o.setAttribute(name, value);
    o._h = n._h; o._props = n._props; wire(o);
    patch(o, n);
  });
  for (let i = a.length - 1; i >= b.length; i--) live.removeChild(a[i]);
}
function walk(n) {
  if (n.nodeType !== 1) return; wire(n); n.childNodes.forEach(walk);
  // Screens are rebuilt when you come back to them; put marked scrollers back where they were.
  const k = n.dataset && n.dataset.keepScroll; if (k && SAVED[k]) { n.scrollLeft = SAVED[k][0]; n.scrollTop = SAVED[k][1]; }
}
document.addEventListener('scroll', e => { const t = e.target, k = t.dataset && t.dataset.keepScroll; if (k) SAVED[k] = [t.scrollLeft, t.scrollTop]; }, true);

function mount(host, tplId, source, ns) {
  // Each instance gets its own storage so hiding places in one doesn't touch the other.
  const store = { getItem: k => localStorage.getItem(ns + k), setItem: (k, v) => localStorage.setItem(ns + k, v), removeItem: k => localStorage.removeItem(ns + k) };
  let queued = false, comp;
  class DCLogic { constructor(p) { this.props = p; this.state = {}; } setState(o) { Object.assign(this.state, typeof o === 'function' ? o(this.state) : o); if (!queued) { queued = true; queueMicrotask(render); } } }
  const Component = new Function('DCLogic', 'localStorage', source + '\nreturn Component;')(DCLogic, store);
  const tplRoot = document.getElementById(tplId).content;
  function render() {
    queued = false;
    let vals;
    try { vals = comp.renderVals(); } catch (e) { host.innerHTML = '<pre style="color:#8A1C0C;white-space:pre-wrap;padding:16px">' + String(e.stack || e) + '</pre>'; console.error(e); return; }
    const frag = document.createElement('div');
    tplRoot.childNodes.forEach(c => build(c, vals, frag));
    patch(host, frag);
  }
  comp = new Component({ $preview: { width: 390, height: 844 } });
  comp.flush = render;
  render();
  return {
    reset() { Object.keys(localStorage).filter(k => k.startsWith(ns)).forEach(k => localStorage.removeItem(k)); clearTimeout(comp.timer); comp = new Component({ $preview: { width: 390, height: 844 } }); comp.flush = render; host.innerHTML = ''; render(); }
  };
}
`;

const phone = (id, label, sub) => `
    <figure class="pv-col">
      <figcaption><strong>${label}</strong><span>${sub}</span></figcaption>
      <div class="pv-phone"><div class="pv-screen" id="${id}"></div></div>
      <button class="pv-reset" data-reset="${id}">Reset this phone</button>
    </figure>`;

const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Getaway prototype: before and after</title>
${A.fonts}
<style>
${B ? B.style : ''}
${A.style}
html,body{margin:0;background:#E9E4DA;font-family:Inter,system-ui,sans-serif;color:#1B1A17}
.pv-top{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 24px;max-width:900px;margin:0 auto;padding:24px 24px 8px}
.pv-top h1{margin:0;font-family:'Bricolage Grotesque',sans-serif;font-size:24px}
.pv-top p{margin:0;font-size:13px;color:#4A463F;max-width:520px;line-height:1.45}
.pv-row{display:flex;flex-wrap:wrap;justify-content:center;gap:40px;padding:16px 24px 48px}
.pv-col{margin:0;display:flex;flex-direction:column;align-items:center;gap:10px}
.pv-col figcaption{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:14px}
.pv-col figcaption span{font-size:12px;color:#5F5B53}
.pv-phone{padding:12px;border-radius:52px;background:#1B1A17;box-shadow:0 24px 60px rgba(27,26,23,.25)}
.pv-screen{width:390px;height:844px;border-radius:40px;overflow:hidden;background:#F6F3EE;position:relative}
/* Shared-element transitions: only the trip picture and the phone screen animate, not the whole page. */
::view-transition-old(root),::view-transition-new(root){animation:none}
#pv-after{view-transition-name:pv-screen}
::view-transition-old(pv-screen),::view-transition-new(pv-screen){animation-duration:.3s}
.pv-reset{min-height:44px;padding:0 16px;border:1px solid #D6D0C4;border-radius:12px;background:#FFFFFF;font:600 13px Inter,sans-serif;color:#1B1A17}
</style>
</head>
<body>
<header class="pv-top">
  <h1>Getaway prototype</h1>
  <p>Both phones run the real prototype logic on sample data. Left is the last commit (${commit}); right has the clarify, harden, quieter, layout, audit and typeset passes. Built from Prototype.dc.html by build_preview.js.</p>
</header>
<main class="pv-row">${B ? phone('pv-before', 'Before', 'Last commit, ' + commit) : ''}${phone('pv-after', 'After', 'Working copy')}
</main>
${B ? tpl('tpl-before', B.template) : ''}
${tpl('tpl-after', A.template)}
<script>
${esc(runtime)}
const SRC_AFTER = ${esc(JSON.stringify(A.js))};
${B ? `const SRC_BEFORE = ${esc(JSON.stringify(B.js))};` : ''}
const apps = {};
${B ? "apps['pv-before'] = mount(document.getElementById('pv-before'), 'tpl-before', SRC_BEFORE, 'pv-before:');" : ''}
apps['pv-after'] = mount(document.getElementById('pv-after'), 'tpl-after', SRC_AFTER, 'pv-after:');
document.querySelectorAll('[data-reset]').forEach(b => b.addEventListener('click', () => apps[b.dataset.reset].reset()));
</script>
</body>
</html>
`;
fs.writeFileSync(path.join(dir, 'preview.html'), html, 'utf8');
console.log('Wrote preview.html (' + Math.round(html.length / 1024) + ' KB)' + (B ? ', before = ' + commit : ''));
