// Collects the posts of a LinkedIn content search (linkedin.com/search/results/content/...).
// Paste it whole into Claude in Chrome's javascript_tool, with the search already open.
// Leaves the result in window.__posts (id -> post) and returns only a summary:
// javascript_tool output is cut at ~1,000 characters (read it with window.__postRow).
// Works with the LinkedIn interface in English or Spanish.

const MAX_POSTS = 40;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

window.__posts = window.__posts || {};

// The id comes from the componentkey of the post text: shareId (own post), postId
// (post in a group) or activityId. That is enough to build a URL that opens the post.
function postId(p) {
  const e = p.querySelector('[componentkey^="translatable-commentary"]');
  const k = e ? e.getAttribute('componentkey') : '';
  const group = k.match(/groupId\D{0,3}(\d+)/);
  const post = k.match(/(?:shareId|postId|activityId|ugcPostId)\D{0,3}(\d+)/);
  if (!post) return null;
  if (group) return { id: 'group-' + group[1] + '-' + post[1],
    url: `https://www.linkedin.com/feed/update/urn:li:groupPost:${group[1]}-${post[1]}/` };
  return { id: 'post-' + post[1], url: `https://www.linkedin.com/feed/update/urn:li:share:${post[1]}/` };
}

// External links go through linkedin.com/safety/go/?url=...: return the target.
function target(a) {
  const m = a.href.match(/[?&]url=([^&]+)/);
  return m ? decodeURIComponent(m[1]) : a.href;
}

function readPosts() {
  document.querySelectorAll('div[role=listitem]').forEach((p) => {
    const ref = postId(p);
    if (!ref || window.__posts[ref.id]) return;
    const box = p.querySelector('[data-testid=expandable-text-box]');
    const text = (box ? box.innerText : p.innerText).trim();
    const profile = [...p.querySelectorAll('a[href*="/in/"], a[href*="/company/"]')]
      .map((a) => a.href.replace(/\?.*/, '')).find(Boolean) || '';
    const author = p.innerText.split('\n').map((s) => s.trim())
      .filter((s) => s && !/^(Feed post|Publicación en el feed)$/.test(s))[0] || '';
    const links = [...p.querySelectorAll('a[href]')].map(target)
      .filter((h) => /^https?:/.test(h) && !/linkedin\.com\/(search|in|company|feed|groups)\//.test(h));
    window.__posts[ref.id] = {
      id: ref.id, url: ref.url, author, profile, text,
      emails: [...new Set(text.match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g) || [])],
      links: [...new Set(links)],
      dm: /\b(DM|inbox|message me|send me a message|escr[ií]b[ei]me|m[aá]ndame (un )?mensaje|por privado|al privado|interesad[oa]s? comenten|comment below|drop a comment|comenta)\b/i.test(text),
    };
  });
}

// The list scrolls inside <main>, not the window: that container has to move to
// load more posts.
let list = document.querySelector('div[role=listitem]');
while (list && !(list.scrollHeight > list.clientHeight + 50 &&
                 /auto|scroll/.test(getComputedStyle(list).overflowY))) {
  list = list.parentElement;
}
for (let i = 0; i < 20 && Object.keys(window.__posts).length < MAX_POSTS; i++) {
  // Expand the "… more" buttons to read the full text.
  document.querySelectorAll('[data-testid=expandable-text-button]').forEach((b) => b.click());
  await wait(400);
  readPosts();
  (list || window).scrollBy(0, 2500);
  await wait(1500);
}
readPosts();

// One post per line, without "=", "&" or "?" (javascript_tool blocks what looks like a query string).
window.__postRow = (x) => [x.id, x.author.slice(0, 30), x.text.replace(/\s+/g, ' ').slice(0, 110),
  'mail:' + x.emails.length, 'link:' + x.links.length, x.dm ? 'DM' : '-']
  .join(';').replace(/[=&?]/g, ' ');

const all = Object.values(window.__posts);
`${all.length} posts; ${all.filter((x) => x.emails.length).length} with email; ` +
`${all.filter((x) => x.links.length).length} with link; ${all.filter((x) => x.dm).length} ask for a DM`;
