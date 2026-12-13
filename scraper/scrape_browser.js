// ÇED Radar — collector for the e-ÇED public announcement portal.
//
// The portal (eced-duyuru.csb.gov.tr) is a JSF/PrimeFaces page with no API and no
// export. Its table pages and its "Detay" text are loaded with AJAX postbacks that need
// the page's ViewState, so this runs inside the open page and asks the table for rows
// the same way the page itself does.
//
// Usage: open https://eced-duyuru.csb.gov.tr/eced-prod/duyurular.xhtml, open the browser
// console, paste this file, then run:
//     await cedRadarCollect({ maxRows: 1500 })
// It downloads ced_announcements_raw.json; scraper/build_data.py turns that into data/.

async function cedRadarCollect({ maxRows = 1500, pageSize = 100, withDetails = true } = {}) {
  const form = document.getElementById('form');
  const tid = 'form:duyurTable';
  const vsInput = form.querySelector('input[name$="faces.ViewState"]');
  const ns = vsInput.name.split('.')[0]; // "javax" or "jakarta"
  const headers = [...document.getElementById(tid).querySelectorAll('thead th')].map(th => th.innerText.trim());

  async function post(params) {
    const r = await fetch(form.action, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Faces-Request': 'partial/ajax',
        'X-Requested-With': 'XMLHttpRequest',
      },
      body: params.toString(),
    });
    const xml = new DOMParser().parseFromString(await r.text(), 'text/xml');
    const vs = [...xml.querySelectorAll('update')].find(u => u.id.includes('ViewState'));
    if (vs) vsInput.value = vs.textContent; // keep the session in step
    return xml;
  }

  function ajax(source, render, extra = {}) {
    const p = new URLSearchParams(new FormData(form));
    p.set(`${ns}.faces.partial.ajax`, 'true');
    p.set(`${ns}.faces.source`, source);
    p.set(`${ns}.faces.partial.execute`, source);
    p.set(`${ns}.faces.partial.render`, render);
    p.set(source, source);
    for (const [k, v] of Object.entries(extra)) p.set(k, v);
    return post(p);
  }

  const rows = [];
  for (let first = 0; first < maxRows; first += pageSize) {
    const xml = await ajax(tid, tid, {
      [`${tid}_pagination`]: 'true',
      [`${tid}_first`]: String(first),
      [`${tid}_rows`]: String(pageSize),
      [`${tid}_encodeFeature`]: 'true',
    });
    const upd = [...xml.querySelectorAll('update')].find(u => u.id === tid);
    if (!upd) break;
    const tbody = document.createElement('tbody');
    tbody.innerHTML = upd.textContent;
    const trs = [...tbody.querySelectorAll('tr')];
    if (!trs.length) break;

    // Detail requests must be made while this page of the table is the current one
    // on the server, so they are fetched page by page.
    for (const tr of trs) {
      const rec = {};
      [...tr.querySelectorAll('td')].forEach((td, i) => {
        if (headers[i] !== 'Detay') rec[headers[i]] = td.innerText.trim();
      });
      const onclick = tr.querySelector('button')?.getAttribute('onclick') || '';
      const src = (onclick.match(/s:"([^"]+)"/) || [])[1];
      const target = (onclick.match(/u:"([^"]+)"/) || [])[1];
      if (withDetails && src && target) {
        try {
          const x = await ajax(src, target);
          const d = [...x.querySelectorAll('update')].find(u => u.id === target);
          if (d) {
            const div = document.createElement('div');
            div.innerHTML = d.textContent;
            rec.detail = div.innerText.replace(/\s+/g, ' ').trim();
            rec.links = [...div.querySelectorAll('a[href]')].map(a => a.href);
          }
        } catch (e) { rec.detailError = String(e); }
      }
      rows.push(rec);
    }
    console.log(`collected ${rows.length}`);
  }

  const out = { source: location.href, collectedAt: new Date().toISOString(), rows };
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out)], { type: 'application/json' }));
  a.download = 'ced_announcements_raw.json';
  document.body.appendChild(a);
  a.click();
  return { rows: rows.length, withDetail: rows.filter(r => r.detail).length };
}
