import streamlit as st

from comun.macizo import o_ejemplo
from calculos import cimbras as ci
from calculos import madera as md
from calculos import dibujo3d
from vistas.dibujo import ver
from vistas.comun import metric_row, veredicto


def render():
    st.title("Sostenimiento con madera")
    t1, t2 = st.tabs(["Cuadros", "Puntales y Jack Pot"])

    with t1:
        cc = st.columns(3)
        lc = cc[0].number_input("Ancho Lc (m)", 1.0, 6.0, 2.4, 0.1)
        ly = cc[1].number_input("Altura del poste Ly (m)", 1.0, 6.0, 2.4, 0.1)
        a = cc[2].number_input("Espaciamiento a (m)", 0.3, 3.0, 1.0, 0.1)
        cc = st.columns(3)
        gamma = cc[0].number_input("γ (t/m³)", 1.5, 5.0, o_ejemplo("gamma", 2.7), 0.05)
        modo = cc[1].radio("Factor α", ["Directo", "Desde RMR (Cuadro 14)"])
        if modo == "Directo":
            alfa = cc[2].number_input("α (factor de Biron)", 0.1, 3.0, 0.70, 0.05)
        else:
            rmr = cc[2].number_input("RMR", 0, 100, o_ejemplo("rmr", 30))
            alfa = ci.alfa_cuadro14(rmr)
        cc = st.columns(3)
        ssf = cc[0].number_input("σ adm. flexión (kg/cm²)", 50.0, 600.0, 280.0)
        tad = cc[1].number_input("τ adm. corte (kg/cm²)", 5.0, 100.0, 30.0)
        k = cc[2].selectbox("K longitud efectiva", [0.5, 0.7, 1.0, 2.0], index=2)

        base = md.cuadro_madera(alfa, lc, ly, gamma, a, ssf, tad, k)
        metric_row([("qt (kg/m)", f"{base.qt_kg_m:,.0f}"), ("Reacción Va (kg)", f"{base.va:,.0f}"),
                    ("Mu (kg·m)", f"{base.mu / 100:,.0f}"), ("Ø requerido", f"{base.dc_req:.1f} cm")])
        sugerido = md.diametro_comercial(base.dc_req)
        pulg = st.slider("Diámetro a verificar (pulgadas)", 4, 16, min(max(sugerido, 4), 16))
        r = md.cuadro_madera(alfa, lc, ly, gamma, a, ssf, tad, k, d_usado_cm=pulg * md.PULG)
        metric_row([("τ con destaje (kg/cm²)", f"{r.tau:.1f}"), ("λ", f"{r.lam:.1f}"), ("ω", f"{r.omega:.2f}"),
                    ("σ tensión / compresión", f"{r.sigma_tension:.0f} / {r.sigma_compresion:.0f}")])
        veredicto(r.corte_ok, f"Corte en el destaje: {r.tau:.1f} ≤ {tad:.0f} kg/cm²" if r.corte_ok
                  else f"Falla por corte en el destaje ({r.tau:.1f} > {tad:.0f} kg/cm²)")
        veredicto(r.poste_ok, f'Poste Ø {pulg}" resiste flexión + flambeo' if r.poste_ok
                  else f'Poste Ø {pulg}" falla: aumentar el diámetro o reducir el espaciamiento')
        ver(dibujo3d.cuadros(lc, ly, a, pulg, alfa * lc), "v3_cuadros")
        st.caption("ω se toma de la tabla con λ (filas = decenas, columnas = unidades) e interpolando. "
                   "El ejemplo 12 entra a la tabla con el radio de giro como columna (ω = 1.44); con λ = 42 sale ω ≈ 1.39.")

    with t2:
        cc = st.columns(3)
        rmr = cc[0].number_input("RMR de la caja techo", 0, 100, o_ejemplo("rmr", 45))
        e = cc[1].number_input("Espaciamiento de puntales E (m)", 0.5, 4.0, 1.5, 0.1)
        gamma2 = cc[2].number_input("γ (t/m³) ", 1.5, 5.0, o_ejemplo("gamma", 2.7), 0.05)
        cc = st.columns(3)
        buz = cc[0].number_input("Buzamiento de la veta (°)", 0.0, 90.0, 35.0)
        alt = cc[1].number_input("Altura de minado (cm)", 50.0, 600.0, 160.0, 10.0)
        dp = cc[2].number_input("Ø del puntal (pulg)", 3.0, 16.0, 8.0, 0.5)
        scm = st.number_input("σ adm. compresión del eucalipto (kg/cm²)", 50.0, 400.0, 206.0)
        p = md.puntal(rmr, e, gamma2, buz, alt, dp * md.PULG, scm)
        metric_row([("ht (m)", f"{p.ht:.2f}"), ("Block muerto (t)", f"{p.p_bloque:.2f}"),
                    ("P·cosθ axial (t)", f"{p.p_axial:.2f}"), ("P·senθ (t)", f"{p.p_tangencial:.2f}")])
        metric_row([("λ", f"{p.lam:.1f}"), ("ω", f"{p.omega:.2f}"), ("σ actuante (kg/cm²)", f"{p.sigma:.1f}"),
                    ("FS", f"{p.fs:.1f}")])
        veredicto(p.fs >= 1.5, f"Puntal de {dp}\" {'adecuado' if p.fs >= 1.5 else 'insuficiente'} (FS = {p.fs:.1f})")
        ver(dibujo3d.puntales(buz, alt / 100, e, dp, p.ht), "v3_puntales", "Los puntales se dibujan normales a las cajas.")
        st.subheader("Jack Pot")
        metric_row([("Carga máx. del puntal (t)", f"{p.p_max:.1f}"), ("Presión máx. de inflado (MPa)", f"{p.inflado_mpa:.1f}"),
                    ("Jack Pot sugerido", f"{p.jack_pot} mm" if p.jack_pot else "> 260 mm")])
        st.caption("Jack Pot: el diámetro comercial inmediato superior al del puntal (140, 160, 175, 190, 220, 260 mm).")
