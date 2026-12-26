import io
import math

import pandas as pd
import streamlit as st

from calculos import clasificacion as cl
from calculos import cunas as cu
from calculos import estructural as es
from calculos import pernos as pe
from calculos.dibujo_estructural import estereograma, figura_cuna_seccion, figura_cunas
from comun import estructuras, macizo
from comun.memoria import tabla as tabla_viva
from calculos.dibujo import Sostenimiento, contorno
from nucleo import evidencia as ev
from nucleo import vistas3d
from vistas.dibujo import ver
from vistas.dibujo import metric_row, veredicto

COLS = ["Buzamiento (°)", "Dir. buzamiento (°)", "Persistencia (m)", "Abertura (mm)", "Espaciamiento (m)"]


def _ejemplo() -> pd.DataFrame:
    """Los datos sintéticos de siempre, con un espaciamiento también sintético por familia (40, 30 y 20 filas)."""
    d = pd.DataFrame(es.datos_ejemplo(), columns=COLS[:4])
    d[COLS[4]] = [round(([.6] * 40 + [.8] * 30 + [.5] * 20)[i] * (.85 + .1 * (i % 4)), 2) for i in range(len(d))]
    return d

RELLENOS = ["Ninguno", "Duro < 5 mm", "Duro > 5 mm", "Blando < 5 mm", "Blando > 5 mm"]


def _datos() -> pd.DataFrame:
    ss = st.session_state
    if "disc_df" not in ss:
        ss.disc_df = _ejemplo()
    st.caption("Una fila por discontinuidad medida en el mapeo. Puedes editar, pegar desde Excel o cargar un CSV. "
               "Los datos iniciales son sintéticos (3 familias) para probar la app.")
    c1, c2, c3 = st.columns(3)
    formato = c1.radio("Formato de orientación", ["Buz./Dir. buz.", "Rumbo/Buz. (mano derecha)"])
    arch = c2.file_uploader("Cargar CSV", type=["csv", "txt"])
    if c3.button("Vaciar tabla", width="stretch"):
        ss.disc_df = pd.DataFrame(columns=COLS, dtype=float)
        ss.disc_v = ss.get("disc_v", 0) + 1
    if c3.button("Datos de ejemplo", width="stretch"):
        ss.disc_df = _ejemplo()
        ss.disc_v = ss.get("disc_v", 0) + 1
    if arch is not None and ss.get("disc_arch") != arch.file_id:
        ss.disc_arch = arch.file_id
        try:
            raw = pd.read_csv(io.StringIO(arch.getvalue().decode("utf-8", "ignore")), sep=None, engine="python")
            raw = raw.iloc[:, :5]
            for _ in range(5 - raw.shape[1]):
                raw[f"extra{_}"] = None
            raw.columns = COLS
            ss.disc_df = raw.apply(pd.to_numeric, errors="coerce")
            ss.disc_v = ss.get("disc_v", 0) + 1
            st.success(f"{len(raw)} registros cargados. Columnas esperadas: buzamiento, dirección (o rumbo), "
                       "persistencia (m), abertura (mm), espaciamiento (m).")
        except Exception as e:  # noqa: BLE001
            st.error(f"No se pudo leer el archivo: {e}")
    v = ss.get("_tablas", {}).get("disc")                       # proyectos guardados antes de tener esta columna
    if v is not None and COLS[4] not in v.get("ultimo", v["base"]):
        v["ultimo"] = v.get("ultimo", v["base"]).assign(**{COLS[4]: float("nan")})
        v["base"], v["visita"] = v["ultimo"], -1
    rot = "Rumbo (°)" if formato.startswith("Rumbo") else COLS[1]
    df = tabla_viva("disc", lambda: ss.disc_df, ss.get("disc_v", 0), num_rows="dynamic", width="stretch",
                    column_config={c: st.column_config.NumberColumn(rot if c == COLS[1] else c, min_value=0.0) for c in COLS})
    ej = _ejemplo()
    ss.fam_ejemplo = len(df) == len(ej) and bool((df[COLS[:2]].to_numpy(float) == ej[COLS[:2]].to_numpy(float)).all())
    if formato.startswith("Rumbo"):
        df["Dir. buzamiento (°)"] = df["Dir. buzamiento (°)"].apply(lambda r: es.rumbo_a_dipdir(r) if pd.notna(r) else r)
    df = df.dropna(subset=COLS[:2])
    df = df[(df[COLS[0]] >= 0) & (df[COLS[0]] <= 90)]
    return df


def render():
    ss = st.session_state
    st.title("Discontinuidades y fallas")
    st.caption("Lo que registres aquí se usa en la malla (taladros, carga y energía frente a cada falla) y en el sostenimiento.")
    c1, c2 = st.columns(2)
    rumbo = macizo.campo(c1, "rumbo")
    n_fam = c2.slider("Número de familias", 1, 6, 3, key="n_fam")
    t0, t6, t1, t2, t3, t4, t5 = st.tabs(["Fallas", "Vista 3D", "Mapeo", "Estereograma", "Familias", "Orientación vs. labor", "Cuñas y pernos"])
    with t0:
        F = estructuras.editor_fallas()
        if F:
            filas = []
            for f in F:
                cal, pts, txt = es.ajuste_orientacion_rmr(f["d"], f["a"], rumbo)
                filas.append({"Falla": f["n"], "Buz./Dir.": f"{f['d']:.0f}/{f['a']:03.0f}", "Condición": cal, "Ajuste RMR": pts, "Motivo": txt})
            st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
        st.page_link(ss._pags["malla"], label="Ver las fallas en la malla", icon=":material/arrow_forward:")

    with t1:
        df = _datos()
        metric_row([("Discontinuidades", len(df)),
                    ("Persistencia mediana (m)", f"{df[COLS[2]].median():.1f}" if df[COLS[2]].notna().any() else "—"),
                    ("Abertura mediana (mm)", f"{df[COLS[3]].median():.2f}" if df[COLS[3]].notna().any() else "—")])
    M = ss.get("malla") or dict(ancho=4.0, alto=4.0)

    def en3d(fam):
        with t6:
            if ss.get("fam_ejemplo") and fam:
                st.warning("Las familias son las del mapeo de ejemplo.")
            Lv = st.slider("Tramo a mostrar (m)", 3.0, 30.0, max(8.0, min(30.0, max([f["y"] + 3 for f in F], default=8.0))), 1.0)
            ver(vistas3d.estructuras(contorno(Sostenimiento(M["ancho"], M["alto"], tipo=M.get("tipo"), radio=M.get("radio"), techo=M.get("techo")), 30), F, fam, rumbo, Lv), "v3_estr",
                "Las fallas van en su posición; de cada familia se muestra un plano medio, repartido a lo largo de la labor.")
    if len(df) < 3:
        ss.familias, ss.fam_frente = [], []   # sin mapeo no quedan familias de antes en la malla
        en3d([])
        st.warning("Ingresa al menos 3 discontinuidades.")
        return
    dips, dds = df[COLS[0]].tolist(), df[COLS[1]].tolist()
    pers = pd.to_numeric(df[COLS[2]], errors="coerce").tolist()
    abert = pd.to_numeric(df[COLS[3]], errors="coerce").tolist()
    esp = pd.to_numeric(df[COLS[4]], errors="coerce").tolist()

    fams, etiq = es.identificar_familias(dips, dds, n_fam)
    for j, f in enumerate(fams):
        f.persistencia = es.resumen_familia(etiq, pers, j)
        f.abertura = es.resumen_familia(etiq, abert, j)
        f.espaciamiento = es.resumen_familia(etiq, esp, j)

    with t2:
        c1, c2, c3 = st.columns(3)
        red = c1.radio("Red", ["equiarea", "equiangulo"], format_func=lambda r: "Equiárea (Schmidt)" if r == "equiarea"
                       else "Equiángulo (Wulff)", horizontal=True)
        cont = c2.toggle("Contornos de densidad", value=True)
        ver_f = c3.toggle("Planos medios de familias", value=True)
        st.plotly_chart(estereograma(dips, dds, etiq, fams if ver_f else None, rumbo, red, cont),
                        width="stretch")
        st.caption("Polos de las discontinuidades en el hemisferio inferior. La línea discontinua es el eje de la labor.")

    with t3:
        st.caption("Familias por agrupamiento automático de polos (k-medias). Revisa el estereograma y ajusta el número "
                   "de familias arriba. La fricción sugerida depende de la abertura y del relleno.")
        filas = []
        for f in fams:
            filas.append({"Familia": f.nombre, "Buz. (°)": f.dip, "Dir. buz. (°)": f.dipdir, "N": f.n,
                          "K Fisher": round(float(f.k_fisher), 1), "Cono 95 % (°)": round(f.cono_95, 1),
                          "Persistencia (m)": None if f.persistencia is None else round(f.persistencia, 1),
                          "Abertura (mm)": None if f.abertura is None else round(f.abertura, 2),
                          "Espaciamiento (m)": None if f.espaciamiento is None else round(f.espaciamiento, 2),
                          "Relleno": "Ninguno", "φ (°)": None})
        tabla = pd.DataFrame(filas)
        for i, f in enumerate(fams):
            tabla.loc[i, "φ (°)"] = es.phi_sugerido(f.abertura or 0.0)[0]
        tabla["Espaciamiento (m)"] = pd.to_numeric(tabla["Espaciamiento (m)"])
        base = tabla
        tabla = tabla_viva("fam", lambda: base, (n_fam, dips, dds, [str(x) for x in pers + abert + esp]), width="stretch", hide_index=True,
                               disabled=["Familia", "N", "K Fisher", "Cono 95 % (°)"],
                               column_config={"Relleno": st.column_config.SelectboxColumn("Relleno", options=RELLENOS)})
        for i, f in enumerate(fams):
            f.dip, f.dipdir = float(tabla.loc[i, "Buz. (°)"]), float(tabla.loc[i, "Dir. buz. (°)"])
            f.persistencia = tabla.loc[i, "Persistencia (m)"]
            f.abertura = tabla.loc[i, "Abertura (mm)"]
            f.espaciamiento = tabla.loc[i, "Espaciamiento (m)"]
            f.relleno = tabla.loc[i, "Relleno"] or "Ninguno"
            sug, txt = es.phi_sugerido(0.0 if pd.isna(f.abertura) else f.abertura, f.relleno)
            f.phi = float(tabla.loc[i, "φ (°)"]) if pd.notna(tabla.loc[i, "φ (°)"]) else sug
            f.phi_nota = txt
        for f in fams:
            if pd.notna(f.abertura) and (f.abertura > 5 or f.relleno.startswith("Blando")):
                st.warning(f"{f.nombre}: abierta o con relleno blando → {f.phi_nota}. Revisa el φ usado.")
        ss.familias = fams
        ss.fam_frente = [dict(nombre=f.nombre, n=int(f.n), espaciamiento=float(f.espaciamiento) if pd.notna(f.espaciamiento) and f.espaciamiento > 0 else None, dip=f.dip, dipdir=f.dipdir, phi=float(f.phi), relleno=f.relleno,
                              persistencia=None if pd.isna(f.persistencia) else float(f.persistencia),
                              abertura=None if pd.isna(f.abertura) else float(f.abertura)) for f in fams]
        st.caption("Fricción sugerida (editable): cerrada 35°, 0.1–1 mm 31°, 1–5 mm 27°, > 5 mm o relleno blando ≤ 18°. "
                   "Es una regla práctica: reemplázala con ensayos de corte o con Barton-Bandis. El espaciamiento es el perpendicular "
                   "entre juntas de la misma familia: lo usa la malla de perforación.")

        en3d(ss.fam_frente)
        st.subheader("Condición de juntas para el RMR")
        pp = [f.persistencia for f in fams if pd.notna(f.persistencia)]
        aa = [f.abertura for f in fams if pd.notna(f.abertura)]
        if pp and aa:
            # la familia más continua y más abierta controla (criterio conservador)
            kp, ka = es.clave_persistencia(max(pp)), es.clave_apertura(max(aa))
            metric_row([("Persistencia → RMR", f"{kp} ({cl.PERSISTENCIA[kp]} pts)"),
                        ("Abertura → RMR", f"{ka} ({cl.APERTURA[ka]} pts)")])
            if st.button("Usar en la pestaña RMR89 de la clasificación", width="stretch"):
                ss.juntas_rmr = dict(persistencia=kp, apertura=ka)
                st.toast("Persistencia y abertura enviadas al RMR89")

    with t4:
        st.caption("Ajuste del RMR89 por orientación de las juntas respecto a la labor (Bieniawski, 1989).")
        filas = []
        peor = (None, 1)
        for f in fams:
            cal, pts, txt = es.ajuste_orientacion_rmr(f.dip, f.dipdir, rumbo)
            filas.append({"Familia": f.nombre, "Buz./Dir.": f"{f.dip:.0f}/{f.dipdir:03.0f}", "Condición": cal,
                          "Ajuste": pts, "Motivo": txt})
            if pts < peor[1]:
                peor = (cal, pts)
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
        st.info(f"Familia más desfavorable: ajuste {peor[1]} ({peor[0]}).")
        if st.button("Usar este ajuste en el RMR89", width="stretch"):
            ss.juntas_rmr = {**ss.get("juntas_rmr", {}), "orientacion": peor[0]}
            st.toast("Ajuste por orientación enviado")

    with t5:
        if len(fams) < 3:
            st.warning("Se necesitan al menos 3 familias para formar cuñas.")
            return
        st.caption("Cuña de tamaño máximo que forman tres familias en el techo y en cada hastial "
                   "(análisis simplificado tipo Unwedge). La persistencia limita el tamaño de la cuña.")
        nombres = [f.nombre for f in fams]
        c1, c2, c3 = st.columns(3)
        sel = [c.selectbox(f"Familia J{i + 1}", nombres, index=i, key=f"cj{i}") for i, c in enumerate((c1, c2, c3))]
        if len(set(sel)) < 3:
            st.error("Elige tres familias distintas.")
            return
        fsel = [next(f for f in fams if f.nombre == n) for n in sel]
        c1, c2, c3, c4 = st.columns(4)
        ancho = c1.number_input("Ancho (m)", 1.0, 30.0, float((ss.get("malla") or {}).get("ancho", 4.0)), 0.1)
        alto = c2.number_input("Alto (m)", 1.0, 30.0, float((ss.get("malla") or {}).get("alto", 4.0)), 0.1)
        gamma = macizo.actual()["gamma"]
        c3.metric("Densidad (t/m³)", f"{gamma:.2f}", help="Viene de Macizo rocoso.")
        usar_p = c4.toggle("Limitar por persistencia", value=True)
        c1, c2, c3 = st.columns(3)
        perno = c1.selectbox("Perno", ["Helicoidal 19 mm grado 75"] + list(pe.PERNOS_FRICCION), key="cu_p")
        if perno.startswith("Helicoidal"):
            cap = pe.perno_helicoidal(19, 5270, 200, 38, 285).capacidad_kg / 1000
        else:
            tm = ev.adherencia("Split Set 39 mm" if perno.startswith("Split") else "Inflable tipo Swellex", macizo.actual()["rmr"])[0]
            cap = min(tm * 1.0, pe.perno_tubular(**pe.PERNOS_FRICCION[perno]).capacidad_kg / 1000)
            st.caption(f"Capacidad por adherencia: {tm:.1f} t/m en 1 m anclado detrás de la cuña. Con pernos más largos sería mayor; confírmala con ensayos de arranque.")
        esp = c2.number_input("Espaciamiento de pernos (m)", 0.5, 3.0, 1.5, 0.1, key="cu_e")
        fs_req = c3.number_input("FS requerido", 1.0, 3.0, 1.5, 0.1, key="cu_fs")

        planos = [(f.dip, f.dipdir) for f in fsel]
        phis = [f.phi for f in fsel]
        persis = [f.persistencia if usar_p and pd.notna(f.persistencia) else None for f in fsel]
        cunas = [cu.cuna_maxima(planos, s, rumbo, ancho, alto, gamma, phis, persis if usar_p else None)
                 for s in ("Techo", "Hastial derecho", "Hastial izquierdo")]

        filas = []
        for c in cunas:
            if not c.existe:
                filas.append({"Superficie": c.superficie, "Cuña": "No se forma", "Peso (t)": None, "Altura (m)": None,
                              "Modo": c.nota, "FS sin soporte": None, "Pernos": None, "FS con pernos": None,
                              "Perno mín. (m)": None})
                continue
            s = cu.soporte_pernos(c, rumbo, cap, esp, fs_req, phis=phis)
            filas.append({"Superficie": c.superficie, "Cuña": "Sí", "Peso (t)": round(c.peso, 2),
                          "Altura (m)": round(c.altura, 2), "Modo": c.modo,
                          "FS sin soporte": "∞" if math.isinf(c.fs) else f"{c.fs:.2f}", "Pernos": s.pernos,
                          "FS con pernos": "∞" if math.isinf(s.fs) else f"{s.fs:.2f}",
                          "Perno mín. (m)": round(s.long_min, 2)})
            c.soporte = s
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
        for c in cunas:
            if c.existe:
                if c.nota:
                    st.caption(f"{c.superficie}: {c.nota}.")
                s = c.soporte
                if c.fs >= fs_req:
                    veredicto(True, f"{c.superficie}: estable sin sostenimiento (FS {c.fs:.2f})" if math.isfinite(c.fs)
                              else f"{c.superficie}: no tiene modo de falla cinemático")
                else:
                    veredicto(s.cumple, f"{c.superficie}: {s.pernos} pernos de {cap:.1f} t, L ≥ {s.long_min:.1f} m → " +
                              (f"FS {s.fs:.2f}" if math.isfinite(s.fs) else "la cuña ya no desliza") + ("" if s.cumple else " (cerrar la malla o usar pernos de mayor capacidad)"))
        c1, c2 = st.tabs(["Cuñas en 3D", "Sección"])
        with c1:
            st.plotly_chart(figura_cunas(cunas, ancho, alto, rumbo), width="stretch")
        with c2:
            st.plotly_chart(figura_cuna_seccion(cunas, ancho, alto, rumbo), width="stretch")
        st.caption("Hipótesis: juntas planas, fricción sin cohesión, sin agua ni esfuerzos in situ; techo plano y "
                   "hastiales verticales. En el techo se aplica el criterio de peso muerto: los pernos que cruzan la "
                   "cuña deben sostener todo su peso y anclarse 1 m detrás del ápice.")
