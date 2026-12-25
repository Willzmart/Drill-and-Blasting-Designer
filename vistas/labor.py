from dataclasses import asdict
from datetime import date

import pandas as pd
import streamlit as st

from calculos import cimbras as ci
from calculos import pernos as p
from calculos.dibujo import Sostenimiento
from calculos.labor import CRITERIOS, DatosLabor, disenar_labor
from comun import macizo, madera_ui
from calculos import cuadros as cq
from calculos import madera_practica as mp
from nucleo.dano import seccion_excavada
from vistas import dibujo
from vistas.dibujo import metric_row


def _formulario() -> DatosLabor:
    d = DatosLabor()
    M = st.session_state.get("malla")
    d.nombre = st.text_input("Nombre de la labor", "Rampa 452-NE")
    with st.expander("1 · Geometría y ubicación", expanded=True):
        origen = "Escribir a mano"
        if M:
            origen = st.radio("Sección que se sostiene", ["Excavada (proyecto + sobrerotura)", "De proyecto", origen], horizontal=True,
                              help="Las dos primeras vienen de la malla de perforación.")
        else:
            st.caption("Si antes diseñas la malla en «Malla y voladura», la sección y la zona dañada llegan solas.")
        cc = st.columns(3)
        if origen == "Escribir a mano":
            sec = madera_ui.elegir("lab_")
        elif origen == "De proyecto":
            sec = madera_ui.de_malla(M)
        else:
            med = cc[0].number_input("Sobrerotura medida (m; 0 = solo la estimada)", 0.0, 2.0, 0.0, 0.05,
                                     help="Por lado. Se usa la mayor entre la medida y la estimada con la voladura.")
            sec = madera_ui.ampliar(madera_ui.de_malla(M), *seccion_excavada(M["ancho"], M["alto"], M["rotura"], med))
        for k, v in sec.items():
            setattr(d, k, v)
        if origen != "Escribir a mano":
            st.caption(f"Tipo de galería: {d.tipo}.")
            cc[1].metric("Ancho × alto (m)", f"{d.ancho:.2f} × {d.alto:.2f}")
            dn = max(M["dano"][z] for z in ("Techo", "Hastial derecho", "Hastial izquierdo"))
            if st.toggle(f"Anclar los pernos fuera de la zona dañada ({dn:.2f} m)", value=True):
                d.dano = dn
        d.longitud = cc[2].number_input("Longitud (m)", 1.0, 10000.0, 100.0, 10.0)
        cc = st.columns(3)
        d.profundidad = macizo.campo(cc[0], "prof")
        d.gamma_t = macizo.campo(cc[1], "gamma")
        d.k = macizo.campo(cc[2], "k")
    with st.expander("2 · Geomecánica", expanded=True):
        cc = st.columns(3)
        d.rmr = macizo.campo(cc[0], "rmr")
        d.q = macizo.campo(cc[1], "q")
        d.sigma_ci = macizo.campo(cc[2], "ucs")
        macizo.aviso_q()
        cc = st.columns(2)
        d.jn = macizo.campo(cc[0], "jn")
        d.jr = macizo.campo(cc[1], "jr")
        d.criterio_carga = st.selectbox("Carga de diseño", CRITERIOS)
    with st.expander("3 · Opciones de sostenimiento"):
        cc = st.columns(2)
        d.perno_helicoidal_mm = cc[0].selectbox("Perno helicoidal Ø (mm)", [19, 22, 25])
        d.acero_helicoidal = cc[1].selectbox("Acero del helicoidal", list(p.ACEROS_HELICOIDAL), index=1)
        d.perno_friccion = cc[0].selectbox("Perno de fricción", list(p.PERNOS_FRICCION))
        d.fs_pernos = cc[1].number_input("FS pernos", 1.0, 5.0, 2.0, 0.1)
        d.espaciamiento_cimbras = cc[0].number_input("Espaciamiento cimbras (m)", 0.3, 3.0, 1.0, 0.1)
        d.acero_cimbra = cc[1].selectbox("Acero de cimbras", list(ci.ACEROS_CIMBRA))
        d.espaciamiento_cuadros = cc[0].number_input("Espaciamiento cuadros de madera (m)", 0.3, 3.0, 1.0, 0.1)
        d.fc_shotcrete = cc[1].number_input("f'c shotcrete (kg/cm²)", 100.0, 600.0, 210.0, 10.0)
        d.espesor_shotcrete_cm = cc[0].number_input("Espesor shotcrete (cm)", 3.0, 30.0, 7.62, 0.5)
        d.espaciamiento_arcos = cc[1].number_input("Espaciamiento arcos noruegos (m)", 0.3, 3.0, 1.0, 0.1)
        st.markdown("**Cuadros de madera**")
        cc = st.columns(2)
        d.tipo_cuadro = cc[0].selectbox("Forma del cuadro", cq.MODOS, help="Automático elige el de mayor sección libre.")
        madera_ui.campos(cc, d)
        st.caption(mp.aviso_espaciamiento(d.rmr, d.espaciamiento_cuadros))
        d.galibo = (cc[0].number_input("Ancho del equipo con holgura (m; 0 = no revisar)", 0.0, 6.0, 0.0, 0.1),
                    cc[1].number_input("Alto del equipo con holgura (m; 0 = no revisar)", 0.0, 6.0, 0.0, 0.1))
    return d


def _reporte(d: DatosLabor, r) -> str:
    lin = [f"# Diseño de sostenimiento - {d.nombre}", f"Fecha: {date.today():%d/%m/%Y}", "",
           "## Datos",
           f"- Sección {d.tipo.split(' (')[0].lower()} {d.ancho:.2f} × {d.alto:.2f} m, longitud {d.longitud:.0f} m, profundidad {d.profundidad:.0f} m",
           f"- γ = {d.gamma_t} t/m³, K = {d.k}, RMR = {d.rmr}, Q = {r.q:.2f}, σci = {d.sigma_ci} MPa", "",
           "## Tensiones",
           f"- σv = {r.sigma_v:.2f} MPa, σ1 = {r.sigma_1:.2f} MPa ({r.direccion_s1}), σ2 = {r.sigma_2:.2f} MPa",
           f"- σci/σ1 = {r.clase_tension[0]:.2f} → clase {r.clase_tension[1]}: {r.clase_tension[2]}", "",
           "## Cargas (t/m²)"]
    lin += [f"- {k}: {v:.2f}" for k, v in r.cargas.items()]
    lin += [f"- **Carga de diseño: {r.presion_diseno:.2f} t/m² ({r.criterio_usado}) → {r.peso_por_metro:.2f} t/m**",
            f"- Zona dañada por la voladura: {d.dano:.2f} m" if d.dano else "- Zona dañada por la voladura: no considerada",
            f"- Longitud mínima de perno: {r.lp_min:.2f} m", "", "## Alternativas",
            "| Sistema | Diseño | Detalle | Cumple | Nota |", "|---|---|---|---|---|"]
    lin += [f"| {o.sistema} | {o.diseno} | {o.detalle} | {'Sí' if o.cumple else 'No'} | {o.nota} |" for o in r.opciones]
    lin += ["", "Prototipo académico: el diseño debe revisarlo un ingeniero geomecánico."]
    return "\n".join(lin)


def render():
    ss = st.session_state
    st.title("Diseño de sostenimiento de la labor")
    st.caption("Ingresa la labor una vez: la app calcula tensiones y cargas y verifica cada sistema del libro "
               "con la misma carga de diseño.")
    d = _formulario()
    try:
        r = disenar_labor(d)
    except ValueError as e:
        st.error(str(e))
        return

    st.header("Resultados")
    metric_row([("σ1 (MPa)", f"{r.sigma_1:.1f}"), ("σ2 (MPa)", f"{r.sigma_2:.1f}"),
                ("σci/σ1", f"{r.clase_tension[0]:.2f}"), ("Clase", r.clase_tension[1])])
    clase = r.clase_tension[1]
    (st.error if clase in "DE" else st.warning if clase == "C" else st.info)(r.clase_tension[2])
    if clase in "DE":
        st.warning("Riesgo de estallido de roca: verifica la demanda de energía en el módulo 6 (Altos esfuerzos).")

    df_c = pd.DataFrame({"Presión (t/m²)": r.cargas}).round(2)
    st.bar_chart(df_c, horizontal=True)
    metric_row([("Carga de diseño (t/m²)", f"{r.presion_diseno:.2f}"), ("Peso a sostener (t/m)", f"{r.peso_por_metro:.2f}"),
                ("Altura cargada (m)", f"{r.h_carga:.2f}"), ("Perno mínimo (m)", f"{r.lp_min:.2f}")])
    if d.dano > r.h_carga:
        st.info(f"La zona dañada por la voladura ({d.dano:.2f} m) manda en la longitud del perno: {r.lp_min:.2f} m en vez de "
                f"{r.h_carga + 1:.2f} m.")
    st.caption(f"Criterio: {r.criterio_usado}. Martin: sobreexcavación {r.martin.sobreexcavacion:.2f} m "
               f"(σmax = {r.martin.sigma_max:.1f} MPa).")

    if r.nota_criterio:
        st.warning(r.nota_criterio)

    st.subheader("Alternativas de sostenimiento")
    for o in r.opciones:
        with st.container(border=True):
            st.markdown(f"**{'✅' if o.cumple else '❌'} {o.sistema}** · {o.diseno}")
            st.caption(o.detalle + (f"  \n_{o.nota}_" if o.nota else ""))

    if r.perfiles:
        with st.expander("Detalle de perfiles de cimbra"):
            st.dataframe(pd.DataFrame([{
                "Perfil": f["perfil"], "σ (kg/cm²)": round(f["esfuerzo"]), "Uso": f"{f['uso']:.0%}",
                "Cumple": "✅" if f["cumple"] else "❌"} for f in r.perfiles]), hide_index=True, width="stretch")

    st.subheader("Visualización del sostenimiento")
    viables = [o for o in r.opciones if o.cumple and o.dibujo]
    if viables:
        etiquetas = [f"{o.sistema} · {o.diseno}" for o in viables]
        por_defecto = [etiquetas[0]] + [e for e in etiquetas if e.startswith("Shotcrete")][:1]
        elegidos = st.multiselect("Sistemas a dibujar (puedes combinarlos)", etiquetas, default=por_defecto)
        c1, c2, c3 = st.columns(3)
        desde = c1.number_input("Pernos desde el piso (m)", 0.0, 3.0, 1.0, 0.1)
        ver_carga = c2.toggle("Mostrar roca cargada", value=True)
        ver_martin = c3.toggle("Mostrar zona plástica", value=True)
        s = Sostenimiento(d.ancho, d.alto, tipo=d.tipo, radio=d.radio, techo=d.techo, pernos_desde_piso=desde, titulo=d.nombre,
                          h_carga=r.h_carga if ver_carga else None,
                          rf=r.martin.rf if ver_martin else None, a_eq=r.martin.a)
        for o in viables:
            if f"{o.sistema} · {o.diseno}" in elegidos:
                for k, v in o.dibujo.items():
                    setattr(s, k, v)
        dibujo.mostrar(s, "labor")
    else:
        st.info("Ninguna alternativa cumple con la carga de diseño: no hay sostenimiento que dibujar.")

    cc = st.columns(2)
    if cc[0].button("Enviar la carga a los otros módulos", width="stretch"):
        ss.peso_t_m = r.peso_por_metro
        ss.long_min_perno = r.lp_min
        ss.presion_labor = r.presion_diseno
        ss.sigma_1, ss.sigma_2 = r.sigma_1, r.sigma_2
        st.toast("Carga, longitud mínima y tensiones enviadas")
    cc[1].download_button("Descargar reporte (.md)", _reporte(d, r).encode("utf-8"),
                          file_name=f"diseno_{d.nombre.replace(' ', '_')}.md", mime="text/markdown",
                          width="stretch")
    st.caption("El libro diseña cada elemento por separado; aquí se comparan todos con la misma carga. "
               "La decisión final (costo, ciclo de minado, disponibilidad) es del ingeniero.")
