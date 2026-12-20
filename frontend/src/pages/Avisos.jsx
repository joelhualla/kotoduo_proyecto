import { useEffect, useState } from "react";
import { api } from "../api";
import { useAutoRefresco } from "../hooks";
import AvisoForm from "../components/AvisoForm.jsx";

export default function Avisos({ puede, alCambiar }) {
  const [ver, setVer] = useState("ABIERTO");
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  const cargar = () =>
    api(`/avisos/?estado=${ver}&tam=50`)
      .then((r) => {
        setD(r.results);
        setError("");
      })
      .catch((e) => setError(e.message));
  useEffect(() => {
    cargar();
  }, [ver]);
  useAutoRefresco(cargar);
  const cambio = () => {
    cargar();
    alCambiar?.();
  };

  return (
    <section>
      <h2>Avisos de insumos</h2>
      <p className="ayuda">Si un material se está agotando o hay que reponerlo, avísalo aquí para que se compre antes de que detenga un trabajo.</p>
      {puede.avisar && (
        <details className="plegable panel" open>
          <summary>Avisar que falta un insumo</summary>
          <AvisoForm onCreado={cambio} />
        </details>
      )}
      <div className="filtros">
        {[
          ["ABIERTO", "Pendientes"],
          ["ATENDIDO", "Atendidos"],
        ].map(([k, t]) => (
          <button key={k} className={"sec" + (ver === k ? " activa" : "")} aria-pressed={ver === k} onClick={() => setVer(k)}>
            {t}
          </button>
        ))}
      </div>
      {error && (
        <p className="msg error" role="alert">
          {error}
        </p>
      )}
      {d && !d.length && <p className="vacio">{ver === "ABIERTO" ? "No hay avisos pendientes." : "Todavía no hay avisos atendidos."}</p>}
      <ul className="lista">
        {d?.map((a) => (
          <Aviso key={a.id} a={a} puede={puede} onCambio={cambio} />
        ))}
      </ul>
    </section>
  );
}

function Aviso({ a, puede, onCambio }) {
  const [resp, setResp] = useState("");
  const [error, setError] = useState("");
  const atender = async (e) => {
    e.preventDefault();
    try {
      await api(`/avisos/${a.id}/atender/`, { method: "POST", body: { respuesta: resp } });
      onCambio();
    } catch (err) {
      setError(err.message);
    }
  };
  return (
    <li className={"material" + (a.urgencia === "URGENTE" && a.estado === "ABIERTO" ? " bajo" : "")}>
      <div>
        <b>{a.material_nombre ?? a.insumo}</b>
        {a.urgencia === "URGENTE" && a.estado === "ABIERTO" && <span className="chip alerta">Urgente</span>}
        {a.estado === "ATENDIDO" && <span className="chip bien">Atendido</span>}
        {a.trabajo_codigo && <span className="chip">{a.trabajo_codigo}</span>}
      </div>
      <div className="cant">
        <small>
          {a.usuario_nombre} · {new Date(a.fecha_hora).toLocaleString("es-CL")}
        </small>
        {a.nota && <span>{a.nota}</span>}
        {a.estado === "ATENDIDO" && (
          <small>
            Atendido por {a.atendido_por_nombre}
            {a.respuesta ? `: ${a.respuesta}` : ""}
          </small>
        )}
      </div>
      {a.estado === "ABIERTO" && puede.atender_avisos && (
        <form className="mov" onSubmit={atender}>
          <input
            aria-label="Respuesta"
            placeholder="Respuesta (ej. compra hecha, llega el jueves)"
            maxLength={300}
            value={resp}
            onChange={(e) => setResp(e.target.value)}
          />
          <button>Marcar atendido</button>
        </form>
      )}
      {error && (
        <p className="msg error fila-completa" role="alert">
          {error}
        </p>
      )}
    </li>
  );
}
