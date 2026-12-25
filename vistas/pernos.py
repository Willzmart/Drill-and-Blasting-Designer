import pandas as pd
import streamlit as st

from calculos import cargas as c
from calculos import pernos as p
from comun.macizo import datos, definido
from nucleo import evidencia as ev
from calculos.dibujo import Sostenimiento
from vistas import dibujo
from vistas.dibujo import metric_row, num


def render():
    ss = st.session_state
    st.title("Pernos de anclaje")
    t1, t2, t3, t4 = st.tabs(["Helicoidal", "Fricción", "Corte por torsión", "Diseño de malla"])

    # ---------------------------------------------- Helicoidal
    with t1:
        col1, col2 = st.columns(2)
        acero = col1.selectbox("Acero", list(p.ACEROS_HELICOIDAL), index=1)
        fy = p.ACEROS_HELICOIDAL[acero]
        dp = col2.selectbox("Diámetro del perno (mm)", [19, 22, 25], index=0)
        cementante = col1.radio("Cementante", ["Lechada", "Cartucho / resina"])
        d_rec = p.diametro_taladro_recomendado(dp, cementante == "Lechada")
        dt = col2.number_input("Diámetro del taladro (mm)", 20.0, 80.0, float(d_rec))
        st.caption(f"Recomendado: {d_rec:.0f} mm (perno + {18 if cementante == 'Lechada' else 15} mm)")
        lp_total = col1.number_input("Longitud del perno (m)", 0.5, 6.0, max(2.1, ss.long_min_perno + 0.1), 0.1)
        fc = col2.number_input("f'c de la lechada (kg/cm²)", 100.0, 500.0, 285.0, 5.0)
        lp_cm = (lp_total - 0.10) * 100  # 10 cm para platina y tuerca

        if dt <= dp + 3:
            st.error(f"El taladro de {dt:.0f} mm no deja espacio para la lechada alrededor del perno de {dp} mm. Usa {d_rec:.0f} mm.")
            dt = float(dp + 4)
        r = p.perno_helicoidal(dp, fy, lp_cm, dt, fc)
        metric_row([("Área (cm²)", f"{r.area:.2f}"), ("Capacidad T1 (t)", f"{r.capacidad_kg / 1000:.2f}"),
                    ("Long. desarrollo (cm)", f"{r.long_desarrollo:.0f}")])
        metric_row([("τ mínima (kg/cm²)", f"{r.tau_min:.2f}"), ("τ lechada 0.1f'c", f"{r.tau_lechada:.1f}"),
                    ("Long. efectiva (cm)", f"{lp_cm:.0f}")])
        if r.adherencia_ok:
            st.success("La lechada desarrolla la adherencia necesaria para que el acero llegue a fluencia.")
        else:
            st.error("La adherencia de la lechada es menor que la mínima: subir f'c o la longitud.")
        if lp_total < ss.long_min_perno:
            st.warning(f"El perno es más corto que la longitud mínima de {ss.long_min_perno:.2f} m de la zona plástica.")

        with st.expander("Lechada de cemento"):
            ac = st.number_input("Relación a/c", 0.25, 0.6, 0.305, 0.005, format="%.3f")
            le = p.lechada(dt, dp, lp_cm, ac)
            metric_row([("Lechada/taladro (L)", f"{le.volumen_taladro_l:.2f}"),
                        ("Agua/bolsa (L)", f"{le.agua_por_bolsa_l:.1f}"),
                        ("Taladros/bolsa", f"{le.taladros_por_bolsa:.1f}")])
            if ac < 0.305:
                st.warning("El libro recomienda a/c ≥ 0.305 para lograr f'c ≥ 285 kg/cm².")
        if st.button("Usar este perno en el diseño de malla", width="stretch", key="u1"):
            ss.capacidad_t = r.capacidad_kg / 1000
            st.toast(f"Capacidad = {ss.capacidad_t:.2f} t")

    # ---------------------------------------------- Fricción
    with t2:
        tipo = st.selectbox("Tipo de perno", list(p.PERNOS_FRICCION) + ["Personalizado"])
        base = p.PERNOS_FRICCION.get(tipo, dict(d_ext_mm=39.0, t_mm=2.0, fy=4200.0))
        cc = st.columns(3)
        dext = cc[0].number_input("Ø instalado (mm)", 20.0, 80.0, base["d_ext_mm"])
        esp_t = cc[1].number_input("Espesor (mm)", 0.5, 6.0, base["t_mm"])
        fyf = cc[2].number_input("fy (kg/cm²)", 2000.0, 7000.0, base["fy"])
        rf_ = p.perno_tubular(dext, esp_t, fyf)
        metric_row([("Área de acero (cm²)", f"{rf_.area:.2f}"),
                    ("Capacidad (t)", f"{rf_.capacidad_kg / 1000:.2f}"),
                    ("t por cm² de acero", f"{rf_.capacidad_por_cm2:.2f}")])
        st.caption("Es la capacidad del acero. Si la adherencia da menos, manda la adherencia.")
        with st.expander("Adherencia medida en ensayos de arranque", expanded=True):
            ca = st.columns(2)
            ta = ca[0].selectbox("Perno ensayado", ev.TIPOS_ADH, index=1)
            ra = ca[1].number_input("RMR de la roca", 5, 100, int(datos()["rmr"]) if definido() else 45)
            la = ca[0].number_input("Longitud anclada fuera de la zona suelta (m)", 0.1, 6.0, 1.5, 0.1)
            gi = ca[1].selectbox("Giro del perno al instalarlo", list(ev.GIRO))
            tm, nota = ev.adherencia(ta, ra)
            if tm is None:
                st.warning("Sin valor: " + nota + ". Haz ensayos de arranque.")
            else:
                adh = tm * la * ev.GIRO[gi]
                metric_row([("Adherencia (t/m)", f"{tm:.2f}"), ("Por adherencia (t)", f"{adh:.2f}"), ("Capacidad que manda (t)", f"{min(adh, rf_.capacidad_kg / 1000):.2f}")])
                st.caption(nota + ". El giro sale de 211 pernos de 2.4 m: 11.06 t sin giro, 7.87 t con más de 90° y 6.24 t con más de 180°.")
                if adh < rf_.capacidad_kg / 1000:
                    st.info("La adherencia controla: el perno deslizaría antes de que el acero fluya.")
                if st.button("Usar la capacidad que manda en el diseño de malla", width="stretch", key="u3"):
                    ss.capacidad_t = min(adh, rf_.capacidad_kg / 1000)
                    st.toast(f"Capacidad = {ss.capacidad_t:.2f} t")
            st.caption("Son valores de otras minas para empezar. Los reemplazan tus ensayos: 90 % de los pernos debe alcanzar el valor de diseño.")
        with st.expander("Capacidad de bolsa de las mallas metálicas"):
            st.dataframe(pd.DataFrame([{"Malla": k, "Bolsa (t)": x} for k, x in ev.BOLSA.items()]), hide_index=True, width="stretch")
            st.caption("Pakalnis y otros (2007), tabla 3.")
        with st.expander("Fuerza de fricción (Hakansson y Li, 1997)"):
            fc_ = st.columns(2)
            lf = fc_[0].number_input("Longitud efectiva (m)", 0.5, 6.0, 2.0)
            qf = fc_[1].number_input("Tensión de contacto q (MPa)", 0.01, 30.0, 0.5)
            phi = fc_[0].number_input("Ángulo de fricción ϕ (°)", 5.0, 60.0, 30.0)
            ii = fc_[1].number_input("Rugosidad del taladro i (°)", 0.0, 30.0, 5.0)
            ff = p.fuerza_friccion_t(dext, lf, qf, phi, ii)
            st.metric("Fuerza de fricción (t)", f"{ff:.2f}")
            if ff < rf_.capacidad_kg / 1000:
                st.info("La fricción controla: el perno deslizaría antes de que el acero fluya.")
        if st.button("Usar este perno en el diseño de malla", width="stretch", key="u2"):
            ss.capacidad_t = rf_.capacidad_kg / 1000
            st.toast(f"Capacidad = {ss.capacidad_t:.2f} t")

    # ---------------------------------------------- Torsión
    with t3:
        cc = st.columns(2)
        tubular = cc[0].radio("Sección", ["Tubular (Split Set, Swellex…)", "Maciza (helicoidal)"])
        dext_t = cc[1].number_input("Ø exterior (mm) ", 10.0, 80.0, 39.5)
        tt = cc[1].number_input("Espesor (mm) ", 0.5, 6.0, 2.4) if tubular.startswith("Tub") else None
        fy_t = cc[0].number_input("fy del acero (kg/cm²)", 2000.0, 7000.0, 4200.0)
        lp_t = cc[1].number_input("Longitud efectiva (cm)", 50.0, 600.0, 200.0)
        bloque = cc[0].number_input("Peso del bloque (kg)", 0.0, 50000.0, 2250.0, 50.0)
        rt = p.torsion_perno(dext_t, fy_t, lp_t, tt, bloque)
        metric_row([("J (cm⁴)", f"{rt.j:.3f}"), ("Carga máx. al corte (t)", f"{rt.p_max_kg / 1000:.2f}"),
                    ("Giro a la falla (°)", f"{rt.angulo_falla_deg:.1f}")])
        (st.success if rt.estable else st.error)(
            f"Bloque de {bloque / 1000:.2f} t → {'estable' if rt.estable else 'falla por corte'} "
            f"(giro estimado {rt.angulo_actual_deg:.1f}°)")
        st.caption("τmax = 0.5·fy y factor 0.53 para elementos a corte, como en el libro.")

    # ---------------------------------------------- Malla
    with t4:
        cc = st.columns(2)
        w = cc[0].number_input("Peso a sostener (t/m de avance)", 0.1, 500.0, float(ss.peso_t_m))
        cap = cc[1].number_input("Capacidad del perno (t)", 0.5, 50.0, float(ss.capacidad_t))
        fs = cc[0].number_input("Factor de seguridad", 1.0, 5.0, 2.0, 0.1)
        ancho_s = cc[1].number_input("Ancho a sostener (m)", 1.0, 40.0, 6.0, 0.5,
                                     help="El libro usa el ancho de la labor. Para incluir hastiales usa el perímetro.")
        largo = st.number_input("Longitud de la labor (m)", 1.0, 10000.0, 300.0, 10.0)
        mz = p.diseno_malla(w, cap, fs, ancho_s, largo)
        metric_row([("Pernos/m", f"{mz.pernos_por_m:.2f} → {mz.pernos_por_m_redondeado}"),
                    ("Densidad (pernos/m²)", f"{mz.densidad:.2f}"),
                    ("Malla cuadrada (m)", f"{mz.espaciamiento:.2f} × {mz.espaciamiento:.2f}")])
        metric_row([("Pernos en total", f"{mz.total:,}"), ("FS con redondeo", f"{mz.fs_real:.2f}"),
                    ("Long. mínima (m)", f"{ss.long_min_perno:.2f}")])
        if mz.espaciamiento < 0.8:
            st.warning("Espaciamiento muy cerrado: conviene un perno de mayor capacidad u otro sostenimiento.")
        with st.expander("Ver la malla dibujada", expanded=True):
            cc = st.columns(3)
            b_d = cc[0].number_input("Ancho de la labor (m)", 1.0, 40.0, float(ancho_s), 0.1, key="bd_p")
            h_d = cc[1].number_input("Alto de la labor (m)", 1.0, 40.0, max(float(ancho_s), 3.0), 0.1, key="hd_p")
            lp_d = cc[2].number_input("Longitud del perno (m)", 0.5, 12.0, max(2.1, float(ss.long_min_perno) + 0.1), 0.1, key="lp_p")
            if h_d < b_d / 2:
                st.warning("Para dibujar, la altura debe ser al menos la mitad del ancho.")
            else:
                dibujo.mostrar(Sostenimiento(b_d, h_d, pernos_long=lp_d, pernos_esp=mz.espaciamiento,
                                             titulo=f"Malla {mz.espaciamiento:.2f} × {mz.espaciamiento:.2f} m"), "pernos")
