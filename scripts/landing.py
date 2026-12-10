#!/usr/bin/env python3
"""Genera la landing page de eBird Argentina (enlace de la bio de Instagram).

Fuentes (editables a mano):
  datos/aves-de-la-semana.csv   numero, nombre_cientifico, fecha, instagram, credito, serie
  datos/enlaces.csv             fecha, etiqueta, titulo, descripcion, url, boton, publicacion, hasta, imagen
                                (los links que se mencionan en las publicaciones)
  datos/noticias.csv            fecha, titulo, resumen, url, imagen
                                (posts de la sección de noticias, https://ebird.org/region/AR/posts)
  assets/aves/<código>.jpg      foto de la tarjeta: 480x480, con el código de eBird (ej. suifly1.jpg)
  fuente/plantilla.html         HTML/CSS/JS de la página (el marcador /*__DATOS__*/ se reemplaza)

Salida: index.html en la raíz del repo. GitHub Pages publica la rama main desde la raíz
(index.html + assets/) en https://ebird-arg.github.io/landingpage/

Links: se ordenan por fecha (más nuevo primero). `hasta` (AAAA-MM-DD, opcional) los oculta solos
después de esa fecha. `imagen` es opcional (ej. assets/enlaces/webinar.jpg). `boton` es el texto de
la llamada a la acción (por defecto "Abrir"); `publicacion`, el post de Instagram que lo menciona.

Noticias: se muestran en el orden del archivo; la primera va en grande. `fecha` (AAAA-MM-DD) e
`imagen` (ej. assets/noticias/equipo.jpg, 960x540) son opcionales.

Directorio: solo las especies con enlace en `instagram`, agrupadas por familia en orden taxonómico
de eBird. La taxonomía (locale es_AR) se descarga de la API de eBird y se guarda en .cache/.

Uso:
  python3 scripts/landing.py
  python3 scripts/landing.py --agregar "Suiriri suiriri" --url https://www.instagram.com/ebird.arg/p/XXXX/ \\
      --fecha 2026-12-04 --credito "Autor ML123456 | Autor 2 ML654321"
"""
import argparse
import csv
import difflib
import json
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
AVES = RAIZ / "datos" / "aves-de-la-semana.csv"
ENLACES = RAIZ / "datos" / "enlaces.csv"
NOTICIAS = RAIZ / "datos" / "noticias.csv"
PLANTILLA = RAIZ / "fuente" / "plantilla.html"
SALIDA = RAIZ / "index.html"
CACHE = RAIZ / ".cache" / "taxonomia_es_AR.json"
URL_TAXONOMIA = "https://api.ebird.org/v2/ref/taxonomy/ebird?fmt=json&locale=es_AR&cat=species"
CAMPOS_AVES = ["numero", "nombre_cientifico", "fecha", "instagram", "credito", "serie"]
CAMPOS_NOTICIAS = ["fecha", "titulo", "resumen", "url", "imagen"]
CAMPOS_ENLACES = ["fecha", "etiqueta", "titulo", "descripcion", "url", "boton", "publicacion", "hasta", "imagen"]

FAMILIAS = {
    "Rheidae": "Ñandúes", "Tinamidae": "Inambúes y martinetas", "Anhimidae": "Chajaes",
    "Anatidae": "Patos, gansos y cisnes", "Cracidae": "Pavas de monte y charatas",
    "Columbidae": "Palomas y torcazas", "Cuculidae": "Cuclillos, pirinchos y crespines",
    "Caprimulgidae": "Atajacaminos", "Apodidae": "Vencejos", "Trochilidae": "Picaflores",
    "Rallidae": "Gallinetas, burritos y gallaretas", "Pluvianellidae": "Chorlito ceniciento",
    "Charadriidae": "Chorlos y teros", "Thinocoridae": "Agachonas", "Rostratulidae": "Aguatero",
    "Scolopacidae": "Playeros y becasinas", "Laridae": "Gaviotas, gaviotines y rayadores",
    "Phoenicopteridae": "Flamencos", "Podicipedidae": "Macaes", "Spheniscidae": "Pingüinos",
    "Diomedeidae": "Albatros", "Oceanitidae": "Paíños australes",
    "Procellariidae": "Petreles y pardelas", "Ciconiidae": "Cigüeñas",
    "Phalacrocoracidae": "Cormoranes", "Threskiornithidae": "Cuervillos, bandurrias y espátulas",
    "Ardeidae": "Garzas y mirasoles", "Pelecanidae": "Pelícanos", "Cathartidae": "Jotes y cóndores",
    "Accipitridae": "Águilas, aguiluchos y gavilanes", "Tytonidae": "Lechuza de campanario",
    "Strigidae": "Búhos, lechuzas y caburés", "Trogonidae": "Surucuáes", "Momotidae": "Yeruvás",
    "Alcedinidae": "Martines pescadores", "Picidae": "Carpinteros", "Cariamidae": "Chuñas",
    "Falconidae": "Halcones y caranchos", "Psittacidae": "Loros, cotorras y guacamayos",
    "Thamnophilidae": "Bataráes y hormigueros", "Rhinocryptidae": "Gallitos y churrines",
    "Formicariidae": "Tovacas", "Furnariidae": "Horneros, trepadores y afines",
    "Cotingidae": "Cotingas", "Oxyruncidae": "Picoagudo", "Tyrannidae": "Mosquetas, benteveos y afines",
    "Vireonidae": "Chivíes", "Hirundinidae": "Golondrinas", "Troglodytidae": "Ratonas",
    "Mimidae": "Calandrias", "Turdidae": "Zorzales", "Motacillidae": "Cachirlas",
    "Fringillidae": "Cabecitanegras y tangaráes", "Passerellidae": "Chingolos y afines",
    "Icteridae": "Tordos, varilleros y boyeros", "Parulidae": "Arañeros",
    "Cardinalidae": "Reinamoras y afines", "Thraupidae": "Fruteros, semilleros y afines",
}


def leer_csv(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def taxonomia():
    """Taxonomía de eBird en español de Argentina; se renueva si tiene más de 30 días."""
    if not CACHE.exists() or time.time() - CACHE.stat().st_mtime > 30 * 86400:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL_TAXONOMIA, timeout=60) as r:
            CACHE.write_bytes(r.read())
    return json.loads(CACHE.read_text(encoding="utf-8"))


def buscar(nombre):
    por_sci = {x["sciName"].lower(): x for x in taxonomia()}
    clave = " ".join(re.sub(r"[()]", " ", nombre).split()).lower()
    if clave in por_sci:
        return por_sci[clave], None
    return None, [por_sci[s]["sciName"] for s in difflib.get_close_matches(clave, por_sci, n=3, cutoff=0.8)]


def agregar(sci, url, fecha, credito=""):
    x, sug = buscar(sci)
    if not x:
        sys.exit(f"No encontré '{sci}' en la taxonomía. Parecidos: {sug or 'ninguno'}")
    filas = leer_csv(AVES)
    fila = next((r for r in filas if r["nombre_cientifico"] == x["sciName"]), None)
    if not fila:
        fila = {k: "" for k in CAMPOS_AVES} | {"nombre_cientifico": x["sciName"]}
        filas.append(fila)
    fila["instagram"], fila["fecha"] = url, fecha
    if credito:
        fila["credito"] = credito
    filas.sort(key=lambda r: r["nombre_cientifico"])
    with open(AVES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_AVES)
        w.writeheader()
        w.writerows(filas)
    print(f"OK: {x['comName']} ({x['sciName']}) → {url}")


def construir():
    tax = {x["sciName"]: x for x in taxonomia()}
    aves, avisos, notas = [], [], []
    for r in leer_csv(AVES):
        if not r["instagram"].strip():
            continue
        x = tax.get(r["nombre_cientifico"])
        if not x:
            avisos.append(f"especie no encontrada en la taxonomía: {r['nombre_cientifico']}")
            continue
        fam = x["familySciName"]
        if fam not in FAMILIAS:
            avisos.append(f"falta el nombre en español de la familia {fam}")
        foto = next((f for f in (RAIZ / "assets" / "aves").glob(f"{x['speciesCode']}.*")
                     if f.suffix.lower() in (".jpg", ".jpeg", ".webp", ".png")), None)
        aves.append({
            "c": x["comName"], "s": x["sciName"], "k": x["speciesCode"], "t": x["taxonOrder"],
            "f": fam, "fe": FAMILIAS.get(fam, x["familyComName"]),
            "ig": r["instagram"].strip(), "d": r["fecha"].strip(),
            "img": f"assets/aves/{foto.name}" if foto else "",
            "cr": [c.strip() for c in (r.get("credito") or "").split("|") if c.strip()],
        })
        if foto and not aves[-1]["cr"]:
            notas.append(f"sin crédito de foto: {x['comName']} ({x['sciName']})")
    aves.sort(key=lambda a: a["t"])

    enlaces = []
    for i, r in enumerate(leer_csv(ENLACES), start=2):
        r = {k: (r.get(k) or "").strip() for k in CAMPOS_ENLACES}
        if not (r["titulo"] and r["url"]):
            avisos.append(f"enlaces.csv fila {i}: falta titulo o url")
            continue
        if r["imagen"] and not (RAIZ / r["imagen"]).exists():
            avisos.append(f"enlaces.csv fila {i}: no existe {r['imagen']}")
        enlaces.append(r)
    enlaces.sort(key=lambda r: r["fecha"], reverse=True)

    noticias = []
    for i, r in enumerate(leer_csv(NOTICIAS), start=2):
        r = {k: (r.get(k) or "").strip() for k in CAMPOS_NOTICIAS}
        if not (r["titulo"] and r["url"]):
            avisos.append(f"noticias.csv fila {i}: falta titulo o url")
            continue
        if r["imagen"] and not (RAIZ / r["imagen"]).exists():
            avisos.append(f"noticias.csv fila {i}: no existe {r['imagen']}")
        noticias.append(r)

    datos = {"aves": aves, "enlaces": enlaces, "noticias": noticias, "generado": date.today().isoformat()}
    html = PLANTILLA.read_text(encoding="utf-8")
    if "/*__DATOS__*/" not in html:
        sys.exit("La plantilla no tiene el marcador /*__DATOS__*/")
    js = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*__DATOS__*/", f"const DATOS = {js};")

    SALIDA.write_text(html, encoding="utf-8")

    con_foto = sum(1 for a in aves if a["img"])
    vigentes = sum(1 for e in enlaces if not e["hasta"] or e["hasta"] >= date.today().isoformat())
    print(f"index.html: {len(aves)} especies publicadas ({con_foto} con foto), "
          f"{len(enlaces)} links ({vigentes} vigentes hoy), {len(noticias)} noticias")
    for n in notas:
        print("nota:", n)
    for a in avisos:
        print("AVISO:", a)
    return 1 if avisos else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--agregar", metavar="NOMBRE_CIENTIFICO", help="Agregar o actualizar un #AveDeLaSemana")
    p.add_argument("--url", help="Enlace a la publicación de Instagram")
    p.add_argument("--fecha", help="Fecha de publicación AAAA-MM-DD")
    p.add_argument("--credito", default="", help='Crédito de la portada: "Autor ML123 | Autor 2 ML456"')
    a = p.parse_args()
    if a.agregar:
        if not (a.url and a.fecha):
            p.error("--agregar necesita --url y --fecha")
        agregar(a.agregar, a.url, a.fecha, a.credito)
    sys.exit(construir())


if __name__ == "__main__":
    main()
