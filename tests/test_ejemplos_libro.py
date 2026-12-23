"""Ejemplos resueltos del libro usados como pruebas.

El libro toma 1 t = 10 kN; la app usa 9.81 kN. Por eso los valores que
pasan por esa conversión se comparan con 2.5 % de tolerancia.
"""
import pytest

from calculos import cargas as c
from calculos import pernos as p

TOL_G = 0.025


def aprox(v, rel=0.01):
    return pytest.approx(v, rel=rel)


# ------------------------------------------------------------- capítulo 1
def test_ej1_tensiones():
    sv = c.tension_vertical(2.7, 1000)  # 27 kN/m3
    assert sv == aprox(27.0, TOL_G)
    assert c.tensiones_principales(27.0, 1.5)[:2] == (40.5, 27.0)


def test_ej2_detonacion_taladros():
    r = c.metodo_detonacion_taladros(0.48, 0.98, 74, 2.7, 1250)
    assert r.k == aprox(0.49)
    assert r.fa == aprox(0.906, 0.002)
    assert r.sigma_v == aprox(30.60, TOL_G)
    assert r.sigma_h == aprox(14.99, TOL_G)


def test_ej2_eveling():
    res, pt = c.eveling(0.5, 4.0, 2.5, 1.0)
    assert res.altura == aprox(2.0)
    assert res.presion == aprox(5.0)
    assert res.carga_lineal == aprox(5.0)
    assert pt == aprox(20.0)


def test_ej3_unal_y_q():
    u = c.unal_rmr(49, 10, 2.7)
    assert u.altura == aprox(5.10)
    assert u.presion == aprox(13.77)
    assert c.q_desde_rmr(49) == aprox(1.75, 0.005)
    assert c.alfa_desde_rmr(49) == aprox(0.51)
    r, clase, _ = c.clase_tensiones(170, 40.5)
    assert r == aprox(4.20, 0.005) and clase == "D"


def test_ej3_barton_libro_y_original():
    q = c.q_desde_rmr(49)
    # Reproduce el valor del libro (8.1 t/m2) con el exponente que usa el libro
    assert c.barton_q(q, 9, 3, exponente_libro=True).presion == aprox(8.1, 0.01)
    # Expresión original de Barton (Q^-1/3)
    assert c.barton_q(q, 9, 3).presion == aprox(5.53, 0.01)


def test_ej4_martin():
    m = c.martin_zona_plastica(32, 16, 110, 4, 4, 2.7)
    assert m.sigma_max == aprox(80)
    assert m.a == aprox(2.13, 0.005)
    assert m.rf == aprox(2.98, 0.005)
    assert m.sobreexcavacion == aprox(0.85, 0.01)
    assert m.peso_por_metro == aprox(9.18, TOL_G)
    assert m.long_min_perno == aprox(1.85, 0.01)


# ------------------------------------------------------------- capítulo 3.1
def test_lechada_volumen_y_bolsa():
    r = p.lechada(38, 19, 200)
    assert r.volumen_taladro_l == aprox(2.13, 0.005)
    assert r.agua_por_bolsa_l == aprox(12.97, 0.005)
    assert r.volumen_mezcla_bolsa_l == aprox(21.36, 0.005)
    assert r.taladros_por_bolsa == aprox(10.0, 0.01)


def test_longitud_desarrollo_y_capacidad_g75():
    r = p.perno_helicoidal(19, 5270, 200, 38, 240)
    assert r.area == aprox(2.84, 0.005)
    assert r.capacidad_kg == aprox(14966.8, 0.005)
    assert r.tau_lechada == aprox(24)
    assert r.long_desarrollo == aprox(52.23, 0.005)
    assert r.tau_min == aprox(12.51, 0.005)


def test_ej5_completo():
    sv = c.tension_vertical(2.7, 800)
    s1, s2, _ = c.tensiones_principales(sv, 1.6)
    assert (s1, s2) == (aprox(34.56, TOL_G), aprox(21.6, TOL_G))
    # Con los valores del libro para aislar la parte geométrica
    m = c.martin_zona_plastica(34.56, 21.6, 100, 6, 6, 2.7)
    assert m.sigma_max == aprox(82.08)
    assert m.a == aprox(3.19, 0.005)
    assert m.rf == aprox(4.84, 0.005)
    assert m.sobreexcavacion == aprox(1.64, 0.01)
    assert m.peso_por_metro == aprox(26.5, 0.01)
    malla = p.diseno_malla(26.5, 15.0, 2.0, 6.0, 300)
    assert malla.pernos_por_m == aprox(3.533, 0.01)  # libro: 3.546 (usa 14.97 t)
    assert malla.pernos_por_m_redondeado == 4
    assert malla.espaciamiento == aprox(1.30, 0.01)
    assert malla.total == pytest.approx(1064, abs=5)


def test_pernos_friccion():
    ss = p.perno_tubular(**p.PERNOS_FRICCION["Split Set (taladro 35 mm)"])
    assert ss.area == aprox(2.46, 0.005)
    assert ss.capacidad_kg == aprox(10284.87, 0.005)  # el libro escribe 10.87 t por errata
    hb = p.perno_tubular(**p.PERNOS_FRICCION["Hydrabolt"])
    assert hb.capacidad_kg / 1000 == aprox(10.535, 0.005)
    sw = p.perno_tubular(**p.PERNOS_FRICCION["Swellex Pm12"])
    assert sw.capacidad_kg / 1000 == aprox(10.29, 0.005)


def test_torsion_split_set():
    r = p.torsion_perno(39.5, 4200, 200, t_mm=2.4, peso_bloque_kg=2250)
    assert r.j == aprox(9.666, 0.005)
    assert r.p_max_kg == aprox(2758.08, 0.005)
    assert r.estable is True
    assert r.angulo_falla_deg == aprox(8.01, 0.005)


# ------------------------------------------------------------- capítulo 3.2 - 3.4
from calculos import cimbras as ci
from calculos import madera as md
from calculos import shotcrete as sh
from calculos.labor import DatosLabor, disenar_labor


def test_ej6_biron():
    b = ci.biron(8.0, 1.5, 1.5, 1400)
    assert b.ay == aprox(1.85, 0.005)
    tabla = {deg: (m, n) for deg, m, n in b.tabla}
    assert tabla[0] == (aprox(-2.785, 0.01), aprox(-12.0))
    assert tabla[90][0] == aprox(3.430, 0.01)
    assert tabla[90][1] == aprox(-1.857, 0.005)
    assert b.s_solo_flexion == aprox(213, 0.01)  # valor del libro -> 6H20
    perfiles = {f["perfil"]: f for f in ci.verificar_perfiles(b, 1400)}
    assert perfiles["6H20 (W6x20)"]["cumple_libro"]
    assert not perfiles["6H20 (W6x20)"]["cumple"]  # con N + M (ec. 35) no cumple


def test_ej7_omega():
    o = ci.omega(370, 10, 2, 4)
    assert o.k == aprox(81.12, 0.002)
    assert o.k_prima == aprox(72.17, 0.002)
    assert o.relacion == aprox(0.89, 0.005)
    assert "N-36" in o.recomendacion


def test_ej8_ej9_mezcla_aci():
    d = sh.diseno_aci(240, "6-7", "1/2", 2.92, 2.63, 4.1, 1.3, aditivo_pct=2)
    assert d.fcr == 324 and d.agua == 228 and d.aire_pct == 2.5
    assert d.a_c == aprox(0.5164, 0.001)
    assert d.cemento_kg == aprox(441.52, 0.001)
    assert d.bolsas == aprox(10.40, 0.002)
    assert d.agregado_seco == aprox(1567.48, 0.002)
    assert d.agregado_humedo == aprox(1631.75, 0.002)
    assert d.aporte_agua == aprox(43.89, 0.002)
    assert d.agua_efectiva == aprox(184.11, 0.002)
    assert d.prop_agregado == aprox(3.55, 0.002)
    assert d.aditivo_kg == aprox(8.83, 0.002)
    assert d.aditivo_l == aprox(6.40, 0.002)


def test_ej10_ej11_cuantia():
    assert sh.beta1(210) == 0.85
    # El libro escribe 0.02125; 0.85·0.85·(210/4200)·0.6 = 0.021675
    assert sh.cuantia_balanceada(210, 4200) == aprox(0.021675, 0.001)
    m = sh.cuantia_malla(210, 5000, 7, 4.88, 11)
    assert m.a_min == aprox(1.42, 0.005)
    assert m.a_max == aprox(9.4, 0.02)
    assert m.a_real == aprox(2.10, 0.025)
    assert m.cumple


def test_ej12_cuadro_madera():
    r = md.cuadro_madera(0.70, 2.4, 2.4, 2.7, 1.0, d_usado_cm=22.74)
    assert r.qt_kg_m == aprox(4536)
    assert r.va == aprox(5443.2)
    assert r.mu == aprox(326592)
    assert r.dc_req == aprox(22.74, 0.005)
    assert r.tau == aprox(17.87, 0.002)
    assert r.sigma_tension == aprox(302, 0.01)
    assert r.sigma_compresion == aprox(-263.6, 0.01)
    assert not r.poste_ok


def test_ej12a_puntal_jackpot():
    p = md.puntal(45, 1.5, 2.7, 35, 160, 20)
    assert p.p_bloque == aprox(5.04, 0.01)
    assert p.p_axial == aprox(4.13, 0.01)
    assert p.lam == aprox(32)
    assert p.sigma == aprox(17.09, 0.03)  # el libro redondea ω a 1.30 (tabla: 1.27)
    assert p.fs == aprox(12, 0.04)
    assert p.inflado_mpa == aprox(15.5, 0.03)
    assert p.jack_pot == 220


def test_labor_integrada_consistente():
    # Ejemplo 6 como labor: con la carga de Eveling (Cuadro 14) la presión es 8 t/m²
    d = DatosLabor(ancho=3.2, alto=3.1, rmr=30, gamma_t=2.5, criterio_carga="Eveling (Cuadro 14)")
    r = disenar_labor(d)
    assert r.presion_diseno == aprox(8.0)
    assert r.biron.qt == aprox(8.0)  # qt = presión · espaciamiento (1 m)
    assert r.biron.ay == aprox(ci.biron(8.0, 1.6, 1.5, 1400).ay)  # r = B/2, h' = H - r
    sistemas = {o.sistema for o in r.opciones}
    assert {"Pernos", "Cimbras H", "Cuadros de madera", "Shotcrete + malla"} <= sistemas
    # la mayor carga nunca es menor que cualquier criterio individual
    r2 = disenar_labor(DatosLabor())
    assert r2.presion_diseno == max(r2.cargas.values())


# ------------------------------------------------------------- capítulos 4 a 9
from calculos import altos_esfuerzos as ae
from calculos import arcos_noruegos as an
from calculos import cable_bolting as cb
from calculos import mathews as mt
from calculos import taladros_largos as tl
from calculos import vibraciones as vb


def test_ej13_estallido():
    e = ae.estallido(2.9, 15, 6000, 1.2, q=0.0)  # hastial: sin componente gravitatoria
    assert e.r0 == aprox(15.46, 0.005)
    assert e.ppv == aprox(2.08, 0.005)
    assert e.ekt == aprox(12.98, 0.005)
    assert e.demanda == aprox(26.0, 0.01)
    sistema = {"Shotcrete con malla reforzada": 6, "Yielding Super Swellex": 21.5}
    assert ae.capacidad_sistema(sistema) == 27.5 >= e.demanda


def test_ej14_vcrit_y_carga_operante():
    r = vb.vcrit_desde_campo(vb.sigma_ci_schmidt(24.63, 26.46), 40)
    assert r.sigma_ci == aprox(38.33, 0.002)
    assert r.q == aprox(0.64, 0.005)
    assert r.vp == aprox(3306.18, 0.001)
    assert r.erm == aprox(2567.16, 0.001)
    assert r.ei == aprox(22.64, 0.002)
    assert r.vcrit == aprox(559.64, 0.002)
    assert vb.carga_operante_maxima(559.64, 2, 861.94, -1.539) == aprox(3.44, 0.005)
    assert vb.vpp(861.94, -1.539, 2, 3.40) == aprox(555.70, 0.002)  # Cuadro N°31


def test_ajuste_atenuacion_recupera_parametros():
    drs = [2, 4, 8, 16, 32]
    aj = vb.ajustar_atenuacion([500 * x ** -1.6 for x in drs], drs)
    assert aj.k == aprox(500) and aj.alfa == aprox(-1.6) and aj.r2 == aprox(1.0)


def test_ej15_slot():
    s = tl.diseno_slot(0.064, 0.1524, 8, 10, 2.6, 55, 55.6, 1.1, b1=0.60)
    assert s.l_un_alivio == aprox(4.21, 0.005)
    assert s.phi3 == aprox(0.43, 0.005)
    assert s.ep == aprox(0.12)
    assert s.ce == aprox(0.35, 0.015)
    assert s.q1 == aprox(1.60, 0.005)
    assert s.carga_taladro == aprox(15.0, 0.005)
    b = [x.burden for x in s.secciones]
    assert b[1:] == [aprox(0.67, 0.01), aprox(0.92, 0.005), aprox(1.16, 0.01)]


def test_ej16_secuencia():
    sec = tl.secuencia_arranque(55, 10)
    assert [f["retardo_ms"] for f in sec[:4]] == [100, 400, 800, 1200]
    assert [f["numero"] for f in sec[:4]] == [1, 4, 7, 9]


def test_ej16_taladros_largos():
    assert vb.vp_desde_q(3.79) == aprox(4078, 0.001)
    assert vb.carga_operante_maxima(2030, 0.5, 357, -2.07) == aprox(1.55, 0.005)
    assert vb.carga_operante_maxima(2436, 0.5, 357, -2.07) == aprox(2.02, 0.005)
    assert tl.lcou_anfo(2.02, 5.1, 10, 0.64).lcou_libre == aprox(1.236, 0.005)
    assert tl.factor_roca_a(0.35) == aprox(9.32, 0.002)
    assert tl.kuz_ram(9.32, 0.35, 10.1, 100) == aprox(6.46, 0.002)
    assert tl.kuz_ram(9.32, 0.35, 20.2, 110) == aprox(6.82, 0.002)


def test_ej17_mathews():
    q = mt.qc(85, 3, 3, 1)
    assert q == 85
    assert mt.radio_hidraulico(25, 30) == aprox(6.8, 0.005)
    assert mt.radio_hidraulico(30, 75) == aprox(10.7, 0.005)
    assert mt.radio_hidraulico(75, 25) == aprox(9.4, 0.005)
    assert mt.factor_a(120, 70) == 0.1
    assert mt.factor_a(120, 0) == 1.0
    assert mt.factor_a(120, 28.5) == aprox(0.35, 0.03)
    assert mt.factor_b(0) == 0.5 and mt.factor_b(90) == 1.0
    assert mt.factor_b(80) == aprox(0.94, 0.01)
    assert mt.factor_c(0) == aprox(1.0) and mt.factor_c(80) == aprox(6.8, 0.01)
    # N con los factores redondeados del libro
    assert q * 0.1 * 0.5 * 1.0 == aprox(4.25)


def test_ej19_ej20_cable_bolting():
    assert cb.agua_por_bolsa(0.35) == aprox(14.875)
    assert cb.agua_por_bolsa(0.375) == aprox(15.9, 0.003)
    r = cb.block_muerto(1.5, 9, 2.7, 23.9, 26.5, cables=3)
    assert r.block == aprox(55, 0.01) and r.fs_fluencia == aprox(1.30, 0.01) and r.fs_rotura == aprox(1.45, 0.005)
    it = cb.interseccion(9.70, 2.6, 44, 23.9)
    assert it.area == aprox(75, 0.005)
    assert it.peso == aprox(343, 0.005)
    assert it.lc_corona == aprox(5.43, 0.002)
    assert it.lc_hastial == aprox(3.07, 0.002)
    assert it.ht == aprox(5.43, 0.01)
    r2 = cb.block_muerto(1.2, 5.40, 2.6, 23.9, 26.5, cables=2)
    assert r2.block == aprox(20.21, 0.002) and r2.fs_fluencia == aprox(2.36, 0.005)


def test_ej21_arco_ligero():
    d = an.peralte_efectivo(23, 4, 0.95, 1.59)
    assert d == aprox(17.26, 0.001)
    s = an.diseno_seccion(3.43, 28, d)
    assert s.rho_req == aprox(0.0128, 0.005)
    assert s.as_req == aprox(6.19, 0.005)
    assert s.rho_max == aprox(0.013547, 0.001)
    assert s.rho_min == aprox(0.00333, 0.002)
    assert s.a == aprox(5.20, 0.005)
    assert s.mn == aprox(3.45, 0.01) and not s.doble
    assert an.n_varillas(s.as_req, '5/8"') == 4  # 6.19/1.99 = 3.1 (el libro coloca 3)


def test_ej22_arco_doblemente_reforzado():
    # Mu = 8.59 t·m del libro como dato (su tabla de momentos no es reproducible)
    s = an.diseno_seccion(8.59, 25, 21.10, d_prima=3.91)
    assert s.doble
    assert s.as_req == aprox(17.98, 0.002)
    assert s.as_max == aprox(7.14, 0.002)
    assert s.a == aprox(6.72, 0.002)
    assert s.fs_comp == aprox(3034.14, 0.002)
    assert s.as_traccion == aprox(12.99, 0.002)
    assert s.as_compresion == aprox(8.10, 0.002)


def test_labor_incluye_arco_noruego():
    r = disenar_labor(DatosLabor(ancho=3.2, alto=3.1, rmr=30, gamma_t=2.5, criterio_carga="Eveling (Cuadro 14)"))
    assert any(o.sistema == "Arco noruego" and o.cumple for o in r.opciones)


# ------------------------------------------------------------- clasificación y dibujos
from calculos import clasificacion as clf
from calculos.dibujo import Sostenimiento, figura_planta, figura_seccion, posiciones_anillo


def test_rmr89_suma_y_clase():
    r = clf.rmr89("50 – 100 MPa", "50 – 75 %", "200 – 600 mm", "1 – 3 m", "0.1 – 1 mm",
                  "Ligeramente rugosa", "Duro < 5 mm", "Moderadamente", "Húmedo", "Regular")
    assert r.basico == 7 + 13 + 10 + 4 + 4 + 3 + 4 + 3 + 10 == 58
    assert r.rmr == 53 and r.clase == "III"
    assert r.gsi == 58 - 10 + 15 - 5  # condición seca, sin ajuste por orientación
    best = clf.rmr89("> 250 MPa", "90 – 100 %", "> 2 m", "< 1 m", "Cerrada", "Muy rugosa", "Ninguno", "Sana",
                     "Completamente seco", "Muy favorable")
    assert best.rmr == 100 and best.clase == "I"


def test_q_barton():
    r = clf.q_barton(85, 3, 3, 1, 1, 1, 25, 1.6)  # datos del ejemplo 17 con Jw = SRF = 1
    assert r.q == 85
    assert r.long_perno == aprox(2 + 0.15 * 25 / 1.6)
    assert r.vano_sin_soporte == aprox(2 * 1.6 * 85 ** 0.4)
    assert clf.q_barton(5, 9, 1, 1, 1, 1, 4, 4).rqd_jn == aprox(10 / 9)  # RQD mínimo 10
    assert clf.calidad_q(1.75) == "Mala" and clf.calidad_q(0.05) == "Extremadamente mala"


def test_cartilla_gsi_monotona():
    t = clf.tabla_gsi()
    filas, cols = list(clf.ESTRUCTURA), list(clf.CONDICION)
    for f in filas:
        assert all(t[f][a] > t[f][b] for a, b in zip(cols, cols[1:]))
    for c in cols:
        assert all(t[a][c] > t[b][c] for a, b in zip(filas, filas[1:]))


def test_dibujo_pernos_simetricos_y_figuras():
    s = Sostenimiento(4, 4, pernos_long=2.4, pernos_esp=1.2, shotcrete_cm=7.5, malla=True, cimbra="6H20",
                      cimbra_esp=1.0, rf=2.9, a_eq=2.13, h_carga=2.2)
    pos = posiciones_anillo(s, 1.2, 1.0)
    xs = sorted(round(p[0][0], 6) for p in pos)
    assert xs == sorted(-x for x in xs)  # simétrico
    assert any(abs(p[0][0]) < 1e-9 and abs(p[0][1] - 4) < 1e-9 for p in pos)  # perno en la corona
    assert all(p[0][1] >= 1.0 - 1e-9 for p in pos)
    assert len(figura_seccion(s).data) >= 5 and len(figura_planta(s).data) >= 2


def test_labor_opciones_tienen_dibujo():
    r = disenar_labor(DatosLabor(ancho=3.2, alto=3.1, rmr=30, gamma_t=2.5, criterio_carga="Eveling (Cuadro 14)"))
    assert all(o.dibujo for o in r.opciones if o.cumple)


# ------------------------------------------------------------- discontinuidades y cuñas
import math

import numpy as np

from calculos import cunas as cu
from calculos import estructural as es


def test_proyeccion_y_planos():
    assert es.proyectar(es.polo(0, 0)) == (0.0, 0.0)  # plano horizontal: polo al centro
    x, y = es.proyectar(es.polo(90, 90))  # plano vertical con buz. al E: polo en el borde W
    assert x == aprox(-1.0) and abs(y) < 1e-9
    assert es.plano_desde_normal(es.normal_plano(35, 220)) == (aprox(35), aprox(220))
    assert es.rumbo_a_dipdir(300) == 30


def test_familias_recuperan_medias():
    d = es.datos_ejemplo()
    fams, et = es.identificar_familias([x[0] for x in d], [x[1] for x in d], 3)
    reales = [(70, 40), (55, 215), (20, 130)]
    for f in fams:
        ang = min(math.degrees(math.acos(min(abs(es.normal_plano(f.dip, f.dipdir) @ es.normal_plano(*r)), 1)))
                  for r in reales)
        assert ang < 6
    assert len(et) == len(d) and {f.n for f in fams} == {40, 30, 20}


def test_ajuste_orientacion_bieniawski():
    assert es.ajuste_orientacion_rmr(70, 90, 90)[1] == 0      # perpendicular, a favor, > 45°
    assert es.ajuste_orientacion_rmr(30, 90, 90)[1] == -2     # a favor, 20–45°
    assert es.ajuste_orientacion_rmr(70, 270, 90)[1] == -5    # contra, > 45°
    assert es.ajuste_orientacion_rmr(30, 270, 90)[1] == -10   # contra, 20–45°
    assert es.ajuste_orientacion_rmr(60, 0, 90)[1] == -12     # paralelo, > 45°
    assert es.ajuste_orientacion_rmr(10, 0, 90)[1] == -5      # 0–20°


def test_claves_rmr_y_friccion():
    assert es.clave_persistencia(2.5) == "1 – 3 m" and es.clave_persistencia(25) == "> 20 m"
    assert es.clave_apertura(0) == "Cerrada" and es.clave_apertura(3) == "1 – 5 mm"
    assert es.phi_sugerido(0)[0] > es.phi_sugerido(3)[0] > es.phi_sugerido(10)[0]
    assert es.phi_sugerido(0.5, "Blando < 5 mm")[0] <= 18


def test_cuna_simetrica_cae_del_techo():
    # tres juntas a 60° separadas 120°: tetraedro regular invertido sobre una labor de 4 m
    c = cu.cuna_maxima([(60, 0), (60, 120), (60, 240)], "Techo", 0, 4, 4, 2.7)
    assert c.existe and c.modo == "Caída libre" and c.fs == 0
    assert c.altura > 0
    # geometría: volumen = área·h/3 y peso = γ·V
    assert c.volumen == aprox(c.area_base * c.altura / 3) and c.peso == aprox(2.7 * c.volumen)
    # el ancho de la base perpendicular al eje (rumbo 0 -> eje N) es igual al ancho de la labor
    xs = [v[0] for v in c.vertices_base]
    assert max(xs) - min(xs) == aprox(4.0)
    s = cu.soporte_pernos(c, 0, 10.3, 1.0)
    assert s.fs == aprox(s.pernos * 10.3 / c.peso) and s.long_min == aprox(c.altura + 1)


def test_deslizamiento_plano_unico():
    # una sola cara en contacto: FS = tanφ / tanβ con β el buzamiento de esa cara
    n = [np.array([0, -math.sin(math.radians(40)), -math.cos(math.radians(40))]),
         np.array([1.0, 0, 0]) * 1, np.array([-1.0, 0, 0])]
    n = [v / np.linalg.norm(v) for v in n]
    n[1] = np.array([0.5, 0.5, 0.707]); n[1] /= np.linalg.norm(n[1])
    n[2] = np.array([-0.5, 0.5, 0.707]); n[2] /= np.linalg.norm(n[2])
    modo, fs = cu._modo_y_fs(n, np.array([0, 0, -1.0]), [30, 30, 30])
    assert modo == "Deslizamiento en J1"
    assert fs == aprox(math.tan(math.radians(30)) / math.tan(math.radians(40)))


def test_persistencia_reduce_la_cuna():
    pl = [(60, 0), (60, 120), (60, 240)]
    c0 = cu.cuna_maxima(pl, "Techo", 0, 4, 4)
    c1 = cu.cuna_maxima(pl, "Techo", 0, 4, 4, persistencias=[2, 2, 2])
    assert c1.escala_persistencia < 1
    assert c1.peso == aprox(c0.peso * c1.escala_persistencia ** 3)
