import { useEffect, useState } from "react";
import { api } from "../api";

const vacia = (estados) => ({
  id: null,
  nombre: "",
  descripcion: "",
  activo: true,
  etapas: estados.map((e) => ({ estado: e.id, usa: true, dias_estimados: 0, instruccion: "" })),
  materiales: [],
});

// Administración de plantillas: etapas habituales (con instrucción y días) y materiales por unidad.
export default function Plantillas({ cat, recargar }) {
  const [lista, setLista] = useState([]);
  const [mats, setMats] = useState([]);
  const [ed, setEd] = useState(null);
  const [error, setError] = useState("");
  const cargar = () =>
    api("/plantillas/?todas=1")
      .then(setLista)
      .catch((e) => setError(e.message));
  useEffect(() => {
    cargar();
    api("/materiales/")
      .then(setMats)
      .catch(() => {});
  }, []);

  const abrir = (p) =>
    setEd(
      p
        ? {
            ...p,
            etapas: cat.estados.map((e) => {
              const x = p.etapas.find((y) => y.estado === e.id);
              return { estado: e.id, usa: !!x, dias_estimados: x?.dias_estimados ?? 0, instruccion: x?.instruccion ?? "" };
            }),
          }
        : vacia(cat.estados),
    );
  const guardar = async (e) => {
    e.preventDefault();
    const cuerpo = {
      nombre: ed.nombre,
      descripcion: ed.descripcion,
      activo: ed.activo,
      etapas: ed.etapas.filter((x) => x.usa).map(({ usa: _, ...x }) => ({ ...x, dias_estimados: Number(x.dias_estimados) || 0 })),
      materiales: ed.materiales.filter((m) => m.material).map((m) => ({ material: Number(m.material), cantidad_por_unidad: m.cantidad_por_unidad })),
    };
    try {
      await api(ed.id ? `/plantillas/${ed.id}/` : "/plantillas/", { method: ed.id ? "PATCH" : "POST", body: cuerpo });
      setEd(null);
      setError("");
      cargar();
      recargar();
    } catch (err) {
      setError(err.message);
    }
  };
  const eliminar = async (p) => {
    if (!window.confirm(`¿Eliminar la plantilla «${p.nombre}»? Los trabajos ya registrados conservan sus etapas.`)) return;
    try {
      await api(`/plantillas/${p.id}/`, { method: "DELETE" });
      cargar();
      recargar();
    } catch (err) {
      setError(err.message);
    }
  };
  const setEtapa = (i, c) => setEd({ ...ed, etapas: ed.etapas.map((x, j) => (j === i ? { ...x, ...c } : x)) });
  const setMat = (i, c) => setEd({ ...ed, materiales: ed.materiales.map((x, j) => (j === i ? { ...x, ...c } : x)) });
  const nombreEtapa = (id) => cat.estados.find((e) => e.id === id)?.nombre_estado;

  return (
    <>
      <h2>Plantillas de proyecto</h2>
      <p className="ayuda">
        Cada tipo de trabajo tiene etapas, materiales y tiempos habituales. Al registrar un trabajo se elige una plantilla y se adapta.
      </p>
      {error && (
        <p className="msg error" role="alert">
          {error}
        </p>
      )}
      <ul className="lista">
        {lista.map((p) => (
          <li key={p.id} className={"material" + (p.activo ? "" : " inactiva")}>
            <div>
              <b>{p.nombre}</b>
              {!p.activo && <span className="chip alerta">Desactivada</span>}
              <small>
                {" "}
                {p.etapas.length} etapas · {p.dias_totales} días · {p.materiales.length} materiales
              </small>
            </div>
            <div className="acciones fila-completa">
              <button className="sec" onClick={() => abrir(p)}>
                Editar
              </button>
              <button className="sec mal" onClick={() => eliminar(p)}>
                Eliminar
              </button>
            </div>
          </li>
        ))}
      </ul>
      {!ed && <button onClick={() => abrir(null)}>Nueva plantilla</button>}
      {ed && (
        <form className="panel grid" onSubmit={guardar}>
          <label>
            Nombre
            <input
              value={ed.nombre}
              maxLength={60}
              required
              onChange={(e) => setEd({ ...ed, nombre: e.target.value })}
              placeholder="Uniforme bordado"
            />
          </label>
          <label>
            Descripción
            <input value={ed.descripcion} maxLength={200} onChange={(e) => setEd({ ...ed, descripcion: e.target.value })} />
          </label>
          <fieldset className="ancho etapas-plantilla">
            <legend>Etapas, instrucción para el operario y días estimados</legend>
            {ed.etapas.map((x, i) => (
              <div key={x.estado} className="fila-etapa">
                <label className="check">
                  <input type="checkbox" checked={x.usa} onChange={(e) => setEtapa(i, { usa: e.target.checked })} />
                  {nombreEtapa(x.estado)}
                </label>
                {x.usa && (
                  <>
                    <input
                      aria-label={`Instrucción de ${nombreEtapa(x.estado)}`}
                      placeholder="Qué debe hacer el operario"
                      maxLength={300}
                      value={x.instruccion}
                      onChange={(e) => setEtapa(i, { instruccion: e.target.value })}
                    />
                    <input
                      aria-label={`Días de ${nombreEtapa(x.estado)}`}
                      type="number"
                      min="0"
                      max="365"
                      value={x.dias_estimados}
                      onChange={(e) => setEtapa(i, { dias_estimados: e.target.value })}
                    />
                    <small>días</small>
                  </>
                )}
              </div>
            ))}
          </fieldset>
          <fieldset className="ancho etapas-plantilla">
            <legend>Materiales por unidad</legend>
            {ed.materiales.map((m, i) => (
              <div key={i} className="fila-etapa">
                <select aria-label="Material" value={m.material} required onChange={(e) => setMat(i, { material: e.target.value })}>
                  <option value="">Elegir material</option>
                  {mats.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.nombre} ({x.unidad_medida})
                    </option>
                  ))}
                </select>
                <input
                  aria-label="Cantidad por unidad"
                  type="number"
                  min="0.01"
                  step="0.01"
                  required
                  value={m.cantidad_por_unidad}
                  onChange={(e) => setMat(i, { cantidad_por_unidad: e.target.value })}
                />
                <button type="button" className="sec mal" onClick={() => setEd({ ...ed, materiales: ed.materiales.filter((_, j) => j !== i) })}>
                  Quitar
                </button>
              </div>
            ))}
            <button
              type="button"
              className="sec"
              onClick={() => setEd({ ...ed, materiales: [...ed.materiales, { material: "", cantidad_por_unidad: "1" }] })}
            >
              Agregar material
            </button>
          </fieldset>
          <label className="check ancho">
            <input type="checkbox" checked={ed.activo} onChange={(e) => setEd({ ...ed, activo: e.target.checked })} />
            Plantilla activa (aparece al registrar trabajos)
          </label>
          <button>Guardar plantilla</button>
          <button type="button" className="sec" onClick={() => setEd(null)}>
            Cancelar
          </button>
        </form>
      )}
    </>
  );
}
