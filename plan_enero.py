"""Plan de arranque de enero 2027 (MASFIN CLUB · Trading). Un mensaje cada domingo a las 6 p. m. (hora Colombia)."""
import datetime as dt

PLAN = {
 dt.date(2027, 1, 3): ("🚀 <b>ARRANQUE 2027 · SEMANA 1 (4 al 8 de enero)</b>\n"
  "Masters, así arrancamos el año en MASFIN: primero proteger, después crecer.\n\n"
  "🛡️ <b>Arranque Seguro</b>: estas dos semanas solo operamos las estrategias de noticias de <b>84% de acierto o más</b> "
  "(IPP, ISM Dólar Guía, Chicago Fed, PIB Reino Unido, BoJ, ADP Sorpresa, ISM Servicios; el NFP solo con sorpresa grande).\n"
  "📈 <b>ORB del Nasdaq</b>:\n"
  "• Cuentas de fondeo de futuros → <b>ORB Acierto 9:30</b> + Rebote Soporte (sin agregados).\n"
  "• Cuentas CFD y cuenta real → ORB Rápido Pirámide + Rebote Soporte, con el riesgo de su perfil.\n"
  "⛔ El <b>ORB Rápido Acierto</b> NO se prende en enero: sigue en demo, en observación.\n\n"
  "📌 ¿Por qué? En los últimos 6 eneros, el ORB Acierto 9:30 cerró en verde 5 veces. Y 2027 es año preelectoral: no se sube el riesgo.\n"
  "💬 Cuéntenos en el CLUB qué cuenta va a operar este mes."),
 dt.date(2027, 1, 10): ("🛡️ <b>ARRANQUE 2027 · SEMANA 2 (11 al 15 de enero)</b>\n"
  "Seguimos en <b>Arranque Seguro</b>: solo noticias de 84% de acierto o más.\n\n"
  "✅ Misma configuración de la semana 1: fondeo de futuros con ORB Acierto 9:30, CFD y real con ORB Rápido Pirámide, Rebote Soporte en todas.\n"
  "📏 Regla de la semana: si un día pierde lo que arriesga en una operación, ese día no opera más.\n"
  "🧠 La primera meta del año no es ganar mucho: es no quemar la cuenta en enero.\n"
  "💬 ¿Cómo le fue en la semana 1? Comparta su resultado (verde o rojo) en el CLUB."),
 dt.date(2027, 1, 17): ("🔓 <b>ARRANQUE 2027 · SEMANA 3 (19 al 22 de enero)</b>\n"
  "⚠️ Lunes 18: festivo en EE. UU. (Martin Luther King). Mercado de acciones cerrado: no hay ORB.\n\n"
  "Si sus dos primeras semanas NO dejaron la cuenta en rojo → desde el martes 19 se prenden <b>todas</b> las estrategias de noticias del Arsenal.\n"
  "Si quedó en rojo → siga en Arranque Seguro una semana más. Sin afán.\n\n"
  "📈 Los ORB siguen igual. El ORB Rápido Acierto sigue apagado (solo demo).\n"
  "💬 ¿Ya está en verde en enero? Cuéntenos en el CLUB."),
 dt.date(2027, 1, 24): ("📊 <b>ARRANQUE 2027 · SEMANA 4 (25 al 29 de enero)</b>\n"
  "Última semana del mes con todo prendido (si cumplió la regla de la semana 3).\n\n"
  "📅 Revise en el CLUB las alertas de noticias de la semana: es semana de mucho dato en EE. UU.\n"
  "🧪 Al cierre del mes revisamos con data cómo le fue al ORB Rápido Acierto en demo. Solo si cumple lo que dice el histórico, se considera para cuenta real y a media bala.\n"
  "📣 El próximo domingo: resultados reales de enero, con las pérdidas incluidas."),
}

FONDEO = ("🏦 <b>CÓMO OPERAR LAS CUENTAS DE FONDEO EN ENERO</b>\n"
  "Exámenes y fondeadas · futuros y CFD. La regla madre: en el examen se busca <b>llegar</b>; en la fondeada se <b>protege el colchón y se cobra</b>.\n\n"
  "📘 <b>FUTUROS (Lucid, Tradeify…)</b>\n"
  "• <b>Examen</b>: ORB Acierto 9:30 + ORB Rebote Soporte + noticias del Arranque Seguro. Riesgo por operación ≈ 30% de la pérdida máxima (en una 50K con colchón de 2.000, unos 600).\n"
  "• <b>Fondeada</b>: las mismas estrategias, con riesgo ≈ 15% del colchón. Meta: sumar los días ganadores que pide la firma para cobrar.\n"
  "• <b>ORB Acierto 9:30</b>: caja de 9:30 a 9:45 NY (de 52 a 125 puntos) → entra en la ruptura → stop al otro lado de la caja → asegura la mitad en +40 puntos y pasa el stop a la entrada → el resto busca 2,5 cajas.\n\n"
  "📗 <b>CFD (FTMO, FundedNext…)</b>\n"
  "• <b>Examen</b>: ORB Rápido Pirámide + ORB Rebote Soporte + noticias del Arranque Seguro. Riesgo ≈ 0,5% de la cuenta por operación.\n"
  "• <b>Fondeada</b>: lo mismo con 0,15% a 0,2% de la cuenta.\n\n"
  "⛔ <b>Nunca en fondeo</b>: el ORB Rápido Acierto (va a doble tamaño). En nuestra simulación de futuros quema 7 de cada 10 exámenes.\n"
  "📏 En todas: si un día pierde lo que arriesga en una operación, ese día no opera más. Y lea las reglas de su firma (noticias, consistencia, mejor día) antes de prender nada.\n"
  "💬 ¿Qué firma y qué fase tiene? Cuéntenos en el CLUB y lo orientamos.")


def mensajes(co):
    """co = hora Colombia. Devuelve [(canal, texto)]."""
    if co.weekday() == 6 and co.hour == 18 and co.date() in PLAN:
        out = [("TELEGRAM_CHAT_TRADING", PLAN[co.date()])]
        if co.date() == dt.date(2027, 1, 3):
            out.append(("TELEGRAM_CHAT_TRADING", FONDEO))
        return out
    return []
