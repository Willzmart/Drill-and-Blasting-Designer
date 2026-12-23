"""Selector del tipo de galería, igual al de las mallas de voladura, para los módulos de sostenimiento."""
import streamlit as st

from core.sections import GALLERY_TYPES, build_section


def elegir(k, ancho=4.0, alto=4.0, indice=1):
    """Devuelve dict(tipo, ancho, alto, radio, techo). El alto puede cambiar en la herradura, que tiene proporciones fijas."""
    tipo = st.selectbox("Tipo de galería", GALLERY_TYPES, index=indice, key=k + "tipo")
    cc = st.columns(3)
    A = cc[0].number_input("Ancho (m)", 1.0, 20.0, ancho, 0.1, key=k + "ancho")
    H = cc[1].number_input("Alto (m)", 1.0, 20.0, alto, 0.1, key=k + "alto")
    r = t = None
    if tipo.startswith("Baúl"):
        r = cc[2].number_input("Radio del baúl (m)", 0.1, A / 2, min(1.25, A / 3), 0.05)
    if tipo.startswith("Trapezoidal"):
        t = cc[2].number_input("Ancho en el techo (m)", 0.3 * A, A, 0.8 * A, 0.05)
    s = build_section(tipo, A, H, r, t)
    if abs(s.height - H) > 0.01:
        st.caption(f"Con ese ancho, la herradura queda de {s.height:.2f} m de alto.")
    return dict(tipo=tipo, ancho=A, alto=s.height, radio=r, techo=t)


def de_malla(M):
    return dict(tipo=M.get("tipo") or GALLERY_TYPES[0], ancho=M["ancho"], alto=M["alto"], radio=M.get("radio"), techo=M.get("techo"))


def ampliar(s, ancho, alto):
    """La misma forma con las medidas excavadas (proyecto + sobrerotura)."""
    da, dh = ancho - s["ancho"], alto - s["alto"]
    r = s["radio"] + min(da / 2, dh) if s["radio"] and s["tipo"].startswith("Baúl") else s["radio"]
    t = s["techo"] + da if s["techo"] else None
    return dict(tipo=s["tipo"], ancho=ancho, alto=build_section(s["tipo"], ancho, alto, r, t).height, radio=r, techo=t)
