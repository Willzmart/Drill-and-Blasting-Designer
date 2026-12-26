import pandas as pd
import streamlit as st

from calculos import altos_esfuerzos as ae
from calculos import dibujo3d
from comun.macizo import actual, fijo, o_ejemplo
from vistas.dibujo import ver
from vistas.dibujo import metric_row, veredicto


def render():
    st.title("Altos esfuerzos y estallido de rocas")
    t1, t2 = st.tabs(["Demanda de energía", "Energía de deformación"])

    with t1:
        st.caption("Energía cinética del bloque eyectado (ec. 57-60) y sistema de sostenimiento "
                   "que la absorbe con FS de energía ≥ 2 (ec. 61).")
        cc = st.columns(3)
        ml = cc[0].number_input("Magnitud ML (Richter)", -2.0, 6.0, 2.9, 0.1)
        r = cc[1].number_input("Distancia foco–zona R (m)", 1.0, 1000.0, 15.0, 1.0)
        m = cc[2].number_input("Masa eyectada (kg)", 10.0, 100000.0, 6000.0, 100.0)
        cc = st.columns(3)
        di = cc[0].number_input("Distancia de eyección di (m)", 0.0, 10.0, 1.2, 0.1)
        ubic = cc[1].selectbox("Ubicación del bloque", list(ae.Q_UBICACION), index=1)
        fs = cc[2].number_input("FS de energía", 1.0, 5.0, 2.0, 0.1)
        cc = st.columns(3)
        area = cc[2].number_input("Área que cubre el bloque (m²)", 0.1, 100.0, 1.0, 0.1, help="Superficie de la pared de donde sale la masa. El ejemplo del libro equivale a 1 m².")
        ci = cc[0].slider("Ci (0.2 a 0.4)", 0.2, 0.4, 0.4, 0.01)
        phi = cc[1].slider("φ (0.53 a 1.14)", 0.53, 1.14, 0.53, 0.01)
        e = ae.estallido(ml, r, m, di, ae.Q_UBICACION[ubic], ci, phi, fs, area)
        metric_row([("R0 (m)", f"{e.r0:.2f}"), ("PPV (m/s)", f"{e.ppv:.2f}"),
                    ("Ekt (kJ/m²)", f"{e.ekt:.1f}"), ("Demanda FS·Ekt (kJ/m²)", f"{e.demanda:.1f}")])
        st.info(f"Intensidad del daño (Cuadro N°26): **{e.intensidad}**")
        esp = m / 1000 / actual()["gamma"] / area
        st.caption(f"Con esa área, la masa equivale a una capa de {esp:.2f} m de roca.")
        if e.ekt <= 0:
            st.info(f"La energía cinética no alcanza para levantar el bloque {di:.1f} m desde el piso: a esa distancia no hay demanda.")
        if e.eg:
            st.caption(f"Componente cinética {e.ek:.1f} kJ + gravitatoria {e.eg:.1f} kJ.")

        M = st.session_state.get("malla") or dict(ancho=4.0, alto=4.0)
        ver(dibujo3d.eyeccion(m, di, r, actual()["gamma"], M["ancho"], M["alto"], ubic), "v3_eyec",
            f"Labor de {M['ancho']:.1f} × {M['alto']:.1f} m. El bloque se dibuja como un cubo de esa masa.")
        st.subheader("Sistema de sostenimiento")
        elegidos = st.multiselect("Elementos que trabajan juntos", list(ae.ELEMENTOS_ENERGIA),
                                  default=["Shotcrete con malla reforzada", "Yielding Super Swellex"])
        energias = {}
        for el in elegidos:
            lo, hi = ae.ELEMENTOS_ENERGIA[el]
            energias[el] = st.slider(f"{el} (kJ/m²)", float(lo), float(hi), (lo + hi) / 2, 0.5) if hi > lo else float(lo)
        cap = ae.capacidad_sistema(energias)
        metric_row([("Capacidad del sistema (kJ/m²)", f"{cap:.1f}"), ("FS de energía", f"{cap / e.ekt:.2f}" if e.ekt else "—")])
        veredicto(cap >= e.demanda, "El sistema absorbe la demanda" if cap >= e.demanda and e.ekt > 0 else "Sin demanda de energía en este caso" if e.ekt <= 0
                  else f"Faltan {e.demanda - cap:.1f} kJ/m²: agregar elementos dúctiles")
        st.dataframe(pd.DataFrame([{"Elemento": k, "Energía (kJ/m²)": f"{v[0]}–{v[1]}" if v[1] > v[0] else f"{v[0]}"}
                                   for k, v in ae.ELEMENTOS_ENERGIA.items()]), hide_index=True, width="stretch")
        st.caption("Energías de los Cuadros N°27 y 28 (rangos de referencia).")

    with t2:
        cc = st.columns(3)
        s1 = cc[0].number_input("σ1 (MPa)", 0.0, 300.0, 60.0)
        s2 = cc[1].number_input("σ2 (MPa)", 0.0, 300.0, 30.0)
        s3 = cc[2].number_input("σ3 (MPa)", 0.0, 300.0, 20.0)
        cc = st.columns(2)
        er = cc[0].number_input("Módulo de elasticidad (GPa)", 1.0, 150.0, o_ejemplo("e", 50.0), disabled=fijo())
        nu = cc[1].number_input("Poisson ν", 0.05, 0.49, o_ejemplo("nu", 0.25), 0.01, disabled=fijo())
        edr = ae.energia_deformacion(s1, s2, s3, er * 1000, nu)
        st.metric("Energía de deformación (kJ/m³)", f"{edr * 1000:.1f}")
        st.caption("Ec. 56 en su forma elástica 1/(2E); el libro imprime 1/E.")
