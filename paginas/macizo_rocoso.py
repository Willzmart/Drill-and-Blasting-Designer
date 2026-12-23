import json

import streamlit as st

from calculos import cargas as c
from comun import estructuras
from comun import macizo as mz
from superficie import diseno as D

ss = st.session_state
m = mz.datos()


def _estimar():
    mz.poner(q=c.q_desde_rmr(m["rmr"]), gsi=m["rmr"] - 5)


def _a_superficie(con):
    S = ss.setdefault("S", D.nuevo())
    ss.setdefault("v", 0), ss.setdefault("na", 0), ss.setdefault("msg", "")
    o = dict(ucs=m["ucs"], densidad=m["gamma"], vp=mz.vp(), e=m["e"], st=mz.sigma_t(), rmr=m["rmr"], gsi=m["gsi"])
    if con:
        o["estructuras"] = dict(
            juntas=[dict(buzamiento=f["dip"], direccion_buzamiento=f["dipdir"], abertura_mm=f.get("abertura")) for f in estructuras.familias()],
            fallas=[dict(nombre=f["n"], buzamiento=f["d"], direccion_buzamiento=f["a"], espesor_m=f["e"], relleno=estructuras.REL[f["r"]],
                         friccion=f["phi"], x_m=0, y_m=0) for f in estructuras.fallas()])
    D.importar_macizo(S, json.dumps(o))
    ss.v += 1
    ss.aviso_mz = "Datos copiados a Superficie." + (" Las fallas llegan con su orientación; ponles su posición en el banco." if con else "")


def _de_superficie():
    S = ss.S
    mz.poner(ucs=S["ucs"], gamma=S["sg"], vp=S["vp"], e=S["E"], st=S["st"], rmr=S["rmr"], gsi=S["gsi"])
    ss.aviso_mz = "Datos traídos de Superficie."


st.title("Macizo rocoso", anchor=False)
st.caption("Estos datos alimentan la malla, las vibraciones y el sostenimiento. Se escriben una sola vez.")
if "aviso_mz" in ss:
    st.success(ss.pop("aviso_mz"))
if not mz.definido():
    st.info("Son valores iniciales de ejemplo. Al cambiar cualquiera, los módulos del libro dejan de mostrar sus ejemplos y usan tus datos.")
    st.button("Usar estos valores tal como están", on_click=lambda: mz.poner(rmr=m["rmr"]))
st.subheader("Calidad", anchor=False)
cc = st.columns(3)
for i, k in enumerate(("rmr", "gsi", "rqd", "q")):
    mz.campo(cc[i % 3], k)
mz.campo(cc[1], "jn", "Jn (familias de juntas)")
mz.campo(cc[2], "jr", "Jr (rugosidad)")
mz.aviso_q()
c1, c2 = st.columns(2)
c1.button("Estimar Q y GSI con el RMR", on_click=_estimar, width="stretch", help="Q = e^((RMR − 44)/9) y GSI = RMR − 5.")
c2.page_link(ss._pags["clasif"], label="Calcular RMR, Q o GSI paso a paso", icon=":material/arrow_forward:")
st.subheader("Roca intacta", anchor=False)
cc = st.columns(3)
for i, k in enumerate(("ucs", "st", "e", "gamma", "vp", "nu")):
    mz.campo(cc[i % 3], k)
st.subheader("Labor", anchor=False)
cc = st.columns(3)
for i, k in enumerate(("prof", "k", "rumbo")):
    mz.campo(cc[i], k)
st.subheader("Daño por voladura", anchor=False)
cc = st.columns(4)
for i, k in enumerate(("hp_k", "hp_a", "f_dano", "f_rot")):
    mz.campo(cc[i], k)
cc = st.columns(3)
v = mz.ppv_critica()
cc[0].metric("VPP crítica = σt·Vp/E", f"{v:,.0f} mm/s")
cc[1].metric("Umbral de daño", f"{v * m['f_dano']:,.0f} mm/s")
cc[2].metric("Umbral de rotura", f"{v * m['f_rot']:,.0f} mm/s")
st.caption("El módulo de vibraciones del libro usa otra forma, Vcrit = 0.1·σci·Vp/Ei, con el módulo de la roca intacta. Si aquí pones el "
           "módulo del macizo, los dos valores no coincidirán.")
st.subheader("Superficie", anchor=False)
st.caption("El tajo y la labor pueden estar en rocas distintas, por eso se copian solo cuando lo pides.")
con = st.toggle("Incluir familias y fallas", value=False, help="Reemplaza las que ya tenga el diseño de superficie.")
c1, c2 = st.columns(2)
c1.button("Copiar a Superficie", on_click=_a_superficie, args=(con,), width="stretch")
c2.button("Traer de Superficie", on_click=_de_superficie, width="stretch", disabled="S" not in ss)
