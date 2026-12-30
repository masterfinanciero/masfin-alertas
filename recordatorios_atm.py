"""Avisos PRIVADOS para Danilo (chat directo con el bot): días que el Arsenal Futuros de NinjaTrader no opera solo
(ADP Sorpresa, ISM Servicios, NFP) -> replicar a mano con ATM si el Arsenal MT5 entra. Y el plan de arranque 2027."""
import datetime as dt

NFP = ["2027-01-08", "2027-02-05", "2027-03-05", "2027-04-02", "2027-05-07", "2027-06-04", "2027-07-02",
       "2027-08-06", "2027-09-03", "2027-10-08", "2027-11-05", "2027-12-03"]
FERIADOS = {"2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
            "2027-09-06", "2027-11-25", "2027-12-24"}


def habil(d):
    return d.weekday() < 5 and d.isoformat() not in FERIADOS


def tercer_habil(anio, mes):
    d, n = dt.date(anio, mes, 1), 0
    while True:
        if habil(d):
            n += 1
            if n == 3:
                return d
        d += dt.timedelta(days=1)


CT = "\n\n<b>Contratos MNQ</b> (riesgo ÷ (puntos del stop × $2)): Lucid examen ($600) <b>{a}</b> · Tradeify Cobradora ($250) <b>{b}</b> · Tradeify Prudente ($200) <b>{c}</b>.\nCon 1 solo contrato: TODO sale en el objetivo 1 (no se parte)."
ADP = ("🔔 <b>HOY ADP SORPRESA</b> (dato 8:15 ET)\n"
       "1) Mire el Arsenal MT5 a las 8:20 ET. <b>Solo si VENDE el Nasdaq</b>, replique en futuros.\n"
       "2) ATM <b>ADP MASFIN</b> en MNQ: Stop <b>240 ticks</b> (60 pts) · Objetivo 1 = la mitad en <b>80 ticks</b> (20 pts) · "
       "Auto Breakeven: al llegar a 80 ticks, stop a la entrada · el resto lo cierra a mano a las <b>10:00 ET</b>."
       + CT.format(a=5, b=2, c=1) + "\nSi el MT5 no entra: hoy no hay ADP.")
ISMS = ("🔔 <b>HOY ISM SERVICIOS</b> (dato 10:00 ET)\n"
        "1) Mire el Arsenal MT5 a las 10:05 ET. <b>Solo si COMPRA el Nasdaq</b> (sorpresa de +1 o más), replique.\n"
        "2) ATM <b>ISM SERV MASFIN</b> en MNQ: Stop <b>320 ticks</b> (80 pts) · Objetivo <b>80 ticks</b> (20 pts), todo junto · "
        "si sigue abierta a las <b>12:05 ET</b>, ciérrela a mano."
        + CT.format(a=3, b=1, c=1) + "\nSi el MT5 no entra: hoy no hay ISM Servicios.")
NFPT = ("🔔 <b>HOY NFP · REBOTE NFP</b> (dato 8:30 ET)\n"
        "1) Mire el Arsenal MT5 a las 9:00 ET. <b>Solo si entra</b> (va en contra del impulso de 8:30 a 9:00), replique.\n"
        "2) El stop cambia cada mes: mire cuántos puntos hay de la entrada al STOP que dibuja el MT5 (llámelos D).\n"
        "3) ATM en MNQ: Stop = <b>D × 4 ticks</b> · Objetivo 1 = la mitad en <b>0,7 × D</b> · Auto Breakeven al tocar el objetivo 1 · "
        "Objetivo 2 = <b>2,5 × D</b> · lo que quede, ciérrelo a las 11:00 ET.\n"
        "<b>Contratos</b> = riesgo ÷ (D × $2), redondeando hacia abajo (Lucid $600 · Cobradora $250 · Prudente $200).\n"
        "Con 1 solo contrato: todo en el objetivo 1. Si el MT5 no entra: hoy no hay NFP.")

PLAN = ("🗓️ <b>PLAN DE ARRANQUE 2027 · SUS 3 CUENTAS DE FONDEO</b>\n"
        "Robot: <b>Arsenal Futuros MASFIN</b> (NinjaTrader). Antes de la cuenta real: compilar (F5) y un día en Sim101.\n"
        "Primer día de mercado: <b>lunes 4 de enero</b>.\n\n"
        "1️⃣ <b>LUCID 50K · EXAMEN</b> (faltan ~$3.000)\n"
        "• Las 2 estrategias (Nasdaq y Oro) con <b>Fase = Examen</b> · riesgo <b>$600</b> · máximo 20 contratos · meta 3000 · tope del día 1200.\n"
        "• Esperado: pasa <b>7 de cada 10</b> veces · típico <b>~26 días hábiles</b> (≈ primera semana de febrero) · 1 de cada 4 tarda más de 36.\n"
        "• Si el examen cae $1.200 desde el inicio: bajar a <b>$400</b> (pasa 8 de 10, ~47 días).\n"
        "• Al pasar: Fase = Fondeada, riesgo $300 → 1.er cobro típico en <b>~30 días hábiles</b> (99% llega).\n\n"
        "2️⃣ <b>TRADEIFY COBRADORA</b> (…674502 · faltan ~$1.180 para el retiro · colchón $1.722)\n"
        "• <b>Fase = Fondeada</b> · riesgo <b>$250</b>.\n"
        "• Esperado: llega al cobro en el 100% de los casos · típico <b>~35 días hábiles</b> (≈ mediados de febrero).\n\n"
        "3️⃣ <b>TRADEIFY PRUDENTE</b> (…209265 · faltan ~$2.050 · colchón solo $850)\n"
        "• <b>Fase = Fondeada</b> · riesgo <b>$200</b> (el colchón es pequeño).\n"
        "• Esperado: cobra 93% · se quema 4% · típico <b>~79 días hábiles</b> (≈ finales de abril). Cuando el colchón pase de $1.700, subir a $250.\n\n"
        "📌 <b>Días manuales con ATM</b> (el robot de Ninja no los opera solo): ese día le llega aquí un aviso a las 7:00 a. m. con el ATM y los contratos. "
        "Enero: ISM Servicios y ADP el <b>miércoles 6</b> · NFP el <b>viernes 8</b>.\n"
        "Regla de oro: si el Arsenal MT5 no entra, usted tampoco.\n\n"
        "<i>Estimado con la data 2021-2026 y la gestión por contratos. Es lo que pasó, no una promesa.</i>")


def mensajes(co):
    """co = hora Colombia. Devuelve [(destino, texto)]."""
    out = []
    d = co.date()
    if d == dt.date(2026, 12, 30) and co.hour == 17:
        out.append(("PRIVADO_DANILO", PLAN))
    if co.hour == 7 and habil(d):
        f = d.isoformat()
        if d == tercer_habil(d.year, d.month):
            out.append(("PRIVADO_DANILO", ISMS))
        for n in NFP:
            nd = dt.date.fromisoformat(n)
            if f == (nd - dt.timedelta(days=2)).isoformat():
                out.append(("PRIVADO_DANILO", ADP))
            if f == n:
                out.append(("PRIVADO_DANILO", NFPT))
    return out
