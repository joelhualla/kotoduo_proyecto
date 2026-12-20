import { useEffect, useState } from "react";
import { api } from "../api";

// Aviso de insumo que se agota o hay que reponer. Lo puede registrar cualquier persona.
export default function AvisoForm({ trabajo, onCreado }) {
  const vacio = { material: "", insumo: "", urgencia: "NORMAL", nota: "" };
  const [materiales, setMateriales] = useState([]);
  const [f, setF] = useState(vacio);
  const [msg, setMsg] = useState(null);
  useEffect(() => {
    api("/materiales/")
      .then(setMateriales)
      .catch(() => {});
  }, []);
  const enviar = async (e) => {
    e.preventDefault();
    try {
      await api("/avisos/", {
        method: "POST",
        body: { ...f, material: f.material ? Number(f.material) : null, trabajo: trabajo ?? null },
      });
      setF(vacio);
      setMsg({ ok: true, texto: "Aviso enviado. Materiales ya puede verlo." });
      onCreado?.();
    } catch (err) {
      setMsg({ ok: false, texto: err.message });
    }
  };
  return (
    <form className="grid" onSubmit={enviar}>
      <label className="ancho">
        Insumo
        <select value={f.material} onChange={(e) => setF({ ...f, material: e.target.value })}>
          <option value="">Otro (escribir abajo)</option>
          {materiales.map((m) => (
            <option key={m.id} value={m.id}>
              {m.nombre} (hay {m.existencia_actual} {m.unidad_medida})
            </option>
          ))}
        </select>
      </label>
      {!f.material && (
        <label className="ancho">
          ¿Qué insumo es?
          <input
            value={f.insumo}
            maxLength={120}
            required
            onChange={(e) => setF({ ...f, insumo: e.target.value })}
            placeholder="Tinta cian para plotter…"
          />
        </label>
      )}
      <label>
        Urgencia
        <select value={f.urgencia} onChange={(e) => setF({ ...f, urgencia: e.target.value })}>
          <option value="NORMAL">Normal: alcanza unos días</option>
          <option value="URGENTE">Urgente: se acaba hoy o mañana</option>
        </select>
      </label>
      <label>
        Detalle (opcional)
        <input value={f.nota} maxLength={300} onChange={(e) => setF({ ...f, nota: e.target.value })} placeholder="Queda poco, lo necesito para…" />
      </label>
      {msg && (
        <p className={"msg ancho " + (msg.ok ? "ok" : "error")} role="alert">
          {msg.texto}
        </p>
      )}
      <button className="ancho">Avisar que falta</button>
    </form>
  );
}
