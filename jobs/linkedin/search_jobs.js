// Collects the cards of a LinkedIn job search (linkedin.com/jobs/search-results).
// Paste it whole into Claude in Chrome's javascript_tool, with the search already open.
// Walks up to MAX_PAGES pages and leaves the result in window.__jobs (id -> card).
// Returns only a summary: javascript_tool output is cut at ~1,000 characters, so the
// list is read afterwards in chunks with window.__jobRow (see APPLYING.md).
// Works with the LinkedIn interface in English or Spanish.

const MAX_PAGES = 3;
const CARD = '[componentkey^="job-card-component-ref-"]';
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

window.__jobs = window.__jobs || {};

function readCards() {
  document.querySelectorAll(CARD).forEach((c) => {
    const id = c.getAttribute('componentkey').split('-').pop();
    const l = c.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
    if (!l.length) return;
    // Cards with the "(Verified job)" badge repeat the title on the second line.
    if (l[1] && l[0].startsWith(l[1])) l.splice(1, 1);
    window.__jobs[id] = {
      id,
      title: l[0].replace(/ \((Verified job|Empleo verificado)\)/, ''),
      company: l[1] || '',
      place: l[2] || '',
      easyApply: /Easy Apply|Solicitud sencilla/.test(c.innerText),
      applied: /Applied|Solicitado/.test(c.innerText),
    };
  });
}

// The list loads cards as it scrolls.
async function walkPage() {
  let list = document.querySelector(CARD);
  while (list && !(list.scrollHeight > list.clientHeight + 50 &&
                   /auto|scroll/.test(getComputedStyle(list).overflowY))) {
    list = list.parentElement;
  }
  if (list) list.scrollTo(0, 0);
  for (let i = 0; i < 12; i++) {
    readCards();
    if (list) list.scrollBy(0, 700);
    await wait(500);
  }
  readCards();
}

for (let p = 1; p <= MAX_PAGES; p++) {
  await walkPage();
  const next = [...document.querySelectorAll('button')]
    .find((b) => /^(Next|Siguiente)$/.test(b.innerText.trim()) && !b.disabled);
  if (!next || p === MAX_PAGES) break;
  next.click();
  await wait(3500);
}

// One card per line, without "=", "&" or "?" (javascript_tool blocks what looks like a query string).
window.__jobRow = (x) => [x.id, x.title.slice(0, 60), x.company.slice(0, 24), x.place.slice(0, 30),
                          x.easyApply ? 'E' : '-'].join(';').replace(/[=&?]/g, ' ');

const all = Object.values(window.__jobs);
`${all.length} jobs; ${all.filter((x) => x.easyApply).length} with Easy Apply`;
