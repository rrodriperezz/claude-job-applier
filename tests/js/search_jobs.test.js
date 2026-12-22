import assert from 'node:assert/strict';
import { test } from 'node:test';
import { page, run, scrollable } from './chrome.js';

const card = (id, ...lines) =>
  `<div componentkey="job-card-component-ref-${id}">${lines.map((l) => `<p>${l}</p>`).join('')}</div>`;

const results = (cards, buttons = '') =>
  page(`<main><div id="list">${cards.join('')}</div>${buttons}</main>`);

test('reads the fields of a card', async () => {
  const window = results([card(101, 'SRE', 'Acme Cloud', 'Remote, LATAM', 'Easy Apply')]);
  assert.equal(await run('search_jobs.js', window), '1 jobs; 1 with Easy Apply');
  assert.deepEqual(window.__jobs['101'], {
    id: '101', title: 'SRE', company: 'Acme Cloud', place: 'Remote, LATAM', easyApply: true, applied: false,
  });
});

test('works with LinkedIn in Spanish', async () => {
  const window = results([
    card(101, 'SRE (Empleo verificado)', 'SRE', 'Acme Cloud', 'Uruguay (En remoto)', 'Solicitud sencilla'),
    card(102, 'Cloud Engineer', 'Foobar Labs', 'Uruguay', 'Solicitado hace 2 días'),
  ]);
  assert.equal(await run('search_jobs.js', window), '2 jobs; 1 with Easy Apply');
  assert.equal(window.__jobs['101'].title, 'SRE');
  assert.equal(window.__jobs['101'].company, 'Acme Cloud');
  assert.equal(window.__jobs['102'].applied, true);
});

test('a verified card repeats its title: the company is still the company', async () => {
  const window = results([card(101, 'SRE (Verified job)', 'SRE', 'Acme Cloud', 'Remote')]);
  await run('search_jobs.js', window);
  assert.deepEqual([window.__jobs['101'].title, window.__jobs['101'].company], ['SRE', 'Acme Cloud']);
});

test('skips placeholders and survives cards with missing lines', async () => {
  const window = results([card(101), card(102, 'SRE')]);
  assert.equal(await run('search_jobs.js', window), '1 jobs; 0 with Easy Apply');
  assert.deepEqual([window.__jobs['102'].company, window.__jobs['102'].place], ['', '']);
});

test('an empty search is a summary, not an error', async () => {
  assert.equal(await run('search_jobs.js', results([])), '0 jobs; 0 with Easy Apply');
});

test('collects the cards that load while the list scrolls', async () => {
  const window = results([card(101, 'SRE', 'Acme Cloud', 'Remote')]);
  const list = window.document.querySelector('#list');
  scrollable(list, (count) => {
    if (count <= 3) list.insertAdjacentHTML('beforeend', card(200 + count, `Job ${count}`, 'Foobar Labs', 'Remote'));
  });
  assert.equal(await run('search_jobs.js', window), '4 jobs; 0 with Easy Apply');
});

for (const label of ['Next', 'Siguiente']) {
  test(`follows the "${label}" button up to three pages`, async () => {
    const window = results([card(1, 'Page 1', 'Acme', 'Remote')], `<button> ${label} </button>`);
    const { document } = window;
    let shown = 1;
    document.querySelector('button').onclick = () => {
      shown += 1;
      document.querySelector('#list').innerHTML = card(shown, `Page ${shown}`, 'Acme', 'Remote');
    };
    await run('search_jobs.js', window);
    assert.deepEqual(Object.keys(window.__jobs), ['1', '2', '3']);
    assert.equal(shown, 3);
  });
}

test('stops on the last page, where the button is disabled', async () => {
  const window = results([card(1, 'SRE', 'Acme', 'Remote')], '<button disabled>Next</button>');
  let clicks = 0;
  window.document.querySelector('button').addEventListener('click', () => { clicks += 1; });
  await run('search_jobs.js', window);
  assert.equal(clicks, 0);
});

test('a second search adds to the first', async () => {
  const window = results([card(1, 'SRE', 'Acme', 'Remote')]);
  await run('search_jobs.js', window);
  window.document.querySelector('#list').innerHTML = card(2, 'Cloud Engineer', 'Acme', 'Remote');
  assert.equal(await run('search_jobs.js', window), '2 jobs; 0 with Easy Apply');
});

test('rows are short and carry nothing javascript_tool would block', async () => {
  const window = results([
    card(1, `R&amp;D? DevOps=SRE ${'x'.repeat(80)}`, 'A company with a really long name', 'A place with a really long name', 'Easy Apply'),
    card(2, 'SRE', 'Acme', 'Remote'),
  ]);
  await run('search_jobs.js', window);
  const row = window.__jobRow(window.__jobs['1']);
  assert.doesNotMatch(row, /[=&?]/);
  assert.ok(row.length <= 130, `${row.length} characters`);
  assert.ok(row.endsWith(';E'));
  assert.equal(window.__jobRow(window.__jobs['2']), '2;SRE;Acme;Remote;-');
});
