"""Pruebas de las conexiones entre módulos."""
import json
import dataclasses
import math

import numpy as np
import pandas as pd
import pytest
from util import RAIZ, abrir, por_etiqueta

from core import energy as en
from core.avance import AvanceOptions, Drill, run_avance
from core.common import Rock, make_explosive
from core.sections import GALLERY_TYPES, build_section
from nucleo import dano, frente, juntas

FALLA = dict(n="F1", d=60.0, a=0.0, e=0.3, r=3, x=0.6, y=0.0, z=1.5, phi=20.0)


@pytest.fixture(scope="module")
def malla():
    rock = Rock()
    return rock, run_avance(build_section(GALLERY_TYPES[0], 3.5, 3.5, 1.25), rock, Drill(), make_explosive("Emulnor 1000", '1 1/4" x 12"'),
                            make_explosive("Emulnor 500", '1" x 12"'), AvanceOptions())


# ---------------------------------------------------------------- cálculo
def test_ejes_de_la_labor():
    # plano vertical que buza al Este (090): con avance al Norte su normal apunta a la derecha; con avance al Este, al frente
    assert np.allclose(frente.normal_labor(90, 90, 0), (1, 0, 0), atol=1e-9)
    assert np.allclose(frente.normal_labor(90, 90, 90), (0, 1, 0), atol=1e-9)
    assert np.allclose(frente.normal_labor(0, 123, 45), (0, 0, 1), atol=1e-9)


def test_sin_fallas_igual_al_original(malla):
    _, res = malla
    seg, P = en.segments(res, {}, 3.5), np.random.default_rng(1).uniform(0, 3, (300, 3))
    assert np.allclose(frente.campo(P, seg, [], "v"), en.hp_ppv(P, seg))
    assert np.allclose(frente.campo(P, seg, [], "e", rho=2.7), en.kleine(P, seg, 2.7))
    H, T, av = frente.ajustar(res.holes, [], 90, frente.Reglas())
    assert T.empty and not av and H.kg.sum() == pytest.approx(res.holes.kg.sum())


def test_energia_detras_de_la_falla(malla):
    _, res = malla
    seg = en.segments(res, {}, 3.5, res.holes[res.holes.x < 0])
    # plano vertical en x = 0.3, paralelo al avance, con panizo (absorbe 90 %)
    F = frente.planos([dict(FALLA, d=90.0, a=0.0, x=0.3)], 90)
    P = np.array([[1.5, 1.5, 1.5]])
    assert frente.campo(P, seg, F, "e")[0] / frente.campo(P, seg, [], "e")[0] == pytest.approx(0.1, rel=1e-6)
    assert frente.campo(P, seg, F, "v")[0] / frente.campo(P, seg, [], "v")[0] == pytest.approx(math.sqrt(0.1), rel=1e-6)
    Q = np.array([[-1.5, 1.5, 1.5]])
    assert frente.campo(Q, seg, F, "e")[0] == pytest.approx(frente.campo(Q, seg, [], "e")[0])


def test_material_inerte_donde_cruza(malla):
    _, res = malla
    f = dict(FALLA, d=90.0, a=90.0, x=0.0, y=1.8, e=0.2)         # perpendicular al avance, a 1.8 m
    R = frente.Reglas(en_cuele=True)
    H, T, _ = frente.ajustar(res.holes, [f], 90, R)
    assert len(T) == len(res.holes)
    for (_, a), (_, b) in zip(H.iterrows(), res.holes.iterrows()):
        c = 1.8 / b.uy
        assert not any(s0 < c + 0.3 and s1 > c - 0.3 for s0, s1, _ in a.cargas)
        assert a.kg == pytest.approx(sum((s1 - s0) * q for s0, s1, q in a.cargas)) and a.kg < b.kg
    H2, _, _ = frente.ajustar(res.holes, [f], 90, frente.Reglas())
    cu = res.holes.cuele.astype(bool)
    assert H2.kg[cu].sum() == pytest.approx(res.holes.kg[cu].sum())       # el cuele no se toca


def test_contorno_cercano(malla):
    _, res = malla
    f = dict(FALLA, d=90.0, a=0.0, x=1.7, e=0.1)                 # corre junto al hastial derecho
    H, T, av = frente.ajustar(res.holes, [f], 90, frente.Reglas())
    der = (res.holes.zona == "Hastiales") & (res.holes.x > 0)
    assert np.allclose(H.kg[der] / res.holes.kg[der], 0.6) and any("paralela" in a for a in av)
    assert frente.taladros_guia(res.holes, [f], 90, frente.Reglas())


def test_mover_cuele():
    f = dict(FALLA, d=90.0, a=0.0, x=0.0, e=0.1)
    libre, x = frente.mover_cuele((0.0, 1.5), 0.3, 3.0, [f], 90, 1.2)
    assert not libre and 0.55 <= abs(x) <= 0.65
    assert frente.mover_cuele((x, 1.5), 0.3, 3.0, [f], 90, 1.2)[0]


def test_dano_un_taladro():
    """Un taladro solo: la penetración debe coincidir con el radio que da la fórmula cerrada."""
    from core.domains import damage_radius
    seg = dict(a=np.array([[0.0, 0, 0]]), u=np.array([[0.0, 1, 0]]), L=np.array([3.0]), q=np.array([0.8]), e=np.array([3.5]), id=np.array([1]),
               r=np.array([0.02]))
    c = [(0.2 * math.cos(t), 0.2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 80, endpoint=False)]
    pf = dano.perfil(c, seg, 1.5, [800], 700, 0.7)
    assert pf["pen"][0].max() == pytest.approx(damage_radius(0.8, 3.0, 800, 700, 0.7) - 0.2, abs=0.06)


def test_calibraciones():
    r = [(700 * (q / d * 2 * math.atan(L / 2 / d)) ** 0.7, q, L, d) for q, L, d in ((0.8, 3, 0.5), (0.8, 3, 1.5), (1.2, 3, 3), (0.5, 2, 2))]
    a = dano.ajuste_campo_cercano(r)
    assert a["K"] == pytest.approx(700, rel=1e-6) and a["alpha"] == pytest.approx(0.7) and a["r2"] == pytest.approx(1)
    d = dano.ajuste_devine([(300 * (x / math.sqrt(w)) ** -1.6, w, x) for w, x in ((5, 10), (8, 20), (3, 40))])
    assert d["K"] == pytest.approx(300) and d["beta"] == pytest.approx(1.6)
    assert dano.ajuste_campo_cercano(r[:2]) is None


# ---------------------------------------------------------------- app completa
def _con_falla(at, **kw):
    at.session_state["fallas"] = [dict(FALLA, **kw)]
    return abrir("malla", at)


@pytest.mark.parametrize("p", ["inicio", "macizo", "clasif", "luz", "disc", "malla", "vib", "tl", "labor", "superficie", "vibsup", "taludes", "cargas", "pernos", "cimbras",
                               "shotcrete", "madera", "altos", "mathews", "cable", "arcos"])
def test_cada_pagina_abre(p):
    at = abrir(p)
    assert not at.exception and at.title


def test_macizo_comun_y_memoria():
    at = abrir("macizo")
    at.number_input(key="mz_rmr").set_value(35).run()
    at.number_input(key="mz_ucs").set_value(60.0).run()
    abrir("malla", at)
    assert at.number_input(key="mz_rmr").value == 35 and at.number_input(key="mz_ucs").value == 60
    por_etiqueta(at.number_input, "Ancho A").set_value(4.2).run()
    por_etiqueta(at.number_input, "Barra (pies)").set_value(9.0).run()
    kg = at.session_state["malla"]["kg"]
    abrir("labor", at)
    assert at.number_input(key="mz_rmr").value == 35 and at.session_state["malla"]["ancho"] == 4.2
    abrir("malla", at)
    assert por_etiqueta(at.number_input, "Ancho A").value == 4.2 and por_etiqueta(at.number_input, "Barra (pies)").value == 9.0
    assert at.session_state["malla"]["kg"] == pytest.approx(kg)
    abrir("cimbras", at)
    assert por_etiqueta(at.slider, "RMR").value == 35                   # ya no muestra el ejemplo del libro


def test_falla_llega_a_la_malla():
    at = abrir("malla")
    k0 = at.session_state["malla"]["kg"]
    _con_falla(abrir("inicio", at))
    assert not at.exception
    k1 = at.session_state["malla"]["kg"]
    assert k1 < k0
    at.toggle(key="rg_activas").set_value(False).run()
    assert at.session_state["malla"]["kg"] == pytest.approx(k0)
    at.toggle(key="rg_activas").set_value(True).run()
    at.toggle(key="rg_guias").set_value(True).run()
    for v in at.radio(key="fr_ver").options:
        at.radio(key="fr_ver").set_value(v).run()
        assert not at.exception
    por_etiqueta(at.button, "Calcular secuencia").click().run()
    assert not at.exception and at.session_state["seq"] is not None
    por_etiqueta(at.button, "Generar PDF").click().run()
    assert not at.exception and at.session_state["pdf_bytes"][:4] == b"%PDF"


def test_agregar_falla_desde_el_formulario():
    at = abrir("disc")
    at.number_input(key="nf_d").set_value(70.0)
    at.number_input(key="nf_x").set_value(0.8)
    por_etiqueta(at.button, "Agregar").click().run()
    por_etiqueta(at.button, "Agregar").click().run()
    assert not at.exception and [f["n"] for f in at.session_state["fallas"]] == ["F1", "F2"]
    assert at.session_state["fallas"][0]["d"] == 70 and at.session_state["fallas"][0]["x"] == 0.8
    abrir("disc", abrir("malla", at))
    assert len(at.session_state["fallas"]) == 2 and not at.exception


def test_contorno_con_cartuchos_y_falla():
    at = _con_falla(abrir())
    por_etiqueta(at.selectbox, "Carguío del contorno").select_index(1).run()
    assert not at.exception
    por_etiqueta(at.button, "Generar PDF").click().run()
    assert not at.exception


def test_boton_mover_cuele():
    at = _con_falla(abrir(), d=85.0, a=0.0, x=0.0, z=1.6, e=0.05)
    b = [b for b in at.button if b.label == "Mover el cuele ahí"]
    if b:
        b[0].click().run()
        assert not at.exception and at.number_input(key="cx_val").value != 0
        assert any("queda libre" in s.value for s in at.success)
    else:
        assert any("atraviesa el arranque" in w.value for w in at.warning)


def test_dano_llega_al_sostenimiento():
    at = abrir("labor", abrir("malla"))
    M = at.session_state["malla"]
    b, h = dano.seccion_excavada(M["ancho"], M["alto"], M["rotura"])
    assert por_etiqueta(at.metric, "Ancho × alto").value == f"{b:.2f} × {h:.2f}" and b > M["ancho"]
    p1 = float(por_etiqueta(at.metric, "Perno mínimo").value)
    por_etiqueta(at.toggle, "Anclar los pernos").set_value(False).run()
    assert float(por_etiqueta(at.metric, "Perno mínimo").value) <= p1
    abrir("macizo", at).number_input(key="mz_f_dano").set_value(0.15).run()
    d0 = M["dano"]["Hastial derecho"]
    abrir("malla", at)
    assert at.session_state["malla"]["dano"]["Hastial derecho"] > d0


def test_otras_labores_con_fallas_cargadas():
    at = _con_falla(abrir())
    for v in ("Chimenea", "Pique", "Producción", "Avance"):
        por_etiqueta(at.radio, "Tipo de labor").set_value(v).run()
        assert not at.exception, v


def test_copiar_a_superficie():
    at = abrir("disc")
    at.session_state["fallas"] = [FALLA]
    abrir("macizo", at)
    at.number_input(key="mz_ucs").set_value(88.0).run()
    por_etiqueta(at.toggle, "Incluir familias").set_value(True).run()
    por_etiqueta(at.button, "Copiar a Superficie").click().run()
    assert not at.exception
    abrir("superficie", at)
    S = at.session_state["S"]
    assert not at.exception and S["ucs"] == 88 and S["st"] == 8.8 and len(S["fal"]) == 1 and len(S["jun"]) == 3


def test_guardar_y_abrir():
    from comun import proyecto
    at = abrir("disc")
    at.slider(key="n_fam").set_value(4).run()
    at.session_state["fallas"] = [FALLA]
    abrir("macizo", at)
    at.number_input(key="mz_rmr").set_value(41).run()
    abrir("malla", at)
    por_etiqueta(at.number_input, "Ancho A").set_value(3.9).run()
    abrir("superficie", at)
    at.number_input(key="w_H").set_value(9.0).run()
    abrir("inicio", at)
    kg = at.session_state["malla"]["kg"]
    texto = at.session_state["_guardado"]
    assert json.loads(texto)["esquema"] == proyecto.ESQUEMA
    b = abrir()
    b.file_uploader[0].upload("p.json", texto.encode(), "application/json").run()
    assert not b.exception and b.success and not b.error
    abrir("malla", b)
    assert not b.exception and b.session_state["malla"]["kg"] == pytest.approx(kg)
    assert por_etiqueta(b.number_input, "Ancho A").value == 3.9 and b.number_input(key="mz_rmr").value == 41
    assert abrir("superficie", b).number_input(key="w_H").value == 9.0
    assert abrir("disc", b).slider(key="n_fam").value == 4 and not b.exception
    assert b.session_state["fallas"][0]["n"] == "F1"


# ---------------------------------------------------------------- vistas 3D
MODULOS = ["metal", "desp", "rampa", "cantera", "escollera", "trinchera", "ladera", "zanja", "nivel", "cimen", "prevol"]


def _superficie(m, fallas=True):
    from superficie import diseno as D
    S = D.nuevo()
    D.cambiar_modulo(S, m)
    if fallas:
        S["fal"] = D.limpiar_fallas([dict(n="F1", d=70, a=200, e=.4, x=4, y=6, r=3, phi=20)])
    return S, D.calcular(S)


@pytest.mark.parametrize("m", MODULOS)
def test_superficie_3d(m):
    from superficie import graficos3d as G3
    from superficie import motor as M
    S, R = _superficie(m)
    for g in (G3.banco, G3.macizo, G3.salida):
        assert len(g(S, R)[0].data) > 5
    e, d = M.campo(R.p, R.hs, "e"), M.campo(R.p, R.hs, "d")
    X, Z = np.meshgrid(d.xs, d.zs)
    k = np.isfinite(d.a) & (d.a > 1)
    P = np.c_[X[k], np.full(k.sum(), d.y0), Z[k]]
    assert np.allclose(G3.valores(R, P, "v"), d.a[k], rtol=1e-3)          # la PPV 3D es la misma del mapa 2D
    X, Z = np.meshgrid(e.xs, e.zs)
    k = np.isfinite(e.a) & (Z < S["H"])
    q = G3.valores(R, np.c_[X[k], np.full(k.sum(), e.y0), Z[k]], "e") * G3.escala(R, e) / e.a[k]
    assert np.median(q) == pytest.approx(1, abs=.02)                      # y la energía usa la misma escala
    for t, z in (("e", e), ("d", d)):
        assert G3.volumen(S, R, t, z, n=(10, 12, 10))[3]


def test_superficie_3d_no_sale_en_espejo():
    """Con la salida al Norte: derecha de la vista = Este. Un plano que buza al Este debe tener normal hacia +X."""
    from superficie import motor as M
    k = M.local(M.N(n="F", e=.1, x=0, y=0, r=0, d=60, a=90, phi=0), 0)
    n = np.array([k.ny, -k.nx, -k.nz])
    n *= np.sign(n[2])
    assert np.allclose(n, M.normal(60, 90), atol=1e-9)
    n0 = M.local(M.N(n="F", e=.1, x=0, y=0, r=0, d=60, a=0, phi=0), 0)
    m = np.array([n0.ny, -n0.nx, -n0.nz])
    assert np.allclose(m * np.sign(m[2]), M.normal(60, 0), atol=1e-9)


def test_corte_de_plano_con_caja():
    from nucleo.escena import corte_caja
    P = corte_caja((1, 1, 1), (.5, .5, .5), (0, 0, 0), (1, 1, 1))
    assert len(P) == 6 and np.allclose(P.sum(1), 1.5)
    assert corte_caja((0, 0, 1), (0, 0, 5), (0, 0, 0), (1, 1, 1)) is None


def test_pernos_3d_coinciden_con_la_planta():
    from calculos.dibujo import Sostenimiento, figura_planta
    from calculos.dibujo3d import _anclajes
    for tb in (True, False):
        for esp in (.9, 1.2, 1.5):
            s = Sostenimiento(4.5, 4.0, pernos_long=2.4, pernos_esp=esp)
            plano = next(t for t in figura_planta(s, 6.0, tb).data if t.name.startswith("Pernos"))
            assert len(_anclajes(s, esp, 6.0, tb)) == len(plano.x)


@pytest.mark.parametrize("sec", ["Diseño", "Macizo", "Salida", "Análisis"])
def test_superficie_alterna_3d_y_2d(sec):
    at = abrir("superficie")
    b = next(x for x in at.button_group if x.key == "sec")
    b.set_value(sec).run()
    assert not at.exception
    for x in [x.key for x in at.button_group if x.key.startswith("ed_v_")]:
        g = next(y for y in at.button_group if y.key == x)
        g.set_value(g.options[1] if isinstance(g.options[1], str) else g.options[1].content).run()
        assert not at.exception


def test_malla_y_dano_en_3d():
    at = _con_falla(abrir())
    for v in ("Sección", "Vista 3D"):
        at.radio(key="dn_ver").set_value(v).run()
        assert not at.exception
    assert at.radio(key="fr_ver").value == "Vista 3D"


# ---------------------------------------------------------------- juntas en la malla
def _fam(dip, dipdir, s=None, n=10, nombre="J1"):
    return dict(nombre=nombre, dip=dip, dipdir=dipdir, n=n, espaciamiento=s)


def test_angulos_de_las_juntas():
    from nucleo import juntas
    a = juntas.analizar([_fam(90, 0, .5)], 90)[0]                          # vertical y paralela al eje: paralela al hastial
    assert a["corona"] == pytest.approx(90) and a["der"] == pytest.approx(0, abs=1e-6) and a["traza"] == pytest.approx(.5)
    a = juntas.analizar([_fam(0, 0, .5)], 90)[0]                           # horizontal: paralela a la corona
    assert a["corona"] == pytest.approx(0, abs=1e-6) and a["izq"] == pytest.approx(90)
    assert juntas.analizar([_fam(90, 90, .5)], 90)[0]["paralela"]          # paralela al frente
    a = juntas.analizar([_fam(90, 45, .5)], 90)[0]
    assert a["traza"] == pytest.approx(.5 / math.sin(math.radians(45)))


def test_propuesta_por_juntas():
    from nucleo import juntas
    p = juntas.proponer([_fam(90, 0, .7)], 90, 1.0, .5)
    assert p.factor == dict(corona=1.0, izq=.7, der=.7) and p.f_ayudas == pytest.approx(.7) and p.avisos
    assert juntas.proponer([_fam(90, 0, .3)], 90, 1.0, .5).f_ayudas == 1   # bloques ya pequeños
    assert juntas.proponer([_fam(90, 0, 1.5)], 90, 1.0, .5).f_ayudas == 1  # más separadas que los taladros
    assert juntas.proponer([_fam(90, 0)], 90, 1.0, .5).Js is None
    assert [juntas.factor(a) for a in (10, 30, 50, 80, None)] == [.7, .8, .9, 1, 1]
    assert juntas.lilly([_fam(60, 90, .3)], 90, .5) == (20, 40) and juntas.lilly([_fam(60, 270, .8)], 90, .5) == (50, 20)
    assert juntas.lilly([_fam(60, 0)], 90, .5) == (None, 30)


def test_factor_por_lado(malla):
    rock, base = malla
    con = run_avance(build_section(GALLERY_TYPES[0], 3.5, 3.5, 1.25), rock, Drill(), make_explosive("Emulnor 1000", '1 1/4" x 12"'),
                     make_explosive("Emulnor 500", '1" x 12"'), AvanceOptions(f_lado=dict(corona=1, izq=1, der=.5)))
    der = lambda r: r.holes[(r.holes.zona == "Hastiales") & (r.holes.x > 0)]
    izq = lambda r: r.holes[(r.holes.zona == "Hastiales") & (r.holes.x < 0)]
    assert len(der(con)) > len(der(base)) and len(izq(con)) == len(izq(base))
    assert der(con).kg.mean() == pytest.approx(.5 * der(base).kg.mean()) and izq(con).kg.mean() == pytest.approx(izq(base).kg.mean())


def test_las_familias_entran_a_la_malla():
    at = abrir("malla")
    k0, n0 = at.session_state["malla"]["kg"], at.session_state["malla"]["taladros"]
    assert any("no toma en cuenta las juntas" in i.value for i in at.info)
    abrir("disc", at)
    assert all(f["espaciamiento"] for f in at.session_state["fam_frente"])
    abrir("malla", at)
    assert at.session_state["malla"]["kg"] == pytest.approx(k0)            # propone, pero no cambia nada sin aprobar
    next(b for b in at.button if b.label == "Aplicar a la malla").click().run()
    assert not at.exception
    M = at.session_state["malla"]
    assert M["taladros"] > n0 and M["kg"] < 1.15 * k0
    por_etiqueta(at.button, "Calcular secuencia").click().run()
    por_etiqueta(at.button, "Generar PDF").click().run()
    assert not at.exception and at.session_state["pdf_bytes"][:4] == b"%PDF"
    at.session_state["fallas"] = [FALLA]
    abrir("malla", abrir("labor", at))
    assert not at.exception and at.toggle(key="fam_on").value              # se conserva al cambiar de página
    for i in (1, 2):
        por_etiqueta(at.selectbox, "Carguío del contorno").select_index(i).run()
        assert not at.exception
    por_etiqueta(at.radio, "Criterio de diseño de la malla").set_value(por_etiqueta(at.radio, "Criterio de diseño de la malla").options[1]).run()
    assert not at.exception
    at.toggle(key="fam_on").set_value(False).run()
    assert not at.exception


def test_factores_de_junta_y_falla_no_se_acumulan(malla):
    _, res = malla
    f = dict(FALLA, d=90.0, a=0.0, x=1.7, e=0.1)
    H, _, _ = frente.ajustar(res.holes, [f], 90, frente.Reglas(), dict(der=.8))
    d = (res.holes.zona == "Hastiales") & (res.holes.x > 0)
    assert np.allclose(H.kg[d] / res.holes.kg[d], .6 / .8)


# ---------------------------------------------------------------- vibraciones de superficie y taludes
def _P(*q):
    from superficie.motor import N
    return [N(n=f"J{i + 1}", d=d, a=a, phi=phi, c=c) for i, (d, a, phi, c) in enumerate(q)]


def test_vibracion_limites_y_leyes():
    from superficie import motor as M
    from superficie import vibra as V
    assert V.osm(50)[0] == pytest.approx(31.75) and V.osm(500)[0] == pytest.approx(25.4) and V.osm(2000)[0] == pytest.approx(19.05)
    assert V.osm(500)[1] == pytest.approx(55 * .3048 / math.sqrt(.45359237))
    r = [(d, w, 900 * (d / math.sqrt(w)) ** -1.5) for d, w in ((100, 200), (200, 300), (400, 250), (800, 500))]
    q = V.ajuste(r)
    assert q.K == pytest.approx(900) and q.n == pytest.approx(1.5) and q.r2 == pytest.approx(1)
    assert M.ppv(300, M.wmax(300, 20, 900, 1.5), 900, 1.5) == pytest.approx(20)
    assert V.aire(400, V.q_aire(400, 133), ) == pytest.approx(133)


def test_onda_elemental():
    from superficie import vibra as V
    w = V.semilla(20)
    assert np.abs(w).max() == pytest.approx(1)
    juntos = V.onda(np.ones(4), np.zeros(4), w)
    assert np.abs(juntos).max() == pytest.approx(4)                        # cuatro taladros a la vez suman
    lejos = V.onda(np.ones(4), np.arange(4) * 2000., w)
    assert np.abs(lejos).max() == pytest.approx(1, rel=1e-3)               # muy separados, no
    medio = V.onda(np.ones(2), np.array([0., 25.]), w)                     # medio periodo de 20 Hz: se cancelan en parte
    assert np.abs(medio[30:]).max() < .5 * np.abs(w).max()                 # tras el primer pico queda menos de la mitad
    S, R = _superficie("cantera", False)
    p = V.ubicar(R, 400, 37, S["az"])
    assert np.linalg.norm(V.planta(R)[0] - p, axis=1).min() == pytest.approx(400, abs=1e-3)
    with pytest.raises(ValueError):
        V.semilla_registro([0, 1, 2], [0, 1, 0])


def test_talud_plano_contra_el_modulo_anterior():
    from superficie import motor as M
    from superficie import taludes as T
    P = _P((45, 0, 30, 10))
    a = M.cinematica(P, 0, 70, 12, 26, 150, 1.5).plano[0]
    b = T.mecanismos(P, 0, 70, 12, 26, FSo=1.5)[0]
    assert b.FS == pytest.approx(a.FS) and b["T"] == pytest.approx(a["T"], rel=1e-4)
    # sin cohesión ni agua, FS = tan φ / tan ψ
    assert T.plana(40, 30, 0, 20, 65, 26).FS == pytest.approx(math.tan(math.radians(30)) / math.tan(math.radians(40)))
    # el agua, la grieta con agua y el sismo bajan el FS
    f = lambda **k: T.plana(35, 35, 100, 60, 50, 26, **k).FS
    assert f() > f(agua=.5) > f(agua=1) and f(grieta=True) > f(grieta=True, agua=1) and f() > f(kh=.1)


def test_cuna_contra_el_modulo_anterior_y_geometria():
    from superficie import motor as M
    from superficie import taludes as T
    P = _P((60, 60, 32, 0), (55, 300, 28, 0))
    a = M.cinematica(P, 0, 70, 12, 26, 150, 1.5).cuna[0]
    b = next(m for m in T.mecanismos(P, 0, 70, 12, 26, FSo=1.5) if m.tipo == "Cuña")
    assert b.FS == pytest.approx(a.FS, rel=1e-6)
    assert T.cuna(b.G, *b.p, 26, 0, T=b["T"]).FS == pytest.approx(1.5, abs=1e-3)
    # cuña simétrica: volumen = área del triángulo de coronación × H / 3
    G = T.geometria_cuna(*_P((60, 50, 30, 0), (60, 310, 30, 0)), 10, 75, 0)
    base = np.linalg.norm(np.cross(G.B - G.A, G.C - G.A)) / 2
    assert G.V == pytest.approx(base * 10 / 3) and G.A1 == pytest.approx(G.A2)
    v = [T.cuna(b.G, *b.p, 26, 0, T=t).FS for t in np.linspace(0, 20000, 30)]
    assert all(y >= x - 1e-9 for x, y in zip(v, v[1:]))                    # más anclaje nunca baja el FS


def test_circular_y_hoek_brown():
    from superficie import taludes as T
    # caso 1(a) de ACADS: talud 2:1 de 10 m, c = 3, φ = 19.6, γ = 20; respuesta de referencia 1.00 (Bishop ≈ 0.99)
    assert T.circular(10, math.degrees(math.atan(.5)), 20, 3, 19.6).FS == pytest.approx(.99, abs=.02)
    h = T.hoek_brown(30, 5, 2, 0, 27, 100)
    assert h.mb == pytest.approx(.0672, abs=2e-4) and h.a == pytest.approx(.619, abs=1e-3) and h.s == pytest.approx(2.6e-5, abs=2e-6)
    assert T.circular(20, 50, 22, 20, 30, ru=.3).FS < T.circular(20, 50, 22, 20, 30).FS


def test_smr_y_bermas():
    from superficie import taludes as T
    q = T.smr(60, _P((40, 3, 30, 0))[0], 0, 70, 10)
    assert q.smr == pytest.approx(60 - .85 * 60 + 10) and q.clase == "V"
    assert T.smr(70, _P((80, 90, 30, 0))[0], 0, 60, 0).clase in ("IIb", "IIa")
    assert T.berma(15) == pytest.approx(7.5)
    assert T.angulo_interrampa(15, 90 - 1e-9, 15) == pytest.approx(45, abs=.01)
    y = 6.
    d = T.a_plano(y, T.N(tipo="Plana", k=_P((45, 0, 30, 0))[0]), 70, 0, 10)
    x, z = y / math.tan(math.radians(70)) + d * math.cos(math.radians(10)), y - d * math.sin(math.radians(10))
    assert z == pytest.approx(x * math.tan(math.radians(45)))              # el punto calculado está sobre el plano


def _con_juntas(az=0):
    from superficie import diseno as D
    at = abrir("superficie")
    S = at.session_state["S"]
    S["jun"] = D.limpiar_juntas([(d + i, a + i, 1, 1) for d, a in ((45, 5), (60, 62), (55, 300), (75, 182)) for i in (-2, 0, 2)])
    S.update(az=az, rmr=55, gsi=45)
    return at


def test_pagina_taludes():
    at = _con_juntas()
    abrir("taludes", at)
    assert not at.exception
    for v in ("Interrampa", "Global", "Banco"):
        por_etiqueta(at.radio, "Escala").set_value(v).run()
        assert not at.exception, v
    t = [d.value for d in at.dataframe if "FS con soporte" in d.value.columns][0]
    assert (t["Cumple"] == "✅").all()
    por_etiqueta(at.selectbox, "Anclaje").set_value("Cable de torones 15.2 mm").run()
    por_etiqueta(at.radio, "Resistencia del macizo").set_value("c y φ conocidos").run()
    assert not at.exception
    at.number_input(key="w_tal").set_value(60.0).run()
    assert at.session_state["S"]["tal"] == 60 and not at.exception


def test_pagina_vibraciones():
    at = _con_juntas()
    abrir("vibsup", at)
    assert not at.exception
    por_etiqueta(at.button, "Buscar").click().run()
    assert not at.exception
    b = [x for x in at.button if x.label == "Usar estos retardos"]
    if b:
        b[0].click().run()
        assert not at.exception
    at.session_state["S"]["mod"] = "taqueo"
    abrir("inicio", at)
    abrir("vibsup", at)
    assert not at.exception and at.info


def test_archivo_ajeno():
    from comun import proyecto
    for t in ("{}", "[]", '{"esquema": "otro"}'):
        with pytest.raises(ValueError):
            proyecto.abrir(t)
    assert (RAIZ / "assets").exists()


# ---------------------------------------------------------------- juntas y fallas en chimenea, pique y producción
from core.common import tilt_xyz                                                                                        # noqa: E402
from core.produccion import PROD_METHODS, ProdOptions, run_produccion                                                   # noqa: E402
from core.sections import build_vertical_section                                                                       # noqa: E402
from core.slot import SlotOptions, run_slot                                                                             # noqa: E402
from core.vertical import CHIMENEA_METHODS, PIQUE_METHODS, VerticalOptions, run_vertical                                # noqa: E402

FAMS = [dict(nombre="J1", n=30, espaciamiento=.9, dip=80, dipdir=85, phi=30), dict(nombre="J2", n=20, espaciamiento=.8, dip=70, dipdir=10, phi=30)]


def _vert(rock, labor, metodo, **k):
    vs = build_vertical_section("Rectangular" if labor == "Chimenea" else "Circular", 1.8 if labor == "Chimenea" else 6.0, 1.8 if labor == "Chimenea" else 6.0)
    return run_vertical(labor, vs, rock, make_explosive("Emulnor 1000", '1 1/4" x 12"'), VerticalOptions(method=metodo, d1_mm=45, **k))


def test_ejes_de_cada_labor():
    P, V = frente.Marco(90, "produccion", (0, 1)), frente.Marco(90, "vertical", (0, 1))
    n = P.normal(90, 90)                                                   # plano vertical que mira al este = avance
    assert np.allclose(np.abs(n), [1, 0, 0])
    a = P.M @ np.array([-1., 0, 0])                                        # la izquierda, mirando el avance, es +y
    assert np.allclose(a, [0, 1, 0]) and np.linalg.det(P.M) == pytest.approx(1)
    assert np.allclose(np.abs(V.normal(90, 90)), [0, 1, 0]) and np.allclose(np.abs(V.normal(0, 0)), [0, 0, 1])
    t = frente.Marco(90, "vertical", (0, 1), giro=math.radians(30))        # chimenea a 60°: los ejes giran como la vista 3D
    n0, nl = V.normal(35, 140), t.normal(35, 140)
    assert np.allclose(tilt_xyz(*nl, t.giro), n0)
    # una junta que buza 30° hacia el este es perpendicular a una chimenea que sube 60° hacia el este
    assert np.allclose(np.abs(t.normal(30, 90)), [0, 0, 1], atol=1e-9)


def test_traza_en_cada_plano():
    f = dict(FALLA, d=60., a=130., x=1., y=.5, z=2.)
    for m in (frente.Marco(40, "produccion", (0, 1)), frente.Marco(40, "produccion", (1, 2)), frente.Marco(40, "vertical", (0, 1), .4),
              frente.Marco(40, "produccion", (1, 2), corte=.3)):
        k = frente.planos([f], m)[0]
        for p in frente.traza(k, 1.3, -9, 9, -9, 9, m):
            Q = np.zeros(3)
            Q[list(m.plano)] = p
            Q[m.n] = 1.3 + m.corte * p[1]
            assert abs(frente.lado(k, Q)) < 1e-9


def test_reparto_del_contorno():
    c = juntas.cierre([_fam(90, 0)], frente.Marco(90, "vertical", (0, 1)))  # junta vertical paralela al lado y: pared x = ±a/2
    assert c.fc(1, 0) == .7 and c.fc(0, 1) == 1
    R = juntas.reparto([(0, 0), (2, 0), (2, 1), (0, 1), (0, 0)], c)
    assert [(k, round(f, 3)) for k, f, _ in R] == [(.7, .333), (1.0, .667)]
    assert juntas.konya_kd([_fam(60, 90)], 90) == .95 and juntas.konya_kd([_fam(60, 270)], 90) == 1.18


@pytest.mark.parametrize("labor,metodo", [("Chimenea", m) for m in CHIMENEA_METHODS] + [("Pique", m) for m in PIQUE_METHODS])
def test_verticales_con_juntas(malla, labor, metodo):
    rock, m = malla[0], frente.Marco(90, "vertical", (0, 1))
    a = _vert(rock, labor, metodo)
    n = _vert(rock, labor, metodo, juntas=juntas.Cierre())                 # factores en 1: la misma malla
    assert np.allclose(a.holes[["X0", "Y0", "kg", "S"]], n.holes[["X0", "Y0", "kg", "S"]]) if "Anillos" not in metodo else len(a.holes) == len(n.holes)
    c = _vert(rock, labor, metodo, juntas=juntas.cierre(FAMS, m, .8))
    if metodo == CHIMENEA_METHODS[5]:
        assert len(c.holes) == len(a.holes) and np.allclose(c.holes.kg, a.holes.kg)
        return
    ca, cc = a.holes[a.holes.zona == "Contorno"], c.holes[c.holes.zona == "Contorno"]
    assert len(cc) > len(ca) and cc.kg.mean() < ca.kg.mean()
    # la carga por metro de pared se conserva: cada taladro baja igual que su espaciamiento (el taladro sobrante es por redondeo)
    assert 0.9 < cc.kg.sum() / ca.kg.sum() < 1 + 1.6 / len(ca) + .1


def test_falla_en_pique_y_chimenea(malla):
    rock, R = malla[0], frente.Reglas()
    f = dict(FALLA, d=0., a=0., e=.1, x=0., y=0.)
    p, m = _vert(rock, "Pique", PIQUE_METHODS[4]), frente.Marco(90, "vertical", (0, 1))
    H, T, av = frente.ajustar(p.holes, [dict(f, z=-1.5)], m, R)
    q = H[~H.cuele.astype(bool)]
    assert all((s1 <= 1.2 + 1e-6 or s0 >= 1.8 - 1e-6) for c in q.cargas for s0, s1, _ in c)         # inerte 1.5 ± (0.05 + 0.25)
    assert H.kg.sum() < p.holes.kg.sum() and any("cuele" in a for a in av)
    assert np.allclose(H.kg[H.cuele.astype(bool)], p.holes.kg[H.cuele.astype(bool)])
    assert np.allclose(frente.ajustar(p.holes, [dict(f, z=1.5)], m, R)[0].kg, p.holes.kg)           # sobre el fondo: no toca nada
    v = _vert(rock, "Chimenea", CHIMENEA_METHODS[5])
    s0, s1, _ = v.holes.cargas.iloc[0][0]
    H, _, av = frente.ajustar(v.holes, [dict(f, z=v.holes.Z0.iloc[0] - (s0 + s1) / 2)], m, R)       # la carga esférica se avisa, no se parte
    assert np.allclose(H.kg, v.holes.kg) and any("esférica" in a for a in av)
    assert frente.en_el_eje(frente.planos([dict(f, z=-4.)], m)[0]) == pytest.approx(-4)


@pytest.mark.parametrize("metodo", PROD_METHODS)
def test_produccion_con_juntas(malla, metodo):
    rock, ex = malla[0], make_explosive("ANFO (granel)", '1 1/4" x 12"')
    o = ProdOptions(method=metodo, D_mm=64, length=12, width=6, height=5 if metodo in PROD_METHODS[5:8] else 12, up_h=10, room=6, ctrl_walls=True, ctrl_roof=True, slot=SlotOptions(widen=True))
    m = frente.Marco(90, "produccion", (0, 1) if metodo not in (PROD_METHODS[2], PROD_METHODS[5], PROD_METHODS[7]) else (1, 2))
    a, n = run_produccion(rock, ex, o), run_produccion(rock, ex, dataclasses.replace(o, juntas=juntas.Cierre(), juntas_slot=juntas.Cierre()))
    assert np.allclose(a.holes[["X0", "Y0", "Z0", "kg"]], n.holes[["X0", "Y0", "Z0", "kg"]])
    c = run_produccion(rock, ex, dataclasses.replace(o, juntas=juntas.cierre(FAMS, m, .8), juntas_slot=juntas.cierre(FAMS, frente.Marco(90, "produccion", (0, 1)), 1., transponer=True)))
    assert c.frag["B"] == pytest.approx(a.frag["B"] * (1 if metodo == PROD_METHODS[3] else .8))
    f = dict(FALLA, d=0., a=0., e=.1, x=0., y=0., z=3.)
    H, _, _ = frente.ajustar(c.holes, [f], m, frente.Reglas())
    assert H.kg.sum() <= c.holes.kg.sum() + 1e-9


def test_slot_dentro_del_tajeo(malla):
    """Una junta paralela a las cajas cierra solo los lados del slot que miran a las cajas."""
    c = juntas.cierre([_fam(90, 0)], frente.Marco(90, "produccion", (0, 1)), 1., transponer=True)
    assert c.fc(1, 0) == .7 and c.fc(0, 1) == 1                            # x del slot es el ancho del tajeo
    r = run_slot(malla[0], make_explosive("ANFO (granel)", '1 1/4" x 12"'), SlotOptions(juntas=c))
    k = r.holes[r.holes.zona == "Contorno"]
    assert set(k.f_junta) == {.7, 1.0} and all((abs(abs(q.x) - .85) < .01) == (q.f_junta == .7) or abs(abs(q.y) - .85) < .01 for q in k.itertuples())


@pytest.mark.parametrize("labor,k", [("Chimenea", "Chimenea"), ("Pique", "Pique"), ("Producción", "Producción")])
def test_otras_labores_proponen_y_el_usuario_aprueba(labor, k):
    at = abrir("malla")
    por_etiqueta(at.radio, "Tipo de labor").set_value(labor).run()
    met = lambda: [(m.label, m.value) for m in at.metric[:6]]
    m0 = met()
    at.session_state["fam_frente"], at.session_state["fallas"] = FAMS, [FALLA]
    at.run()
    assert met() == m0 and any("ninguna ubicada" in i.value for i in at.info)                      # nada cambia sin aprobar ni ubicar
    next(b for b in at.button if b.label == "Aplicar a la malla").click().run()
    m1 = met()
    assert not at.exception and at.toggle(key=f"fam_on_{k}").value and m1 != m0
    at.checkbox(key=f"w_fp_{k}_F1_0").check().run()
    at.number_input(key=f"w_fp_{k}_F1_3").set_value(-1.5 if labor == "Pique" else 3.0).run()
    at.number_input(key=f"w_fp_{k}_F1_1").set_value(6.0 if labor == "Producción" else 0.0).run()
    assert not at.exception and at.session_state["fal_pos"][k]["F1"][0] and met() != m1
    for v in at.radio(key=f"fo_ver_{k}").options:
        at.radio(key=f"fo_ver_{k}").set_value(v).run()
        assert not at.exception, v
    por_etiqueta(at.button, "Calcular secuencia").click().run()
    por_etiqueta(at.button, "Generar PDF").click().run()
    assert not at.exception and at.session_state["pdf_bytes"][:4] == b"%PDF"
    abrir("malla", abrir("disc", at))
    assert not at.exception and at.session_state["fal_pos"][k]["F1"][0]


# ---------------------------------------------------------------- costo y perforación de una sola voladura
COSTO = dict(exp=2.0, drill=10.0, acc=5.0, cord=1.0, spacer=1.0, pvc=1.0)


@pytest.mark.parametrize("metodo", PROD_METHODS)
def test_costo_de_una_voladura(malla, metodo):
    o = ProdOptions(method=metodo, D_mm=64, length=20, width=6, height=5 if metodo in PROD_METHODS[5:8] else 12, up_h=10, room=6, slot=SlotOptions(widen=True))
    f = lambda **k: run_produccion(malla[0], make_explosive("ANFO (granel)", '1 1/4" x 12"'), dataclasses.replace(o, **k), COSTO)
    r = f()
    S, hb = r.summary, en.blast_holes(r)
    m = r.p["f_perf"] * hb.L.sum()
    assert S["N° taladros cargados"] == len(hb) and S["Explosivo total (kg)"] == pytest.approx(hb.kg.sum())
    assert S["Perforación total (m)"] == pytest.approx(m) and S["Perforación específica (m/m³)"] == pytest.approx(m / S["Volumen roto (m³)"])
    base = 10 * m + 2 * hb.kg.sum() + 5 * len(hb) + S.get("Costo cordón y espaciadores (US$)", 0)
    assert S["Costo total por disparo (US$)"] == pytest.approx(base) and S["Costo por tonelada (US$/t)"] == pytest.approx(base / S["Tonelaje roto (t)"])
    # alargar el tajeo no puede encarecer la tonelada: antes sí lo hacía
    if metodo not in (PROD_METHODS[3], PROD_METHODS[5], PROD_METHODS[7]):
        assert f(length=60).summary["Costo por tonelada (US$/t)"] == pytest.approx(S["Costo por tonelada (US$/t)"], rel=.12)


def test_costo_por_tramos(malla):
    rock = malla[0]
    for metodo in CHIMENEA_METHODS[3:]:
        a, b = (_vert(rock, "Chimenea", metodo, length=L).summary["Perforación específica (m/m³)"] for L in (15, 30))
        assert a == pytest.approx(b, rel=.02), metodo                       # no depende de la altura de la chimenea
    a, b = (run_slot(rock, make_explosive("ANFO (granel)", '1 1/4" x 12"'), SlotOptions(L=L, blast="Por tramos")).summary for L in (12, 24))
    assert a["Perforación específica (m/m³)"] == pytest.approx(b["Perforación específica (m/m³)"], rel=.1)


# ---------------------------------------------------------------- reglas de publicaciones
from nucleo import evidencia as ev                                                                                      # noqa: E402


def test_curvas_publicadas():
    assert ev.luz(60)[0] == pytest.approx(9.1) and ev.zona_luz(20, 2) == "inestable" and ev.zona_luz(60, 12) == "potencialmente inestable"
    assert all(ev.luz(r)[0] <= ev.luz(r)[1] for r in range(5, 96))
    # casos de la fig. 9 del paper: (RH, N') y la clase del polígono donde se dibujan
    assert ev.dilucion(90, 10) == "< 5 %" and ev.dilucion(6, 11) == "10 a 15 %" and ev.dilucion(.65, 8.2) == "> 20 %"
    for c, _, _ in ev.DILUCION:
        assert ev.dilucion(8.0, .999 * ev.rh_para(8.0, c)) == c or c == "15 a 20 %"
    assert ev.factor_c_potvin(0) == 2 and ev.factor_c_potvin(90) == pytest.approx(8) and ev.factor_b_potvin(180) == .3
    assert ev.burden_rustan(102)[1] == pytest.approx(2.80, abs=.01)
    assert ev.adherencia("Split Set 46 mm", 50)[0] == 2.6 and ev.adherencia("Split Set 46 mm", 20)[0] is None and ev.adherencia("Inflable tipo Swellex", 44)[0] == 1.49
    L = ev.LEY_ABANICO                                                     # el paper da 2668.2 mm/s a 5.5 m con 203 kg por retardo
    assert L["K"] * (5.5 / 203 ** .5) ** -L["beta"] == pytest.approx(2668.2, rel=.06)


def test_contraste_de_mallas(malla):
    rock, res, *_ = malla
    M = dict(rmr=28, rqd=45, ucs=35.0)
    # junta con rumbo paralelo al avance (norte) que buza al oeste: sale a la labor en el hastial derecho
    f = [dict(nombre="J1", n=9, espaciamiento=.2, dip=70, dipdir=270, phi=30, abertura=4.0)]
    F = {r["Tema"]: r for r in ev.revisar(res, "Avance", M, f, 0.0)}
    assert F["J1 buza hacia la labor en el hastial derecho"] and F["Juntas por espaciamiento del contorno"]["Estado"] == "Revisar"
    assert F["Abertura de J1"]["Estado"] == "Revisar" and F["RQD y daño por voladura"]["Estado"] == "Revisar"
    ex = make_explosive("ANFO (granel)", '1 1/4" x 12"')
    s = run_slot(rock, ex, SlotOptions())
    G = {r["Tema"]: r for r in ev.revisar(s, "Producción", disparo=(12.0, True, 4.0))}
    assert G["Alivio para romper la chimenea ciega de una vez"]["Estado"] == "Revisar" and "CVR" in " ".join(G)
    # CVR a mano: un vacío de 200 mm y un taladro de 100 mm a 300 mm entre centros
    R, h = pd.DataFrame([dict(X0=0., Y0=0., d_mm=200.)]), pd.Series(dict(X0=.3, Y0=0., d_mm=100.))
    a, b, d = .1, .05, .3
    t = math.asin((a - b) / d)
    hull = 2 * (.5 * (a + b) * d * math.cos(t)) + a * a * (math.pi / 2 + t) + b * b * (math.pi / 2 - t)
    v = math.pi * (a * a + b * b)
    assert ev.cvr(R, h) == pytest.approx(100 * v / (hull - v), rel=.02)


def test_pantallas_con_publicaciones():
    at = abrir("malla")
    assert not at.exception and any("otros. Solo informa" in c.value for c in at.caption)
    abrir("mathews", at)
    assert not at.exception and any("Dilución esperada" in d.value.columns for d in at.dataframe)
    abrir("pernos", at)
    at.button(key="u3").click().run()
    assert not at.exception and at.session_state["capacidad_t"] == pytest.approx(2.6 * 1.5 if at.number_input else 0, rel=.01)
    abrir("vib", at)
    next(b for b in at.button if b.label == "Usar en la malla como referencia").click().run()
    assert at.session_state["devine"]["K"] == 623.87
