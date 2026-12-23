"""Figuras Plotly: estereograma (tipo Dips) y cuñas en 3D (tipo Unwedge)."""
from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go

from .estructural import circulo_mayor, densidad, polo, proyectar

COLORES_FAM = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b", "#e377c2"]


def estereograma(dips, dipdirs, etiquetas=None, familias=None, rumbo_labor=None, red="equiarea",
                 contornos=True, ver_polos=True, titulo="Estereograma (hemisferio inferior)"):
    fig = go.Figure()
    if contornos and len(dips) >= 3:
        P = np.array([polo(d, a) for d, a in zip(dips, dipdirs)])
        xs, ys, Z = densidad(P, red)
        fig.add_trace(go.Contour(x=xs, y=ys, z=Z, colorscale="YlOrRd", opacity=0.75, showscale=True,
                                 contours=dict(start=10, end=100, size=10), line_width=0.5,
                                 colorbar=dict(title="% máx.", len=0.6, thickness=12),
                                 hoverinfo="skip", name="Densidad"))
    t = np.linspace(0, 2 * math.pi, 181)
    fig.add_trace(go.Scatter(x=np.sin(t), y=np.cos(t), mode="lines", line=dict(color="#222", width=1.5),
                             hoverinfo="skip", showlegend=False))
    for az, lab in [(0, "N"), (90, "E"), (180, "S"), (270, "W")]:
        a = math.radians(az)
        fig.add_annotation(x=1.09 * math.sin(a), y=1.09 * math.cos(a), text=lab, showarrow=False, font=dict(size=13))
    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers", marker=dict(symbol="cross-thin", size=10,
                             line=dict(color="#555", width=1)), hoverinfo="skip", showlegend=False))

    if ver_polos and len(dips):
        pts = [proyectar(polo(d, a), red) for d, a in zip(dips, dipdirs)]
        et = etiquetas if etiquetas is not None else [None] * len(pts)
        grupos = sorted(set(et), key=lambda x: (x is None, x))
        for g in grupos:
            idx = [i for i, e in enumerate(et) if e == g]
            color = "#444" if g is None else COLORES_FAM[g % len(COLORES_FAM)]
            fig.add_trace(go.Scatter(
                x=[pts[i][0] for i in idx], y=[pts[i][1] for i in idx], mode="markers",
                marker=dict(size=6, color=color, line=dict(color="white", width=0.5)),
                name="Polos" if g is None else f"Polos F{g + 1}",
                text=[f"{dips[i]:.0f}/{dipdirs[i]:03.0f}" for i in idx],
                hovertemplate="Buz./Dir. %{text}<extra></extra>"))

    for i, f in enumerate(familias or []):
        x, y = circulo_mayor(f.dip, f.dipdir, red=red)
        color = COLORES_FAM[i % len(COLORES_FAM)]
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=color, width=2.5),
                                 name=f"{f.nombre}: {f.dip:.0f}/{f.dipdir:03.0f}", hoverinfo="name"))
        px, py = proyectar(polo(f.dip, f.dipdir), red)
        fig.add_trace(go.Scatter(x=[px], y=[py], mode="markers+text", text=[f.nombre], textposition="top right",
                                 marker=dict(symbol="square", size=11, color=color, line=dict(color="black", width=1)),
                                 showlegend=False, hoverinfo="skip"))

    if rumbo_labor is not None:
        a = math.radians(rumbo_labor)
        fig.add_trace(go.Scatter(x=[-math.sin(a), math.sin(a)], y=[-math.cos(a), math.cos(a)], mode="lines",
                                 line=dict(color="black", width=3, dash="dash"), name=f"Eje de la labor ({rumbo_labor:03.0f}°)"))
        fig.add_annotation(x=math.sin(a) * 0.95, y=math.cos(a) * 0.95, ax=-math.sin(a) * 0.55, ay=-math.cos(a) * 0.55,
                           xref="x", yref="y", axref="x", ayref="y", showarrow=True, arrowhead=3, arrowwidth=2,
                           text="")

    fig.update_xaxes(range=[-1.18, 1.18], visible=False)
    fig.update_yaxes(range=[-1.18, 1.18], visible=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(title=titulo + (" · equiárea (Schmidt)" if red == "equiarea" else " · equiángulo (Wulff)"),
                      plot_bgcolor="white", height=560, margin=dict(l=10, r=10, t=50, b=10),
                      legend=dict(orientation="h", y=-0.02, font=dict(size=11)))
    return fig


def figura_cunas(cunas, ancho, alto, rumbo, largo=None):
    """Labor (caja de alambre) y cuñas como sólidos."""
    fig = go.Figure()
    a = math.radians(rumbo)
    ax = np.array([math.sin(a), math.cos(a), 0.0])
    perp = np.array([ax[1], -ax[0], 0.0])
    largo = largo or max(8.0, max((np.linalg.norm(c.vertices_base[0] - c.vertices_base[1]) for c in cunas if c.existe),
                                  default=8.0) * 1.6)
    # contorno de la labor en dos secciones y líneas longitudinales
    r = ancho / 2
    yc = max(alto - r, 0)
    ts = np.linspace(0, math.pi, 25)
    sec = [(-r, 0)] + [(-r, yc)] + [(r * math.cos(math.pi - t), yc + r * math.sin(math.pi - t)) for t in ts] + [(r, yc), (r, 0)]
    for s in (-largo / 2, largo / 2):
        pts = np.array([ax * s + perp * u + np.array([0, 0, v]) for u, v in sec])
        fig.add_trace(go.Scatter3d(x=pts[:, 0], y=pts[:, 1], z=pts[:, 2], mode="lines",
                                   line=dict(color="#555", width=4), showlegend=False, hoverinfo="skip"))
    for u, v in [(-r, 0), (-r, yc), (0, alto), (r, yc), (r, 0)]:
        p0, p1 = ax * (-largo / 2) + perp * u + [0, 0, v], ax * (largo / 2) + perp * u + [0, 0, v]
        fig.add_trace(go.Scatter3d(x=[p0[0], p1[0]], y=[p0[1], p1[1]], z=[p0[2], p1[2]], mode="lines",
                                   line=dict(color="#999", width=2), showlegend=False, hoverinfo="skip"))
    colores = {"Techo": "#e74c3c", "Hastial derecho": "#3498db", "Hastial izquierdo": "#27ae60"}
    for c in cunas:
        if not c.existe:
            continue
        v = np.array(c.vertices_base + [c.apice])
        fig.add_trace(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=[0, 0, 0, 1], j=[1, 1, 2, 2], k=[2, 3, 3, 3],
                                color=colores.get(c.superficie, "#888"), opacity=0.75, flatshading=True,
                                name=f"{c.superficie}: {c.peso:.1f} t", showlegend=True,
                                hovertemplate=f"{c.superficie}<br>{c.peso:.2f} t · {c.modo}<extra></extra>"))
        aristas = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
        xs, ys, zs = [], [], []
        for i, j in aristas:
            xs += [v[i, 0], v[j, 0], None]
            ys += [v[i, 1], v[j, 1], None]
            zs += [v[i, 2], v[j, 2], None]
        fig.add_trace(go.Scatter3d(x=xs, y=ys, z=zs, mode="lines", line=dict(color="black", width=3),
                                   showlegend=False, hoverinfo="skip"))
    fig.update_layout(height=560, margin=dict(l=0, r=0, t=30, b=0),
                      scene=dict(aspectmode="data", xaxis_title="Este (m)", yaxis_title="Norte (m)", zaxis_title="Cota (m)",
                                 camera=dict(eye=dict(x=1.6, y=-1.6, z=0.9))),
                      legend=dict(orientation="h", y=0.02))
    return fig


def figura_cuna_seccion(cunas, ancho, alto, rumbo):
    """Proyección de las cuñas sobre la sección transversal de la labor."""
    a = math.radians(rumbo)
    ax = np.array([math.sin(a), math.cos(a), 0.0])
    perp = np.array([ax[1], -ax[0], 0.0])
    fig = go.Figure()
    r = ancho / 2
    yc = max(alto - r, 0)
    ts = np.linspace(0, math.pi, 50)
    xs = [-r, -r] + [r * math.cos(math.pi - t) for t in ts] + [r, r]
    ys = [0, yc] + [yc + r * math.sin(math.pi - t) for t in ts] + [yc, 0]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#2c3e50", width=2), name="Labor", hoverinfo="skip"))
    colores = {"Techo": "#e74c3c", "Hastial derecho": "#3498db", "Hastial izquierdo": "#27ae60"}
    for c in cunas:
        if not c.existe:
            continue
        v = np.array(c.vertices_base + [c.apice])
        u, z = v @ perp, v[:, 2]
        # envolvente convexa 2D
        pts = sorted(set(zip(np.round(u, 6), np.round(z, 6))))

        def cross(o, a_, b):
            return (a_[0] - o[0]) * (b[1] - o[1]) - (a_[1] - o[1]) * (b[0] - o[0])
        lower, upper = [], []
        for p in pts:
            while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
                lower.pop()
            lower.append(p)
        for p in reversed(pts):
            while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
                upper.pop()
            upper.append(p)
        hull = lower[:-1] + upper[:-1] + [lower[0]]
        fig.add_trace(go.Scatter(x=[p[0] for p in hull], y=[p[1] for p in hull], fill="toself", mode="lines",
                                 fillcolor=colores.get(c.superficie, "#888"), opacity=0.55,
                                 line=dict(color="black", width=1), name=f"{c.superficie} ({c.peso:.1f} t)"))
    fig.update_yaxes(scaleanchor="x", scaleratio=1, title="m")
    fig.update_xaxes(title="m (mirando en el sentido del avance)")
    fig.update_layout(height=460, plot_bgcolor="white", margin=dict(l=10, r=10, t=30, b=10),
                      title="Cuñas proyectadas en la sección", legend=dict(orientation="h", y=-0.15))
    return fig
