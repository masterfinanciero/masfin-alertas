"""Alerta Granero MASFIN — corre gratis en GitHub Actions una vez al día.
Calcula las reglas del Granero y, si hay algo que hacer, manda el mensaje
al canal de Telegram de MASFIN. También actualiza la página docs/index.html.

Reglas (validadas con data 2015-2026 en el laboratorio MASFIN):
  1. Tendencia Bitcoin 50 (versión inversor): 2 cierres diarios seguidos por
     encima de la media de 50 días -> ENTRAR (IBIT / BTCUSD). 2 cierres seguidos
     por debajo -> SALIR (SGOV / efectivo).
  2. Invierno Bitcoin: bala 2 cuando la caída desde el pico llega a -70%;
     bala 3 en el primer cierre mensual por encima de la media de 10 meses,
     con 12+ meses desde el pico.
  3. Oro de Recortes: primer recorte de la Fed tras 12+ meses sin recortes.
  4. Siembra: el día 1 de cada mes, recordatorio de la compra mensual de oro.
  5. Domingo: semáforo de la semana (para que el alumno sepa que el sistema vive).

Variables de entorno (se ponen en GitHub -> Settings -> Secrets):
  TELEGRAM_TOKEN          token del bot MASFIN Alertas (@MasfinAlertas_bot)
  TELEGRAM_CHAT_BOLSA     id del canal MASFIN Bolsa    (-1005679042673)
  TELEGRAM_CHAT_TRADING   id del canal MASFIN Trading  (-1005749694976)
Corre cada hora: el Granero solo en la corrida de las 0 h UTC (7 p. m. Colombia);
las noticias del Arsenal en todas (víspera a las 7 p. m. y aviso 1 hora antes).
Uso local de prueba: python alerta.py --dry   (no envía nada, imprime)
"""
import csv, io, json, os, sys, datetime as dt, urllib.request, urllib.parse

DRY = "--dry" in sys.argv
UA = {"User-Agent": "Mozilla/5.0 (GraneroMASFIN)"}


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def yahoo(symbol, rng="5y"):
    """Cierres diarios [(fecha, cierre)] sin la vela de hoy (incompleta)."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(symbol)}?range={rng}&interval=1d")
    r = json.loads(get(url))["chart"]["result"][0]
    out = []
    for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
        if c is None:
            continue
        d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
        if out and out[-1][0] == d:
            out[-1] = (d, c)
        else:
            out.append((d, c))
    hoy = dt.datetime.now(dt.timezone.utc).date()
    return [x for x in out if x[0] < hoy]


def fred(series):
    """Serie diaria de FRED [(fecha, valor)] (sin clave)."""
    txt = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}")
    out = []
    for row in csv.reader(io.StringIO(txt)):
        try:
            out.append((dt.date.fromisoformat(row[0]), float(row[1])))
        except (ValueError, IndexError):
            continue
    return out


def sma(vals, n, i):
    return sum(vals[i - n + 1:i + 1]) / n if i >= n - 1 else None


# ---------- Regla 1: Tendencia Bitcoin 50, 2 cierres seguidos ----------
def tendencia(btc):
    closes = [c for _, c in btc]
    estado, racha, hist = 0, 0, []
    for i, c in enumerate(closes):
        m = sma(closes, 50, i)
        if m is None:
            hist.append(estado)
            continue
        quiere = 1 if c > m else 0
        racha = racha + 1 if quiere != estado else 0
        if racha >= 2:
            estado, racha = quiere, 0
        hist.append(estado)
    i = len(closes) - 1
    return {"estado": hist[-1], "cambio": hist[-1] != hist[-2],
            "precio": closes[i], "media": sma(closes, 50, i), "fecha": btc[-1][0]}


# ---------- Regla 2: Invierno Bitcoin ----------
def invierno(btc):
    pico_i = max(range(len(btc)), key=lambda k: btc[k][1])
    pico_f, pico = btc[pico_i]
    f, c = btc[-1]
    caida = c / pico - 1
    caida_ayer = btc[-2][1] / pico - 1
    meses = (f.year - pico_f.year) * 12 + f.month - pico_f.month
    # cierres mensuales (último cierre de cada mes ya terminado)
    mens = {}
    for d, v in btc:
        mens[(d.year, d.month)] = (d, v)
    claves = sorted(mens)
    ult_mes_cerrado = claves[-1] if f.month != (f + dt.timedelta(days=1)).month else claves[-2]
    vals = [mens[k][1] for k in claves if k <= ult_mes_cerrado]
    bala3 = False
    if len(vals) >= 11 and meses >= 12:
        m10 = sum(vals[-10:]) / 10
        m10_prev = sum(vals[-11:-1]) / 10
        cerro_hoy = f.month != (f + dt.timedelta(days=1)).month  # hoy fue fin de mes
        bala3 = cerro_hoy and vals[-1] > m10 and vals[-2] <= m10_prev
    return {"pico": pico, "pico_f": pico_f, "caida": caida, "meses": meses,
            "bala2": caida <= -0.70 and caida_ayer > -0.70, "bala3": bala3,
            "nivel70": pico * 0.30}


# ---------- Regla 3: Oro de Recortes ----------
def recorte_fed(tasa):
    """True si el último cambio de la tasa objetivo (límite superior) fue un
    recorte en los últimos 3 días y no hubo otro recorte en los 12 meses previos."""
    cambios = [(tasa[i][0], tasa[i][1] - tasa[i - 1][1])
               for i in range(1, len(tasa)) if tasa[i][1] != tasa[i - 1][1]]
    if not cambios:
        return False, None
    f, delta = cambios[-1]
    hoy = dt.datetime.now(dt.timezone.utc).date()
    if delta >= 0 or (hoy - f).days > 3:
        return False, tasa[-1][1]
    previos = [x for x in cambios[:-1] if x[1] < 0 and (f - x[0]).days <= 365]
    return len(previos) == 0, tasa[-1][1]


def usd(x):
    return f"${x:,.0f}".replace(",", ".")


def enviar(chat_env, texto):
    if DRY or not os.environ.get("TELEGRAM_TOKEN") or not os.environ.get(chat_env):
        print(f"---- MENSAJE ({chat_env}) ----\n" + texto)
        return
    data = urllib.parse.urlencode({
        "chat_id": os.environ[chat_env], "text": texto,
        "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
        data=data, timeout=30).read()


def main():
    ahora = dt.datetime.now(dt.timezone.utc)
    diaria = ahora.hour == 0 or "--diaria" in sys.argv
    try:
        import noticias
        for m in noticias.mensajes(noticias.calendario(get), ahora, vispera=diaria):
            enviar("TELEGRAM_CHAT_TRADING", m + "\n\n<i>Herramienta educativa MASFIN; no es recomendación personal.</i>")
    except Exception as e:
        print("Calendario no disponible:", e)
    if "--diaria" in sys.argv:  # corrida manual desde "Run workflow": prueba de conexión
        for chat in ("TELEGRAM_CHAT_BOLSA", "TELEGRAM_CHAT_TRADING"):
            enviar(chat, "✅ <b>Alertas MASFIN conectadas.</b> Desde hoy los avisos llegan solos a este canal.")
    if diaria:
        granero()
    else:
        print("Corrida horaria: solo noticias")


def granero():
    hoy = dt.datetime.now(dt.timezone.utc).date()
    btc = yahoo("BTC-USD", "10y")
    oro = yahoo("GC=F", "2y")
    T, W = tendencia(btc), invierno(btc)
    try:
        primer_recorte, tasa = recorte_fed(fred("DFEDTARU"))
    except Exception as e:  # FRED caído: no frena las demás alertas
        primer_recorte, tasa = False, None
        print("FRED no respondió:", e)

    msgs = []
    pie = ("\n\n<i>Herramienta educativa MASFIN. Reglas públicas y probadas con "
           "datos históricos; no es una recomendación personal. Resultados "
           "pasados no garantizan resultados futuros.</i>")

    if T["cambio"]:
        if T["estado"] == 1:
            msgs.append(
                "🟢 <b>GRANERO MASFIN · ENTRAR A BITCOIN</b>\n\n"
                f"Bitcoin cerró 2 días seguidos por encima de su media de 50 días "
                f"({usd(T['precio'])} vs {usd(T['media'])}).\n\n"
                "<b>Qué hacer hoy:</b>\n"
                "• Interactive Brokers: venda su <b>SGOV</b> de la bolsa Tendencia y compre <b>IBIT</b> con el 100%.\n"
                "• Exness (poca plata): compre <b>BTCUSD</b>, 0,01 lote por cada "
                f"{usd(T['precio'] * 0.01)} de su bolsa Tendencia. Sin apalancamiento extra.\n"
                "• Bala de Invierno y Siembra: no se tocan.")
        else:
            msgs.append(
                "🔴 <b>GRANERO MASFIN · SALIR DE BITCOIN</b>\n\n"
                f"Bitcoin cerró 2 días seguidos por debajo de su media de 50 días "
                f"({usd(T['precio'])} vs {usd(T['media'])}).\n\n"
                "<b>Qué hacer hoy:</b>\n"
                "• Interactive Brokers: venda el <b>IBIT</b> de la bolsa Tendencia y compre <b>SGOV</b> con el 100%.\n"
                "• Exness: cierre su <b>BTCUSD</b> de la bolsa Tendencia.\n"
                "• Bala de Invierno y Siembra: NO se venden (son de largo plazo).")
    if W["bala2"]:
        msgs.append(
            "❄️ <b>GRANERO MASFIN · BALA DE INVIERNO 2 de 3</b>\n\n"
            f"Bitcoin cayó 70% desde su pico ({usd(W['pico'])}). Hoy: {usd(T['precio'])}.\n"
            "<b>Qué hacer:</b> compre IBIT (o BTCUSD) con el segundo tercio de su Bala de Invierno "
            "y déjelo quieto 24 meses.")
    if W["bala3"]:
        msgs.append(
            "❄️ <b>GRANERO MASFIN · BALA DE INVIERNO 3 de 3</b>\n\n"
            "Bitcoin cerró el mes por encima de su media de 10 meses: el invierno terminó.\n"
            "<b>Qué hacer:</b> compre IBIT (o BTCUSD) con el último tercio de su Bala de Invierno "
            "y déjelo quieto 24 meses.")
    if primer_recorte:
        msgs.append(
            "🥇 <b>GRANERO MASFIN · ORO DE RECORTES</b>\n\n"
            f"La Fed hizo el PRIMER recorte de tasas del ciclo (techo nuevo {tasa:.2f}%).\n"
            "<b>Qué hacer:</b> compre la Bala de Oro (GLD en Interactive Brokers, o XAUUSD en Exness "
            "si su cuenta lo aguanta sin apalancamiento) y déjela 24 meses.")
    if hoy.day == 1:
        estado = "DENTRO (IBIT)" if T["estado"] else "FUERA (SGOV)"
        msgs.append(
            "🌾 <b>GRANERO MASFIN · SIEMBRA DEL MES</b>\n\n"
            "Hoy toca la siembra mensual:\n"
            "• Oro: compre GLD con su cuota del mes (o súmela a XAUUSD si su cuenta lo aguanta).\n"
            "• Nasdaq: compre QQQ con su cuota del mes.\n"
            f"• Bitcoin de la siembra: hoy la Tendencia está <b>{estado}</b>; si está FUERA, la cuota va a SGOV.\n"
            f"\nBitcoin {usd(T['precio'])} · media 50 {usd(T['media'])} · "
            f"caída desde el pico {W['caida']*100:.0f}% · mes {W['meses']} del ciclo.")
    elif hoy.weekday() == 6 and not msgs:
        estado = "🟢 DENTRO" if T["estado"] else "🔴 FUERA"
        msgs.append(
            "📊 <b>Semáforo Granero de la semana</b>\n\n"
            f"Tendencia Bitcoin 50: {estado}\n"
            f"Bitcoin {usd(T['precio'])} · media 50 {usd(T['media'])}\n"
            f"Invierno: mes {W['meses']} desde el pico, caída {W['caida']*100:.0f}% "
            f"(bala 2 en {usd(W['nivel70'])})\n"
            f"Oro {usd(oro[-1][1])}\n\nSin órdenes esta semana. Nada que hacer. 🧘")

    for m in msgs:
        enviar("TELEGRAM_CHAT_BOLSA", m + pie)
    if not msgs:
        print("Sin cambios", hoy)

    pagina(T, W, oro, tasa, hoy)


def pagina(T, W, oro, tasa, hoy):
    dentro = T["estado"] == 1
    color, txt = ("#16a34a", "DENTRO · IBIT") if dentro else ("#dc2626", "FUERA · SGOV")
    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Semáforo Granero MASFIN</title>
<style>body{{margin:0;font-family:system-ui,sans-serif;background:#0b0f14;color:#e8edf2}}
main{{max-width:560px;margin:auto;padding:24px 16px}}h1{{font-size:22px;margin:0 0 4px}}
.s{{color:#94a3b8;font-size:14px}}.card{{background:#121923;border-radius:14px;padding:18px;margin:14px 0}}
.big{{font-size:30px;font-weight:800;color:{color}}}td{{padding:4px 0}}td:last-child{{text-align:right;font-weight:600}}
table{{width:100%}}</style></head><body><main>
<h1>🌾 Semáforo Granero MASFIN</h1><div class="s">Actualizado {hoy.isoformat()} (cierre diario)</div>
<div class="card"><div class="s">Tendencia Bitcoin 50</div><div class="big">{txt}</div>
<table><tr><td>Bitcoin</td><td>{usd(T['precio'])}</td></tr><tr><td>Media 50 días</td><td>{usd(T['media'])}</td></tr></table></div>
<div class="card"><div class="s">Invierno Bitcoin</div><table>
<tr><td>Pico del ciclo</td><td>{usd(W['pico'])} ({W['pico_f'].isoformat()})</td></tr>
<tr><td>Caída desde el pico</td><td>{W['caida']*100:.0f}%</td></tr>
<tr><td>Meses desde el pico</td><td>{W['meses']}</td></tr>
<tr><td>Bala 2 se activa en</td><td>{usd(W['nivel70'])}</td></tr></table></div>
<div class="card"><div class="s">Oro</div><table><tr><td>Oro (futuro)</td><td>{usd(oro[-1][1])}</td></tr>
<tr><td>Tasa Fed (techo)</td><td>{'' if tasa is None else f'{tasa:.2f}%'}</td></tr></table></div>
<p class="s">Herramienta educativa MASFIN. Reglas públicas probadas con datos históricos;
no es una recomendación personal. Resultados pasados no garantizan resultados futuros.</p>
</main></body></html>"""
    os.makedirs("docs", exist_ok=True)
    with open("docs/index.html", "w", encoding="utf-8") as fh:
        fh.write(html)


if __name__ == "__main__":
    main()
