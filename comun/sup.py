"""Acceso al diseño de superficie desde sus páginas (voladura, vibraciones y taludes)."""
import streamlit as st

from nucleo import escena as E
from superficie import diseno as D

ss = st.session_state


def datos():
    if "S" not in ss:
        ss.S = D.nuevo()
    for k, v in dict(v=0, na=0, msg="").items():
        ss.setdefault(k, v)
    return ss.S, D.calcular(ss.S)


def _cambio(k):
    v = ss[f"w_{k}"]
    if v is not None or D.DEF[k] is None:
        D.fijar(ss.S, k, v)


def campo(cont, k, etiqueta, **kw):
    """Número ligado al mismo dato que usa el diseño de la voladura."""
    a, b = map(float, D.LIM[k])
    v = ss.S[k]
    ss[f"w_{k}"] = None if v is None else min(max(float(v), a), b)
    return cont.number_input(etiqueta, a, b, value=None, key=f"w_{k}", on_change=_cambio, args=(k,), format="%.6g",
                             step=.1 if b - a <= 40 else 1., **kw)


def ver3d(f, clave, nota=""):
    st.plotly_chart(E.encuadrar(f), width="stretch", key=clave, config=E.CFG)
    st.caption("Arrastra para girar, pellizca o usa la rueda para acercar, y toca la leyenda para ocultar elementos." + (" " + nota if nota else ""))


def avisos():
    if ss.get("aviso_sup"):
        st.success(ss.pop("aviso_sup"))
