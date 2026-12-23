"""Cuñas estructuralmente controladas en techo y hastiales (análisis tipo Unwedge simplificado).

Hipótesis (como Hoek, Practical Rock Engineering):
- Tres familias planas y persistentes; resistencia de Mohr-Coulomb solo con fricción.
- Techo plano a la altura de la corona y hastiales verticales paralelos al eje.
- Cuña de tamaño máximo: su base ocupa todo el ancho de la labor (techo) o toda la altura
  del hastial (paredes).
- Sin agua, sin esfuerzos in situ; pernos como fuerza constante en su dirección.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import combinations

import numpy as np

from .estructural import normal_plano

GRAV = np.array([0.0, 0.0, -1.0])


@dataclass
class Cuna:
    superficie: str
    existe: bool
    vertices_base: list = field(default_factory=list)  # 3 puntos 3D
    apice: np.ndarray | None = None
    area_base: float = 0.0
    altura: float = 0.0       # distancia del ápice a la superficie (m)
    volumen: float = 0.0
    peso: float = 0.0         # t
    modo: str = ""
    fs: float = 0.0
    planos: tuple = ()
    normales_ext: list = field(default_factory=list)
    nota: str = ""
    escala_persistencia: float = 1.0


def _eje(rumbo: float) -> np.ndarray:
    a = math.radians(rumbo)
    return np.array([math.sin(a), math.cos(a), 0.0])


def _marco(superficie: str, rumbo: float, ancho: float, alto: float):
    """Devuelve (origen, e1, e2, w) del plano de la superficie; w apunta hacia la roca."""
    ax = _eje(rumbo)
    perp = np.array([ax[1], -ax[0], 0.0])  # horizontal, a la derecha del avance
    if superficie == "Techo":
        return np.array([0, 0, alto]), ax, perp, np.array([0, 0, 1.0]), ancho
    hast = alto - ancho / 2 if alto > ancho / 2 else alto
    if superficie == "Hastial derecho":
        return perp * ancho / 2 + np.array([0, 0, 0.0]), ax, np.array([0, 0, 1.0]), perp, hast
    return -perp * ancho / 2, ax, np.array([0, 0, 1.0]), -perp, hast


def _modo_y_fs(n_ext: list, R: np.ndarray, phis: list) -> tuple[str, float]:
    """Análisis cinemático tipo Goodman-Shi con una fuerza resultante R."""
    mag = np.linalg.norm(R)
    if mag < 1e-9:
        return "Estable (sin fuerza neta)", math.inf
    r = R / mag
    dots = [float(r @ n) for n in n_ext]
    if all(d < 1e-9 for d in dots):
        return "Caída libre", 0.0
    mejores = []
    for i, n in enumerate(n_ext):
        if dots[i] <= 0:
            continue
        s = r - dots[i] * n
        if np.linalg.norm(s) < 1e-9:
            continue
        s /= np.linalg.norm(s)
        if all(float(s @ n_ext[j]) < 1e-9 for j in range(3) if j != i):
            N = mag * dots[i]
            T = float(R @ s)
            mejores.append((f"Deslizamiento en J{i + 1}", N * math.tan(math.radians(phis[i])) / T if T > 1e-12 else math.inf))
    for i, j in combinations(range(3), 2):
        s = np.cross(n_ext[i], n_ext[j])
        if np.linalg.norm(s) < 1e-9:
            continue
        s /= np.linalg.norm(s)
        if s @ r < 0:
            s = -s
        k = 3 - i - j
        if float(s @ n_ext[k]) > 1e-9:
            continue
        Rp = R - (R @ s) * s
        A = np.stack([n_ext[i], n_ext[j]], axis=1)
        Ni, Nj = np.linalg.lstsq(A, Rp, rcond=None)[0]
        if Ni < -1e-9 or Nj < -1e-9:
            continue
        T = float(R @ s)
        res = Ni * math.tan(math.radians(phis[i])) + Nj * math.tan(math.radians(phis[j]))
        mejores.append((f"Deslizamiento en J{i + 1}–J{j + 1}", res / T if T > 1e-12 else math.inf))
    if not mejores:
        return "Estable (sin modo cinemático)", math.inf
    return min(mejores, key=lambda t: t[1])


def cuna_maxima(planos: list[tuple[float, float]], superficie: str, rumbo: float, ancho: float,
                alto: float, gamma: float = 2.7, phis: list | None = None,
                persistencias: list | None = None) -> Cuna:
    """persistencias (m): si una familia es menos persistente que la cara que debe formar,
    la cuña se reduce (homotecia desde el centro de la base) hasta que quepa."""
    phis = phis or [30.0, 30.0, 30.0]
    o, e1, e2, w, limite = _marco(superficie, rumbo, ancho, alto)
    N = [normal_plano(d, a) for d, a in planos]
    # trazas en el plano: n·(o + a e1 + b e2) = d  ->  (n·e1) a + (n·e2) b = d - n·o
    coef = [np.array([n @ e1, n @ e2]) for n in N]
    if any(np.linalg.norm(c) < 1e-6 for c in coef):
        return Cuna(superficie, False, nota="Una familia es paralela a la superficie")
    d0 = [0.0, 0.0, 1.0]  # tres rectas con desplazamientos de prueba

    def vertices(ds):
        pts = []
        for i, j in [(0, 1), (1, 2), (2, 0)]:
            A = np.stack([coef[i], coef[j]])
            if abs(np.linalg.det(A)) < 1e-9:
                return None
            pts.append(np.linalg.solve(A, [ds[i], ds[j]]))
        return pts

    tri = vertices(d0)
    if tri is None:
        return Cuna(superficie, False, nota="Dos familias tienen trazas paralelas en esta superficie")
    # escalar para que el ancho (dirección e2) sea igual al límite
    ext = max(p[1] for p in tri) - min(p[1] for p in tri)
    if ext < 1e-9:
        return Cuna(superficie, False, nota="Cuña degenerada")
    esc = limite / ext
    tri = [p * esc for p in tri]
    ds = [x * esc for x in d0]
    # centrar en la superficie
    c2 = (max(p[1] for p in tri) + min(p[1] for p in tri)) / 2
    c1 = sum(p[0] for p in tri) / 3
    base = [o + (p[0] - c1) * e1 + (p[1] - c2 + (0 if superficie == "Techo" else limite / 2)) * e2 for p in tri]
    if superficie == "Techo":
        base = [o + (p[0] - c1) * e1 + (p[1] - c2) * e2 for p in tri]
    # constantes de los planos que pasan por las aristas
    pares = [(0, 1), (1, 2), (2, 0)]
    dpl = [None] * 3
    for k, (i, j) in enumerate(pares):
        pass
    # el plano i contiene la arista entre los vértices que comparten la recta i
    # vértice 0 = rectas 0∩1, vértice 1 = 1∩2, vértice 2 = 2∩0
    dpl[0] = N[0] @ base[0]
    dpl[1] = N[1] @ base[1]
    dpl[2] = N[2] @ base[2]
    M = np.stack(N)
    if abs(np.linalg.det(M)) < 1e-9:
        return Cuna(superficie, False, nota="Las tres familias comparten una dirección: no forman cuña")
    apice = np.linalg.solve(M, dpl)
    prof = float((apice - o) @ w)
    if prof < 0:
        # la cuña simétrica (triángulo invertido) es la que entra en la roca
        cen = sum(base) / 3
        base = [2 * cen - b for b in base]
        dpl = [N[0] @ base[0], N[1] @ base[1], N[2] @ base[2]]
        apice = np.linalg.solve(M, dpl)
        prof = float((apice - o) @ w)
    # Recentrar sobre la superficie (traslación paralela a ella: no cambia la geometría)
    objetivo = 0.0 if superficie == "Techo" else limite / 2
    v2 = [float((b - o) @ e2) for b in base]
    v1 = [float((b - o) @ e1) for b in base]
    desp = (objetivo - (max(v2) + min(v2)) / 2) * e2 - (sum(v1) / 3) * e1
    base = [b + desp for b in base]
    apice = apice + desp
    # Persistencia: longitud máxima de traza que exige cada cara
    esc_p = 1.0
    if persistencias:
        caras = [(base[0], base[2]), (base[0], base[1]), (base[1], base[2])]
        for k, (a, b) in enumerate(caras):
            largo = max(np.linalg.norm(a - b), np.linalg.norm(a - apice), np.linalg.norm(b - apice))
            if persistencias[k] and persistencias[k] > 0 and largo > 0:
                esc_p = min(esc_p, persistencias[k] / largo)
        if esc_p < 1.0:
            cb = sum(base) / 3
            base = [cb + (b - cb) * esc_p for b in base]
            apice = cb + (apice - cb) * esc_p
            prof = float((apice - o) @ w)
    area = 0.5 * float(np.linalg.norm(np.cross(base[1] - base[0], base[2] - base[0])))
    vol = area * prof / 3
    peso = vol * gamma
    cen = (sum(base) + apice) / 4
    n_ext = []
    for k in range(3):
        n = N[k]
        n_ext.append(n if n @ (base[k] - cen) > 0 else -n)
    modo, fs = _modo_y_fs(n_ext, peso * GRAV, phis)
    nota = ""
    if esc_p < 1.0:
        nota = (f"Cuña reducida al {esc_p:.0%} de su tamaño máximo por la persistencia de las juntas "
                f"(peso al {esc_p ** 3:.0%})")
    return Cuna(superficie, True, base, apice, area, prof, vol, peso, modo, fs, tuple(planos), n_ext, nota, esc_p)


@dataclass
class Soporte:
    pernos: int
    fuerza: float      # t
    fs: float
    modo: str
    long_min: float    # m
    cumple: bool


def soporte_pernos(c: Cuna, rumbo: float, capacidad_t: float, espaciamiento: float,
                   fs_req: float = 1.5, anclaje: float = 1.0, phis: list | None = None) -> Soporte:
    phis = phis or [30.0, 30.0, 30.0]
    _, _, _, w, _ = _marco(c.superficie, rumbo, 1, 1)
    n = max(int(math.floor(c.area_base / espaciamiento ** 2)), 1 if c.area_base > 0 else 0)
    # todo perno que cruce la cuña aporta su capacidad completa (anclaje detrás del ápice)
    f = n * capacidad_t
    R = c.peso * GRAV + f * w
    modo, fs = _modo_y_fs(c.normales_ext, R, phis)
    if c.superficie == "Techo":
        # criterio de suspensión (peso muerto) para cuñas de techo
        fs = min(fs, f / c.peso) if c.peso > 0 and math.isfinite(fs) else (f / c.peso if c.peso > 0 else math.inf)
        modo = modo + " · criterio de peso muerto"
    return Soporte(n, f, fs, modo, c.altura + anclaje, fs >= fs_req)
