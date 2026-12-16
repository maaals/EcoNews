// Guarda la app y las últimas ediciones (cifradas) para leer sin conexión.
const APP = "econews-app-__VERSION__";
const DATOS = "econews-datos";
const ARCHIVOS = ["./", "index.html", "estilo.css", "app.js", "cifrado.js", "guardadas.js", "manifest.webmanifest", "iconos/icono-180.png", "iconos/icono-192.png"];
const MAX_EDICIONES = 7;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(APP).then((c) => c.addAll(ARCHIVOS.map((a) => new Request(a, { cache: "reload" })))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith("econews-app-") && k !== APP).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

async function datos(peticion) {
  const cache = await caches.open(DATOS);
  try {
    const r = await fetch(peticion, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error(r.status);
    await cache.put(peticion.url, r.clone());
    const ediciones = (await cache.keys()).filter((k) => k.url.includes("/ediciones/")).sort((a, b) => (a.url < b.url ? 1 : -1));
    await Promise.all(ediciones.slice(MAX_EDICIONES).map((k) => cache.delete(k)));
    return r;
  } catch (error) {
    const guardada = await cache.match(peticion.url);
    if (!guardada) throw error;
    const cabeceras = new Headers(guardada.headers);
    cabeceras.set("x-econews-guardada", "1");
    return new Response(guardada.body, { status: 200, headers: cabeceras });
  }
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.includes("/datos/")) e.respondWith(datos(e.request));
  else e.respondWith(caches.open(APP).then((c) => c.match(e.request, { ignoreSearch: true })).then((r) => r || fetch(e.request)));
});
