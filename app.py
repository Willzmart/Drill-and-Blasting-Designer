"""Voladura y sostenimiento: una sola app para minería subterránea y superficial.

Ejecutar:  streamlit run app.py
"""
import streamlit as st

from comun import memoria

memoria.instalar()
from vistas import (altos_esfuerzos, arcos_noruegos, cable_bolting, cargas, cimbras, clasificacion, discontinuidades, labor,  # noqa: E402
                    madera, mathews, pernos, shotcrete, taladros_largos, vibraciones)

ss = st.session_state
for k, v in dict(sigma_1=32.0, sigma_2=16.0, peso_t_m=9.18, capacidad_t=15.0, long_min_perno=1.85, presion_labor=8.0).items():
    ss.setdefault(k, v)

PIE = "Prototipo académico. Todo diseño debe revisarlo un ingeniero responsable antes de usarse en operación."
SOST = {"cargas": (cargas, "Cargas sobre la excavación", "download"), "pernos": (pernos, "Pernos de anclaje", "push_pin"),
        "cimbras": (cimbras, "Cimbras", "door_open"), "shotcrete": (shotcrete, "Shotcrete", "format_paint"),
        "madera": (madera, "Madera", "forest"), "altos": (altos_esfuerzos, "Altos esfuerzos", "bolt"),
        "mathews": (mathews, "Mathews (tajeos)", "show_chart"), "cable": (cable_bolting, "Cable bolting", "cable"),
        "arcos": (arcos_noruegos, "Arcos noruegos", "architecture")}


def _vista(mod, compartidos=False):
    def render():
        mod.render()
        if compartidos:
            st.divider()
            st.caption(f"Valores que se pasan entre módulos: σ1 = {ss.sigma_1:.2f} MPa · σ2 = {ss.sigma_2:.2f} MPa · peso a sostener = "
                       f"{ss.peso_t_m:.2f} t/m · perno mínimo = {ss.long_min_perno:.2f} m · capacidad del perno = {ss.capacidad_t:.2f} t. "
                       "1 t = 9.81 kN (el libro redondea a 10 kN).")
        st.caption(PIE)
    return render


def _p(mod, titulo, url, icono, comp=False):
    return st.Page(_vista(mod, comp), title=titulo, url_path=url, icon=f":material/{icono}:")


P = dict(inicio=st.Page("paginas/inicio.py", title="Inicio", icon=":material/home:", default=True),
         macizo=st.Page("paginas/macizo_rocoso.py", title="Macizo rocoso", url_path="macizo", icon=":material/landscape:"),
         clasif=_p(clasificacion, "Clasificación (RMR, Q, GSI)", "clasificacion", "straighten"),
         disc=_p(discontinuidades, "Discontinuidades y fallas", "discontinuidades", "layers"),
         malla=st.Page("paginas/subterranea.py", title="Malla y voladura", url_path="malla", icon=":material/grid_on:"),
         vib=_p(vibraciones, "Vibraciones", "vibraciones", "vibration"),
         tl=_p(taladros_largos, "Taladros largos (libro)", "taladros-largos", "vertical_align_bottom"),
         labor=_p(labor, "Diseño de la labor", "labor", "foundation", True),
         superficie=st.Page("paginas/superficie.py", title="Voladura de superficie", url_path="superficie", icon=":material/terrain:"),
         vibsup=st.Page("paginas/vibraciones_sup.py", title="Vibraciones de superficie", url_path="vibraciones-superficie", icon=":material/vibration:"),
         taludes=st.Page("paginas/taludes.py", title="Sostenimiento de taludes", url_path="taludes", icon=":material/landslide:"))
for k, (mod, tit, ic) in SOST.items():
    P[k] = _p(mod, tit, k, ic, True)
pg = st.navigation({"": [P["inicio"]], "Macizo": [P["macizo"], P["clasif"], P["disc"]], "Voladura subterránea": [P["malla"], P["vib"], P["tl"]],
                    "Sostenimiento": [P["labor"], *(P[k] for k in SOST)], "Superficie": [P["superficie"], P["vibsup"], P["taludes"]]}, position="top")
st.set_page_config(page_title=f"{pg.title} · Voladura y sostenimiento", page_icon=":material/construction:",
                   layout="wide" if pg.url_path in ("malla", "superficie") else "centered",
                   initial_sidebar_state="collapsed" if pg.url_path == "superficie" else "auto")
ss["_pags"] = P
if memoria.entrar(pg.url_path or "inicio") and pg.url_path == "superficie" and "v" in ss:
    ss.v += 1                                                  # rehace las tablas de superficie con sus datos actuales
pg.run()
