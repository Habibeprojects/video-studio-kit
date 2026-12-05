// Stage control for a hero page inside the palette reel.
// The reel calls window.stage({photo, build, accent}), each 0..1:
//   photo  0 = the .photo frame fills the whole 1440x900 window, 1 = its designed slot
//   build  reveals every [data-b] element in order (data-b="0", "1", ...)
//   accent 0 = accent elements in a neutral mix of the two base colours, 1 = the real accent (--acc)
// Opened on its own (no reel), the page shows finished.
(() => {
  const root = document.documentElement;
  const C = { b1: root.dataset.b1, b2: root.dataset.b2, acc: root.dataset.acc };
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mix = (a, b, k) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * k)).join(',')})`; };
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const ease = x => 1 - Math.pow(1 - x, 3);
  let slot = null, photo = null, items = [];
  const init = () => {
    photo = document.querySelector('.photo');
    if (photo) { const r = photo.getBoundingClientRect(); slot = { l: r.left, t: r.top, w: r.width, h: r.height, rad: parseFloat(getComputedStyle(photo).borderRadius) || 0 }; }
    items = [...document.querySelectorAll('[data-b]')].sort((a, b) => a.dataset.b - b.dataset.b);
  };
  window.stage = ({ photo: p = 1, build = 1, accent = 1 } = {}) => {
    if (!slot) init();
    if (photo && slot) {
      const k = ease(clamp(p));
      Object.assign(photo.style, { position: 'absolute', right: 'auto', bottom: 'auto', margin: 0,
        left: (slot.l * k) + 'px', top: (slot.t * k) + 'px',
        width: (1440 + (slot.w - 1440) * k) + 'px', height: (900 + (slot.h - 900) * k) + 'px',
        borderRadius: (slot.rad * k) + 'px', zIndex: k < 1 ? 50 : '' });
    }
    const n = items.length;
    const maxB = n ? Math.max(...items.map(e => +e.dataset.b)) : 0;
    items.forEach(e => { const i = +e.dataset.b; const k = ease(clamp((build * (maxB + 3) - i) / 2.2));
      e.style.opacity = k; e.style.transform = `translateY(${14 * (1 - k)}px)`; });
    root.style.setProperty('--acc', mix(mix(C.b1, C.b2, .38), C.acc, ease(clamp(accent))));
  };
  // where image point (u, v) of the <img> matching sel sits on the page now (object-fit: cover aware)
  window.pointOn = (sel, u, v) => {
    const img = document.querySelector(sel); if (!img) return null;
    const r = img.getBoundingClientRect(); const iw = img.naturalWidth, ih = img.naturalHeight;
    const s = Math.max(r.width / iw, r.height / ih);
    const pos = getComputedStyle(img).objectPosition.split(' ').map(p => parseFloat(p) / 100);
    const ox = (r.width - iw * s) * (isNaN(pos[0]) ? .5 : pos[0]), oy = (r.height - ih * s) * (isNaN(pos[1]) ? .5 : pos[1]);
    return { x: r.left + ox + u * iw * s, y: r.top + oy + v * ih * s };
  };
  window.addEventListener('load', () => { init(); });
})();
