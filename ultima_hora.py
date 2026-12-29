"""Última Hora MASFIN: revisa cada 5 minutos páginas oficiales y medios en español
y publica en MASFIN Trading solo lo de alto impacto (máximo 2 de medios al día).

Oficiales (siempre que salgan): comunicados de la Fed y datos del BLS (IPC, empleo, IPP).
Medios: titulares en español con palabras de alto impacto.
Cada alerta trae cómo van el oro, el Nasdaq y el dólar en ese momento.
"""
import re, html, json, urllib.parse, datetime as dt

OFICIALES = [
    ("https://www.federalreserve.gov/feeds/press_monetary.xml", "fed"),
    ("https://www.bls.gov/feed/bls_latest.rss", "bls"),
]
MEDIOS = [
    "https://es.investing.com/rss/news_14.rss",
    "https://es.investing.com/rss/news_1.rss",
    "https://www.fxstreet.es/rss/news",
]
ALTO = ["última hora", "ultima hora", "urgente", "ataque", "guerra", "invade", "misil", "bombarde",
        "fed sube", "fed recorta", "fed mantiene", "sube las tasas", "recorta las tasas", "baja las tasas",
        "aranceles", "sanciones", "emergencia", "quiebra", "renuncia", "destituye", "colapso", "desplome"]
BLS = {"consumer price index": "📊 <b>SALIÓ EL IPC DE EE. UU.</b> (inflación)",
       "employment situation": "📊 <b>SALIÓ EL EMPLEO DE EE. UU.</b> (NFP)",
       "producer price index": "📊 <b>SALIÓ EL IPP DE EE. UU.</b>",
       "job openings": "📊 <b>SALIÓ EL JOLTS</b> (vacantes de empleo)"}
MAX_MEDIOS_DIA = 2


def items(xml):
    out = []
    for it in re.findall(r"<item\b.*?</item>", xml, flags=re.S | re.I):
        t = re.search(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", it, flags=re.S)
        l = re.search(r"<link>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</link>", it, flags=re.S)
        if t and l:
            out.append((html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip(), l.group(1).strip()))
    return out


def mercado(get):
    def cambio(sym):
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=5m"
            m = json.loads(get(u))["chart"]["result"][0]["meta"]
            p, c = m["regularMarketPrice"], m.get("chartPreviousClose") or m.get("previousClose")
            return p, (p / c - 1) * 100
        except Exception:
            return None
    lin = []
    for emo, nom, sym, fmt in (("🥇", "Oro", "GC=F", "${:,.0f}"), ("📉", "Nasdaq", "NQ=F", "{:,.0f}"), ("💵", "Dólar", "DX-Y.NYB", "{:,.1f}")):
        r = cambio(sym)
        if r:
            p, ch = r
            e = emo if nom != "Nasdaq" else ("📈" if ch >= 0 else "📉")
            pct = f"{ch:+.1f}".replace(".", ",").replace("-", "−")
            precio = fmt.format(p).replace(",", "#").replace(".", ",").replace("#", ".")
            lin.append(f"{e} {nom} <b>{pct}%</b> · {precio}")
    return ("\n\n" + "\n".join(lin)) if lin else ""


def revisar(get, estado, ahora):
    """Devuelve lista de textos a publicar y actualiza estado['uh'] y estado['uh_dia']."""
    orden = list(estado.get("uh", []))
    vistos = set(orden)
    primera = "uh" not in estado          # primer arranque: marcar todo como visto, no publicar
    hoy = ahora.date().isoformat()
    cuenta = estado.get("uh_dia", {}).get(hoy, 0)
    nuevos = []
    for url, tipo in OFICIALES:
        try:
            for t, l in items(get(url))[:10]:
                k = l[:200]
                if k in vistos:
                    continue
                vistos.add(k); orden.append(k)
                if primera:
                    continue
                if tipo == "fed":
                    nuevos.append(("of", f"🏦 <b>COMUNICADO OFICIAL DE LA FED</b>\n{html.escape(t)}\n🔗 <a href=\"{l}\">Leer en la Fed</a>"))
                else:
                    for clave, txt in BLS.items():
                        if clave in t.lower():
                            nuevos.append(("of", f"{txt}\n🔗 <a href=\"{l}\">Ver el dato oficial (BLS)</a>"))
        except Exception as e:
            print("Oficial no respondió:", url, e)
    for url in MEDIOS:
        try:
            for t, l in items(get(url))[:15]:
                k = t.lower()[:80]
                if k in vistos:
                    continue
                vistos.add(k); orden.append(k)
                if primera or not any(a in t.lower() for a in ALTO):
                    continue
                nuevos.append(("me", f"<b>{html.escape(t)}</b>\n🔗 <a href=\"{l}\">Leer más</a>"))
        except Exception as e:
            print("Medio no respondió:", url, e)
    salida = []
    for tipo, cuerpo in nuevos:
        if tipo == "me":
            if cuenta >= MAX_MEDIOS_DIA:
                continue
            cuenta += 1
        salida.append(cuerpo)
    if salida:
        mk = mercado(get)
        salida = [f"🚨 <b>ÚLTIMA HORA</b>\n{c}{mk}\n\n💬 ¿Qué opina? Cuéntenos en el CLUB" for c in salida]
    estado["uh"] = orden[-600:]
    estado["uh_dia"] = {hoy: cuenta}
    return salida
