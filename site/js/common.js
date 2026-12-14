/* Shared by every page: top bar, footer, helpers, screenshot zoom, reveal-on-scroll. */
(function () {
  'use strict';
  const D = window.GL;
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const md = v => esc(v).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/✅/g, '✓');
  const eur = (n, d = 2) => Number(n).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
  const R = Object.fromEntries(D.results.map(r => [r.id, r]));
  const REPO = 'https://github.com/ckatsambas/Rollout-Brussels-SME';
  const PAGES = [['transaction.html', 'Transaction'], ['approach.html', 'Approach'], ['migration.html', 'Migration'], ['testing.html', 'Testing'], ['documents.html', 'Documents']];
  const shot = (f, cap) => `<figure class="shot hair"><img src="assets/evidence/${f}" alt="${esc(cap)}" loading="lazy" data-zoom><figcaption class="hair">${esc(cap)}</figcaption></figure>`;

  const here = location.pathname.split('/').pop() || 'index.html';
  document.body.insertAdjacentHTML('afterbegin', `<header class="bar">
    <a class="mark" href="index.html"><i></i>Rollout-Brussels-SME</a>
    <button class="menu" type="button" aria-expanded="false">Menu</button>
    <nav aria-label="Pages">${PAGES.map(p => `<a href="${p[0]}" class="${p[0] === here ? 'on' : ''}">${p[1]}</a>`).join('')}<a href="${REPO}" target="_blank" rel="noopener">GitHub ↗</a></nav></header>`);
  document.body.insertAdjacentHTML('beforeend', `<footer class="site on-green">
    <span>Rollout-Brussels-SME · Christos Katsampas · ${esc(D.project.odoo)}</span>
    <span class="dim">Client, people and amounts are fictional. Every result comes from a real test run.</span></footer>`);

  const menu = document.querySelector('.bar .menu'), nav = document.querySelector('.bar nav');
  menu.addEventListener('click', () => { const o = nav.classList.toggle('open'); menu.setAttribute('aria-expanded', o); });

  document.addEventListener('click', e => {
    const z = e.target.closest('[data-zoom]');
    if (z) {
      const m = document.createElement('div'); m.className = 'modal';
      m.innerHTML = `<button class="btn x" type="button">Close</button><img src="${z.src}" alt="${esc(z.alt)}">`;
      m.addEventListener('click', () => m.remove()); document.body.appendChild(m); m.querySelector('.x').focus();
    }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelector('.modal')?.remove(); });

  function reveal() {
    const io = new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } }), { threshold: .15 });
    document.querySelectorAll('.rv').forEach(el => io.observe(el));
  }
  function filters(box, rows, key) {
    box.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      box.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
      document.querySelectorAll(rows).forEach(tr => tr.hidden = b.dataset.f !== 'all' && tr.dataset[key] !== b.dataset.f);
    });
  }
  window.SITE = { D, esc, md, eur, R, REPO, shot, reveal, filters };
})();
