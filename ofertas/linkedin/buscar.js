// Junta las tarjetas de una búsqueda de empleos de LinkedIn (linkedin.com/jobs/search-results).
// Se pega entero en javascript_tool de Claude in Chrome, con la búsqueda ya abierta.
// Recorre hasta MAX_PAGINAS páginas y deja el resultado en window.__avisos (id -> ficha).
// Devuelve sólo un resumen: la salida de javascript_tool se corta en ~1.000 caracteres,
// así que la lista se lee después por tramos con window.__fila (ver POSTULAR.md).

const MAX_PAGINAS = 3;
const TARJETA = '[componentkey^="job-card-component-ref-"]';
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

window.__avisos = window.__avisos || {};

function leerTarjetas() {
  document.querySelectorAll(TARJETA).forEach((c) => {
    const id = c.getAttribute('componentkey').split('-').pop();
    const l = c.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
    if (!l.length) return;
    // Los avisos con sello "(Empleo verificado)" repiten el título en la segunda línea.
    if (l[1] && l[0].startsWith(l[1])) l.splice(1, 1);
    window.__avisos[id] = {
      id,
      titulo: l[0].replace(/ \((Empleo verificado|Verified job)\)/, ''),
      empresa: l[1] || '',
      lugar: l[2] || '',
      sencilla: /Solicitud sencilla|Easy Apply/.test(c.innerText),
      solicitado: /Solicitado|Applied/.test(c.innerText),
    };
  });
}

// La lista carga las tarjetas a medida que se la desplaza.
async function recorrerPagina() {
  let lista = document.querySelector(TARJETA);
  while (lista && !(lista.scrollHeight > lista.clientHeight + 50 &&
                    /auto|scroll/.test(getComputedStyle(lista).overflowY))) {
    lista = lista.parentElement;
  }
  if (lista) lista.scrollTo(0, 0);
  for (let i = 0; i < 12; i++) {
    leerTarjetas();
    if (lista) lista.scrollBy(0, 700);
    await espera(500);
  }
  leerTarjetas();
}

for (let p = 1; p <= MAX_PAGINAS; p++) {
  await recorrerPagina();
  const sig = [...document.querySelectorAll('button')]
    .find((b) => /^(Siguiente|Next)$/.test(b.innerText.trim()) && !b.disabled);
  if (!sig || p === MAX_PAGINAS) break;
  sig.click();
  await espera(3500);
}

// Una ficha por renglón, sin "=", "&" ni "?" (javascript_tool bloquea lo que parece query string).
window.__fila = (x) => [x.id, x.titulo.slice(0, 60), x.empresa.slice(0, 24), x.lugar.slice(0, 30),
                        x.sencilla ? 'S' : '-'].join(';').replace(/[=&?]/g, ' ');

const todos = Object.values(window.__avisos);
`${todos.length} avisos; ${todos.filter((x) => x.sencilla).length} con Solicitud sencilla`;
