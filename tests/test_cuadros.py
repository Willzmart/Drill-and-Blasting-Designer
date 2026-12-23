"""Cuadros de madera ajustados al tipo de galería."""
import pytest
from shapely.geometry import Polygon

from calculos import cuadros as cq
from calculos import dibujo as db
from calculos import dibujo3d
from calculos import madera as md
from calculos import madera_practica as mp
from calculos.labor import DatosLabor, disenar_labor
from comun import seccion_ui
from util import abrir, por_etiqueta

TIPOS = cq.GALLERY_TYPES


@pytest.mark.parametrize("tipo", TIPOS)
@pytest.mark.parametrize("modo", cq.MODOS)
@pytest.mark.parametrize("medidas", [(1.5, 1.8), (2.4, 2.7), (4, 4), (5, 4.5)])
def test_nada_sale_del_contorno(tipo, modo, medidas):
    c = cq.ajustar(tipo, *medidas, 0.25, modo=modo)
    if c is None:
        assert medidas[0] < 2 and tipo.startswith("Herradura")
        return
    p, borde = cq.piezas(c), c.contorno.buffer(1e-6)
    assert all(borde.contains(Polygon(q)) for q in p["postes"] + [p["sombrero"]] + p["topes"] + p["costillas"] + p["travesanos"])
    assert all(c.contorno.contains(Polygon([(x + a, z + b) for a, b in ((-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05))])) for x, z in p["rollizos"])
    assert c.angulo <= 4.01 and (modo != cq.MODOS[1] or c.angulo == 0)
    assert 0 < c.area_libre < c.area_excavada


def test_cuadro_recto_a_todo_el_ancho_es_el_del_libro():
    r = md.cuadro_madera(0.70, 2.4, 2.4, 2.7, 1.0, d_usado_cm=22.74)
    v = cq._esfuerzos(2.4, 2.4, 0, .2274, 0.70 * 2.4 * 2.7, 2.4, 1.0)
    assert (v.q, v.v, v.mu, v.tau, v.lam, v.omega, v.sigma_poste) == pytest.approx(
        (r.qt_kg_m, r.va, r.mu, r.tau, r.lam, r.omega, r.sigma_tension))
    assert v.ok == (r.corte_ok and r.poste_ok)


def test_poste_inclinado_en_equilibrio():
    c = cq.ajustar("Trapezoidal", 4, 4, .25)
    v = cq.verificar(c, 5, 4, 1)
    assert 2 * v.v == pytest.approx(5 * 4 * 1000)               # toda la carga del ancho baja por los postes
    assert v.n ** 2 == pytest.approx(v.v ** 2 + v.h ** 2)
    k = cq.verificar(c, 5, 4, 1, k_lat=2.0)
    assert k.mu_hastial == pytest.approx(2.0 * 5000 * c.largo_poste ** 2 / 8 * 100) and k.uso_poste > v.uso_poste
    assert cq.verificar(c, 5, 4, 1, k_lat=.01).uso_poste == v.uso_poste          # manda el mayor, no la suma
    assert cq.verificar(c, 5, 4, 1, k_lat=.01, metodo=cq.METODOS[2]).uso_poste < v.uso_poste
    assert cq.verificar(c, 5, 4, 1, 150, 12, 110).uso_poste > v.uso_poste


def test_galibo_del_equipo():
    libre = cq.ajustar(TIPOS[1], 4, 4, .25)
    c = cq.ajustar(TIPOS[1], 4, 4, .25, galibo=(1.6, 3.2))
    assert libre.libre_alto < 3.2 <= c.libre_alto and c.galibo_ok
    c = cq.ajustar(TIPOS[1], 4, 4, .25, galibo=(3.8, 3.8))
    assert c.galibo_ok is False and any("equipo" in t for t in cq.avisos(c, cq.verificar(c, 5, 4, 1)))


@pytest.mark.parametrize("tipo", TIPOS)
def test_dibujos_siguen_la_seccion(tipo):
    s = db.Sostenimiento(4, 4, tipo=tipo, pernos_long=2.4, pernos_esp=1.2, shotcrete_cm=7.5, malla=True, cimbra="6H20", arco_cm=25,
                         madera_pulg=10, madera_esp=1.0, h_carga=2.0)
    C, I = db.contorno(s), db._offset(s, .3)
    assert len(C) == len(I) and C[0][1] == 0 and C[-1][0] == pytest.approx(-C[0][0])
    pol = db._seccion(s).polygon.buffer(1e-6)
    assert all(pol.contains(Polygon([(x, y), (x + 1e-6, y), (x, y + 1e-6)]).centroid) for x, y in I[1:-1])
    pos = db.posiciones_anillo(s, 1.2, 1.0)
    assert sorted(round(p[0][0], 5) for p in pos) == sorted(round(-p[0][0], 5) for p in pos)
    for (x, y), (nx, ny) in pos:                                  # la normal sale de la excavación
        assert not db._seccion(s).polygon.contains(Polygon([(x + .05 * nx, y + .05 * ny), (x + .051 * nx, y + .05 * ny), (x + .05 * nx, y + .051 * ny)]))
    assert db.figura_seccion(s).data and db.figura_planta(s).data and dibujo3d.labor(s).data


def test_medio_punto_igual_al_contorno_de_siempre():
    a, b = db.Sostenimiento(4, 4), db.Sostenimiento(4, 4, tipo=TIPOS[1])
    assert db.perimetro_sostenido(a, 1) == pytest.approx(db.perimetro_sostenido(b, 1), rel=2e-3)
    for p, q in zip(db.posiciones_anillo(a, 1.2, 1), db.posiciones_anillo(b, 1.2, 1)):
        assert p[0] == pytest.approx(q[0], abs=5e-3) and p[1] == pytest.approx(q[1], abs=5e-2)


@pytest.mark.parametrize("tipo", TIPOS)
def test_diseno_de_la_labor_usa_la_seccion(tipo):
    r = disenar_labor(DatosLabor(ancho=2.4, alto=2.7, tipo=tipo, rmr=45, criterio_carga="Unal (RMR)"))
    o = next(o for o in r.opciones if o.sistema.startswith("Cuadros"))
    assert r.cuadro and o.cumple and o.dibujo["madera_geom"] is r.cuadro
    assert r.cuadro.largo_sombrero < 2.4


def test_seccion_excavada_conserva_la_forma():
    s = dict(tipo=TIPOS[0], ancho=4.0, alto=4.0, radio=1.2, techo=None)
    e = seccion_ui.ampliar(s, 4.4, 4.2)
    assert (e["ancho"], e["alto"], e["radio"]) == pytest.approx((4.4, 4.2, 1.4))
    assert seccion_ui.ampliar(dict(tipo=TIPOS[4], ancho=4.0, alto=4.0, radio=None, techo=3.2), 4.4, 4.2)["techo"] == pytest.approx(3.6)


@pytest.mark.parametrize("pagina,k", [("labor", "lab_"), ("madera", "mad_")])
def test_paginas_con_cada_seccion(pagina, k):
    at = abrir(pagina)
    for t in TIPOS:
        por_etiqueta(at.selectbox, "Tipo de galería").set_value(t).run()
        por_etiqueta(at.number_input, "Ancho (m)").set_value(2.0).run()
        por_etiqueta(at.number_input, "Ancho (m)").set_value(4.0).run()
        if t.startswith("Baúl"):
            por_etiqueta(at.number_input, "Radio del baúl").set_value(1.9).run()
        assert not at.exception, at.exception


def test_la_seccion_de_la_malla_llega_al_cuadro():
    at = abrir("malla")
    por_etiqueta(at.selectbox, "Tipo de galería").set_value(TIPOS[4]).run()
    assert at.session_state["malla"]["tipo"] == TIPOS[4] and at.session_state["malla"]["techo"]
    for p in ("labor", "madera"):
        at = abrir(p, at)
        assert not at.exception, at.exception
        assert any("Trapezoidal" in c.value for c in at.caption)


# ------------------------------------------------------------- contraste con los documentos
def test_tesis_chalhuane_cargas():
    r = md.cuadro_madera(.65, 2.5, 2.4, 2.7, 1.0)                                  # recto @ 1.00 m, págs. 91 a 93
    assert (r.qt_kg_m, r.va, r.mu, r.dc_req, r.tau) == pytest.approx((4387.5, 5484.38, 342773.44, 23.19, 17.31), rel=1e-3)
    r = md.cuadro_madera(.65, 2.21, 2.4, 2.7, 1.2)                                 # cónico @ 1.20 m, págs. 100 a 102
    assert (r.qt_kg_m, r.va, r.mu, r.dc_req, r.tau) == pytest.approx((4654.26, 5142.96, 284148.39, 21.78, 18.41), rel=1e-3)
    assert mp.k_hastial(35, 60) == pytest.approx(.77, abs=.005)
    v = cq._esfuerzos(2.5, 2.4, 0, .2319, 3.70, 2.1, 1.0, k_lat=2.84 / 3.70)       # poste, pág. 96
    assert v.mu_hastial == pytest.approx(204480, rel=1e-3)


def test_tesis_chalhuane_geometria():
    c, s = cq.para_luz(2.10, 2.40, .2032, 0)
    assert c.largo_sombrero == pytest.approx(2.50, abs=.01)                         # fig. 31
    a = __import__("math").degrees(__import__("math").atan(.15 / 2.4))
    c, s = cq.para_luz(2.10, 2.40, .2032, a)                                        # fig. 34: 1.80 arriba, sombrero 2.21, poste 2.74
    assert (c.libre_techo, c.largo_sombrero, c.largos[0]) == pytest.approx((1.80, 2.21, 2.74), abs=.01)
    p, borde = cq.piezas(c), c.contorno.buffer(1e-6)
    assert all(borde.contains(Polygon(q)) for q in p["postes"] + [p["sombrero"]] + p["costillas"] + p["topes"])


def test_la_shole_luz_libre():
    c = cq.ajustar("Rectangular", 2.4, 2.4, .2032, modo=cq.MODOS[1], holgura=.02)   # galería 2.40 × 2.40 con Ø 8"
    assert (c.libre_piso, c.libre_alto) == pytest.approx((1.95, 2.20), abs=.03)


def test_apoyo_del_encribado():
    f = lambda a: cq._esfuerzos(2, 2.4, 0, .2, 5, 2.4, 1, apoyo=a).mu
    u, p, c = map(f, cq.APOYOS)
    assert c == pytest.approx(2 * u) and p < u


def test_costo_y_vida():
    assert all(mp.precio_puntal(d) == pytest.approx(p, rel=.04) for d, p in mp.PUNTALES.items())
    assert [mp.reposiciones(10, m) for m in (6, 10, 11, 24)] == [0, 0, 1, 2]
    k = mp.costo(9, [2.92, 2.82, 2.5], 1.0, puntal=56)
    assert k.madera * mp.TC == pytest.approx(168)
    # La tabla 10 reparte los tres puntales entre 2.5 cuadros; con ese reparto sale su costo.
    t = ((mp.MANO + 168 / 2.5) * 1.1 + mp.OTROS) / mp.TC
    assert t == pytest.approx(78.83, rel=.002) and k.cuadro > t


def test_castillo_ejemplo_de_barczak():
    pul = dict(altura_m=80 * .0254, largo_cm=30 * 2.54, ancho_cm=6 * 2.54, espesor_cm=5 * 2.54)
    kips = lambda n, x: mp.castillo(n=n, psi=987, dureza=1145, **pul).fuerza(x * 25.4) / .453592
    c = mp.castillo(n=3, psi=987, dureza=1145, **pul)
    assert (c.A, c.Kp, c.ht, c.pct, c.ar, c.arf) == pytest.approx((319.8, 17.2, .68, .9, 4.44, .94), rel=.01)
    assert (kips(2, 2.4), kips(3, 2.4), kips(4, 2.4)) == pytest.approx((132, 266, 474), rel=.01)
    assert c.fuerza(c.acortamiento(100)) == pytest.approx(100)
    assert mp.castillo(n=3, psi=987, dureza=1145, vuelo=False, **pul).fuerza(60) < c.fuerza(60)


def test_madera_humeda_y_norma():
    assert cq.admisibles(cq.LIBRO, "Húmeda o verde (> 20 %)")[:2] == (140.0, 15.0)
    assert cq.admisibles("E.010 grupo B", "Húmeda o verde (> 20 %)") == cq.ADMISIBLES["E.010 grupo B"]


def test_pagina_madera_por_luz():
    at = abrir("madera")
    por_etiqueta(at.radio, "Sección").set_value("Luz libre que necesito").run()
    assert not at.exception, at.exception
    por_etiqueta(at.selectbox, "Esfuerzos admisibles").set_value("Escribir").run()
    por_etiqueta(at.selectbox, "Apoyo del encribado").set_value(cq.APOYOS[2]).run()
    assert not at.exception, at.exception
    assert any("duplica" in w.value for w in at.warning)


# ------------------------------------------------------------- manuales de enmaderadores
from calculos import chimeneas_madera as cm  # noqa: E402
from calculos import ensambles as en  # noqa: E402


def test_union_marsa():
    m = dict(en.medidas(en.MARSA, 9 * 2.54))                                        # Ø 9": 2" × 6" × 7", pág. 63
    assert (m["Rebaje bajo el sombrero"], m["Largo de la espiga"], m["Ancho de la espiga"]) == ("5.1 cm", "15.2 cm", "17.8 cm")
    assert .55 < en.geometria(en.MARSA, 20.32)[2] / 324.3 < .67                     # la espiga de 12 × 16 cm de Chalhuane da 0.59


def test_union_ingemmet():
    m = dict(en.medidas(en.SIMPLE, 18.0))                                           # maderos de 18 cm, pág. 128
    assert (m["Cara mayor"], m["Profundidad"]) == ("14.4 cm", "3.6 cm")
    for t in en.TIPOS:
        p = en.perfil(t, 18.0)
        assert p[0][0] == 0 and p[-1] == (18.0, 0) and max(q[1] for q in p) <= 6.0
        assert en.figura(t, 18.0, 4).data


def test_union_sin_rebaje_es_el_corte_del_libro():
    e = en.revisar(en.BOCA, 22.74, 5000.0)
    assert e.tau == pytest.approx(5000 / (.75 * 3.14159265 * 22.74 ** 2 / 4)) and e.tope == 0
    assert en.revisar(en.BOCA, 22.74, 5000.0, empuje=9000).tope == float("inf")
    a, b = en.revisar(en.DOBLE, 22.74, 5000.0, empuje=4000), en.revisar(en.DOBLE, 22.74, 5000.0, empuje=4000, abre=1000)
    assert a.tau > e.tau and b.tope < a.tope                                        # inclinar el poste alivia el resalte
    x = cq.disenar(TIPOS[0], 2.4, 2.7, 4.5, 1.0)
    y = cq.disenar(TIPOS[0], 2.4, 2.7, 4.5, 1.0, ensamble=en.MARSA)
    assert x[2].uso_ensamble == 0 and y[0] >= x[0] and y[3]


def test_conico_marsa():
    from math import atan, degrees
    for piso, techo, g in ((2.10, 1.70, 4.8), (2.40, 1.80, 7.1)):                   # 7' × 8' y 8' × 8', pág. 19
        a = degrees(atan((piso - techo) / 2 / 2.40))
        assert a == pytest.approx(g, abs=.05)
        assert cq.para_luz(piso, 2.40, .2032, a)[0].libre_techo == pytest.approx(techo, abs=.01)


@pytest.mark.parametrize("tipo", TIPOS)
def test_cojo_y_solera(tipo):
    n = cq.completar(cq.ajustar(tipo, 2.4, 2.7, .2))
    c = cq.completar(cq.ajustar(tipo, 2.4, 2.7, .2), cojo=1, solera=True)
    p = cq.piezas(c)
    assert len(p["postes"]) == 1 and max(x for x, _ in p["postes"][0]) < 0 and p["solera"] and not p["patillas"]
    assert c.luz > n.luz and c.largo_sombrero > n.largo_sombrero and len(c.largos) == 3 and len(n.largos) == 3
    r = cq.verificar(c, 4, 2.4, 1.0, ensamble=en.MARSA)
    s = cq.revisar_solera(c, r)
    assert s.con < s.sin and s.uso > 0 and any("cojo" in t for t in cq.avisos(c, r))
    k = db.Sostenimiento(2.4, 2.7, tipo=tipo, madera_pulg=8, madera_esp=1, madera_geom=c)
    assert db.figura_seccion(k).data and dibujo3d.labor(k).data


def test_flexion_ingemmet_da_la_reserva_del_libro():
    """Rotura de redondos al centro de la luz (pág. 25): 100 mm a 2 m entre 1.5 y 1.6 t; 70 mm a 2 m entre 0.5 y 0.6 t; 100 mm a 1 m entre 3 y 3.5 t."""
    s = [P * L / 4 * 1e5 / (3.14159265 * d ** 3 / 32) for P, L, d in ((1.55, 2, 10), (.55, 2, 7), (3.25, 1, 10))]
    assert all(760 < x < 850 for x in s) and 2.6 < min(s) / 280 < 3.0


def test_chimenea_marsa():
    assert [len(cm.square_set(r, d).barras) for r, d in ((50, False), (30, False), (50, True), (30, True))] == [4, 4, 7, 7]   # págs. 32 y 33
    s = cm.square_set(50)
    assert s.paso == pytest.approx(1.38) and s.seccion == (1.40, 1.70) and cm.square_set(40).luz_poste == 1.00
    assert sum(n for _, n, _, _ in cm.square_set(50, True).piezas) == 13 and dibujo3d.chimenea(cm.square_set(50, True), 20.32).data
    a, b = cm.verificar(s, 3, 20.32), cm.verificar(cm.square_set(30), 3, 20.32)
    assert b[2].mu < a[2].mu


def test_espaciamiento_y_puntales():
    assert [mp.terreno(r)[0] for r in (90, 80, 61, 60, 41, 40, 21, 20, 0)] == ["Compacto", "Fracturado", "Fracturado", "Quebrado", "Quebrado", "Molido",
                                                                              "Molido", "Panizado", "Panizado"]
    assert mp.terreno(50)[1] == pytest.approx((.914, 1.219), abs=.001) and "superan" in mp.aviso_espaciamiento(30, 1.0)
    assert not mp.avisos_puntal(240, 20.32, 0) and mp.avisos_puntal(260, 20.32, 0) and "13 cm" in mp.avisos_puntal(160, 20, 35)[0]


def test_paginas_con_uniones():
    at = abrir("madera")
    for t in en.TIPOS + ["Solo el corte del libro"]:
        por_etiqueta(at.selectbox, "Unión de poste").set_value(t).run()
        assert not at.exception, at.exception
    por_etiqueta(at.toggle, "Con solera").set_value(True).run()
    assert any("sin solera" in i.value for i in at.info) and not at.exception
    por_etiqueta(at.selectbox, "Postes").set_value("Cojo: caja derecha competente").run()
    assert not any("sin solera" in i.value for i in at.info) and any("cojo" in w.value for w in at.warning)
    por_etiqueta(at.selectbox, "Compartimientos").set_value("Chute y camino").run()
    assert not at.exception, at.exception
    at = abrir("labor")
    por_etiqueta(at.toggle, "Con solera").set_value(True).run()
    por_etiqueta(at.selectbox, "Postes").set_value("Cojo: caja izquierda competente").run()
    assert not at.exception, at.exception
