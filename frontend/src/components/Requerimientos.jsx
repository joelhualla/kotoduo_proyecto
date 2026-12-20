import { useEffect, useState } from "react";
import { api } from "../api";

// Materiales que pide la plantilla del trabajo frente a lo consumido y a la bodega: anticipa faltantes.
export default function Requerimientos({ t, refresco }) {
  const [r, setR] = useState(null);
  useEffect(() => {
    if (t.plantilla)
      api(`/trabajos/${t.id}/requerimientos/`)
        .then(setR)
        .catch(() => {});
  }, [t.id, t.plantilla, t.cantidad_total, refresco]);
  if (!t.plantilla) return <p className="vacio">Este trabajo no usa una plantilla, así que no hay materiales calculados.</p>;
  if (!r) return null;
  if (!r.materiales.length) return <p className="vacio">La plantilla «{r.plantilla}» no define materiales.</p>;
  return (
    <>
      {r.faltantes > 0 && (
        <p className="msg error" role="status">
          {r.faltantes} {r.faltantes === 1 ? "material no alcanza" : "materiales no alcanzan"} en bodega para terminar este trabajo. Avisa antes de
          quedarte sin él.
        </p>
      )}
      <table className="req">
        <thead>
          <tr>
            <th>Material</th>
            <th>Necesario</th>
            <th>Usado</th>
            <th>En bodega</th>
          </tr>
        </thead>
        <tbody>
          {r.materiales.map((m) => (
            <tr key={m.material} className={m.alcanza ? "" : "falta"}>
              <td>{m.nombre}</td>
              <td>
                {+m.requerido} {m.unidad}
              </td>
              <td>{+m.consumido}</td>
              <td>
                {+m.disponible} {!m.alcanza && <span className="chip alerta">Faltan {+m.falta}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
