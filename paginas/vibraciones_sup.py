"""Vibraciones y onda aérea de la voladura de superficie."""
import io
import math

import numpy as np
import pandas as pd
import streamlit as st

from comun import sup
from comun.memoria import tabla
from superficie import graficos_vt as G
from superficie import motor as M
from superficie import vibra as V
from superficie.diseno import fx

ss = st.session_state
S, R = sup.datos()
INV = {v: k for k, v in V.NORMAS.items()}
COL = ["Punto", "Distancia (m)", "Azimut (°)", "Criterio", "Frecuencia (Hz)", "Límite propio (mm/s)"]


def _usar_ley(K, n):
    S["Kv"], S["nv"] = M.r(K, 1), M.r(n, 3)
    ss.v += 1
    ss.aviso_sup = "La ley ya se usa en toda la parte de superficie."


def _usar_punto(D, f, nor):
    S["dist"], S["frec"] = float(D), float(f)
    if nor in ("us", "d1", "d2", "d3"):
        S["nor"] = nor
    ss.aviso_sup = "Punto copiado a «Salida» del diseño de voladura."


def _usar_ms(a, b):
    S["trb"], S["trf"] = float(a), float(b)
    ss.aviso_sup = f"Diseño actualizado: {a:g} ms entre taladros y {b:g} ms entre filas."


st.title("Vibraciones de superficie", anchor=False)
sup.avisos()
if R.aux or not R.ok:
    st.info("El tipo de voladura elegido no tiene una malla secuenciada. Elige otro, o corrige el diseño, en «Voladura de superficie».")
    st.page_link(ss._pags["superficie"], label="Ir al diseño", icon=":material/arrow_back:")
    st.stop()
Q, K, n = R.sq.mic, S["Kv"], S["nv"]
st.caption(f"Usa el diseño actual: {len(R.todos)} taladros y {fx(Q, 0)} kg en la ventana de 8 ms más cargada. Ley del sitio: PPV = {fx(K, 0)}·(D/√Q)^−{fx(n, 2)}.")
if (K, n) == (1400, 1.6):
    st.warning("K = 1400 y n = 1,6 son del ejemplo del manual, no de tu mina. Calíbralos en «Ley del sitio» antes de decidir con estos resultados.")
t1, t2, t3, t4, t5 = st.tabs(["Puntos a proteger", "Ley del sitio", "Onda elemental y retardos", "Onda aérea", "Daño al talud"])

# ================================================================ PUNTOS
with t1:
    C = st.column_config
    st.caption("La distancia va al taladro más próximo. El azimut es la dirección desde la voladura hacia el punto.")
    base = lambda: pd.DataFrame([["Vivienda", float(S["dist"]), 0., V.NORMAS["us"], float(S["frec"]), None], ["Talud final", 60., (S["az"] + 180.) % 360, V.NORMAS["ta"], 30., None]],
                                columns=COL).astype({COL[5]: float})
    d = tabla("vs_pts", base, num_rows="dynamic", hide_index=True, width="stretch", column_config={
        COL[0]: C.TextColumn(max_chars=24), COL[1]: C.NumberColumn(min_value=1., max_value=20000., required=True), COL[2]: C.NumberColumn(min_value=0., max_value=360., default=0.),
        COL[3]: C.SelectboxColumn(options=list(INV), default=V.NORMAS["us"], required=True), COL[4]: C.NumberColumn(min_value=1., max_value=200., default=15.),
        COL[5]: C.NumberColumn(min_value=.1, max_value=5000.)})
    pts = []
    for i, r in enumerate(d.to_dict("records")):
        D = r[COL[1]]
        if not pd.notna(D) or D <= 0 or r[COL[3]] not in INV:
            continue
        nor, f = INV[r[COL[3]]], r[COL[4]] if pd.notna(r[COL[4]]) else 15.
        lim = V.limite(nor, f, D, r[COL[5]] if pd.notna(r[COL[5]]) else None)
        v = M.ppv(D, Q, K, n)
        pts.append(M.N(n=r[COL[0]] if isinstance(r[COL[0]], str) and r[COL[0]].strip() else f"P{i + 1}", D=float(D), az=float(r[COL[2]]) if pd.notna(r[COL[2]]) else 0., nor=nor, f=float(f),
                       lim=lim, v=v, wm=M.wmax(D, lim, K, n) if math.isfinite(lim) else math.nan))
    if not pts:
        st.info("Agrega al menos un punto con distancia y criterio.")
    else:
        for p in pts:
            p.xy = V.ubicar(R, p.D, p.az, S["az"])
        st.dataframe(pd.DataFrame([{"Punto": p.n, "PPV (mm/s)": round(p.v, 1), "Límite (mm/s)": round(p.lim, 1) if math.isfinite(p.lim) else None,
                                    "Uso": f"{100 * p.v / p.lim:.0f} %" if math.isfinite(p.lim) else "—",
                                    "Cumple": "—" if not math.isfinite(p.lim) else "✅" if p.v <= p.lim else "❌",
                                    "Carga máx. por retardo (kg)": round(p.wm) if math.isfinite(p.wm) else None} for p in pts]), hide_index=True, width="stretch")
        ev = [p for p in pts if math.isfinite(p.lim)]
        if any(p.nor == "pr" and not math.isfinite(p.lim) for p in pts):
            st.warning("Hay un punto con «Límite propio» sin valor en la última columna.")
        if ev:
            c = max(ev, key=lambda p: p.v / p.lim)
            (st.error if c.v > c.lim else st.success)(f"Manda **{c.n}**: {fx(c.v)} de {fx(c.lim)} mm/s. La carga por retardo no debe pasar de **{fx(min(p.wm for p in ev), 0)} kg**; el diseño tiene {fx(Q, 0)} kg.")
            st.button(f"Usar {c.n} como punto del diseño", on_click=_usar_punto, args=(c.D, c.f, c.nor))
        sup.ver3d(G.mapa3d(R, K, n, Q, [(p.n, p.xy, p.v, p.lim) for p in pts]), "vs3d", "La altura es la PPV en escala logarítmica, no el relieve del terreno. Columna verde: cumple; roja: supera el límite.")
        with st.expander("Regla sin sismógrafo (OSMRE)"):
            st.dataframe(pd.DataFrame([{"Punto": p.n, "D/√Q del diseño": round(p.D / math.sqrt(Q), 1), "Mínimo exigido (m/kg^½)": round(V.osm(p.D)[1], 1),
                                        "Carga máx. (kg por 8 ms)": round((p.D / V.osm(p.D)[1]) ** 2)} for p in pts]), hide_index=True, width="stretch")
            st.caption("Es una norma de EE. UU. para carbón a cielo abierto: distancia escalada de 50, 55 o 65 pie/lb^½ según la distancia. Sirve como referencia conservadora si aún no tienes registros.")
    st.caption("Los límites son de normas extranjeras de uso común. Verifica cuál exige tu instrumento de gestión ambiental o tu autoridad.")

# ================================================================ LEY
with t2:
    st.caption("Un registro por fila. La carga es la de la ventana de 8 ms que produjo el pico, no la total del disparo. La tabla empieza vacía.")
    cr = ["Distancia (m)", "Carga por retardo (kg)", "PPV (mm/s)"]
    rg = tabla("vs_reg", lambda: pd.DataFrame(columns=cr, dtype=float), num_rows="dynamic", hide_index=True, width="stretch",
               column_config={c: st.column_config.NumberColumn(min_value=0.) for c in cr}).dropna().to_numpy(float)
    e = st.radio("Distancia escalada", ["Raíz cuadrada: D/√Q", "Raíz cúbica: D/∛Q"], horizontal=True)
    q, alt = V.ajuste(rg, .5), V.ajuste(rg, 1 / 3)
    ver = q if e.startswith("Raíz cuad") else alt
    if ver is None:
        st.info("Se necesitan al menos 3 registros con distancias escaladas distintas, donde la PPV baje al alejarse.")
    else:
        c = st.columns(5)
        for a, (l, v) in zip(c, (("K medio", fx(ver.K, 0)), ("n", fx(ver.n, 2)), ("R²", fx(ver.r2, 2)), ("K al 95 %", fx(ver.K95, 0)), ("Registros", ver.N))):
            a.metric(l, v)
        st.plotly_chart(G.ley(ver), width="stretch", key="vs_ley")
        if q and alt:
            st.caption(f"R² con raíz cuadrada {fx(q.r2, 3)}; con raíz cúbica {fx(alt.r2, 3)}. La app calcula con raíz cuadrada, la habitual para cargas cilíndricas.")
        if ver.r2 < .7 or ver.N < 10:
            st.warning("Ajuste débil: conviene tener más de 10 registros, bien repartidos en distancia escalada, antes de usarlo para cumplir un límite.")
        if q:
            sdd = [p.D / math.sqrt(Q) for p in pts]
            if sdd and (min(sdd) < q.lo or max(sdd) > q.hi):
                st.warning(f"Tus puntos caen entre {fx(min(sdd))} y {fx(max(sdd))} de distancia escalada, y los registros cubren de {fx(q.lo)} a {fx(q.hi)}: parte del uso sería extrapolación.")
            c1, c2 = st.columns(2)
            c1.button("Usar la recta del 95 %", on_click=_usar_ley, args=(q.K95, q.n), type="primary", width="stretch", help="Lado seguro: 1.645 desviaciones sobre la media.")
            c2.button("Usar la media", on_click=_usar_ley, args=(q.K, q.n), width="stretch")

# ================================================================ ONDA ELEMENTAL
with t3:
    st.caption("Suma la onda de un solo taladro tantas veces como taladros tiene el diseño, con su carga, su distancia y su tiempo de salida. Sirve para comparar secuencias y ver la frecuencia que llega al punto.")
    if not pts:
        st.info("Agrega primero un punto a proteger.")
    else:
        c = st.columns(3)
        nom = c[0].selectbox("Punto", [f"{i + 1}. {p.n}" for i, p in enumerate(pts)])
        p = pts[int(nom.split(".")[0]) - 1]
        K1 = c[1].number_input("K de un solo taladro", 1., 1e5, float(K), 10., help="De una prueba con un taladro aislado. Si usas la K de voladuras completas, el valor absoluto queda del lado alto.")
        n1 = c[2].number_input("n de un solo taladro", .3, 4., float(n), .01)
        c = st.columns(3)
        cs = c[0].number_input("Velocidad de la onda en el terreno (m/s)", 200., 7000., 2500., 100.)
        dis = c[1].number_input("Dispersión de los detonadores (% del tiempo)", 0., 10., 1.5, .1, help="Pirotécnicos: alrededor de 1 a 3 %. Electrónicos: cerca de 0,1 %.")
        fq = c[2].number_input("Frecuencia de la onda elemental (Hz)", 2., 150., float(p.f), 1.)
        arch = st.file_uploader("Onda medida de un taladro (CSV: tiempo en ms, velocidad en mm/s). Opcional", type=["csv", "txt"], key="vs_onda")
        R1 = R
        if R.pc and not st.toggle("Incluir el precorte", value=True, help="Quítalo para comparar solo los retardos de producción."):
            R1 = R.con(todos=R.hs, pc=[])
        w = V.semilla(fq)
        if arch is not None:
            try:
                o = pd.read_csv(io.StringIO(arch.getvalue().decode("utf-8", "ignore")), sep=None, engine="python", header=None).apply(pd.to_numeric, errors="coerce").dropna()
                w = V.semilla_registro(o.iloc[:, 0], o.iloc[:, 1])
                st.success(f"Se usa tu onda ({len(w)} ms). La forma sale del registro y la amplitud, de K y n.")
            except Exception as x:  # noqa: BLE001
                st.error(f"No se pudo leer la onda: {x}. Sigo con la sintética.")
        z = V.simular(R1, p.xy, K1, n1, w, cs, dis)
        c = st.columns(4)
        for a, (l, v) in zip(c, (("Pico nominal", f"{fx(z.pico)} mm/s"), ("Pico, percentil 90", f"{fx(z.p90)} mm/s"), ("Un solo taladro", f"{fx(z.uno)} mm/s"), ("Frecuencia dominante", f"{fx(z.fdom, 0)} Hz"))):
            a.metric(l, v)
        st.plotly_chart(G.ondas(z, p.lim), width="stretch", key="vs_ond")
        st.plotly_chart(G.espectro(z), width="stretch", key="vs_esp")
        if R1.pc and R.sq.mp >= .3 * Q:
            st.warning("El precorte sale con muchos taladros a la vez y puede dominar el pico. Divídelo en grupos («Taladros de precorte por retardo», en Diseño) o quítalo de esta comparación para buscar retardos de producción.")
        st.subheader("Buscar retardos con menos vibración", anchor=False)
        st.caption("Compara combinaciones contra el diseño actual en este punto. La zona punteada es la del manual (7 a 11 ms por metro de burden, y entre filas 2 a 3 veces): fuera de ella puede empeorar la fragmentación.")
        if S["sal"] == "fila":
            st.info("La salida fila por fila no usa retardo entre taladros. Cambia el tipo de salida para buscar combinaciones.")
        elif st.button("Buscar", type="primary"):
            b = S["B"]
            xs = np.unique(np.round(np.linspace(max(5, 3 * b), 16 * b, 12)))
            ys = np.unique(np.round(np.linspace(8 * b, 36 * b, 12)))
            with st.spinner("Probando combinaciones…"):
                Z = V.barrido(R1, p.xy, K1, n1, w, xs, ys, cs, dis)
                Z0 = V.barrido(R1, p.xy, K1, n1, w, [S["trb"]], [S["trf"]], cs, dis)[0, 0]
            ss["_vs_bar"] = (repr((K1, n1, cs, dis, fq, nom, S["trb"], S["trf"], b, len(R1.todos))), xs, ys, Z / Z0)
        r = ss.get("_vs_bar")
        if r and r[0] == repr((K1, n1, cs, dis, fq, nom, S["trb"], S["trf"], S["B"], len(R1.todos))):
            _, xs, ys, Z = r
            b = S["B"]
            st.plotly_chart(G.mapa_retardos(xs, ys, Z, (S["trb"], S["trf"]), (7 * b, 11 * b)), width="stretch", key="vs_map")
            X, Y = np.meshgrid(xs, ys)
            ok = (X >= 7 * b) & (X <= 11 * b) & (Y >= 2 * X) & (Y <= 3 * X)
            if ok.any():
                i = np.unravel_index(np.where(ok, Z, np.inf).argmin(), Z.shape)
                g = 1 - Z[i]
                if g > .03:
                    st.success(f"Dentro de la zona del manual, la mejor es **{X[i]:g} ms entre taladros y {Y[i]:g} ms entre filas**: {g * 100:.0f} % menos vibración que ahora.")
                    st.button("Usar estos retardos", on_click=_usar_ms, args=(X[i], Y[i]))
                else:
                    st.info("Ninguna combinación dentro de la zona del manual mejora más de 3 %. Para bajar la vibración, reduce la carga por retardo.")
        st.caption("Hipótesis: onda igual para todos los taladros, suma lineal, terreno uniforme y distancia en planta. Es una comparación, no reemplaza el monitoreo.")

# ================================================================ ONDA AÉREA
with t4:
    c = st.columns(3)
    D = c[0].number_input("Distancia (m)", 10., 10000., float(S["dist"]), 10.)
    Qa = c[1].number_input("Carga por retardo (kg)", .1, 1e6, float(max(Q, .1)), 10.)
    lim = c[2].number_input("Límite (dB)", 90., 160., 133., 1., help="OSMRE: 134 dB (0,1 Hz), 133 dB (2 Hz) o 129 dB (6 Hz), según el equipo de medición.")
    c = st.columns(2)
    Ka = c[0].number_input("Ka (kPa)", 1., 600., 20., 1., help="AS 2187.2: de 10 a 100 con carga confinada en taladro; 516 sin confinar.")
    a = c[1].number_input("Exponente a", .8, 2., 1.45, .01)
    dB = V.aire(D, Qa, Ka, a)
    (st.success if dB <= lim else st.error)(f"**{fx(dB)} dB** a {fx(D, 0)} m, {'bajo' if dB <= lim else 'sobre'} el límite de {fx(lim, 0)} dB. Carga máxima por retardo: **{fx(V.q_aire(D, lim, Ka, a), 0)} kg**.")
    st.plotly_chart(G.aire(D, Qa, lim, Ka, a), width="stretch", key="vs_air")
    st.caption("P = Ka·(D/∛Q)^−a. El viento, las inversiones térmicas y el relieve pueden cambiar el nivel varios decibeles, y un taco corto lo dispara: por eso Ka se debe calibrar.")

# ================================================================ TALUD
with t5:
    st.caption("Umbrales de Bauer y Calder (1971) y Holmberg–Persson para el campo cercano, donde la distancia escalada no sirve.")
    rd = V.radios_dano(R)
    st.dataframe(pd.DataFrame([{"PPV (mm/s)": f"{'hasta ' if i < 3 else 'más de '}{fx(u if i < 3 else 2540, 0)}", "Efecto en el talud": t, "Un taladro de producción lo supera hasta (m)": round(rd[i][1], 1) if i < len(rd) else None}
                               for i, (u, t) in enumerate(V.DANO_TALUD)]), hide_index=True, width="stretch")
    d = M.campo(R.p, R.hs, "d")
    c = st.columns(3)
    c[0].metric("PPV crítica σt·Vp/E", f"{fx(d.pc, 0)} mm/s")
    c[1].metric("Fracturas nuevas " + ("en la pared" if R.p.pared else "tras la última fila"), f"{fx(d.pen[1])} m")
    c[2].metric("Fractura intensa", f"{fx(d.pen[2])} m")
    st.caption("Esa profundidad pasa a «Sostenimiento de taludes»: los anclajes se fijan más allá de la roca dañada. No descuenta el efecto protector del precorte.")
    st.page_link(ss._pags["taludes"], label="Ir a sostenimiento de taludes", icon=":material/arrow_forward:")
    st.page_link(ss._pags["superficie"], label="Ver el daño en 3D (sección Análisis)", icon=":material/arrow_back:")
