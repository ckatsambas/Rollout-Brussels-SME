/* Shared by every page: background, top bar, footer, helpers, screenshot viewer, animations. */
(function () {
  'use strict';
  const D = window.GL;
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const md = v => esc(v).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/✅/g, '✓');
  const eur = (n, d = 2) => Number(n).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
  const R = Object.fromEntries(D.results.map(r => [r.id, r]));
  const REPO = 'https://github.com/ckatsambas/Rollout-Brussels-SME';
  const PAGES = [['transaction.html', 'Transaction'], ['approach.html', 'Approach'], ['migration.html', 'Migration'], ['testing.html', 'Testing'], ['documents.html', 'Documents']];
  const shot = (f, cap) => `<figure class="shot"><img src="assets/evidence/${f}" alt="${esc(cap)}" loading="lazy" data-zoom><figcaption>${esc(cap)}</figcaption></figure>`;
  const status = r => r === 'PASS' ? '<span class="tag ok">Pass</span>' : r === 'FAIL' ? '<span class="tag hot">Fail</span>' : '<span class="tag hot">Pending</span>';

  const here = location.pathname.split('/').pop() || 'index.html';
  document.body.insertAdjacentHTML('afterbegin', `<div class="bg" aria-hidden="true"><span class="grid"></span><i class="l1"></i><i class="l2"></i></div>
    <header class="bar"><a class="mark" href="index.html"><i></i>Rollout-Brussels-SME</a>
    <button class="menu" type="button" aria-expanded="false">Menu</button>
    <nav aria-label="Pages">${PAGES.map(p => `<a href="${p[0]}" class="${p[0] === here ? 'on' : ''}">${p[1]}</a>`).join('')}<a href="${REPO}" target="_blank" rel="noopener">GitHub ↗</a></nav></header>`);
  document.body.insertAdjacentHTML('beforeend', `<footer class="site"><span>Rollout-Brussels-SME · Christos Katsampas · ${esc(D.project.odoo)}</span><span>Client, people and amounts are fictional. Every result comes from a real test run.</span></footer>`);

  const menu = document.querySelector('.bar .menu'), nav = document.querySelector('.bar nav');
  menu.addEventListener('click', () => menu.setAttribute('aria-expanded', nav.classList.toggle('open')));

  document.addEventListener('click', e => {
    const z = e.target.closest('[data-zoom]'); if (!z) return;
    const m = document.createElement('div'); m.className = 'modal';
    m.innerHTML = `<div class="sheet"><div class="row"><span>${esc(z.alt)}</span><button class="btn" type="button">Close</button></div><img src="${z.src}" alt="${esc(z.alt)}"></div>`;
    m.addEventListener('click', ev => { if (ev.target === m || ev.target.closest('.btn')) m.remove(); });
    document.body.appendChild(m); m.querySelector('.btn').focus();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelector('.modal')?.remove(); });

  /* count-up for figures marked data-count */
  function count(el) {
    const to = parseFloat(el.dataset.count), dec = (el.dataset.count.split('.')[1] || '').length, t0 = performance.now(), dur = 1400;
    const fmt = v => dec ? v.toFixed(dec) : Math.round(v).toLocaleString('en-GB');
    const tick = now => { const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3); el.textContent = fmt(to * e); if (p < 1) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }
  function animate() {
    document.querySelectorAll('.stagger').forEach(g => [...g.children].forEach((c, i) => { c.classList.add('rv'); c.style.setProperty('--d', (i * 0.08) + 's'); }));
    const io = new IntersectionObserver(es => es.forEach(x => {
      if (!x.isIntersecting) return;
      x.target.classList.add('in');
      x.target.querySelectorAll('[data-count]').forEach(count);
      if (x.target.matches('[data-count]')) count(x.target);
      io.unobserve(x.target);
    }), { threshold: .12 });
    document.querySelectorAll('.rv, .line-in').forEach(el => io.observe(el));
  }
  function filters(box, rows, key) {
    box.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      box.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
      document.querySelectorAll(rows).forEach(tr => tr.hidden = b.dataset.f !== 'all' && tr.dataset[key] !== b.dataset.f);
    });
  }
  window.SITE = { D, esc, md, eur, R, REPO, shot, status, animate, filters, reveal: animate };
})();
