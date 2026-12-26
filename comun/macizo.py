"""Macizo rocoso: el único lugar donde se escribe la roca. Lo leen la voladura subterránea y de superficie, las vibraciones, el
sostenimiento, los taludes y los elementos finitos.

Dominios: "" la roca de la labor (el mineral si hay cajas), "ct_" caja techo, "cp_" caja piso y "su_" superficie. Las cajas y la
roca de superficie solo se usan si se activan; si no, todo sale de la primera.
"""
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
    jsf=(0.0, 0.0, 1.0, 0.05, "JSF (0 = según el RMR)", "Factor de juntas de Carpio, Tabla 01: 1.0 con RMR mayor de 60, 0.9 hasta 40, 0.8 hasta 20 y 0.7 por debajo."),
    hd=(5.0, 1.0, 10.0, 0.5, "Dureza de Mohs", "Entra en el índice de volabilidad de la voladura de superficie."),
    mi=(15.0, 1.0, 40.0, 1.0, "mi (Hoek–Brown)", "Constante de la roca intacta. Orientativo: lutita 6, caliza 10, andesita 25, granito 32. Se usa en taludes."),
    cajas=(0, 0, 1, 1, "Cajas distintas del mineral", None),
    donde=(0, 0, 2, 1, "La labor se excava en", None),
    su_propia=(0, 0, 1, 1, "La superficie está en otra roca", None),
)
_DOM = {  # valores iniciales de cada dominio; rango, paso, etiqueta y ayuda son los del campo principal
    "ct_": dict(rmr=40, gsi=35, rqd=40, ucs=45.0, gamma=2.70, q=0.6, e=20.0, st=0.0, nu=0.25, vp=0.0, jsf=0.0),
    "cp_": dict(rmr=55, gsi=50, rqd=65, ucs=80.0, gamma=2.70, q=3.0, e=35.0, st=0.0, nu=0.25, vp=0.0, jsf=0.0),
    "su_": dict(rmr=None, gsi=None, rqd=75, ucs=110.0, gamma=2.60, e=50.0, st=0.0, nu=0.25, vp=4500.0, hd=5.0, mi=15.0)}
CAMPOS |= {p + k: (v, *CAMPOS[k][1:]) for p, d in _DOM.items() for k, v in d.items()}
CAMPOS |= dict(su_ucs=(110.0, 1.0, 500.0, 5.0, *CAMPOS["ucs"][4:]), su_gamma=(2.6, 1.0, 6.0, 0.01, *CAMPOS["gamma"][4:]), su_e=(50.0, 1.0, 200.0, 1.0, *CAMPOS["e"][4:]),
               su_st=(0.0, 0.0, 50.0, 0.5, *CAMPOS["st"][4:]), su_vp=(4500.0, 300.0, 9000.0, 50.0, "Vp medida (m/s)", None))
ENTEROS = ("rmr", "gsi", "rqd")
DONDE = ("Mineral", "Caja techo", "Caja piso")
JN = [0.5, 1, 2, 3, 4, 6, 9, 12, 15, 20]
JR = [0.5, 1, 1.5, 2, 3, 4]


def datos():
    ss = st.session_state
    if "cajas" not in ss.get("macizo", ()):
        ss.macizo = {k: c[0] for k, c in CAMPOS.items() if c[0] is not None} | dict(jn=9, jr=3) | ss.get("macizo", {})
    return ss.macizo


def actual(donde=None):
    """Datos de la roca donde se excava la labor: los del macizo, con las propiedades de la caja si la labor va en ella."""
    m = datos()
    i = (m["donde"] if donde is None else donde) if m["cajas"] else 0
    p = ("", "ct_", "cp_")[i]
    return {**m, **{k: m[p + k] for k in _DOM[p]}} if p else m


def superficie():
    """Roca del tajo, la cantera o el talud: la misma de la labor o la propia, si se activó."""
    m = datos()
    if not m["su_propia"]:
        return m | dict(vp=float(round(vp(m))), st=sigma_t(m))
    o = {**m, **{k: m.get("su_" + k) for k in _DOM["su_"]}}
    return o | dict(st=sigma_t(o))


def separar_superficie():
    """Al activar la roca propia de superficie, parte de los datos de la labor."""
    m = datos()
    if m["su_propia"]:
        return
    o = superficie() | dict(st=m["st"])                       # 0 sigue a σci
    poner(su_propia=1, **{"su_" + k: o[k] for k in _DOM["su_"]})


def valor(k):
    m = datos()
    return m["rumbo"] if k.startswith("rumbo") and m.get(k) is None else m.get(k)


def definido():
    """True cuando el usuario ya puso sus datos (antes de eso los módulos del libro muestran sus ejemplos)."""
    return bool(st.session_state.get("macizo_propio"))


def o_ejemplo(k, ejemplo, donde=None):
    """Dato del macizo si ya se definió; si no, el del ejemplo del libro."""
    if not definido():
        st.session_state["_ejemplo"] = True                    # app.py avisa que la página muestra un ejemplo
        return ejemplo
    st.session_state["_del_macizo"] = True                     # app.py pone el enlace para editarlos
    return type(ejemplo)(actual(donde)[k])


def fijo():
    """Para `disabled`: con el macizo ya definido, los módulos solo lo leen."""
    return definido()


def poner(**kw):
    m = datos()
    for k, v in kw.items():
        if v is None or (isinstance(v, float) and not math.isfinite(v)):
            continue
        if k in CAMPOS:
            d, a, b = CAMPOS[k][:3]
            v = min(max(v, a), b)
            v = int(round(v)) if isinstance(d, int) or k.split("_")[-1] in ENTEROS else float(v)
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
    if k.endswith("q"):
        com["format"] = "%.3f"
    if d is None and not k.startswith("rumbo"):
        com.update(value=None, placeholder="Sin dato")
    return cont.number_input(etiqueta or lab, a, b, step=paso, **com)


def interruptor(cont, k, etiqueta, **kw):
    w = f"mz_{k}"
    st.session_state[w] = bool(datos()[k])
    return cont.toggle(etiqueta, key=w, on_change=_cambio, args=(k, w), **kw)


def elegir_donde(cont, suf=""):
    """Roca en la que se excava la labor. Solo aparece si las cajas son distintas del mineral."""
    if not datos()["cajas"]:
        return "Mineral"
    w = f"mz_donde{suf}"
    st.session_state[w] = datos()["donde"]
    return DONDE[cont.selectbox("La labor se excava en", range(3), format_func=DONDE.__getitem__, key=w, on_change=_cambio, args=("donde", w),
                                help="Avances, chimeneas y piques usan la roca donde se excavan; por ejemplo, una rampa en la caja piso. Vale también para su sostenimiento.")]


def _num(v, d=0):
    return "sin dato" if v is None else f"{v:.{d}f}"


def texto(m, claves=("ucs", "gamma", "e", "st", "rmr", "gsi", "rqd", "q")):
    f = dict(ucs=lambda: f"σci {_num(m['ucs'])} MPa", gamma=lambda: f"{_num(m['gamma'], 2)} t/m³", e=lambda: f"E {_num(m['e'])} GPa", st=lambda: f"σt {_num(sigma_t(m), 1)} MPa",
             nu=lambda: f"ν {_num(m['nu'], 2)}", vp=lambda: f"Vp {_num(vp(m))} m/s", rmr=lambda: f"RMR {_num(m['rmr'])}", gsi=lambda: f"GSI {_num(m['gsi'])}",
             rqd=lambda: f"RQD {_num(m['rqd'])} %", q=lambda: f"Q {_num(m['q'], 2)}", jsf=lambda: f"JSF {jsf(m):g}", jn=lambda: f"Jn {m['jn']:g}", jr=lambda: f"Jr {m['jr']:g}",
             hd=lambda: f"Mohs {_num(m['hd'], 1)}", mi=lambda: f"mi {_num(m['mi'])}")
    return " · ".join(f[k]() for k in claves)


def enlace(cont=st, etiqueta="Editar en Macizo rocoso"):
    cont.page_link(st.session_state._pags["macizo"], label=etiqueta, icon=":material/landscape:")


def resumen(cont, m, claves=("ucs", "gamma", "e", "st", "rmr", "gsi", "rqd", "q"), titulo="Roca"):
    """La roca en uso, solo para leer, con el enlace para cambiarla."""
    cont.markdown(f"**{titulo}:** {texto(m, claves)}")
    if not definido():
        cont.caption("Son valores iniciales de ejemplo, no los de tu mina.")
    enlace(cont)


def sigma_t(m=None):
    m = m or datos()
    return m["st"] or round(m["ucs"] / 10, 1)


def vp(m=None):
    m = m or datos()
    return m["vp"] or 3500 + 1000 * math.log10(max(m["q"], 1e-3))


def jsf(m=None):
    m = m or datos()
    r = m["rmr"]
    return m["jsf"] or (1.0 if r > 60 else 0.9 if r > 40 else 0.8 if r > 20 else 0.7)


def ppv_critica(m=None):
    """σt·Vp/E en mm/s."""
    m = m or datos()
    return sigma_t(m) * vp(m) / m["e"]


def aviso_q(m=None):
    m = m or datos()
    est = 9 * math.log(max(m["q"], 1e-3)) + 44
    if abs(est - m["rmr"]) > 15:
        st.warning(f"RMR = {m['rmr']} y Q = {m['q']:.2f} no concuerdan: ese Q equivale a un RMR de {est:.0f}. Revisa si falta actualizar uno.")
