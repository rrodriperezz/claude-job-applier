// Runs a script of jobs/linkedin/ the way Claude in Chrome's javascript_tool does: as the
// body of an async function on the page, giving back the value of its last expression.
//
// jsdom has the real selectors and events but no layout, so three things are filled in:
// innerText, the size of the scrolling list, and scrolling itself (which loads more cards).

import { readFileSync } from 'node:fs';
import { JSDOM } from 'jsdom';

const BLOCKS = new Set(['DIV', 'P', 'LI', 'BR', 'H3', 'SECTION']);

function innerText(node) {
  if (node.nodeType === 3) return node.data;
  const inside = [...node.childNodes].map(innerText).join('');
  return BLOCKS.has(node.tagName) ? `\n${inside}\n` : inside;
}

export function page(html) {
  const { window } = new JSDOM(html, { url: 'https://www.linkedin.com/' });
  Object.defineProperty(window.HTMLElement.prototype, 'innerText', {
    get() { return innerText(this).replace(/\n{2,}/g, '\n').trim(); },
  });
  return window;
}

// Makes `element` scrollable: every scrollBy calls onScroll with the count so far.
export function scrollable(element, onScroll = () => {}) {
  let count = 0;
  element.style.overflowY = 'auto';
  Object.defineProperties(element, { scrollHeight: { value: 5000 }, clientHeight: { value: 500 } });
  element.scrollTo = () => {};
  element.scrollBy = () => onScroll(++count);
  return element;
}

export async function run(script, window) {
  const source = readFileSync(new URL(`../../jobs/linkedin/${script}`, import.meta.url), 'utf8');
  const body = source.replace(/\n(`[^]*)$/, '\nreturn $1');
  if (body === source) throw new Error(`${script} does not end with a summary`);
  const AsyncFunction = (async () => {}).constructor;
  const instantly = (callback) => setImmediate(callback);
  return new AsyncFunction('window', 'document', 'getComputedStyle', 'setTimeout', body)(
    window, window.document, window.getComputedStyle.bind(window), instantly);
}
