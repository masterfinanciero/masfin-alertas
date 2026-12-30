"""Contenido diario MASFIN para Telegram (1-2 publicaciones por canal al día).

MASFIN Trading (lun-vie):
  9:05 a. m. Colombia  -> "Lo que mueve el mercado hoy": 2 titulares del día (RSS), con enlace.
  4:05 p. m. Colombia  -> Cápsula de trading (gestión de riesgo, psicología, noticias).
MASFIN Bolsa (lun-sáb):
  10:05 a. m. Colombia -> Idea de bolsa / acertijo (la respuesta sale al día siguiente).
MASFIN Bolsa: además dividendos (lun 8 a. m.), portafolio (mié 12 m.) y valorizaciones + criptos (vie 5 p. m.), ver bolsa_semana.py.
MASFIN Bolsa 6:05 p. m. (lun-vie): estudio académico / estrategia validada / frase.\nCada publicación cierra con los enlaces a YouTube, Facebook e Instagram.
El banco de cápsulas está en contenido.json: se puede ampliar sin tocar el código.
"""
import json, os, re, html, datetime as dt
from zoneinfo import ZoneInfo

CO = ZoneInfo("America/Bogota")
FUENTES = [
    "https://es.investing.com/rss/news_14.rss",     # Investing.com en español · economía
    "https://es.investing.com/rss/news_1.rss",      # Investing.com en español · forex
    "https://www.fxstreet.es/rss/news",              # FXStreet en español
]
CLAVES = ["fed", "powell", "inflaci", "ipc", "empleo", "nómina", "nomina", "tasa", "oro", "nasdaq",
          "s&p", "petróleo", "petroleo", "dólar", "dolar", "bitcoin", "bce", "recesi", "aranc", "bono"]


def banco():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "contenido.json"), encoding="utf-8") as fh:
        return json.load(fh)


def redes(n, b):
    from pie import PIE
    return PIE


def titulares(get):
    vistos, out = set(), []
    for url in FUENTES:
        try:
            xml = get(url)
        except Exception as e:
            print("RSS no respondió:", url, e)
            continue
        for item in re.findall(r"<item>(.*?)</item>", xml, flags=re.S):
            t = re.search(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", item, flags=re.S)
            l = re.search(r"<link>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</link>", item, flags=re.S)
            if not t or not l:
                continue
            titulo = html.unescape(t.group(1)).strip()
            enlace = l.group(1).strip()
            k = titulo.lower()[:60]
            if k in vistos:
                continue
            vistos.add(k)
            if any(c in titulo.lower() for c in CLAVES):
                out.append((titulo, enlace))
        if len(out) >= 2:
            break
    return out[:2]


def mensajes(ahora_utc, get):
    """Devuelve [(canal_env, texto)] para esta hora."""
    b = banco()
    co = ahora_utc.astimezone(CO)
    dia = co.timetuple().tm_yday
    sem = co.weekday()  # 0 = lunes
    out = []
    if co.hour == 9 and sem < 5:
        t = titulares(get)
        if t:
            lineas = "\n".join(f"• <a href=\"{l}\">{html.escape(x)}</a>" for x, l in t)
            out.append(("TELEGRAM_CHAT_TRADING",
                        f"📰 <b>LO QUE MUEVE EL MERCADO HOY</b>\n{lineas}\n💬 ¿A favor o en contra del dólar? Opine en el CLUB"
                        + redes(dia, b)))
    if co.hour == 16 and sem < 5:
        if dia % 3 == 2:   # 1 de cada 3 días: frase de cierre en vez de cápsula
            f = b["frases"][dia % len(b["frases"])]
            out.append(("TELEGRAM_CHAT_TRADING", f"💪 <b>FRASE DEL DÍA</b>\n<i>{f}</i>" + redes(dia, b)))
        else:
            c = b["trading"][dia % len(b["trading"])]
            out.append(("TELEGRAM_CHAT_TRADING", f"🧠 <b>{c['t']}</b>\n{c['x']}" + redes(dia + 1, b)))
    if co.hour == 10 and sem < 6:
        lista = b["bolsa"]
        c = lista[dia % len(lista)]
        txt = f"🌱 <b>{c['t']}</b>\n{c['x']}"
        ayer = lista[(dia - (2 if sem == 0 else 1)) % len(lista)]   # el lunes responde el acertijo del sábado
        if ayer.get("r"):
            txt = f"✅ <b>Respuesta de ayer:</b> {ayer['r']}\n\n" + txt
        out.append(("TELEGRAM_CHAT_BOLSA", txt + redes(dia + 2, b)))
    if co.hour == 18 and sem < 5:   # Bolsa 6 p. m.: estudio académico / estrategia validada / frase
        k = dia % 3
        if k == 0:
            c = b["estudios"][(dia // 3) % len(b["estudios"])]
            out.append(("TELEGRAM_CHAT_BOLSA", f"🎓 <b>ESTUDIO · {c['t']}</b>\n{c['x']}" + redes(dia, b)))
        elif k == 1:
            c = b["estrategias"][(dia // 3) % len(b["estrategias"])]
            out.append(("TELEGRAM_CHAT_BOLSA", f"🧪 <b>ESTRATEGIA VALIDADA MASFIN · {c['t']}</b>\n{c['x']}" + redes(dia, b)))
        else:
            f = b["frases"][(dia + 5) % len(b["frases"])]
            out.append(("TELEGRAM_CHAT_BOLSA", f"💪 <b>FRASE DEL DÍA</b>\n<i>{f}</i>" + redes(dia, b)))
    try:
        import plan_enero
        for chat, m in plan_enero.mensajes(co):
            out.append((chat, m + redes(dia, b)))
    except Exception as e:
        print("Plan de enero no disponible:", e)
    try:
        import recordatorios_atm
        out.extend(recordatorios_atm.mensajes(co))
    except Exception as e:
        print("Recordatorios ATM no disponibles:", e)
    try:
        import bolsa_semana
        for chat, m in bolsa_semana.mensajes(co, get, b):
            out.append((chat, m + redes(dia, b)))
    except Exception as e:
        print("Bolsa semanal no disponible:", e)
    return out
