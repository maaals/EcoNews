// Noticias guardadas. Viven solo en este dispositivo, con una copia completa de cada una.
const CLAVE = "econews-guardadas";
const MAX_IMPORTAR = 5_000_000;

export function leer() {
  try { return JSON.parse(localStorage.getItem(CLAVE)) ?? {}; } catch { return {}; }
}

const escribir = (todas) => localStorage.setItem(CLAVE, JSON.stringify(todas));

export function alternar(noticia, fecha) {
  const todas = leer();
  if (todas[noticia.id]) delete todas[noticia.id];
  else todas[noticia.id] = { guardada_el: new Date().toISOString(), fecha, nota: "", noticia };
  escribir(todas);
  navigator.storage?.persist?.().catch(() => {});
  return Boolean(todas[noticia.id]);
}

export function anotar(id, nota) {
  const todas = leer();
  if (todas[id]) { todas[id].nota = nota; escribir(todas); }
}

export const lista = () => Object.values(leer()).sort((a, b) => (a.guardada_el < b.guardada_el ? 1 : -1));

export const exportar = () => JSON.stringify({ econews_guardadas: 1, guardadas: leer() });

const textos = (o, ...claves) => claves.every((c) => typeof o?.[c] === "string");
const listas = (o, ...claves) => claves.every((c) => Array.isArray(o?.[c]));

function valida(g, id) {
  const n = g?.noticia;
  return textos(g, "guardada_el", "nota") && /^\d{4}-\d{2}-\d{2}$/.test(g.fecha) && textos(n, "titular", "region") && n.id === id
    && listas(n, "fuentes", "enfoques", "temas", "terminos") && n.fuentes.length > 0 && n.fuentes.every((f) => textos(f, "medio", "url"))
    && Number.isInteger(n.cobertura?.medios) && Number.isInteger(n.cobertura?.regiones) && typeof n.interpretacion === "object" && n.interpretacion !== null;
}

// Añade las que falten. Las que ya estaban no se tocan, para no perder tus notas.
export function importar(texto) {
  if (texto.length > MAX_IMPORTAR) throw new Error("demasiado grande");
  const datos = JSON.parse(texto);
  if (datos?.econews_guardadas !== 1) throw new Error("no es una copia de EcoNews");
  const todas = leer();
  let nuevas = 0;
  for (const [id, g] of Object.entries(datos.guardadas ?? {})) {
    if (!/^\d{8}-[0-9a-f]{8}$/.test(id) || todas[id] || !valida(g, id)) continue;
    todas[id] = g;
    nuevas += 1;
  }
  escribir(todas);
  return nuevas;
}
