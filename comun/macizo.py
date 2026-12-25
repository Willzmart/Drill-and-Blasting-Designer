"""Macizo rocoso compartido por la malla, las vibraciones y el sostenimiento."""
import math

import streamlit as st

# clave: (valor inicial, mínimo, máximo, paso, etiqueta, ayuda)
CAMPOS = dict(
    rmr=(50, 5, 100, 1, "RMR", None),
    gsi=(45, 5, 100, 1, "GSI", None),
    rqd=(55, 1, 100, 1, "RQD (%)", None),
    ucs=(75.0, 1.0, 400.0, 5.0, "σci (MPa)", "Resistencia a compresión de la roca intacta."),
    gamma=(2.75, 1.5, 5.0, 0.01, "Densidad (t/m³)", None),
    q=(1.95, 0.001, 1000.0, 0.1, "Q de Barton", None),
    e=(35.0, 1.0, 120.0, 1.0, "E (GPa)", None),
    st=(0.0, 0.0, 40.0, 0.5, "σt tracción (MPa; 0 = σci/10)", "Se usa en la VPP crítica y en varios criterios de burden."),
    nu=(0.25, 0.05, 0.45, 0.01, "Poisson ν", None),
    vp=(0.0, 0.0, 7000.0, 50.0, "Vp medida (m/s; 0 = estimar con Q)", None),
    k=(1.0, 0.1, 5.0, 0.1, "K = σh/σv", None),
    prof=(500.0, 10.0, 5000.0, 10.0, "Profundidad (m)", None),
    rumbo=(90.0, 0.0, 359.9, 5.0, "Rumbo de avance de la labor (°)", "Azimut hacia donde avanza la labor."),
    # los de abajo siguen al rumbo de avance hasta que se escriben
    rumbo_ch=(None, 0.0, 359.9, 5.0, "Azimut del lado y de la sección (°)", "Azimut hacia donde apunta el eje y del dibujo. En una chimenea inclinada es hacia donde sube."),
    rumbo_pq=(None, 0.0, 359.9, 5.0, "Azimut del lado y del pique (°)", "Azimut hacia donde apunta el eje y del dibujo."),
    rumbo_sl=(None, 0.0, 359.9, 5.0, "Azimut del lado y de la sección (°)", "Azimut hacia donde apunta el eje y del dibujo. En un slot inclinado es hacia donde sube."),
    rumbo_pr=(None, 0.0, 359.9, 5.0, "Azimut del eje x del tajeo (°)", "Azimut hacia donde progresa la explotación desde la cara libre (el slot, el frente o el corte inicial)."),
    f_dano=(1.0, 0.05, 2.0, 0.05, "Factor del umbral de daño",
            "Multiplica la VPP crítica. Úsalo si tu monitoreo muestra daño antes o después de lo teórico."),
    f_rot=(4.0, 1.0, 10.0, 0.5, "Factor del umbral de rotura", "4 veces la VPP crítica: fracturamiento intenso."),
    hp_k=(700.0, 50.0, 2000.0, 10.0, "K (Holmberg–Persson)",
          "K = 700 y α = 0.7 son de roca dura sueca. La plantilla del curso usa K = 470 y α = 0.94. Calíbralos."),
    hp_a=(0.7, 0.3, 1.5, 0.01, "α (Holmberg–Persson)", None),
)
JN = [0.5, 1, 2, 3, 4, 6, 9, 12, 15, 20]
JR = [0.5, 1, 1.5, 2, 3, 4]


def datos():
    ss = st.session_state
    if "macizo" not in ss:
        ss.macizo = {k: c[0] for k, c in CAMPOS.items() if c[0] is not None} | dict(jn=9, jr=3)
    return ss.macizo


def valor(k):
    m = datos()
    return m["rumbo"] if k.startswith("rumbo") and m.get(k) is None else m[k]


def definido():
    """True cuando el usuario ya puso sus datos (antes de eso los módulos del libro muestran sus ejemplos)."""
    return bool(st.session_state.get("macizo_propio"))


def o_ejemplo(k, ejemplo):
    """Dato del macizo si ya se definió; si no, el del ejemplo del libro."""
    if not definido():
        st.session_state["_ejemplo"] = True                    # app.py avisa que la página muestra un ejemplo
        return ejemplo
    return type(ejemplo)(datos()[k])


def poner(**kw):
    m = datos()
    for k, v in kw.items():
        if v is None or (isinstance(v, float) and not math.isfinite(v)):
            continue
        if k in CAMPOS:
            d, a, b = CAMPOS[k][:3]
            v = min(max(v, a), b)
            v = int(round(v)) if isinstance(d, int) else float(v)
        elif k == "jn":
            v = min(JN, key=lambda x: abs(x - v))
        elif k == "jr":
            v = min(JR, key=lambda x: abs(x - v))
        else:
            continue
        m[k] = v
    st.session_state.macizo_propio = True


def _cambio(k, w):
    v = st.session_state.get(w)
    if v is not None:
        poner(**{k: v})


def campo(cont, k, etiqueta=None, suf="", **kw):
    """Campo ligado al macizo compartido: lo que se cambia aquí cambia en toda la app."""
    ss, m = st.session_state, datos()
    w = f"mz_{k}{suf}"                                        # suf: el mismo dato mostrado dos veces en una página
    ss[w] = valor(k)
    com = dict(key=w, on_change=_cambio, args=(k, w), **kw)
    if k in ("jn", "jr"):
        ops = JN if k == "jn" else JR
        return cont.selectbox(etiqueta or k.capitalize(), ops, **com)
    d, a, b, paso, lab, ayuda = CAMPOS[k]
    com.setdefault("help", ayuda)
    if k == "q":
        com["format"] = "%.3f"
    return cont.number_input(etiqueta or lab, a, b, step=paso, **com)


def sigma_t():
    m = datos()
    return m["st"] or round(m["ucs"] / 10, 1)


def vp():
    m = datos()
    return m["vp"] or 3500 + 1000 * math.log10(max(m["q"], 1e-3))


def ppv_critica():
    """σt·Vp/E en mm/s."""
    return sigma_t() * vp() / datos()["e"]


def aviso_q():
    m = datos()
    est = 9 * math.log(max(m["q"], 1e-3)) + 44
    if abs(est - m["rmr"]) > 15:
        st.warning(f"RMR = {m['rmr']} y Q = {m['q']:.2f} no concuerdan: ese Q equivale a un RMR de {est:.0f}. Revisa si falta actualizar uno.")
