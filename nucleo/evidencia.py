"""Reglas y curvas tomadas de publicaciones, con su fuente y su límite de uso.

Nada de este módulo cambia un diseño: compara y avisa. Las curvas marcadas «digitalizada» se leyeron de la figura; no son ecuaciones de los autores.
"""
import math

import numpy as np
from shapely.geometry import Point
from shapely.ops import unary_union

from nucleo import frente, juntas

FUENTES = dict(
    singh="Singh (2000), The Influence of Rock Mass Characteristics on Overbreak Control, ISEE",
    rouse="Rouse (2024), Modern Underground Raise and Slot Design, ISEE",
    liu="Liu y Tran (2000), Techniques of inverse drop raise blasting and slot drilling, CIM Bulletin 93",
    allen="Allen y Worsey (2015), Burn Cut Pull Optimization through Varying Relief Hole Depths, ISEE",
    himanshu="Vishwakarma y otros, Optimization of Blast Design Parameter for Ring Blasting, ISEE",
    pakalnis="Pakalnis y otros (2007), Weak Rock Mass Design for Underground Mining Operations, NIOSH",
    barnard="Barnard y otros (2015), Inflatable Rock Bolt Bond Strength vs. RMR, 34th ICGCM",
    reardon="Reardon y otros (2022), Friction bolt performance over the past ten years in Australian mines, AusRock",
    suorineni="Suorineni y otros (2016), A Dilution-based Stability Graph for Open Stope Design, MassMin",
)


def _interp(x, pts):
    a = np.array(pts, float)
    return float(np.interp(x, a[:, 0], a[:, 1]))


# ------------------------------------------------------------------ luz en labores con ingreso de personal
# Pakalnis y otros (2007), fig. 4, digitalizada: (RMR76, luz en m)
LUZ_ESTABLE = [(42.3, 0), (50, 3.8), (60, 9.1), (70, 15.2), (80, 23.6), (90, 37.1), (94, 45)]
LUZ_INESTABLE = [(24.5, 0), (30, 3.1), (40, 7.8), (50, 13.4), (60, 19.3), (70, 26.1), (80, 34.8), (87.6, 45)]


def luz(rmr):
    """(luz estable, luz desde la que es inestable), en m."""
    return _interp(rmr, LUZ_ESTABLE), _interp(rmr, LUZ_INESTABLE)


def zona_luz(rmr, b):
    e, i = luz(rmr)
    return "estable" if b <= e else "potencialmente inestable" if b <= i else "inestable"


def altura_falla(rmr, b):
    """Unal (1983), citado por Pakalnis: profundidad de falla de la corona (m)."""
    return (100 - rmr) / 100 * b


def pega_por_rmr(rmr):
    """Mina SSX, luz sostenida de 5 m: (avance mínimo, avance máximo, nota) en m, o None fuera de los datos."""
    return None if rmr < 15 else (1.2, 1.2, "con marchavantes (spiling)") if rmr <= 20 else (2.4, 2.4, "") if rmr <= 30 else \
        (2.4, 3.7, "") if rmr < 55 else (3.7, 3.7, "")


def carguio_por_rmr(rmr):
    """Mina Goldstrike, frente de 5 × 5 m."""
    return "frente completo, 115 a 160 kg" if rmr > 45 else "medio frente cargado, unos 40 kg o menos" if rmr >= 25 else "solo arrastres, o excavar sin voladura"


# ------------------------------------------------------------------ adherencia de pernos de fricción
def adherencia(tipo, rmr):
    """(t/m, comentario) o (None, motivo)."""
    if tipo == "Split Set 39 mm":
        return (3.0 if rmr >= 45 else 1.8), "Mina 4 de Nevada, línea de diseño (Pakalnis y otros, 2007, fig. 12)"
    if tipo.startswith("Split Set 46 mm"):
        k = 0 if rmr > 55 else 1 if rmr > 35 else 2 if rmr >= 25 else None
        if k is None:
            return None, "no hay ensayos con RMR menor de 25"
        return ((7.2, 5.8, 4.4) if "inyectado" in tipo else (4.1, 2.6, 1.5))[k], "Mina Kencana, valor de diseño (Pakalnis y otros, 2007, tabla 2)"
    if tipo.startswith("Split Set 47 mm"):
        return 3.0, "Valor alcanzado por 90 % de los pernos en las minas con resultados bajos; otras logran 4 t/m (Reardon y otros, 2022)"
    return (3.0, "98 % de los ensayos lo alcanzó (Barnard y otros, 2015)") if rmr >= 45 else (1.49, "97 % de los ensayos lo alcanzó (Barnard y otros, 2015)")


TIPOS_ADH = ["Split Set 39 mm", "Split Set 46 mm", "Split Set 46 mm inyectado", "Split Set 47 mm (Australia)", "Inflable tipo Swellex"]
# promedio de 211 pernos de 2.4 m en la mina F: 11.06, 7.87 y 6.24 t
GIRO = {"Menos de 90°": 1.0, "Entre 90° y 180°": 7.87 / 11.06, "Más de 180°": 6.24 / 11.06}
BOLSA = {"Electrosoldada 4×4 in, calibre 4": 3.6, "Electrosoldada 4×4 in, calibre 6": 3.3, "Electrosoldada 4×4 in, calibre 9": 1.9, "Electrosoldada 4×2 in, calibre 12": 1.4,
         "Eslabonada 2 in, calibre 11, negra": 2.9, "Eslabonada 2 in, calibre 11, galvanizada": 1.7, "Eslabonada 2 in, calibre 9, negra": 3.7,
         "Eslabonada 2 in, calibre 9, galvanizada": 3.2}


# ------------------------------------------------------------------ dilución en tajeos abiertos
# Suorineni y otros (2016), figs. 9 y 13, digitalizadas: N' = a · RH^b separa cada clase de la siguiente
DILUCION = [("< 5 %", 3.72, .755), ("5 a 10 %", 1.81, .791), ("10 a 15 %", 1.27, .462), ("15 a 20 %", 1.05, .092)]


def dilucion(n, rh):
    return next((c for c, a, b in DILUCION if n >= a * rh ** b), "> 20 %")


def rh_para(n, clase):
    """Radio hidráulico máximo que mantiene la clase pedida."""
    _, a, b = next(d for d in DILUCION if d[0] == clase)
    return (n / a) ** (1 / b)


def factor_b_potvin(ang):
    return _interp(min(abs(ang) % 180, 180 - abs(ang) % 180), [(0, .3), (10, .2), (30, .2), (60, .8), (90, 1.)])


def factor_c_potvin(buz):
    return 8 - 6 * math.cos(math.radians(buz))


# ------------------------------------------------------------------ vibración y burden
LEY_ABANICO = dict(K=623.87, beta=1.574, rmin=26.0, rmax=120.0, qmin=35.0, qmax=240.0)


def burden_rustan(d_mm):
    """Rustan (1990), abanicos con carga acoplada: (mínimo, medio, máximo) en m."""
    b = 11.8 * (d_mm / 1000) ** .63
    return .75 * b, b, 1.4 * b


# ------------------------------------------------------------------ chimeneas y slot
def alivio_necesario(L):
    """Rouse (2024), fig. 1, línea media digitalizada entre 3.4 y 20 m: alivio efectivo (mm) para romper una chimenea ciega de L metros."""
    return 173 + 15.4 * (L - 3.4)


def alivio(relief):
    """Alivio efectivo d·√n (mm); con diámetros distintos, el del área total."""
    return float(np.sqrt((relief.d_mm.astype(float) ** 2).sum()))


def cvr(relief, h):
    """Relación de vacío crítica (%) del primer taladro: huecos entre roca que rompe hacia ellos."""
    c = [Point(r.X0, r.Y0).buffer(r.d_mm / 2000) for r in relief.itertuples()]
    a = unary_union(c + [Point(h.X0, h.Y0).buffer(h.d_mm / 2000)])
    r = unary_union([a]).convex_hull.area - a.area
    return 100 * a.area / r if r > 0 else math.inf


# ------------------------------------------------------------------ contraste de una malla
def revisar(res, labor, macizo=None, fams=(), m=None, disparo=None):
    """Filas (tema, diseño, referencia, estado, lectura, fuente). macizo: dict si el usuario ya puso sus datos.

    disparo: (longitud, ciega, área) de una chimenea o slot que se dispara entera."""
    o, H = [], res.holes
    add = lambda tema, dis, ref, ok, txt, f: o.append(dict(Tema=tema, **{"Tu diseño": dis, "Referencia": ref}, Estado="Dato" if ok is None else "Cumple" if ok else "Revisar",
                                                           Lectura=txt, Fuente=FUENTES[f]))
    frontal = res.labor == "Avance"
    slot = H[H.grupo < 0] if labor == "Producción" and "grupo" in H and (H.grupo < 0).any() else H
    R = res.relief
    # --- cuele con vacíos
    if R is not None and len(R):
        i, j = ("X0", "Z0") if frontal else ("X0", "Y0")
        c = np.array([R[i].mean(), R[j].mean()])
        d = np.hypot(slot[i] - c[0], slot[j] - c[1])
        h, fi = slot.loc[d.idxmin()], alivio(R)
        add("Distancia del vacío al primer taladro", f"{1000 * d.min():.0f} mm = {1000 * d.min() / fi:.2f}·Φ", "1.5·Φ o menos", 1000 * d.min() <= 1.55 * fi,
            f"Φ = d·√n = {fi:.0f} mm. En chimeneas largas conviene acercarse más si la perforación se desvía.", "rouse")
        if not frontal:
            v = cvr(R, h)
            add("Relación de vacío del primer taladro (CVR)", f"{v:.0f} %", "más de 20 %; habitual 27 a 33 %", v >= 20,
                "Espacio para que la roca del primer taladro se esponje. Se mide con el taladro cargado más cercano a los vacíos.", "rouse")
        if disparo:
            L, ciega, area = disparo
            if ciega:
                n = alivio_necesario(L)
                add("Alivio para romper la chimenea ciega de una vez", f"Φ = {fi:.0f} mm para {L:.1f} m", f"unos {n:.0f} mm" if 3.4 <= L <= 20 else "sin datos fuera de 3.4 a 20 m",
                    fi >= n if 3.4 <= L <= 20 else None, "Línea media de chimeneas de Canadá, Australia y Sudáfrica: cerca de la mitad de los casos rompió con menos.", "rouse")
            add("Espacio libre al pie", f"{area * L:.0f} m³ en banco", f"{area * L * 1.1:.0f} a {area * L * 1.3:.0f} m³ libres", None,
                "Con esponjamiento de 30 a 50 % y sin llenar más del 20 % de la chimenea. Compáralo con el vacío de la galería inferior.", "liu")
        if len(R) and float(R.L.max()) <= float(slot.L.max()) + .05:
            add("Longitud de los vacíos", "igual que los cargados", "al menos 0.10 m más largos", None,
                "En 12 cueles de 1.5 m en caliza el avance subió unos 7 cm. Falta probarlo en pegas largas.", "allen")
    # --- abanicos
    if labor == "Producción" and res.p.get("kz_ring"):
        D, B = float(H[H.grupo >= 0].d_mm.median()), float(res.frag["B"])
        a, b, c = burden_rustan(D)
        add("Burden entre anillos", f"{B:.2f} m = {1000 * B / D:.0f}·D", f"{a:.2f} a {c:.2f} m (media {b:.2f})", a <= B <= c, "Rustan (1990), para carga acoplada; lo cita el paper.", "himanshu")
        if macizo and macizo["ucs"] <= 50:
            add("Burden en roca blanda", f"{1000 * B / D:.0f}·D", "35 a 40·D", 35 <= 1000 * B / D <= 40,
                "Sale de una simulación con σci = 35 MPa y taladro de 102 mm, sin voladura de comprobación.", "himanshu")
    # --- macizo
    if macizo:
        q = macizo["rqd"]
        add("RQD y daño por voladura", f"{q:.0f} %", "70 % o más", q >= 70, "Menos de 50 %: espaciamiento corto, carga ligera y taladros de alivio en el contorno." if q < 50 else
            "Entre 50 y 70 % el macizo es más sensible al daño." if q < 70 else "Sin restricción especial.", "singh")
        if frontal:
            g, L = pega_por_rmr(macizo["rmr"]), float(res.p.get("adv") or H.L.max())
            if g and macizo["rmr"] <= 55:
                add("Longitud de la pega según el RMR", f"{L:.1f} m", f"{g[0]:.1f} m" if g[0] == g[1] else f"{g[0]:.1f} a {g[1]:.1f} m", L <= g[1] + .05,
                    f"Mina SSX, luz sostenida de 5 m{', ' + g[2] if g[2] else ''}. Carguío de Goldstrike para ese RMR: {carguio_por_rmr(macizo['rmr'])}.", "pakalnis")
    # --- juntas frente al contorno
    C = H[H.zona.isin(frente.CONTORNO)]
    if fams and m is not None:
        A = juntas.analizar(fams, m)
        s = min((a["traza"] for a in A if a["traza"]), default=None)
        if len(C) and s:
            r = float(C.S.mean()) / s
            add("Juntas por espaciamiento del contorno", f"{r:.1f}", "menos de 2", r < 2, "Con dos o más juntas entre taladros el contorno empeora. Worsey (1981) no vio ese efecto en taludes.", "singh")
        for f, a in zip(fams, A):
            ab = f.get("abertura")
            if ab and ab >= 3 and len(C):
                add(f"Abertura de {a['nombre']}", f"{ab:.1f} mm", "menos de 3 mm", False, "Una junta de 3 mm refleja la energía como cara libre: no se forma el corte entre taladros.", "singh")
            if frontal and a["traza"]:
                g = math.degrees(math.atan2(abs(a["m"][1]), abs(a["m"][0])))       # con el hastial vertical
                if g < 60 and abs(a["n"][1]) < .5 and abs(a["n"][0]) > .1:
                    n = a["n"] * (1 if a["n"][2] >= 0 else -1)
                    add(f"{a['nombre']} buza hacia la labor en el hastial {'derecho' if n[0] < 0 else 'izquierdo'}", f"{g:.0f}° con la pared", "—", False,
                        "En 8 disparos el hastial con la junta hacia la labor conservó 12 % de medias cañas; el opuesto, 46 %. Refuerza ese lado.", "singh")
    # --- alternativa de contorno
    if len(C) and frontal:
        D = float(C.d_mm.median())
        add("Precorte como alternativa", f"S = {C.S.mean():.2f} m", f"S = {12 * D / 1000:.2f} m, carga de Ø {D / 4:.0f} mm", None,
            "Punto de partida: 12·D entre taladros, medio burden hasta la producción y disparo antes que el resto. Exige perforación precisa.", "rouse")
    return o
