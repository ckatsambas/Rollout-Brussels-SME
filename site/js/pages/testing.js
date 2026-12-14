(function () {
  const { D, esc, md, reveal, filters } = window.SITE, K = D.kpis;
  const kind = r => r.result === 'NOT RUN' ? 'enterprise' : r.id[0] === 'T' ? 'flow' : 'negative';
  document.getElementById('page').innerHTML = `
  <section class="page-head on-green">
    <div class="eyebrow"><b>07</b> Testing and go-live</div>
    <h1 class="t-hero" style="margin-top:40px">${K.tests_pass} passed.<br>${K.tests_fail} failed.</h1>
    <p class="lead dim" style="margin-top:32px">Every result on this page was written by the test run, not by hand. ${K.tests_notrun} tests need Enterprise and are marked pending. Underneath sit ${esc(K.rule_tests)} unit tests on the migration rules and ${esc(K.module_tests)} module tests.</p>
  </section>

  <section class="block on-bone">
    <div class="eyebrow"><b>■</b> Acceptance tests</div>
    <div class="filters" id="tf" style="margin-top:40px">${[['all', 'All'], ['flow', 'Business flow'], ['negative', 'Negative'], ['enterprise', 'Enterprise']].map((f, i) => `<button class="${i ? '' : 'on'}" data-f="${f[0]}">${f[1]}</button>`).join('')}</div>
    <div class="scroll-x"><table class="tbl"><thead><tr><th>ID</th><th>Scenario</th><th>Expected</th><th>Result from the run</th><th></th></tr></thead><tbody>
      ${D.results.map(r => `<tr data-k="${kind(r)}"><td class="m">${esc(r.id)}</td><td class="k">${esc(r.scenario)}</td><td class="dim">${esc(r.expected)}</td><td>${esc(r.actual)}</td><td><span class="tag ${r.result === 'PASS' ? 'green' : 'solid'}">${r.result === 'PASS' ? 'Pass' : r.result === 'FAIL' ? 'Fail' : 'Pending'}</span></td></tr>`).join('')}
    </tbody></table></div>
  </section>

  <section class="block on-green">
    <div class="eyebrow"><b>■</b> Issues found and how they were handled</div>
    <ol class="rows hair" style="margin-top:40px">${D.issues.map(i => `<li class="hair"><span class="n">${esc(i['#'])}</span><div><h3>${md(i.Issue)}</h3><p class="dim">${md(i.Resolution)}</p><p style="margin-top:10px"><span class="tag ${/Closed/.test(i.Status) ? '' : 'solid'}">${/Closed/.test(i.Status) ? 'Closed' : 'Open'}</span></p></div></li>`).join('')}</ol>
  </section>

  <section class="block on-red">
    <div class="eyebrow"><b>■</b> Cut-over</div>
    <h2 class="t-xl" style="margin-top:32px">Live on 4 January.</h2>
    <ol class="rows hair" style="margin-top:48px">${D.timeline.map(t => `<li class="hair" style="grid-template-columns:200px 1fr"><span class="n" style="opacity:1">${md(t.When)}</span><div><h3>${md(t.Step)}</h3><p style="opacity:.8">${md(t.Owner)} · done when ${md(t['Done when'])}</p></div></li>`).join('')}</ol>
  </section>

  <section class="block on-bone">
    <div class="eyebrow"><b>■</b> Go / no-go criteria · decided on 31 December, 18:00</div>
    <div class="cols c4 hair" style="margin-top:48px">${D.gonogo.map(g => `<div class="hair"><span style="font:500 13px var(--mono);color:var(--red)">${String(g['#']).padStart(2, '0')}</span><p class="t-m" style="margin-top:12px">${md(g.Criterion)}</p><p class="dim" style="margin-top:8px;font-size:15px">${md(g['Go if'])}</p></div>`).join('')}</div>
    <p class="lead dim" style="margin-top:48px">Hypercare: week 1 on site for the first Peppol invoices and roasts; week 2 tunes reordering rules and the first CODA reconciliation; weeks 3–4 cover the first VAT close and a yield review with the owner.</p>
    <div class="foot"><a class="go" href="documents.html">Next: documents and evidence</a></div>
  </section>`;
  filters(document.getElementById('tf'), 'tr[data-k]', 'k');
  reveal();
})();
