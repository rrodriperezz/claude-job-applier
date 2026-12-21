// Junta las publicaciones de una búsqueda de contenido de LinkedIn
// (linkedin.com/search/results/content/...). Se pega entero en javascript_tool de
// Claude in Chrome, con la búsqueda ya abierta.
// Deja el resultado en window.__posts (id -> ficha) y devuelve sólo un resumen: la
// salida de javascript_tool se corta en ~1.000 caracteres (leer con window.__filaPost).

const MAX_POSTS = 40;
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

window.__posts = window.__posts || {};

// El id sale del componentkey del texto: shareId (post propio), postId (post en un
// grupo) o activityId. Con eso se arma una URL que abre el post.
function idDelPost(p) {
  const e = p.querySelector('[componentkey^="translatable-commentary"]');
  const k = e ? e.getAttribute('componentkey') : '';
  const grupo = k.match(/groupId\D{0,3}(\d+)/);
  const post = k.match(/(?:shareId|postId|activityId|ugcPostId)\D{0,3}(\d+)/);
  if (!post) return null;
  if (grupo) return { id: 'grupo-' + grupo[1] + '-' + post[1],
    url: `https://www.linkedin.com/feed/update/urn:li:groupPost:${grupo[1]}-${post[1]}/` };
  return { id: 'post-' + post[1], url: `https://www.linkedin.com/feed/update/urn:li:share:${post[1]}/` };
}

// Los links externos pasan por linkedin.com/safety/go/?url=...: se devuelve el destino.
function destino(a) {
  const m = a.href.match(/[?&]url=([^&]+)/);
  return m ? decodeURIComponent(m[1]) : a.href;
}

function leerPosts() {
  document.querySelectorAll('div[role=listitem]').forEach((p) => {
    const ref = idDelPost(p);
    if (!ref || window.__posts[ref.id]) return;
    const caja = p.querySelector('[data-testid=expandable-text-box]');
    const texto = (caja ? caja.innerText : p.innerText).trim();
    const perfil = [...p.querySelectorAll('a[href*="/in/"], a[href*="/company/"]')]
      .map((a) => a.href.replace(/\?.*/, '')).find(Boolean) || '';
    const autor = p.innerText.split('\n').map((s) => s.trim())
      .filter((s) => s && !/^(Publicación en el feed|Feed post)$/.test(s))[0] || '';
    const enlaces = [...p.querySelectorAll('a[href]')].map(destino)
      .filter((h) => /^https?:/.test(h) && !/linkedin\.com\/(search|in|company|feed|groups)\//.test(h));
    window.__posts[ref.id] = {
      id: ref.id, url: ref.url, autor, perfil, texto,
      mails: [...new Set(texto.match(/[\w.+-]+@[\w-]+\.[\w.]+/g) || [])],
      enlaces: [...new Set(enlaces)],
      privado: /\b(DM|inbox|message me|send me a message|escr[ií]beme|m[aá]ndame (un )?mensaje|por privado|al privado|interesad[oa]s? comenten|comment below|drop a comment|comenta)\b/i.test(texto),
    };
  });
}

// La lista se desplaza dentro de <main>, no en la ventana: hay que mover ese contenedor
// para que cargue más publicaciones.
let lista = document.querySelector('div[role=listitem]');
while (lista && !(lista.scrollHeight > lista.clientHeight + 50 &&
                  /auto|scroll/.test(getComputedStyle(lista).overflowY))) {
  lista = lista.parentElement;
}
for (let i = 0; i < 20 && Object.keys(window.__posts).length < MAX_POSTS; i++) {
  // Expandir los "… más" para leer el texto completo.
  document.querySelectorAll('[data-testid=expandable-text-button]').forEach((b) => b.click());
  await espera(400);
  leerPosts();
  (lista || window).scrollBy(0, 2500);
  await espera(1500);
}
leerPosts();

// Una ficha por renglón, sin "=", "&" ni "?" (javascript_tool bloquea lo que parece query string).
window.__filaPost = (x) => [x.id, x.autor.slice(0, 30), x.texto.replace(/\s+/g, ' ').slice(0, 110),
  'mail:' + x.mails.length, 'link:' + x.enlaces.length, x.privado ? 'DM' : '-']
  .join(';').replace(/[=&?]/g, ' ');

const todos = Object.values(window.__posts);
`${todos.length} posts; ${todos.filter((x) => x.mails.length).length} con mail; ` +
`${todos.filter((x) => x.enlaces.length).length} con link; ${todos.filter((x) => x.privado).length} piden privado`;
