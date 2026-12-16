import { derivar, descifrar, leerClave, guardarClave, borrarClave } from "./cifrado.js";

const REGIONES = {
  global: "Mundo", europa: "Europa", norteamerica: "Norteamérica", latinoamerica: "Latinoamérica",
  asia: "Asia y Oriente Medio", africa: "África", oceania: "Oceanía",
};
const TEMAS = {
  inflacion: "Inflación y precios", tipos_de_interes: "Tipos de interés", empleo: "Empleo y salarios",
  crecimiento: "Crecimiento económico", comercio: "Comercio y aranceles", impuestos_y_gasto: "Impuestos y gasto público",
  deuda: "Deuda", mercados: "Bolsa y mercados", divisas: "Divisas", energia: "Energía", materias_primas: "Materias primas",
  vivienda: "Vivienda", banca: "Banca y finanzas", tecnologia: "Tecnología", empresas: "Empresas",
  industria: "Industria y transporte", agricultura: "Agricultura y alimentos", turismo: "Turismo",
  criptoactivos: "Criptoactivos", geopolitica: "Geopolítica", regulacion: "Leyes y regulación", clima: "Clima",
};
const $ = (id) => document.getElementById(id);
const estado = { indice: null, clave: null, edicion: null, modo: "cinco", sinConexion: false };

// Todo el texto entra con textContent: nada de lo que venga de fuera puede ejecutarse.
function crear(etiqueta, clase, ...hijos) {
  const e = document.createElement(etiqueta);
  if (clase) e.className = clase;
  for (const h of hijos) if (h !== null && h !== undefined) e.append(h);
  return e;
}

const fechaLarga = (f) => new Date(`${f}T12:00:00`).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long" });
const hoyMadrid = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Madrid" });
const decimal = (n) => n.toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

async function pedir(ruta) {
  const r = await fetch(`datos/${ruta}`, { cache: "no-cache" });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  if (r.headers.get("x-econews-guardada")) estado.sinConexion = true;
  return r.json();
}

async function abrirEdicion(fecha) {
  const nombre = `ediciones/${fecha}.json`;
  const sobre = await pedir(nombre);
  const edicion = await descifrar(estado.clave, sobre, nombre);
  if (edicion.version_esquema !== 1) throw new Error("versión desconocida");
  return edicion;
}

function enlace(f) {
  let url;
  try { url = new URL(f.url); } catch { return crear("span", "", f.medio); }
  if (!["https:", "http:"].includes(url.protocol)) return crear("span", "", f.medio);
  const a = crear("a", "", f.medio);
  a.href = url.href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function fuente(f) {
  const detalles = [];
  if (f.autor) detalles.push(f.autor);
  if (f.publicada) {
    const d = new Date(f.publicada).toLocaleString("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    detalles.push(f.fecha_estimada ? `vista el ${d}` : d);
  }
  if (f.oficial) detalles.push("fuente oficial");
  if (f.licencia) detalles.push(f.licencia);
  const original = crear("span", "original", f.titular_original);
  return crear("li", "", enlace(f), original, crear("span", "detalle", detalles.join(" · ")),
    f.nota ? crear("span", "detalle", f.nota) : null);
}

function noticia(n, nivel) {
  const a = crear("article", "noticia");
  a.id = n.id;
  a.append(crear("p", "temas", [REGIONES[n.region], ...n.temas.map((t) => TEMAS[t] ?? t)].join(" · ")));
  a.append(crear(nivel, "", n.titular));
  if (n.hechos) a.append(crear("p", "hechos", n.hechos));
  if (n.solo_titular) a.append(crear("p", "aviso-menor", "Solo disponemos del titular de un medio: el resumen es muy limitado."));

  const i = n.interpretacion;
  if (i.por_que_importa || i.te_afecta || n.enfoques.length) {
    const caja = crear("section", "interpretacion", crear("p", "etiqueta", "Interpretación de la IA"));
    if (i.por_que_importa) caja.append(crear("p", "", crear("strong", "", "Por qué importa. "), i.por_que_importa));
    if (i.te_afecta) caja.append(crear("p", "", crear("strong", "", "¿Y a mí qué? "), i.te_afecta));
    for (const e of n.enfoques) caja.append(crear("p", "", crear("strong", "", `Cómo lo cuentan en ${REGIONES[e.region]}. `), e.texto));
    a.append(caja);
  }
  if (n.terminos.length) {
    const lista = crear("dl", "");
    for (const t of n.terminos) lista.append(crear("dt", "", t.termino), crear("dd", "", t.explicacion));
    a.append(crear("details", "", crear("summary", "", "Palabras difíciles"), lista));
  }
  const { medios, regiones } = n.cobertura;
  const texto = medios === 1 ? `Fuente: ${n.fuentes[0].medio}` : `Lo cuentan ${medios} medios${regiones > 1 ? ` de ${regiones} regiones` : ""}`;
  a.append(crear("details", "", crear("summary", "", texto), crear("ul", "fuentes", ...n.fuentes.map(fuente))));
  return a;
}

function pintar() {
  const { edicion: e, modo } = estado;
  const contenido = $("contenido");
  const cinco = modo === "cinco";
  $("modo-cinco").setAttribute("aria-pressed", cinco);
  $("modo-completo").setAttribute("aria-pressed", !cinco);
  const piezas = [crear("h2", "fecha", fechaLarga(e.fecha))];

  const avisos = [...e.avisos];
  const hoy = hoyMadrid();
  if (e.prueba) avisos.unshift("Edición de prueba: los resúmenes son de relleno.");
  if (estado.indice.ultima_edicion < hoy) avisos.unshift("La edición de hoy todavía no está disponible. Estás viendo una anterior.");
  if (estado.sinConexion) avisos.unshift("Sin conexión: estás leyendo la copia guardada en el móvil.");
  for (const t of avisos) piezas.push(crear("p", "aviso", t));

  piezas.push(crear("section", "portada", crear("p", "", e.portada.texto)));
  const regiones = $("regiones");
  regiones.replaceChildren();
  regiones.hidden = cinco;
  if (cinco) {
    const porId = new Map(e.noticias.map((n) => [n.id, n]));
    for (const id of e.cinco_minutos) piezas.push(noticia(porId.get(id), "h3"));
    const mas = crear("button", "principal", `Ver la edición completa (${e.noticias.length} noticias)`);
    mas.onclick = () => cambiarModo("completo");
    piezas.push(mas);
  } else {
    for (const [clave, nombre] of Object.entries(REGIONES)) {
      const suyas = e.noticias.filter((n) => n.region === clave).sort((a, b) => b.importancia - a.importancia);
      if (!suyas.length) continue;
      const titulo = crear("h2", "region", nombre);
      titulo.id = `region-${clave}`;
      const b = crear("button", "", nombre);
      b.onclick = () => titulo.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      regiones.append(b);
      piezas.push(titulo, ...suyas.map((n) => noticia(n, "h3")));
    }
  }
  contenido.replaceChildren(...piezas);
  const c = e.coste;
  $("datos-edicion").textContent = `Se leyeron ${e.titulares_leidos.toLocaleString("es-ES")} titulares de ${e.medios_leidos} medios. `
    + (e.prueba ? "Edición de prueba, sin coste." : `Coste de hoy: ${decimal(c.usd)} $. Media de ${c.dias_medidos} día${c.dias_medidos === 1 ? "" : "s"}: ${decimal(c.media_diaria)} $, unos ${Math.round(c.estimacion_mes)} $ al mes.`);
}

function cambiarModo(modo) {
  estado.modo = modo;
  try { localStorage.setItem("modo", modo); } catch { /* sin almacenamiento, no se recuerda */ }
  pintar();
  scrollTo(0, 0);
}

function mostrar(pantalla) {
  for (const p of ["acceso", "app", "cargando"]) $(p).hidden = p !== pantalla;
}

function fallo(texto) {
  $("cargando").textContent = texto;
  mostrar("cargando");
}

async function entrar(fecha) {
  estado.edicion = await abrirEdicion(fecha);
  mostrar("app");
  pintar();
}

function llenarDias() {
  const lista = estado.indice.ediciones.slice(0, 30);
  $("dias").replaceChildren(...lista.map((f) => {
    const o = crear("option", "", new Date(`${f}T12:00:00`).toLocaleDateString("es-ES", { day: "numeric", month: "short", year: "numeric" }));
    o.value = f;
    return o;
  }));
}

async function iniciar() {
  try { if (localStorage.getItem("modo") === "completo") estado.modo = "completo"; } catch { /* modo por defecto */ }
  try {
    estado.indice = await pedir("indice.json");
  } catch {
    return fallo("No se ha podido abrir EcoNews. Comprueba la conexión y vuelve a intentarlo.");
  }
  if (!estado.indice.ediciones.length) return fallo("Todavía no hay ninguna edición.");
  llenarDias();
  const guardada = await leerClave().catch(() => null);
  if (!guardada || guardada.sal !== estado.indice.sal) return mostrar("acceso");
  estado.clave = guardada.clave;
  try {
    await entrar(estado.indice.ultima_edicion);
  } catch (e) {
    if (e.name === "OperationError") { await borrarClave().catch(() => {}); return mostrar("acceso"); }
    fallo("No se ha podido abrir la edición. Comprueba la conexión y vuelve a intentarlo.");
  }
}

$("formulario").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("error").textContent = "";
  $("entrar").disabled = true;
  try {
    const { sal, iteraciones, ultima_edicion } = estado.indice;
    estado.clave = await derivar($("frase").value, sal, iteraciones);
    await entrar(ultima_edicion);
    $("frase").value = "";
    await guardarClave(sal, estado.clave).catch(() => {});
  } catch (e) {
    $("error").textContent = e.name === "OperationError" ? "La frase no es correcta. Revísala e inténtalo otra vez." : "No se ha podido abrir la edición. Comprueba la conexión.";
  } finally {
    $("entrar").disabled = false;
  }
});
$("ver").addEventListener("change", (e) => { $("frase").type = e.target.checked ? "text" : "password"; });
$("modo-cinco").onclick = () => cambiarModo("cinco");
$("modo-completo").onclick = () => cambiarModo("completo");
$("dias").addEventListener("change", async (e) => {
  const anterior = estado.edicion.fecha;
  estado.sinConexion = false;
  try { await entrar(e.target.value); scrollTo(0, 0); } catch {
    e.target.value = anterior;
    $("contenido").prepend(crear("p", "aviso", "No se ha podido abrir ese día. Puede que necesites conexión."));
  }
});
$("salir").onclick = async () => {
  if (!confirm("Tendrás que volver a escribir la frase para leer EcoNews en este dispositivo.")) return;
  await borrarClave().catch(() => {});
  location.reload();
};
// Si la app se queda abierta de un día para otro, al volver busca la edición nueva.
document.addEventListener("visibilitychange", async () => {
  if (document.visibilityState !== "visible" || !estado.edicion) return;
  try {
    const nuevo = await pedir("indice.json");
    if (nuevo.ultima_edicion !== estado.indice.ultima_edicion || nuevo.sal !== estado.indice.sal) location.reload();
  } catch { /* sin conexión: se sigue con lo que hay */ }
});

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
iniciar();
