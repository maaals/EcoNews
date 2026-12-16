import io
import json
import re
import shutil
import subprocess
import zipfile
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from herramientas.montar_web import montar
from herramientas.revisar_medios import evaluar
from proceso import comprobar, edicion, redactar
from proceso.almacen import Almacen, podar
from proceso.cifrado import Cifrador
from proceso.comun import RAIZ, config, huella, limpiar
from proceso.ia import IA, RespuestaInvalida, TopeAlcanzado
from proceso.recoger import depurar, leer_feed, leer_gkg
from proceso.simulador import responder

AHORA = datetime(2026, 12, 16, 3, 0, tzinfo=timezone.utc)
FRASE = "cinco caballos verdes cruzan despacio el puente"


def entrada(n, **k):
    return {"clave": f"c{n}", "titular": f"Central bank number {n} raises rates", "entradilla": "", "oficial": False,
            "url": f"https://medio{n % 12}.com/a/{n}", "fuente": f"m{n % 12}", "medio": f"Medio {n % 12}",
            "region": redactar.REGIONES[n % 7], "idioma": "eng", "publicada": AHORA.isoformat(), "autor": None,
            "fecha_estimada": False, "licencia": None, "nota": None, "origen": "gdelt", "peso": 5, "es": "Titular"} | k


# --- Recogida ---

def gkg(*filas):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", "\n".join("\t".join(f) for f in filas))
    return b.getvalue()


def fila(url, titulo, temas="ECON_INFLATION;TAX", idioma=""):
    c = [""] * 27
    c[1], c[4], c[7], c[25], c[26] = "20261216010000", url, temas, idioma, f"<PAGE_TITLE>{titulo}</PAGE_TITLE>"
    return c


def test_gdelt_solo_acepta_medios_de_la_lista():
    medios = {"rp.pl": ("rp.pl", "Rzeczpospolita", "europa")}
    r = leer_gkg(gkg(
        fila("https://pro.rp.pl/a", "Inflacja spada &amp; rosną płace", idioma="srclc:pol;eng:x"),
        fila("https://otro.com/a", "Inflation falls again today"),
        fila("https://falsorp.pl/a", "Inflation falls again today"),
        fila("https://rp.pl/b", "Wynik meczu piłkarskiego dzisiaj", temas="SPORT"),
        fila("javascript:alert(1)", "Inflation falls again today"),
        ["fila", "rota"]), medios)
    assert [(e["titular"], e["idioma"], e["region"]) for e in r] == [("Inflacja spada & rosną płace", "pol", "europa")]


def rss(*items):
    return ("<?xml version='1.0' encoding='utf-8'?><rss version='2.0'><channel>" + "".join(
        f"<item><title>{t}</title><link>{u}</link><author>{a}</author><description>{d}</description>{f}</item>"
        for t, u, a, d, f in items) + "</channel></rss>").encode()


FUENTE = {"id": "x", "medio": "X", "region": "europa", "idioma": "es", "licencia": "CC BY", "url": "https://x.es/rss"}
HOY = "<pubDate>Tue, 15 Dec 2026 20:00:00 GMT</pubDate>"


def test_feed_recorta_y_descarta_terceros_y_antiguas():
    f = FUENTE | {"excluir_autor": "EFE", "excluir_url": "/theguardian/"}
    datos = rss(("Buena", "/a", "Ana", "&lt;p&gt;" + "palabra " * 200 + "&lt;/p&gt;", HOY),
                ("De agencia", "/b", "EFE", "", HOY), ("Ajena", "/theguardian/c", "Ana", "", HOY),
                ("Vieja", "/d", "Ana", "", "<pubDate>Tue, 01 Dec 2026 20:00:00 GMT</pubDate>"))
    r, _ = leer_feed(f, datos, AHORA, 36, {}, 500)
    assert [e["titular"] for e in r] == ["Buena"]
    assert r[0]["url"] == "https://x.es/a" and len(r[0]["entradilla"]) <= 501 and "<" not in r[0]["entradilla"]


def test_feed_sin_fecha_no_toma_todo_como_nuevo_la_primera_vez():
    datos = rss(("Uno", "/1", "", "", ""), ("Dos", "/2", "", "", ""))
    nuevas, marcas = leer_feed(FUENTE, datos, AHORA, 36, {}, 500)
    assert nuevas == [] and len(marcas) == 2
    nuevas, _ = leer_feed(FUENTE, datos, AHORA, 36, {marcas[0]: "2026-12-15"}, 500)
    assert [e["titular"] for e in nuevas] == ["Dos"] and nuevas[0]["fecha_estimada"]


def test_depurar_quita_usadas_repetidas_y_limita_por_medio():
    es = [entrada(i, clave=f"k{i}", fuente="uno", medio="Uno") for i in range(10)]
    es += [entrada(50, clave="k0"), entrada(51, clave="usada"), entrada(52)]
    r = depurar(es, {"usada": "2026-12-15"}, 4, 100)
    claves = [e["clave"] for e in r]
    assert len(claves) == len(set(claves)) and "usada" not in claves
    assert sum(e["fuente"] == "uno" for e in r) == 4


def test_misma_direccion_misma_huella():
    assert huella("http://www.X.com/a/?utm_source=rss#z") == huella("https://x.com/a")
    assert huella("https://x.com/a?id=1") != huella("https://x.com/a?id=2")
    assert limpiar("a<script>malo()</script> &lt;b&gt;b&lt;/b&gt;") == "a b"


# --- Controles ---

@pytest.mark.parametrize("texto,origen,malas", [
    ("Sube un 2,5 %", "Up 2.5%", []),
    ("Sube un 3,5 %", "Up 2.5%", ["3,5"]),
    ("Invertirá 1.500 millones", "$1.5 billion plan", []),
    ("Son 12.300 empleos", "12,300 jobs", []),
    ("Crecerá en 2027", "Growth next year", ["2027"]),
    ("Tres países y 3 bancos", "Three banks", []),
])
def test_cifras(texto, origen, malas):
    assert comprobar.cifras_inventadas(texto, origen) == malas


def test_detecta_copia_y_consejos():
    original = "El Gobierno aprueba una subida del salario mínimo para el próximo año tras meses de negociación"
    assert comprobar.copiado("Según se sabe, el gobierno aprueba una subida del salario minimo para el próximo año.", original)
    assert not comprobar.copiado("El salario mínimo subirá el año que viene.", original)
    assert comprobar.CONSEJO.search("Es buen momento para comprar acciones")
    assert comprobar.CONSEJO.search("Conviene vender dólares")
    assert not comprobar.CONSEJO.search("El banco central podría vender dólares para frenar la caída")


def respuesta(**k):
    return {"coherente": True, "usadas": [0], "titular": "Suben los tipos", "hechos": "El banco sube los tipos.",
            "por_que_importa": "Puede encarecer el crédito.", "te_afecta": "El efecto es pequeño.", "terminos": [],
            "enfoques": [], "sectores": [], "temas": ["tipos_de_interes"], "paises": ["us"]} | k


def test_cifra_inventada_se_corrige_o_se_elimina():
    pasos = []

    def simular(paso, datos):
        pasos.append(paso)
        return respuesta(hechos="El banco sube los tipos. Lo hace un 9,9 %.")

    ia = IA({}, {}, 1, simular)
    n = redactar.redactar_una(ia, {"region": "europa", "importancia": 50, "entradas": [entrada(1)]}, "2026-12-16", [], [])
    assert pasos == ["redactar", "corregir"] and n["hechos"] == "El banco sube los tipos."


def test_sectores_sin_consejos_y_con_confianza_limitada():
    bueno = {"sector": "banca", "direccion": "favorecido", "por_que": "Podría cobrar más por los préstamos.",
             "que_puede_fallar": "Que suban los impagos.", "confianza": "alta"}
    malos = [bueno | {"sector": "salud", "por_que": "Es una oportunidad de compra."},
             bueno | {"sector": "defensa", "por_que": "Podría crecer un 77 %."}]
    ia = IA({}, {}, 1, lambda p, d: respuesta(sectores=[bueno, *malos]))
    n = redactar.redactar_una(ia, {"region": "europa", "importancia": 50, "entradas": [entrada(1)]}, "2026-12-16", [], [])
    assert n["interpretacion"]["sectores"] == [bueno | {"confianza": "baja"}]


def test_el_programa_cuenta_los_medios_y_no_la_ia():
    es = [entrada(1, medio="A", region="europa"), entrada(2, medio="A", region="europa"), entrada(3, medio="B", region="asia")]
    ia = IA({}, {}, 1, lambda p, d: respuesta(usadas=[0, 1, 2, 99]))
    n = redactar.redactar_una(ia, {"region": "europa", "importancia": 50, "entradas": es}, "2026-12-16", [], [])
    assert n["cobertura"] == {"medios": 2, "regiones": 2} and n["paises"] == ["US"] and not n["solo_titular"]


# --- IA: tope y errores ---

def ia_falsa(monkeypatch, tope=1.0, **r):
    ia = IA({"m": "claude-sonnet-5-5"}, {"claude-sonnet-5-5": {"entrada": 2, "salida": 10}}, tope)
    uso = SimpleNamespace(input_tokens=100_000, output_tokens=10_000)
    base = {"usage": uso, "stop_reason": "end_turn", "content": [SimpleNamespace(type="text", text='{"a": 1}')]}
    monkeypatch.setattr(ia, "_enviar", lambda *a: SimpleNamespace(**(base | r)))
    return ia


def test_coste_y_tope(monkeypatch):
    ia = ia_falsa(monkeypatch, tope=0.35)
    assert ia.pedir("p", "m", "s", {}, {}, 1000) == {"a": 1}
    assert ia.gastado == pytest.approx(0.30) and ia.reservado == pytest.approx(0)
    with pytest.raises(TopeAlcanzado):
        ia.pedir("p", "m", "s", {}, {}, 10_000)


@pytest.mark.parametrize("motivo", ["refusal", "max_tokens"])
def test_respuesta_rechazada_o_cortada_no_se_usa(monkeypatch, motivo):
    with pytest.raises(RespuestaInvalida):
        ia_falsa(monkeypatch, stop_reason=motivo).pedir("p", "m", "s", {}, {}, 1000)


# --- Edición completa, cifrado y publicación ---

def generar(tmp_path, ahora=AHORA, desde=0, simular=responder):
    ia = IA({}, {}, 1, simular)
    info = {"gdelt": 1.0, "caidas": [], "marcas": ["x:1"]}
    a = Almacen(tmp_path, FRASE)
    return a, edicion.generar(ahora, a, ia, True, [entrada(i, clave=f"k{desde + i}", url=f"https://m.com/{desde + i}")
                                                   for i in range(200)], info)


def test_edicion_completa_y_memoria(tmp_path):
    a, e = generar(tmp_path)
    assert e["fecha"] == "2026-12-16" and len(e["noticias"]) == 32 and len(e["cinco_minutos"]) == 6
    assert a.edicion("2026-12-16") == e and a.estado()["usadas"] and a.estado()["vistas_sin_fecha"] == {"x:1": "2026-12-16"}
    generar(tmp_path, AHORA + timedelta(days=1), 1000)
    b = Almacen(tmp_path, FRASE)
    assert b.indice()["ediciones"] == ["2026-12-17", "2026-12-16"] and b.edicion("2026-12-16") == e


def test_si_falla_se_conserva_la_anterior(tmp_path):
    generar(tmp_path)
    antes = {f.name: f.read_bytes() for f in tmp_path.rglob("*.json")}

    def roto(paso, datos):
        if paso == "redactar":
            raise RespuestaInvalida("x")
        return responder(paso, datos)

    with pytest.raises(edicion.SinEdicion):
        generar(tmp_path, AHORA + timedelta(days=1), 1000, roto)
    assert {f.name: f.read_bytes() for f in tmp_path.rglob("*.json")} == antes


def test_cifrado(tmp_path):
    with pytest.raises(ValueError):
        Cifrador("corta")
    c = Cifrador(FRASE, iteraciones=1000)
    sobre = c.cifrar({"a": "ñ"}, "uno")
    assert Cifrador("  Cinco caballos VERDES cruzan  despacio el puente ", c.sal, 1000).descifrar(sobre, "uno") == {"a": "ñ"}
    with pytest.raises(Exception):
        c.descifrar(sobre, "otro")
    generar(tmp_path)
    with pytest.raises(Exception):
        Almacen(tmp_path, FRASE + " no").estado()


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta Node")
def test_el_movil_descifra_lo_que_cifra_el_proceso(tmp_path):
    c = Cifrador(FRASE, iteraciones=1000)
    (tmp_path / "s.json").write_text(json.dumps(c.cifrar({"a": "ñandú €"}, "ediciones/x.json")), "utf-8")
    shutil.copy(RAIZ / "app" / "cifrado.js", tmp_path / "cifrado.mjs")
    (tmp_path / "p.mjs").write_text("""
import { derivar, descifrar } from "./cifrado.mjs"; import fs from "node:fs";
const s = JSON.parse(fs.readFileSync("s.json", "utf8"));
const k = await derivar(" CINCO caballos verdes cruzan despacio el  puente", s.sal, s.iteraciones);
process.stdout.write((await descifrar(k, s, "ediciones/x.json")).a);""", "utf-8")
    r = subprocess.run(["node", "p.mjs"], cwd=tmp_path, capture_output=True, timeout=60)
    assert r.stdout.decode("utf-8") == "ñandú €", r.stderr.decode("utf-8", "replace")


def test_montar_solo_publica_lo_cifrado(tmp_path):
    datos, web = tmp_path / "datos", tmp_path / "web"
    generar(datos)
    montar(datos, web)
    publicado = {f.relative_to(web).as_posix() for f in web.rglob("*") if f.is_file()}
    assert {"index.html", "datos/indice.json", "datos/ediciones/2026-12-16.json"} <= publicado
    assert "datos/estado.json" not in publicado
    assert "__VERSION__" not in (web / "sw.js").read_text("utf-8")
    assert "Medio" not in (web / "datos/ediciones/2026-12-16.json").read_text("utf-8")
    (datos / "ediciones" / "claro.json").write_text("{}", "utf-8")
    with pytest.raises(SystemExit):
        montar(datos, web)


def test_coste_medio_suma_las_repeticiones_del_dia():
    c, lista = edicion.calcular_coste(0.5, [{"fecha": "2026-12-15", "usd": 1.0}, {"fecha": "2026-12-16", "usd": 0.5}], "2026-12-16")
    assert c == {"usd": 1.0, "media_diaria": 1.0, "dias_medidos": 2, "estimacion_mes": 30.4} and len(lista) == 2


def test_podar():
    assert podar({"a": "2026-12-01", "b": "2026-12-15"}, date(2026, 12, 16), 10) == {"b": "2026-12-15"}


# --- Configuración ---

def test_configuracion_coherente():
    medios, fuentes, etiquetas = config("medios"), config("fuentes"), config("etiquetas")
    regiones = set(etiquetas["regiones"])
    assert set(medios) <= regiones and regiones == set(redactar.REGIONES)
    assert len({f["id"] for f in fuentes}) == len(fuentes)
    assert all(f["region"] in regiones and f["url"].startswith("https://") for f in fuentes)
    js = (RAIZ / "app" / "app.js").read_text("utf-8")
    for clave, nombre in (etiquetas["temas"] | etiquetas["sectores"] | etiquetas["regiones"]).items():
        assert re.search(rf'\b{clave}: "{re.escape(nombre)}"', js), f"falta {clave} en app.js"


def test_revisar_medios():
    assert evaluar(200, "User-agent: *\nDisallow: /admin", "") == "ok"
    assert "ClaudeBot" in evaluar(200, "User-agent: ClaudeBot\nDisallow: /", "")
    assert evaluar(403, "", "") != "ok" and evaluar(404, "", "") == "ok"
    assert evaluar(200, "", '[{"location": "/", "tdm-reservation": 1}]') != "ok"
