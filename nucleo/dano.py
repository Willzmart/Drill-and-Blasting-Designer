"""Zona dañada alrededor de la labor con la PPV de Holmberg–Persson, para pasarla al sostenimiento."""
import math

import numpy as np
from shapely.geometry import Polygon

from core import energy as en


def perfil(contorno, seg, y, umbrales, K, alpha, n=72, rmax=6.0, paso=0.05):
    """Penetración (m) de cada umbral de PPV, medida hacia afuera desde el contorno de proyecto en la sección y.

    No descuenta el efecto de las fallas (resultado del lado seguro) y usa la envolvente de los taladros."""
    pol = Polygon(contorno)
    ring = pol.exterior
    s = (np.arange(n) + 0.5) * ring.length / n
    P = np.array([ring.interpolate(v).coords[0] for v in s])
    T = np.array([ring.interpolate((v + 0.01) % ring.length).coords[0] for v in s]) - \
        np.array([ring.interpolate((v - 0.01) % ring.length).coords[0] for v in s])
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.c_[T[:, 1], -T[:, 0]] * (1 if ring.is_ccw else -1)
    r = np.arange(0, rmax + 1e-9, paso)
    X = P[:, None, :] + N[:, None, :] * r[None, :, None]
    Q = np.c_[X[..., 0].ravel(), np.full(X[..., 0].size, y), X[..., 1].ravel()]
    V = en.hp_ppv(Q, seg, K, alpha).reshape(n, len(r)) if len(seg["L"]) else np.zeros((n, len(r)))
    pen = [np.array([r[np.nonzero(v >= u)[0][-1]] if (v >= u).any() else 0.0 for v in V]) for u in umbrales]
    zona = np.where(N[:, 1] > 0.5, "Techo", np.where(N[:, 1] < -0.5, "Piso", np.where(N[:, 0] > 0, "Hastial derecho",
                                                                                     "Hastial izquierdo")))
    return dict(P=P, N=N, pen=pen, zona=zona, tope=rmax)


def resumen(pf, i):
    """Penetración máxima del umbral i por zona."""
    return {z: float(pf["pen"][i][pf["zona"] == z].max()) if (pf["zona"] == z).any() else 0.0
            for z in ("Techo", "Hastial derecho", "Hastial izquierdo", "Piso")}


def seccion_excavada(ancho, alto, rot, medida=0.0):
    """Sección que debe sostenerse: proyecto + sobrerotura (la mayor entre la estimada y la medida en campo)."""
    m = lambda z: max(rot.get(z, 0.0), medida)
    return ancho + m("Hastial derecho") + m("Hastial izquierdo"), alto + m("Techo")


def ajuste_campo_cercano(reg):
    """K y α de Holmberg–Persson desde registros (ppv mm/s, carga lineal kg/m, longitud m, distancia perpendicular m).

    Regresión log–log de la PPV contra q/R·2·atan(L/2R), con el geófono frente al centro de la carga."""
    d = np.array([r for r in reg if all(np.isfinite(r)) and min(r) > 0], float).reshape(-1, 4)
    if len(d) < 3:
        return None
    v, q, L, R = d.T
    X, Y = np.log(q / R * 2 * np.arctan(L / (2 * R))), np.log(v)
    sxx = ((X - X.mean()) ** 2).sum()
    if sxx < 1e-9:
        return None
    a = float(((X - X.mean()) * (Y - Y.mean())).sum() / sxx)
    b = float(Y.mean() - a * X.mean())
    st = float(((Y - Y.mean()) ** 2).sum())
    r2 = 1 - float(((Y - b - a * X) ** 2).sum()) / st if st > 0 else 1.0
    return dict(K=math.exp(b), alpha=a, r2=r2, n=len(d), rmin=float(R.min()), rmax=float(R.max()))


def ajuste_devine(reg, exp=0.5):
    """K y β de PPV = K·(D/Q^exp)^(−β) desde (ppv, carga kg, distancia m)."""
    d = np.array([r for r in reg if all(np.isfinite(r)) and min(r) > 0], float).reshape(-1, 3)
    if len(d) < 3:
        return None
    v, q, D = d.T
    X, Y = np.log(D / q ** exp), np.log(v)
    sxx = ((X - X.mean()) ** 2).sum()
    if sxx < 1e-9:
        return None
    b = float(((X - X.mean()) * (Y - Y.mean())).sum() / sxx)
    a = float(Y.mean() - b * X.mean())
    st = float(((Y - Y.mean()) ** 2).sum())
    return dict(K=math.exp(a), beta=-b, r2=1 - float(((Y - a - b * X) ** 2).sum()) / st if st > 0 else 1.0, n=len(d),
                dmin=float(D.min()), dmax=float(D.max()))
