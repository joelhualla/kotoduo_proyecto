import { plazo } from "../lib/fechas.js";

export default function Plazo({ t }) {
  const p = plazo(t);
  return (
    <>
      {p && <span className={"chip plazo " + p.clase}>{p.texto}</span>}
      {t.en_riesgo && !t.completado && !t.anulado && (
        <span className="chip plazo aviso" title="Según los tiempos de la plantilla, no alcanza a la fecha de entrega">
          En riesgo
        </span>
      )}
    </>
  );
}
