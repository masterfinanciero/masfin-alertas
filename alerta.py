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
UA = {"User-Agent": "Mozilla/5.0 (GraneroMASFIN; masfin-alertas@users.noreply.github.com)"}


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


# Todo se publica en MASFIN CLUB (un solo espacio), en sus temas de alertas cerrados.
CLUB = "-1006060126860"
DESTINO = {"TELEGRAM_CHAT_TRADING": (CLUB, 28),   # tema 📰 Alertas Trading
           "TELEGRAM_CHAT_BOLSA": (CLUB, 29)}     # tema 🏦 Alertas Bolsa
DESTINO["PRIVADO_DANILO"] = ("639393892", None)   # chat privado de Danilo con @MasfinAlertas_bot


def enviar(chat_env, texto):
    chat, tema = DESTINO.get(chat_env, (os.environ.get(chat_env), None))
    if DRY or not os.environ.get("TELEGRAM_TOKEN") or not chat:
        print(f"---- MENSAJE ({chat_env} -> tema {tema}) ----\n" + texto)
        return
    campos = {"chat_id": chat, "text": texto, "parse_mode": "HTML", "disable_web_page_preview": "true"}
    if tema:
        campos["message_thread_id"] = str(tema)
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
        data=urllib.parse.urlencode(campos).encode(), timeout=30).read()


def cargar_estado():
    try:
        with open("docs/estado.json", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def guardar_estado(e):
    os.makedirs("docs", exist_ok=True)
    with open("docs/estado.json", "w", encoding="utf-8") as fh:
        json.dump(e, fh, ensure_ascii=False)


def main():
    """Corre cada 5 minutos. Última Hora en todas; lo horario solo en la primera corrida de cada hora."""
    from pie import PIE
    ahora = dt.datetime.now(dt.timezone.utc)
    manual = "--diaria" in sys.argv
    estado = cargar_estado()
    try:
        import ultima_hora
        for m in ultima_hora.revisar(get, estado, ahora):
            enviar("TELEGRAM_CHAT_TRADING", m + PIE)
    except Exception as e:
        print("Última hora no disponible:", e)
    marca = ahora.strftime("%Y-%m-%dT%H")
    nueva_hora = estado.get("hora") != marca
    if nueva_hora or manual:
        estado["hora"] = marca
        diaria = ahora.hour == 0 or manual
        try:
            import noticias
            for m in noticias.mensajes(noticias.calendario(get), ahora, vispera=diaria):
                enviar("TELEGRAM_CHAT_TRADING", m + PIE)
        except Exception as e:
            print("Calendario no disponible:", e)
        if not manual:
            try:
                import contenido
                for chat, m in contenido.mensajes(ahora, get):
                    enviar(chat, m)
            except Exception as e:
                print("Contenido no disponible:", e)
        if manual:  # botón "Run workflow" en modo prueba: confirma que el bot publica en los temas
            for chat in ("TELEGRAM_CHAT_TRADING", "TELEGRAM_CHAT_BOLSA"):
                enviar(chat, "✅ <b>Alertas MASFIN conectadas al CLUB.</b> Desde hoy los avisos llegan solos a este tema.")
        if diaria:
            granero()
    else:
        print("Corrida de 5 minutos: solo Última Hora")
    guardar_estado(estado)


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
    from pie import PIE as pie

    if T["cambio"]:
        if T["estado"] == 1:
            msgs.append("🟢 <b>ENTRAR A BITCOIN</b>\n"
                        "Vender SGOV → comprar <b>IBIT</b>\n"
                        f"💵 Exness: BTCUSD 0,01 lote por cada {usd(T['precio'] * 0.01)}\n"
                        "🔒 Bala y Siembra: no se tocan")
        else:
            msgs.append("🔴 <b>SALIR DE BITCOIN</b>\n"
                        "Vender IBIT → comprar <b>SGOV</b>\n"
                        "💵 Exness: cerrar BTCUSD\n"
                        "🔒 Bala y Siembra: no se tocan")
    if W["bala2"]:
        msgs.append("❄️ <b>BALA DE INVIERNO 2/3</b>\nBitcoin −70% desde el pico\nComprar <b>IBIT</b> · dejarlo 24 meses")
    if W["bala3"]:
        msgs.append("❄️ <b>BALA DE INVIERNO 3/3</b>\nTerminó el invierno\nComprar <b>IBIT</b> · dejarlo 24 meses")
    if primer_recorte:
        msgs.append("🥇 <b>ORO DE RECORTES</b>\nPrimer recorte de la Fed\nComprar <b>GLD</b> · dejarlo 24 meses")
    if hoy.day == 1:
        estado = "🟢 DENTRO" if T["estado"] else "🔴 FUERA → su cuota va a SGOV"
        msgs.append(f"🌾 <b>SIEMBRA DEL MES</b>\nComprar <b>GLD</b> + <b>QQQ</b> con su cuota\nBitcoin: {estado}")
    elif hoy.weekday() == 6 and not msgs:
        estado = "🟢 DENTRO" if T["estado"] else "🔴 FUERA"
        msgs.append(f"📊 <b>SEMÁFORO DE LA SEMANA</b>\nBitcoin: {estado}\n❄️ Invierno: mes {W['meses']} · {W['caida']*100:.0f}%\n🧘 Nada que hacer")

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
