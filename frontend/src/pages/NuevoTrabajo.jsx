import { useState } from "react";
import { api } from "../api";
import { parseFecha } from "../lib/fechas.js";
import Select from "../components/Select.jsx";

export default function NuevoTrabajo({ cat, onCreado, yo }) {
  const [f, setF] = useState({
    cliente: "",
    tipo_trabajo: "",
    cantidad_total: "1",
    descripcion: "",
    fecha: "",
    area_actual: "",
    responsable: yo?.rol === "TRABAJADOR" ? String(yo.id) : "", // el trabajador se asigna a sí mismo por defecto
    observaciones: "",
    plantilla: "",
  });
  const [etapas, setEtapas] = useState(cat.estados.map((e) => e.id));
  const [error, setError] = useState("");
  const plantillas = cat.plantillas ?? [];
  const plan = plantillas.find((p) => String(p.id) === String(f.plantilla));
  const elegirPlantilla = (v) => {
    const p = plantillas.find((x) => String(x.id) === v);
    setF((x) => ({ ...x, plantilla: v, tipo_trabajo: p && !x.tipo_trabajo ? p.nombre : x.tipo_trabajo }));
    if (p) setEtapas(cat.estados.filter((e) => p.etapas.some((pe) => pe.estado === e.id)).map((e) => e.id));
  };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const fecha = parseFecha(f.fecha);
  // La persona asignada debe ser del área del trabajo: se filtran las opciones y se mantienen coherentes.
  const delArea = (w, area) => !area || !w.area || String(w.area) === String(area);
  const cambiarArea = (v) =>
    setF((x) => ({
      ...x,
      area_actual: v,
      responsable: cat.trabajadores.some((w) => String(w.id) === String(x.responsable) && delArea(w, v)) ? x.responsable : "",
    }));
  const cambiarResponsable = (v) =>
    setF((x) => ({ ...x, responsable: v, area_actual: x.area_actual || (cat.trabajadores.find((w) => String(w.id) === v)?.area ?? "") }));

  const enviar = async (e) => {
    e.preventDefault();
    if (fecha === null) return setError("La fecha de entrega es obligatoria.");
    if (fecha === undefined) return setError("Fecha no válida. Escribe 20, 20/12 o 20/12/2026.");
    if (etapas.length < 2) return setError("Elige al menos 2 etapas.");
    try {
      const { fecha: _, ...resto } = f;
      onCreado(
        await api("/trabajos/", {
          method: "POST",
          body: {
            ...resto,
            cantidad_total: Number(f.cantidad_total),
            etapas,
            plantilla: f.plantilla ? Number(f.plantilla) : null,
            area_actual: f.area_actual || null,
            responsable: f.responsable ? Number(f.responsable) : null,
            fecha_comprometida: fecha,
          },
        }),
      );
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form className="panel grid" onSubmit={enviar}>
      {plantillas.length > 0 && (
        <label className="ancho">
          Plantilla de proyecto
          <Select valor={f.plantilla} vacio="Sin plantilla (elegir etapas a mano)" opciones={plantillas} onChange={elegirPlantilla} />
          <span className="ayuda">
            {plan
              ? `Trae ${plan.etapas.length} etapas y ${plan.dias_totales} días estimados. Puedes ajustar las etapas abajo.`
              : "Cada tipo de trabajo tiene etapas, materiales y tiempos habituales."}
          </span>
        </label>
      )}
      <label>
        Cliente
        <input value={f.cliente} onChange={set("cliente")} required maxLength={120} />
      </label>
      <label>
        Tipo de trabajo
        <input value={f.tipo_trabajo} onChange={set("tipo_trabajo")} required maxLength={60} placeholder="Bordado, sublimación…" />
      </label>
      <label>
        Cantidad de unidades
        <input type="number" min="1" value={f.cantidad_total} onChange={set("cantidad_total")} required />
      </label>
      <label>
        Fecha de entrega
        <input type="date" value={f.fecha} onChange={set("fecha")} required />
      </label>
      <label className="ancho">
        Descripción
        <textarea value={f.descripcion} onChange={set("descripcion")} rows={2} />
      </label>
      <label>
        Área inicial
        <Select valor={f.area_actual} vacio="Sin asignar" opciones={cat.areas} onChange={cambiarArea} />
      </label>
      <label>
        Asignar a
        <Select
          valor={f.responsable}
          vacio="Sin asignar"
          opciones={cat.trabajadores.filter((w) => delArea(w, f.area_actual))}
          onChange={cambiarResponsable}
        />
        <span className="ayuda">Solo aparecen las personas del área elegida.</span>
      </label>
      <label>
        Observaciones
        <input value={f.observaciones} onChange={set("observaciones")} />
      </label>
      <fieldset className="ancho etapas">
        <legend>Etapas que necesita este trabajo</legend>
        {cat.estados.map((e) => (
          <label key={e.id} className="check">
            <input
              type="checkbox"
              checked={etapas.includes(e.id)}
              onChange={() => setEtapas((x) => (x.includes(e.id) ? x.filter((i) => i !== e.id) : [...x, e.id]))}
            />
            {e.nombre_estado}
          </label>
        ))}
        <span className="ayuda">Desmarca las que no se usan; por ejemplo, Diseño si el cliente trae su diseño listo.</span>
      </fieldset>
      {plan && plan.materiales.length > 0 && (
        <p className="msg aviso ancho" role="status">
          Materiales previstos para {Number(f.cantidad_total) || 0} u.:{" "}
          {plan.materiales.map((m) => `${m.nombre} ${+(m.cantidad_por_unidad * (Number(f.cantidad_total) || 0)).toFixed(2)} ${m.unidad}`).join(" · ")}
        </p>
      )}
      {error && (
        <p className="msg error ancho" role="alert">
          {error}
        </p>
      )}
      <button className="ancho">Guardar trabajo</button>
    </form>
  );
}
