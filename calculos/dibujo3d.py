"""Vistas 3D del sostenimiento. Ejes: x = derecha mirando el frente, y = avance, z = altura. Todo a escala."""
import math

import numpy as np

from calculos import cuadros as cq
from calculos.dibujo import (COLORES, Sostenimiento, _offset, _punto_en_perimetro, _r, _semicircular, contorno, cuadro_de,
                              techo_cargado)
from nucleo import escena as E

EJES = ("x (m)", "Avance (m)", "Altura (m)")


def _anillos(avance, esp):
    return np.arange(esp / 2, avance + 1e-9, esp)


def _sec(P, y):
    return [(x, y, z) for x, z in P]


def _anclajes(s, esp, avance, tresbolillo):
    """Bocas y normales de los anclajes de todo el tramo, simétricos respecto de la corona."""
    o = []
    for i, y in enumerate(_anillos(avance, esp)):
        off, k = (esp / 2 if tresbolillo and i % 2 else 0.0), 0
        while k < 200:
            q = _punto_en_perimetro(s, k * esp + off, s.pernos_desde_piso)
            if q is None:
                break
            for lado in ((1,) if k == 0 and not off else (1, -1)):
                (x, z), (nx, nz) = q
                o.append((np.array([lado * x, y, z]), np.array([lado * nx, 0, nz])))
            k += 1
    return o


def _cuadros(f, c, ys, L, nombre):
    """Las mismas piezas de la sección transversal; el encribado y el encostillado corren entre cuadros."""
    p, b, t = cq.piezas(c), c.d / math.cos(math.radians(c.angulo)), math.tan(math.radians(c.angulo))
    h = 0 if c.solera else c.patilla
    ejes = [[(s * (c.wp - b / 2 + h * t), y, -h), (s * (c.ws - b / 2), y, c.zp)] for y in ys for s in (-1, 1) if s != c.cojo]
    if c.solera:
        ejes += [[(-c.wp, y, -c.d / 2), (c.wp, y, -c.d / 2)] for y in ys]
    x0, x1 = p["sombrero"][0][0], p["sombrero"][1][0]
    E.vigas(f, ejes + [[(x0, y, c.zp + c.d / 2), (x1, y, c.zp + c.d / 2)] for y in ys], c.d, c.d, COLORES["madera"], nombre, 12)

    def cajas(lista):
        for q in lista:
            x, z = [u for u, _ in q], [v for _, v in q]
            yield min(x), max(x), sum(z) / len(z), max(z) - min(z)
    if p["topes"]:
        E.vigas(f, [[(a, y, z), (e, y, z)] for a, e, z, _ in cajas(p["topes"]) for y in ys], .15, .15, "#d9794a", "Topes")
    if len(ys) > 1:
        z = c.zp + c.d / 2
        E.vigas(f, [[(s * (c.ws - c.d / 2), ys[0], z), (s * (c.ws - c.d / 2), ys[-1], z)] for s in (-1, 1)], .127, .127, "#b5793f", "Tirantes", 8)
    if p["costillas"]:
        E.vigas(f, [[((a + e) / 2, 0, z), ((a + e) / 2, L, z)] for a, e, z, _ in cajas(p["costillas"])], .115, .05, "#caa06a", "Encostillado")
    enc = [[(x, 0, z), (x, L, z)] for x, z in p["rollizos"]] + [[(a, y, z), (e, y, z)] for a, e, z, _ in cajas(p["travesanos"]) for y in ys]
    if enc:
        E.vigas(f, enc, p["dr"], p["dr"], "#d9b98c", "Encribado", 6)


def labor(s: Sostenimiento, avance=6.0, tresbolillo=True, alto=580):
    f = E.nueva(alto, *EJES, ojo=(1.15, -1.9, .75), id="labor")
    C, ys = contorno(s, 36), (0.0, avance)
    E.franja(f, _sec(C, 0), _sec(C, avance), "#b9ada0", .30 if not s.shotcrete_cm else .12, "Contorno excavado")
    for y in ys:
        E.linea(f, _sec(C, y), COLORES["contorno"], 4)
    r, rp = _r(s), C[-1][0]
    E.poligono(f, [(-rp, 0, 0), (rp, 0, 0), (rp, avance, 0), (-rp, avance, 0)], "#cfc7bb", .5)
    if s.shotcrete_cm:
        e = s.shotcrete_cm / 100
        I = _offset(s, e, n_arco=36)
        E.franja(f, _sec(I, 0), _sec(I, avance), "#8d9296", .55, f"Shotcrete {s.shotcrete_cm:.1f} cm" + (" + malla" if s.malla else ""))
        for y in ys:
            E.franja(f, _sec(C, y), _sec(I, y), "#6d7276", .9)
    if s.h_carga and s.h_carga > 0:
        t = s.alto + s.h_carga
        B = techo_cargado(s) if s.tipo else C[1:-1]
        yc = B[0][1]
        E.franja(f, _sec([(x, t) for x, _ in B], 0), _sec([(x, t) for x, _ in B], avance), "#c0392b", .18, f"Roca cargada (h = {s.h_carga:.2f} m)")
        for y in ys:
            E.franja(f, _sec(B, y), _sec([(x, t) for x, _ in B], y), "#c0392b", .18)
        for x in (-r, r):
            E.poligono(f, [(x, 0, yc), (x, avance, yc), (x, avance, t), (x, 0, t)], "#c0392b", .10)
    if s.rf and s.a_eq and s.rf > s.a_eq:
        A = [(s.rf * math.cos(a), s.alto / 2 + s.rf * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)]
        E.franja(f, _sec(A, 0), _sec(A, avance), COLORES["plastica"], .10, f"Zona plástica Rf = {s.rf:.2f} m")
        for y in ys:
            E.linea(f, _sec(A, y), COLORES["plastica"], 3, raya="dash")
    e0 = (s.shotcrete_cm or 0) / 100
    if s.arco_cm:
        h, b = s.arco_cm / 100, (s.arco_b_cm or 28) / 100
        P = _offset(s, e0 + h / 2, n_arco=30)
        E.vigas(f, [_sec(P, y) for y in _anillos(avance, s.arco_esp or 1)], b, h, "#d68910", f"Arcos {s.arco_b_cm or 28:.0f} × {s.arco_cm:.0f} cm @ {s.arco_esp or 1:.2f} m")
    if s.cimbra:
        P = _offset(_semicircular(s), e0 + .08, n_arco=30)
        E.vigas(f, [_sec(P, y) for y in _anillos(avance, s.cimbra_esp or 1)], .13, .13, COLORES["cimbra"], f"Cimbras {s.cimbra} @ {s.cimbra_esp or 1:.2f} m")
    if s.madera_pulg:
        c = cuadro_de(s)
        if c:
            _cuadros(f, c, _anillos(avance, s.madera_esp or 1), avance, f'Cuadros de madera Ø {s.madera_pulg:.0f}" @ {s.madera_esp or 1:.2f} m')
    for L, esp, col, nom, an in ((s.pernos_long, s.pernos_esp, COLORES["perno"], s.pernos_nombre, 6), (s.cables_long, s.cables_esp, COLORES["cable"], "Cables", 4)):
        if L and esp:
            A = _anclajes(s, esp, avance, tresbolillo)
            E.tramos(f, [(p, p + n * L) for p, n in A], col, an, f"{nom}: {len(A)} en {avance:.0f} m, L = {L:.1f} m")
            E.puntos(f, [p for p, _ in A], COLORES["placa"], 4, simbolo="square")
    return f


def cuadros(ancho, alto, esp, pulg, h_carga, n=4):
    """Cuadros de madera rectos con la carga de techo que reciben."""
    f, d, L = E.nueva(540, *EJES, id="cuadros"), pulg * .0254, n * esp
    a, x = _anillos(L, esp), ancho / 2 + d / 2
    E.vigas(f, [[(s * x, y, 0), (s * x, y, alto)] for y in a for s in (-1, 1)], d, d, COLORES["madera"], f'Postes Ø {pulg}"', 14)
    E.vigas(f, [[(-x - d / 2, y, alto + d / 2), (x + d / 2, y, alto + d / 2)] for y in a], d, d, "#a9713d", "Sombreros", 14)
    z = alto + d
    E.vigas(f, [[(u, 0, z + .025), (u, L, z + .025)] for u in np.linspace(-x, x, 7)], .15, .05, "#d1b48c", "Encostillado (ilustrativo)")
    E.caja(f, (-x, 0, z + .05), (x, L, z + .05 + h_carga), "#c0392b", .16, f"Roca cargada (h = {h_carga:.2f} m)", "#c0392b")
    E.poligono(f, [(-x - d, 0, 0), (x + d, 0, 0), (x + d, L, 0), (-x - d, L, 0)], "#cfc7bb", .6)
    return f


def chimenea(s, lado, tramos=3):
    """Cuadros de chimenea superpuestos."""
    f, d = E.nueva(560, "Ancho (m)", "Fondo (m)", "Cota (m)", (1.5, -1.9, .7), id="chimenea"), lado / 100
    xs = np.cumsum([0.0, 1.00 + d] + ([1.20 + d] if s.doble else []))
    fy, H = 1.30 + d, tramos * s.paso
    E.vigas(f, [[(x, y, 0), (x, y, H)] for x in xs for y in (0, fy)], d, d, COLORES["madera"], "Postes")
    z = [k * s.paso for k in range(tramos + 1)]
    E.vigas(f, [[(x, 0, v), (x, fy, v)] for x in xs for v in z], d, d, "#a9713d", "Sombreros")
    E.vigas(f, [[(a, y, v), (b, y, v)] for a, b in zip(xs, xs[1:]) for y in (0, fy) for v in z], d, d, "#caa06a", "Tirantes")
    A, F = s.seccion
    x0, y0 = xs[-1] / 2 - A / 2, fy / 2 - F / 2
    E.caja(f, (x0, y0, 0), (x0 + A, y0 + F, H), "#b9ada0", .12, "Sección excavada", "#8a7f73")
    return f


def puntales(buz, alto, esp, pulg, ht, n=3):
    """Puntales normales a las cajas en un tajeo inclinado."""
    f, b, d, L = E.nueva(540, "Horizontal (m)", "A lo largo (m)", "Cota (m)", (1.4, -1.9, .6), id="puntal"), math.radians(buz), pulg * .0254, n * esp
    u, w, v = np.array([math.cos(b), 0, math.sin(b)]), np.array([-math.sin(b), 0, math.cos(b)]), np.array([0, 1, 0])

    def cara(h):
        return [w * h + u * i * L + v * j * L for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
    E.poligono(f, cara(0), "#8f8375", .6, "Caja piso", "#555")
    E.poligono(f, cara(alto), "#b9ada0", .35, "Caja techo", "#555")
    c = [(i + .5) * esp for i in range(n)]
    E.vigas(f, [[u * i + v * j, u * i + v * j + w * alto] for i in c for j in c], d, d, COLORES["madera"], f'Puntales Ø {pulg:g}" cada {esp:g} m', 14)
    P = [u * (c[1] + s * esp / 2) + v * (c[1] + t * esp / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A, B = [p + w * alto for p in P], [p + w * (alto + ht) for p in P]
    E.franja(f, A + A[:1], B + B[:1], "#c0392b", .35, f"Bloque que carga un puntal (ht = {ht:.2f} m)")
    E.poligono(f, B, "#c0392b", .35)
    return f


def panel(e_cm, d_cm, alambre_mm, n):
    """Un metro cuadrado de shotcrete con su malla a la profundidad del peralte."""
    f, e, z = E.nueva(420, "cm", "cm", "Espesor (cm)", (1.2, -1.5, 1.1), id="panel"), e_cm, max(e_cm - d_cm, 0)
    E.caja(f, (0, 0, 0), (100, 100, e), "#8d9296", .28, f"Shotcrete {e_cm:.1f} cm", "#555")
    x, a = (np.arange(n) + .5) * 100 / n, alambre_mm / 10
    E.vigas(f, [[(u, 0, z), (u, 100, z)] for u in x] + [[(0, u, z + a), (100, u, z + a)] for u in x], a, a, "#1f2a33",
            f"Malla: {n} alambres de {alambre_mm:g} mm por metro", 6)
    return f


def tajeo(ancho, largo, alto, buz, filas):
    """Tajeo de Mathews. `alto` se toma a lo largo del buzamiento, como en el radio hidráulico de las cajas."""
    f, b = E.nueva(560, "Horizontal (m)", "Rumbo (m)", "Cota (m)", (1.7, -1.5, .7), id="tajeo"), math.radians(buz)
    u, x, y = np.array([math.cos(b), 0, math.sin(b)]) * alto, np.array([ancho, 0, 0]), np.array([0, largo, 0])
    v = {q["superficie"]: q for q in filas}
    o = np.zeros(3)
    N = [q["N"] for q in filas]
    lo, hi = math.log10(max(min(N), 1e-3)), math.log10(max(max(N), 1e-3))

    def color(n):
        t = (math.log10(max(n, 1e-3)) - lo) / (hi - lo) if hi > lo else .5
        a, m, c = (192, 57, 43), (240, 196, 25), (39, 138, 90)
        p, q, t = (a, m, 2 * t) if t < .5 else (m, c, 2 * t - 1)
        return "rgb(" + ",".join(str(round(i + (j - i) * t)) for i, j in zip(p, q)) + ")"
    # la veta buza hacia −x: la caja techo es la cara que queda encima
    for n, P in (("Caja techo", (o, y, y + u, u)), ("Caja piso", (x, x + y, x + y + u, x + u)), ("Corona", (u, u + x, u + x + y, u + y)),
                 ("Laterales", (o, x, x + u, u)), ("Laterales", (y, y + x, y + x + u, y + u))):
        q = v[n]
        E.poligono(f, P, color(q["N"]), .62, f"{n}: N = {q['N']:.1f}, S = {q['S']:.1f} m", "#333", leyenda=not (n == "Laterales" and P[0][1] > 0),
                   texto=f"{n}<br>N = {q['N']:.2f}<br>S = {q['S']:.2f} m")
    return f


def cables(esp, largo, n=5):
    """Techo de un tajeo con la malla de cables y el bloque muerto de uno de ellos."""
    f, L = E.nueva(540, "m", "m", "Sobre el techo (m)", (1.5, -1.7, .5), id="cables"), n * esp
    E.poligono(f, [(0, 0, 0), (L, 0, 0), (L, L, 0), (0, L, 0)], "#b9ada0", .55, "Techo del tajeo", "#555")
    c = [(i + .5) * esp for i in range(n)]
    E.tramos(f, [((x, y, 0), (x, y, largo)) for x in c for y in c], COLORES["cable"], 6, f"Cables L = {largo:g} m, {esp:g} × {esp:g} m")
    E.puntos(f, [(x, y, 0) for x in c for y in c], COLORES["placa"], 4, simbolo="square")
    k = n // 2
    E.caja(f, (k * esp, k * esp, 0), ((k + 1) * esp, (k + 1) * esp, largo), "#c0392b", .25, "Bloque muerto de un taladro", "#c0392b")
    return f


def interseccion(span, lc, lh, esp, alto=4.0):
    """Cruce con el cono de roca que se sostiene. El ancho de las labores y el alto son ilustrativos."""
    f, R, h = E.nueva(560, "x (m)", "y (m)", "Altura (m)", (1.4, -1.7, .55), id="inter"), (span + .5) / 2, span / 2
    w, e = span / (2 * math.sqrt(2)), span * .95
    P = [(w, -e), (w, -w), (e, -w), (e, w), (w, w), (w, e), (-w, e), (-w, w), (-e, w), (-e, -w), (-w, -w), (-w, -e)]
    muros = [(P[i], P[i + 1]) for i in range(0, 12) if i + 1 < 12 and not (abs(P[i][0]) == e and abs(P[i + 1][0]) == e) and not (abs(P[i][1]) == e and abs(P[i + 1][1]) == e)]
    for a, b in muros + [(P[-1], P[-2])]:
        E.poligono(f, [(*a, 0), (*b, 0), (*b, alto), (*a, alto)], "#b9ada0", .30, borde="#999")
    for q in ([(-w, -e), (w, -e), (w, e), (-w, e)], [(-e, -w), (e, -w), (e, w), (-e, w)]):
        E.poligono(f, [(*p, 0) for p in q], "#cfc7bb", .6)
    t = np.linspace(0, 2 * math.pi, 41)
    B = [(R * math.cos(a), R * math.sin(a), alto) for a in t]
    E.franja(f, B, [(0, 0, alto + h)] * len(t), "#c0392b", .28, f"Cono de roca (h = {h:.1f} m)")
    g = np.arange(-math.floor(R / esp), math.floor(R / esp) + 1) * esp
    C = [(x, y) for x in g for y in g if math.hypot(x, y) <= R]
    E.tramos(f, [((x, y, alto), (x, y, alto + lc)) for x, y in C], COLORES["cable"], 6, f"{len(C)} cables en la corona, L = {lc:.1f} m")
    H = [((sx * w, sy * w, z), np.array([sx, sy, 0]) / math.sqrt(2)) for sx in (-1, 1) for sy in (-1, 1) for z in np.arange(1.5, alto, esp)]
    E.tramos(f, [(np.array(p), np.array(p) + n * lh) for p, n in H], "#1f6fb2", 6, f"Cables en las esquinas, L = {lh:.1f} m")
    return f


def slot(s, phi1, phi2, n_al, lt):
    """Chimenea slot: vacíos, taladros por sección y carga."""
    f = E.nueva(600, "x (m)", "y (m)", "Profundidad (m)", (1.5, -1.7, .7), id="slot")
    P, k = [(0.0, 0.0)] if n_al % 6 == 1 or n_al < 3 else [], 1    # alivios agrupados en anillos (posición ilustrativa)
    while len(P) < n_al:
        m = min(6 * k, n_al - len(P))
        P += [(1.35 * phi2 * k * math.cos(2 * math.pi * i / m), 1.35 * phi2 * k * math.sin(2 * math.pi * i / m)) for i in range(m)]
        k += 1
    E.vigas(f, [[(x, y, 0), (x, y, -lt)] for x, y in P], phi2, phi2, "#f4f4f4", f"{n_al} alivios Ø {phi2 * 1000:.0f} mm", 12)
    col = ["#d62728", "#ff7f0e", "#2ca02c", "#1f77b4"]
    T, bocas = [], []
    for i, q in enumerate(s.secciones):
        r = q.practico if i == 0 else q.abertura / 2 + q.practico
        if r <= 0:
            continue
        H = [(r * math.cos(math.pi / 4 * (i % 2) + math.pi / 2 * j), r * math.sin(math.pi / 4 * (i % 2) + math.pi / 2 * j)) for j in range(4)]
        E.tramos(f, [((x, y, -s.taco), (x, y, -lt)) for x, y in H], col[i], 9, f"Sección {q.n}: B' = {q.practico:.2f} m")
        E.linea(f, [(*p, 0) for p in H + H[:1]], col[i], 3)
        E.linea(f, [(*p, -lt) for p in H + H[:1]], col[i], 2, raya="dash")
        T += [((x, y, 0), (x, y, -s.taco)) for x, y in H]
        bocas += [(x, y, 0) for x, y in H]
    E.tramos(f, T, "#c9b7a6", 9, f"Taco {s.taco:.2f} m")
    E.puntos(f, bocas, "#111", 3)
    return f


def eyeccion(masa, dist, foco, gamma, ancho, alto, ubic):
    """Foco sísmico, labor y bloque eyectado."""
    f = E.nueva(540, *EJES, ojo=(1.4, -1.6, .6), id="eyec")
    s = Sostenimiento(ancho, max(alto, ancho / 2 + .01))
    C, L, lado = contorno(s, 30), max(2 * ancho, 6), (masa / 1000 / gamma) ** (1 / 3)
    E.franja(f, _sec(C, 0), _sec(C, L), "#b9ada0", .3, "Labor")
    for y in (0, L):
        E.linea(f, _sec(C, y), "#555", 4)
    if "orona" in ubic or "echo" in ubic:
        a, d = np.array([0, L / 2, s.alto - lado / 2]), np.array([0, 0, -1.])
    elif "iso" in ubic:
        a, d = np.array([0, L / 2, lado / 2]), np.array([0, 0, 1.])
    else:
        a, d = np.array([ancho / 2 - lado / 2, L / 2, s.alto * .45]), np.array([-1., 0, 0])
    E.caja(f, a - lado / 2, a + lado / 2, "#c0392b", .25, "Posición inicial", "#c0392b")
    b = a + d * dist
    E.caja(f, b - lado / 2, b + lado / 2, "#c0392b", .85, f"Bloque eyectado ({masa / 1000:.1f} t, lado {lado:.2f} m)")
    p = a - d * foco
    E.tramos(f, [(p, a)], "#8e44ad", 4, f"Distancia al foco R = {foco:g} m")
    E.puntos(f, [p], "#8e44ad", 9, "Foco sísmico", ["Foco sísmico"], "diamond")
    return f


def superficie_vpp(k, alfa, vcrit, d, q):
    """VPP según la distancia y la carga por retardo, con el plano de la velocidad crítica."""
    import plotly.graph_objects as go
    f = E.nueva(540, "Distancia d (m)", "Carga Q' (kg)", "VPP (mm/s)", (-1.6, -1.5, .8), id="vpp")
    D, Q = np.linspace(max(d * .4, .1), max(d * 2.5, 1), 40), np.linspace(max(q * .1, .05), max(q * 2.5, .5), 40)
    X, Y = np.meshgrid(D, Q)
    Z = np.minimum(k * (X / np.cbrt(Y)) ** alfa, 4 * vcrit)
    f.add_trace(go.Surface(x=D, y=Q, z=Z, colorscale="YlOrRd", cmin=0, cmax=4 * vcrit, opacity=.92, colorbar=dict(title="mm/s", thickness=12, len=.7),
                           hovertemplate="d %{x:.2f} m · Q' %{y:.2f} kg<br>%{z:.0f} mm/s<extra></extra>"))
    E.poligono(f, [(D[0], Q[0], vcrit), (D[-1], Q[0], vcrit), (D[-1], Q[-1], vcrit), (D[0], Q[-1], vcrit)], "#1f6fb2", .35, f"Límite {vcrit:.0f} mm/s")
    E.puntos(f, [(d, q, k * (d / q ** (1 / 3)) ** alfa)], "#111", 6, "Tu diseño")
    f.update_layout(scene=dict(aspectmode="cube"))
    return f
