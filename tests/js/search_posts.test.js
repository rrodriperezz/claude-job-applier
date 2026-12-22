import assert from 'node:assert/strict';
import { test } from 'node:test';
import { page, run, scrollable } from './chrome.js';

const post = (key, text, { author = 'Sam Sample', extra = '' } = {}) => `
  <div role="listitem">
    <div>Feed post</div>
    <div>${author}</div>
    <a href="https://www.linkedin.com/in/sam-sample?trk=feed">profile</a>
    <div componentkey="translatable-commentary-${key}"><div data-testid="expandable-text-box">${text}</div></div>
    ${extra}
  </div>`;

function feed(...posts) {
  const window = page(`<main>${posts.join('')}</main>`);
  const main = window.document.querySelector('main');
  scrollable(main);
  return window;
}

const only = (window) => Object.values(window.__posts)[0];

test('reads the fields of a post', async () => {
  const window = feed(post('shareId:7001', 'Hiring a DevOps engineer. Send your CV to jobs@example.com, or to jobs@example.com.'));
  assert.equal(await run('search_posts.js', window), '1 posts; 1 with email; 0 with link; 0 ask for a DM');
  const found = only(window);
  assert.equal(found.id, 'post-7001');
  assert.equal(found.url, 'https://www.linkedin.com/feed/update/urn:li:share:7001/');
  assert.equal(found.author, 'Sam Sample');
  assert.equal(found.profile, 'https://www.linkedin.com/in/sam-sample');
  assert.deepEqual(found.emails, ['jobs@example.com']);
});

for (const kind of ['shareId', 'postId', 'activityId', 'ugcPostId']) {
  test(`takes the id from ${kind}`, async () => {
    const window = feed(post(`${kind}=7002`, 'Hiring'));
    await run('search_posts.js', window);
    assert.equal(only(window).id, 'post-7002');
  });
}

test('a post in a group links to the group', async () => {
  const window = feed(post('groupId:55-postId:7003', 'Hiring'));
  await run('search_posts.js', window);
  assert.equal(only(window).id, 'group-55-7003');
  assert.equal(only(window).url, 'https://www.linkedin.com/feed/update/urn:li:groupPost:55-7003/');
});

test('a list item without an id is not a post', async () => {
  const window = feed('<div role="listitem">People you may know</div>', post('shareId:7001', 'Hiring'));
  await run('search_posts.js', window);
  assert.deepEqual(Object.keys(window.__posts), ['post-7001']);
});

test('external links are unwrapped and LinkedIn\'s own are dropped', async () => {
  const window = feed(post('shareId:7001', 'Apply here', { extra: `
    <a href="https://www.linkedin.com/safety/go/?url=https%3A%2F%2Fjobs.example.com%2F1%3Fa%3D2&trk=x">jobs</a>
    <a href="https://www.linkedin.com/safety/go/?url=https%3A%2F%2Fjobs.example.com%2F1%3Fa%3D2&trk=y">again</a>
    <a href="https://lnkd.in/abc">short</a>
    <a href="https://www.linkedin.com/feed/hashtag/devops">tag</a>
    <a href="https://www.linkedin.com/company/acme">company</a>
    <a href="mailto:jobs@example.com">mail</a>` }));
  await run('search_posts.js', window);
  assert.deepEqual(only(window).links, ['https://jobs.example.com/1?a=2', 'https://lnkd.in/abc']);
});

for (const [text, dm] of [
  ['Send me a DM', true], ['Please message me', true], ['Drop a comment below', true],
  ["Escribime", true], ["Escríbeme o mándame un mensaje", true], ['Interesados comenten', true], ['Hablame por privado', true],
  ['Apply on our site', false], ['We build admin tools', false],
]) {
  test(`"${text}" ${dm ? 'asks' : 'does not ask'} for a DM`, async () => {
    const window = feed(post('shareId:7001', text));
    await run('search_posts.js', window);
    assert.equal(only(window).dm, dm);
  });
}

test('expands long posts before reading them', async () => {
  const window = feed(post('shareId:7001', 'Hiring… ', { extra: '<button data-testid="expandable-text-button">more</button>' }));
  const { document } = window;
  document.querySelector('button').onclick = () => {
    document.querySelector('[data-testid=expandable-text-box]').textContent = 'Hiring. Write to jobs@example.com';
  };
  await run('search_posts.js', window);
  assert.deepEqual(only(window).emails, ['jobs@example.com']);
});

test('scrolls the list for more posts and stops at 40', async () => {
  const window = page(`<main>${post('shareId:1', 'Hiring')}</main>`);
  const main = window.document.querySelector('main');
  let scrolls = 0;
  scrollable(main, (count) => {
    scrolls = count;
    for (let i = 0; i < 10; i++) main.insertAdjacentHTML('beforeend', post(`shareId:${count}0${i}`, 'Hiring'));
  });
  await run('search_posts.js', window);
  const total = Object.keys(window.__posts).length;
  // Soft cap: what loaded with the last scroll is kept.
  assert.ok(total >= 40 && total <= 60, `${total} posts`);
  assert.ok(scrolls <= 5, `${scrolls} scrolls`);
});

test('an empty search is a summary, not an error', async () => {
  const window = page('<main></main>');
  window.scrollBy = () => {};
  assert.equal(await run('search_posts.js', window), '0 posts; 0 with email; 0 with link; 0 ask for a DM');
});

test('rows are short and carry nothing javascript_tool would block', async () => {
  const window = feed(post('shareId:7001', `R&amp;D? a=b ${'word '.repeat(60)} DM me at jobs@example.com`));
  await run('search_posts.js', window);
  const row = window.__postRow(only(window));
  assert.doesNotMatch(row, /[=&?\n]/);
  assert.ok(row.length <= 200, `${row.length} characters`);
  assert.ok(row.endsWith('mail:1;link:0;DM'));
});
