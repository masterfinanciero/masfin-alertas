"""Alerta de Noticias del Arsenal MASFIN (canal MASFIN Trading).

Lee el calendario económico de la semana (ForexFactory, JSON público) y avisa:
  1. La víspera (corrida de las 7 p. m. Colombia): agenda de las próximas 24 h
     con las noticias donde el Arsenal tiene módulo.
  2. Una hora antes de cada una de esas noticias.

La lista ARSENAL se edita aquí: palabra del título + país -> módulo y activo.
"""
import json, datetime as dt, urllib.request
from zoneinfo import ZoneInfo

CO = ZoneInfo("America/Bogota")
NY = ZoneInfo("America/New_York")
FUENTE = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"

# (país, texto que debe contener el título, módulo del Arsenal, activo, nota)
ARSENAL = [
    ("USD", "Non-Farm Employment Change", "Kairós + Rebote NFP", "Oro y Nasdaq", "Alto impacto: entrada en el segundo 1"),
    ("USD", "ADP Non-Farm", "ADP Sorpresa", "Oro", "Solo si hay sorpresa grande"),
    ("USD", "CPI", "Kairós", "Oro", "IPC: alto impacto"),
    ("USD", "PPI", "Kairós", "Oro", ""),
    ("USD", "Retail Sales", "Venta Ventas Minoristas + Kairós", "Nasdaq y oro", ""),
    ("USD", "Unemployment Claims", "Kairós", "Oro", ""),
    ("USD", "Advance GDP", "Kairós", "Oro", ""),
    ("USD", "Federal Funds Rate", "FOMC PRE", "Oro y Nasdaq", "Decisión de la Fed"),
    ("USD", "Flash Manufacturing PMI", "PMI en contra", "Oro", "9:45 NY: se opera EN CONTRA del dato"),
    ("USD", "Flash Services PMI", "PMI en contra", "Oro", "9:45 NY: se opera EN CONTRA del dato"),
    ("CNY", "Industrial Production", "IPI China", "Oro", ""),
    ("EUR", "Main Refinancing Rate", "Quiebre de Asia BCE", "EUR/USD", "Solo con el BCE en ciclo de subidas"),
]


def calendario(get):
    return json.loads(get(FUENTE))


def del_arsenal(eventos):
    out = []
    for e in eventos:
        for pais, clave, modulo, activo, nota in ARSENAL:
            if e.get("country") == pais and clave.lower() in e.get("title", "").lower():
                try:
                    t = dt.datetime.fromisoformat(e["date"])
                except (KeyError, ValueError):
                    continue
                out.append({**e, "t": t, "modulo": modulo, "activo": activo, "nota": nota})
                break
    # varias noticias del mismo módulo a la misma hora (CPI y Core CPI) -> una sola línea
    unico = {}
    for e in sorted(out, key=lambda x: x["t"]):
        unico.setdefault((e["t"], e["modulo"]), e)
    return list(unico.values())


DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def hora(t):
    h = t.strftime("%I:%M").lstrip("0")
    return f"{h} {'a. m.' if t.hour < 12 else 'p. m.'}"


def linea(e):
    c = e["t"].astimezone(CO)
    hc = f"{DIAS[c.weekday()]} {c.day} {MESES[c.month-1]} · {hora(c)} Colombia"
    hn = hora(e["t"].astimezone(NY)) + " NY"
    prev = f" · previsión {e['forecast']} (anterior {e['previous']})" if e.get("forecast") else ""
    nota = f"\n   ↳ {e['nota']}" if e["nota"] else ""
    return (f"🕐 <b>{hc}</b> ({hn}) · {e['country']} {e['title']}{prev}\n"
            f"   🤖 {e['modulo']} → {e['activo']}{nota}")


def mensajes(eventos, ahora, vispera):
    ev = del_arsenal(eventos)
    msgs = []
    if vispera:
        prox = [e for e in ev if dt.timedelta(0) < e["t"] - ahora <= dt.timedelta(hours=24)]
        if prox:
            msgs.append("📰 <b>MASFIN TRADING · NOTICIAS DEL ARSENAL (próximas 24 h)</b>\n\n"
                        + "\n\n".join(linea(e) for e in prox)
                        + "\n\n✅ Deje el PC o VPS encendido con el Arsenal activo y revise su riesgo.")
    pronto = [e for e in ev if 40 <= (e["t"] - ahora).total_seconds() / 60 < 100]
    if pronto:
        msgs.append("⏰ <b>NOTICIA DEL ARSENAL EN 1 HORA</b>\n\n" + "\n\n".join(linea(e) for e in pronto)
                    + "\n\n✅ Arsenal encendido, MT5 conectado y sin operaciones abiertas que estorben.")
    return msgs
