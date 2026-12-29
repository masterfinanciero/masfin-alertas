"""Contenido semanal de bolsa para el tema Alertas Bolsa del CLUB (datos reales de Yahoo Finance).

Lunes 8 a. m. Colombia     -> 💰 Dividendos de la semana (quién paga mejor y pagos estimados de la semana).
Miércoles 12 m. Colombia   -> 📊 Portafolio de la semana (portafolio modelo con su resultado real a 1 año).
Viernes 5 p. m. Colombia   -> 📈 Las que más se valorizaron + cómo van las criptos.
Todo es educativo: rendimientos pasados, no recomendación.
"""
import json, statistics, urllib.parse, datetime as dt

DIV = ["SCHD", "JEPI", "JEPQ", "VYM", "O", "MAIN", "ARCC", "KO", "PEP", "JNJ", "PG", "XOM", "CVX", "VZ",
       "T", "MO", "PFE", "ABBV", "MRK", "IBM", "HD", "MCD", "CSCO", "TXN", "UPS", "BTI", "ENB", "EPD", "CIB", "EC"]
MOV = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "JPM", "V", "MA", "LLY", "UNH", "COST",
       "NFLX", "AMD", "PLTR", "ORCL", "CRM", "ADBE", "INTC", "BAC", "WMT", "XOM", "KO", "DIS", "NKE", "PYPL",
       "UBER", "SHOP", "COIN", "MSTR", "CIB", "EC", "SPY", "QQQ", "GLD"]
CRIPTO = [("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("SOL-USD", "Solana"), ("XRP-USD", "XRP")]
CUENTAS = ('\n\n🏦 Invierta con acciones reales: <a href="https://ibkr.com/referral/nilton962">Interactive Brokers</a> · '
           '<a href="https://geolink.xtb.com/BaXU6">XTB</a> <i>(enlaces de afiliado)</i>')
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def chart(get, sym, rng="1y", div=False):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}"
           f"?range={rng}&interval=1d" + ("&events=div" if div else ""))
    r = json.loads(get(url))["chart"]["result"][0]
    cl = [(dt.datetime.fromtimestamp(t, dt.timezone.utc).date(), c)
          for t, c in zip(r.get("timestamp", []), r["indicators"]["quote"][0]["close"]) if c is not None]
    dv = sorted((dt.datetime.fromtimestamp(int(k), dt.timezone.utc).date(), v["amount"])
                for k, v in (r.get("events", {}).get("dividends", {}) or {}).items())
    return cl, dv


def pct(a, b):
    return (a / b - 1) * 100


def f_pct(x):
    return (f"+{x:.1f}" if x >= 0 else f"{x:.1f}").replace(".", ",") + " %"


def dividendos(get, hoy):
    filas = []
    for s in DIV:
        try:
            cl, dv = chart(get, s, "2y", div=True)
        except Exception as e:
            print("Dividendos sin dato:", s, e)
            continue
        if not cl or len(dv) < 2:
            continue
        precio = cl[-1][1]
        ult12 = [a for d, a in dv if d > hoy - dt.timedelta(days=365)]
        rend = sum(ult12) / precio * 100
        gaps = [(dv[i][0] - dv[i - 1][0]).days for i in range(1, len(dv))]
        paso = statistics.median(gaps[-6:])
        prox = dv[-1][0] + dt.timedelta(days=round(paso))
        filas.append((s, rend, prox, dv[-1][1], paso))
    if not filas:
        return None
    lunes = hoy - dt.timedelta(days=hoy.weekday())
    top = sorted(filas, key=lambda x: -x[1])[:5]
    sem = sorted([f for f in filas if lunes <= f[2] <= lunes + dt.timedelta(days=6)], key=lambda x: -x[1])[:5]
    frec = lambda p: "semanal" if p < 10 else "mensual" if p < 45 else "trimestral" if p < 120 else "semestral"
    t = "💰 <b>DIVIDENDOS DE LA SEMANA</b>\n\n<b>Los que más pagan (rendimiento últimos 12 meses):</b>\n"
    t += "\n".join(f"• <b>{s}</b> · {f_pct(r)[1:]} al año · pago {frec(p)}" for s, r, _, _, p in top)
    if sem:
        t += "\n\n<b>Podrían marcar dividendo esta semana</b> (fecha estimada por su calendario):\n"
        t += "\n".join(f"• <b>{s}</b> · ~{DIAS[d.weekday()]} {d.day} · último pago US${str(round(a, 3)).replace('.', ',')}"
                       for s, r, d, a, _ in sem)
    t += ("\n\n📌 Para cobrarlo hay que tener la acción ANTES de la fecha ex-dividendo. "
          "Un rendimiento muy alto también puede ser señal de riesgo: revise por qué.")
    t += "\n💬 ¿Cuál tiene usted en su portafolio? Cuéntenos en Bolsa · De Cero a Capo"
    return t


def semana(get, hoy):
    filas = []
    for s in MOV:
        try:
            cl, _ = chart(get, s, "1mo")
        except Exception as e:
            print("Sin dato:", s, e)
            continue
        cl = [x for x in cl if x[0] <= hoy]
        if len(cl) < 6:
            continue
        filas.append((s, pct(cl[-1][1], cl[-6][1]), cl[-1][1]))
    if not filas:
        return None
    filas.sort(key=lambda x: -x[1])
    t = "📈 <b>LAS QUE MÁS SE VALORIZARON ESTA SEMANA</b>\n"
    t += "\n".join(f"🟢 <b>{s}</b> {f_pct(p)}" for s, p, _ in filas[:5])
    t += "\n\n<b>Las que más cayeron:</b>\n" + "\n".join(f"🔴 <b>{s}</b> {f_pct(p)}" for s, p, _ in filas[-3:][::-1])
    cr = []
    for sym, nom in CRIPTO:
        try:
            cl, _ = chart(get, sym, "1mo")
            precio = f"{cl[-1][1]:,.0f}".replace(",", ".")
            cr.append(f"• {nom}: US${precio} · semana {f_pct(pct(cl[-1][1], cl[-8][1]))}")
        except Exception as e:
            print("Cripto sin dato:", sym, e)
    if cr:
        t += "\n\n🪙 <b>Criptos</b>\n" + "\n".join(cr)
    t += "\n\n📌 Una semana no hace una tendencia: lo que se valorizó rápido también puede corregir rápido."
    t += "\n💬 ¿Cuál le sorprendió? Opine en el CLUB"
    return t


def portafolio(get, p):
    vals = {}
    for s in p["w"]:
        cl, _ = chart(get, s, "1y")
        vals[s] = pct(cl[-1][1], cl[0][1])
    total = sum(p["w"][s] / 100 * vals[s] for s in p["w"])
    comp = "\n".join(f"• {s} · {w} % · 1 año {f_pct(vals[s])}" for s, w in p["w"].items())
    return (f"📊 <b>PORTAFOLIO DE LA SEMANA · {p['t']}</b>\n{p['x']}\n\n{comp}\n\n"
            f"<b>Resultado del portafolio en el último año: {f_pct(total)}</b>\n"
            "📌 Resultado pasado, sin comisiones ni impuestos. Es material educativo, no una recomendación."
            "\n💬 ¿Lo armaría distinto? Cuéntenos en Bolsa · De Cero a Capo")


def mensajes(co, get, b):
    hoy = co.date(); sem = co.weekday(); out = []
    if co.hour == 8 and sem == 0:
        m = dividendos(get, hoy)
        if m: out.append(("TELEGRAM_CHAT_BOLSA", m + CUENTAS))
    if co.hour == 12 and sem == 2 and b.get("portafolios"):
        p = b["portafolios"][(co.isocalendar()[1]) % len(b["portafolios"])]
        try: out.append(("TELEGRAM_CHAT_BOLSA", portafolio(get, p) + CUENTAS))
        except Exception as e: print("Portafolio sin dato:", e)
    if co.hour == 17 and sem == 4:
        m = semana(get, hoy)
        if m: out.append(("TELEGRAM_CHAT_BOLSA", m + CUENTAS))
    return out
