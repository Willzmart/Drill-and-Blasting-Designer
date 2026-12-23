"""Pruebas de las conexiones entre módulos."""
import json
import math

import numpy as np
import pytest
from util import RAIZ, abrir, por_etiqueta

from core import energy as en
from core.avance import AvanceOptions, Drill, run_avance
from core.common import Rock, make_explosive
from core.sections import GALLERY_TYPES, build_section
from nucleo import dano, frente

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


@pytest.mark.parametrize("p", ["inicio", "macizo", "clasif", "disc", "malla", "vib", "tl", "labor", "superficie", "cargas", "pernos", "cimbras",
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


def test_archivo_ajeno():
    from comun import proyecto
    for t in ("{}", "[]", '{"esquema": "otro"}'):
        with pytest.raises(ValueError):
            proyecto.abrir(t)
    assert (RAIZ / "assets").exists()
