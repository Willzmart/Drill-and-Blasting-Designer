"""Bloque reutilizable para mostrar la sección y la planta del sostenimiento."""
import streamlit as st

from calculos.dibujo import Sostenimiento, figura_planta, figura_seccion


def mostrar(s: Sostenimiento, clave: str, avance_def: float = 6.0):
    t1, t2 = st.tabs(["Sección transversal", "Planta desarrollada"])
    with t1:
        st.plotly_chart(figura_seccion(s), width="stretch", key=f"sec_{clave}")
    with t2:
        c1, c2 = st.columns(2)
        av = c1.slider("Tramo a mostrar (m)", 2.0, 20.0, avance_def, 1.0, key=f"av_{clave}")
        tb = c2.toggle("Malla en tresbolillo", value=True, key=f"tb_{clave}")
        st.plotly_chart(figura_planta(s, av, tb), width="stretch", key=f"pl_{clave}")
    st.caption("Pellizca o usa la rueda del mouse para hacer zoom; el ícono de cámara descarga la imagen.")
