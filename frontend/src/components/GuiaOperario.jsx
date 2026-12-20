import { fmt } from "../lib/fechas.js";

// «Qué hago ahora»: instrucción de la etapa actual, etapa que sigue y fecha estimada de término.
export default function GuiaOperario({ t }) {
  const g = t.guia;
  if (!g && !t.fecha_estimada) return null;
  return (
    <section className="guia" aria-label="Qué hacer ahora">
      {g && (
        <>
          <small>Qué hacer ahora · {g.etapa}</small>
          <p>{g.instruccion || "Sin instrucción definida para esta etapa."}</p>
          {g.siguiente && (
            <p className="siguiente">
              Después: <b>{g.siguiente}</b>
              {g.instruccion_siguiente ? ` — ${g.instruccion_siguiente}` : ""}
            </p>
          )}
        </>
      )}
      {t.fecha_estimada && (
        <p className={"estimada" + (t.en_riesgo ? " riesgo" : "")}>
          Término estimado: <b>{fmt(t.fecha_estimada)}</b>
          {t.en_riesgo && t.fecha_comprometida ? ` · supera la entrega comprometida (${fmt(t.fecha_comprometida)})` : ""}
        </p>
      )}
    </section>
  );
}
