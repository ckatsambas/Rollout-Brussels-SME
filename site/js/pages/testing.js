(function () {
  const { D, esc, md, status, animate, filters } = window.SITE, K = D.kpis;
  const kind = r => r.result === 'NOT RUN' ? 'enterprise' : r.id[0] === 'T' ? 'flow' : 'negative';
  document.getElementById('page').innerHTML = `
  <section class="panel">
    <div class="eyebrow"><b>06</b> Testing and go-live</div>
    <div class="fill"><div class="two">
      <div class="rv"><h1 class="t-hero"><span data-count="${K.tests_pass}">0</span> passed.<br>${K.tests_fail} failed.</h1>
        <p class="lead" style="margin-top:28px">Every result on this page was written by the test run, not by hand. ${K.tests_notrun} tests need Enterprise and are marked pending.</p></div>
      <div class="grid2 stagger">${[[K.tests_pass, 'acceptance tests passed', ''], [K.tests_notrun, 'pending Enterprise trial', 'red'], [K.rule_tests.split(' ')[0], 'unit tests on migration rules', ''], [K.module_tests, 'roast_batch module tests', '']].map(c => `<div class="card"><div class="big ${c[2]}">${c[0]}</div><p class="muted" style="margin-top:12px;font-size:14.5px">${c[1]}</p></div>`).join('')}</div>
    </div></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>■</b> Acceptance tests</div>
    <div class="fill" style="justify-content:flex-start;padding-top:24px">
      <div class="filters" id="tf">${[['all', 'All'], ['flow', 'Business flow'], ['negative', 'Negative'], ['enterprise', 'Enterprise']].map((f, i) => `<button class="${i ? '' : 'on'}" data-f="${f[0]}">${f[1]}</button>`).join('')}</div>
      <div class="card scroll-x rv"><table class="tbl"><thead><tr><th>ID</th><th>Scenario</th><th>Expected</th><th>Result from the run</th><th></th></tr></thead><tbody>
        ${D.results.map(r => `<tr data-k="${kind(r)}"><td class="m">${esc(r.id)}</td><td class="k">${esc(r.scenario)}</td><td class="muted">${esc(r.expected)}</td><td>${esc(r.actual)}</td><td>${status(r.result)}</td></tr>`).join('')}
      </tbody></table></div>
    </div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>■</b> Issues</div>
    <div class="fill"><div class="two top">
      <div class="rv"><h2 class="t-xl">Found, fixed, re-tested.</h2><p class="lead" style="margin-top:24px">The test run caught a real bug in the migration: re-running it after go-live reset live stock to the opening count. It is fixed, guarded by two flags and checked by T-010.</p></div>
      <div class="card rv" style="--d:.15s"><ol class="rows">${D.issues.map(i => `<li><span class="num">${esc(i['#'])}</span><div><h3>${md(i.Issue)}</h3><p class="muted">${md(i.Resolution)}</p><p style="margin-top:8px"><span class="tag ${/Closed/.test(i.Status) ? 'ok' : 'hot'}">${/Closed/.test(i.Status) ? 'Closed' : 'Open'}</span></p></div></li>`).join('')}</ol></div>
    </div></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>■</b> Cut-over</div>
    <div class="fill"><div class="two top">
      <div class="rv"><h2 class="t-xl">Live on<br>4 January.</h2>
        <ol class="rows" style="margin-top:36px">${D.timeline.map(t => `<li style="grid-template-columns:130px 1fr"><span class="num" style="${/Go-live/.test(t.Step) ? '' : 'color:var(--b60)'}">${md(t.When)}</span><div><h3>${md(t.Step)}</h3><p class="muted">${md(t.Owner)}</p></div></li>`).join('')}</ol></div>
      <div class="card rv" style="--d:.15s"><span class="label">Go / no-go · 31 December, 18:00</span>
        <ol class="rows" style="margin-top:16px">${D.gonogo.map(g => `<li><span class="num">${String(g['#']).padStart(2, '0')}</span><div><h3>${md(g.Criterion)}</h3><p class="muted">${md(g['Go if'])}</p></div></li>`).join('')}</ol></div>
    </div></div>
    <div class="foot"><a class="go" href="documents.html">Next: documents and evidence</a></div>
  </section>`;
  filters(document.getElementById('tf'), 'tr[data-k]', 'k');
  animate();
})();
