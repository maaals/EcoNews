// Descifra las ediciones y guarda la clave en este dispositivo. La frase nunca se guarda ni se envía.
const bytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

export const normalizar = (frase) => frase.normalize("NFKC").toLowerCase().split(/\s+/).filter(Boolean).join(" ");

export async function derivar(frase, sal, iteraciones) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(normalizar(frase)), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt: bytes(sal), iterations: iteraciones },
    base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
}

export async function descifrar(clave, sobre, nombre) {
  const claro = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: bytes(sobre.iv), additionalData: new TextEncoder().encode(nombre) }, clave, bytes(sobre.datos));
  return JSON.parse(new TextDecoder().decode(claro));
}

function almacen(modo, accion) {
  return new Promise((bien, mal) => {
    const abrir = indexedDB.open("econews", 1);
    abrir.onupgradeneeded = () => abrir.result.createObjectStore("claves");
    abrir.onerror = () => mal(abrir.error);
    abrir.onsuccess = () => {
      const bd = abrir.result;
      const t = bd.transaction("claves", modo);
      const p = accion(t.objectStore("claves"));
      t.oncomplete = () => { bd.close(); bien(p.result); };
      t.onerror = t.onabort = () => { bd.close(); mal(t.error); };
    };
  });
}

export const leerClave = () => almacen("readonly", (a) => a.get("acceso"));
export const guardarClave = (sal, clave) => almacen("readwrite", (a) => a.put({ sal, clave }, "acceso"));
export const borrarClave = () => almacen("readwrite", (a) => a.delete("acceso"));
