"""Diseño integrado del sostenimiento de una labor.

Junta los métodos del libro en un solo flujo:
datos de la labor -> tensiones -> carga de diseño -> verificación de cada
alternativa (pernos, cimbras, cuadros de madera, shotcrete con malla).
El libro diseña cada elemento por separado; aquí se evalúan todos con la
misma carga para compararlos. La elección final es del ingeniero.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import cargas as c
from . import arcos_noruegos as an
from . import cimbras as ci
from . import madera as md
from . import pernos as p
from . import shotcrete as sh


@dataclass
class DatosLabor:
    nombre: str = "Labor"
    ancho: float = 4.0          # m
    alto: float = 4.0           # m
    longitud: float = 100.0     # m
    profundidad: float = 500.0  # m
    gamma_t: float = 2.7        # t/m3
    rmr: float = 45.0
    q: float | None = None      # si None se estima desde RMR
    jn: float = 9.0
    jr: float = 3.0
    k: float = 1.0
    sigma_ci: float = 100.0     # MPa
    criterio_carga: str = "La mayor (conservador)"
    fs_pernos: float = 2.0
    # pernos
    perno_helicoidal_mm: float = 19.0
    acero_helicoidal: str = "Grado 75 (ASTM A615)"
    perno_friccion: str = "Split Set (taladro 35 mm)"
    # cimbras
    espaciamiento_cimbras: float = 1.0
    acero_cimbra: str = "Resistencia 37 (fy 2400, σsf 1400)"
    # madera
    espaciamiento_cuadros: float = 1.0
    sigma_madera: float = 280.0
    tau_madera: float = 30.0
    # arcos noruegos
    espaciamiento_arcos: float = 1.0
    # shotcrete
    fc_shotcrete: float = 210.0
    espesor_shotcrete_cm: float = 7.62
    fy_malla: float = 5000.0
    alambre_mm: float = 4.88
    alambres_por_m: int = 11
    # voladura
    dano: float = 0.0           # m de roca dañada que el perno debe atravesar


CRITERIOS = ["La mayor (conservador)", "Unal (RMR)", "Eveling (Cuadro 14)", "Barton (Q)", "Martin (zona plástica)"]


@dataclass
class Opcion:
    sistema: str
    diseno: str
    detalle: str
    cumple: bool
    nota: str = ""
    dibujo: dict = field(default_factory=dict)


@dataclass
class ResultadoLabor:
    sigma_v: float
    sigma_1: float
    sigma_2: float
    direccion_s1: str
    clase_tension: tuple
    q: float
    cargas: dict           # método -> presión t/m2
    presion_diseno: float  # t/m2
    criterio_usado: str
    martin: c.ResultadoMartin
    peso_por_metro: float  # t/m (presión · ancho)
    h_carga: float = 0.0   # m, altura equivalente de roca cargada
    lp_min: float = 0.0    # m
    opciones: list = field(default_factory=list)
    biron: ci.ResultadoBiron | None = None
    perfiles: list = field(default_factory=list)


def disenar_labor(d: DatosLabor) -> ResultadoLabor:
    # 1. Tensiones
    sv = c.tension_vertical(d.gamma_t, d.profundidad)
    s1, s2, direc = c.tensiones_principales(sv, d.k)
    clase = c.clase_tensiones(d.sigma_ci, s1)

    # 2. Cargas
    q = d.q if d.q else c.q_desde_rmr(d.rmr)
    martin = c.martin_zona_plastica(s1, s2, d.sigma_ci, d.ancho, d.alto, d.gamma_t)
    cargas = {
        "Unal (RMR)": c.unal_rmr(d.rmr, d.ancho, d.gamma_t).presion,
        "Eveling (Cuadro 14)": ci.alfa_cuadro14(d.rmr) * d.ancho * d.gamma_t,
        "Barton (Q)": c.barton_q(q, d.jn, d.jr).presion,
        "Martin (zona plástica)": martin.sobreexcavacion * d.gamma_t,
    }
    if d.criterio_carga == CRITERIOS[0]:
        usado = max(cargas, key=cargas.get)
    else:
        usado = d.criterio_carga
    pres = cargas[usado]
    w = pres * d.ancho  # t por metro de avance
    # Longitud mínima de perno: altura de la zona que genera la carga + 1 m de
    # anclaje (criterio del libro con Martin, Lp = Sexc + 1, aplicado a la
    # altura equivalente h = presión/γ del método usado).
    h_carga = pres / d.gamma_t
    lp_min = max(h_carga, d.dano) + 1.0

    res = ResultadoLabor(sv, s1, s2, direc, clase, q, cargas, pres, usado, martin, w, h_carga, lp_min)

    # 3a. Pernos helicoidales
    fy = p.ACEROS_HELICOIDAL[d.acero_helicoidal]
    helic = p.perno_helicoidal(d.perno_helicoidal_mm, fy, 200, p.diametro_taladro_recomendado(d.perno_helicoidal_mm, True), 285)
    _agregar_pernos(res, f"Perno helicoidal {d.perno_helicoidal_mm:.0f} mm {d.acero_helicoidal.split(' (')[0]}",
                    helic.capacidad_kg / 1000, w, d, lp_min)

    # 3b. Pernos de fricción
    fr = p.perno_tubular(**p.PERNOS_FRICCION[d.perno_friccion])
    _agregar_pernos(res, d.perno_friccion.split(" (")[0], fr.capacidad_kg / 1000, w, d, lp_min)

    # 3c. Cimbras H (Biron)
    r = d.ancho / 2
    h_hast = d.alto - r
    sigma_sf = ci.ACEROS_CIMBRA[d.acero_cimbra]
    if h_hast > 0:
        b = ci.biron(pres * d.espaciamiento_cimbras, r, h_hast, sigma_sf)
        perfiles = ci.verificar_perfiles(b, sigma_sf)
        res.biron, res.perfiles = b, perfiles
        ok = [f for f in perfiles if f["cumple"]]
        libro = next((f for f in perfiles if f["cumple_libro"]), None)
        nota = f"Criterio del libro (solo flexión): {libro['perfil'].split(' ')[0]}" if libro else ""
        if ok:
            f = ok[0]
            res.opciones.append(Opcion("Cimbras H", f"{f['perfil']} @ {d.espaciamiento_cimbras:.2f} m",
                                       f"σ = {f['esfuerzo']:.0f} kg/cm² ({f['uso']:.0%} del permisible)", True, nota,
                                       dibujo=dict(cimbra=f['perfil'].split(' ')[0], cimbra_esp=d.espaciamiento_cimbras)))
        else:
            res.opciones.append(Opcion("Cimbras H", "Ningún perfil de la lista",
                                       f"S requerido ≈ {b.s_ec37:.0f} cm³", False,
                                       "Reducir espaciamiento o usar acero de resistencia 52"))
    else:
        res.opciones.append(Opcion("Cimbras H", "—", "La altura debe ser ≥ ancho/2", False))

    # 3d. Cuadros de madera
    alfa_eq = pres / (d.ancho * d.gamma_t)  # misma presión de diseño
    elegido = None
    for pulg in range(6, 15):
        cm = md.cuadro_madera(alfa_eq, d.ancho, d.alto, d.gamma_t, d.espaciamiento_cuadros,
                              d.sigma_madera, d.tau_madera, d_usado_cm=pulg * md.PULG)
        if cm.corte_ok and cm.poste_ok:
            elegido = (pulg, cm)
            break
    if elegido:
        pulg, cm = elegido
        res.opciones.append(Opcion("Cuadros de madera", f'Eucalipto Ø {pulg}" @ {d.espaciamiento_cuadros:.2f} m',
                                   f"σ poste = {max(abs(cm.sigma_tension), abs(cm.sigma_compresion)):.0f} kg/cm² · "
                                   f"τ = {cm.tau:.1f} kg/cm²", True,
                                   "Usual en labores pequeñas" if d.ancho <= 3 else "Labor ancha: revisar la viabilidad",
                                   dibujo=dict(madera_pulg=pulg, madera_esp=d.espaciamiento_cuadros)))
    else:
        res.opciones.append(Opcion("Cuadros de madera", 'Ni con Ø 14"', "Carga demasiado alta para eucalipto", False,
                                   "Reducir espaciamiento o cambiar de sistema"))

    # 3e. Arco noruego (sección mínima que resiste el |M| máximo de Biron)
    if h_hast > 0:
        bn = ci.biron(pres * d.espaciamiento_arcos, r, h_hast, sigma_sf)
        mu = bn.m_max_abs
        arco = None
        for hh in range(23, 61, 2):
            dd = an.peralte_efectivo(hh, 4.0, 0.95, 1.59)
            sec = an.diseno_seccion(mu, 28, dd)
            if not sec.doble and sec.mn >= mu - 1e-6:
                arco = (hh, sec)
                break
        if arco:
            hh, sec = arco
            n = an.n_varillas(sec.as_traccion, '5/8"')
            res.opciones.append(Opcion("Arco noruego", f"Sección 28 × {hh} cm @ {d.espaciamiento_arcos:.2f} m",
                                       f"Mu = {mu:.2f} t·m · {n} Ø 5/8\" en tracción (As {sec.as_traccion:.2f} cm²)", True,
                                       "Para roca mala a muy mala; reemplaza a las cimbras",
                                       dibujo=dict(arco_cm=hh, arco_esp=d.espaciamiento_arcos)))
        else:
            res.opciones.append(Opcion("Arco noruego", "Ni con 28 × 59 cm", f"Mu = {mu:.2f} t·m", False,
                                       "Reducir espaciamiento o ensanchar la sección"))

    # 3f. Shotcrete con malla (verificación de cuantía)
    dm = sh.cuantia_malla(d.fc_shotcrete, d.fy_malla, max(d.espesor_shotcrete_cm - 0.62, 1.0),
                          d.alambre_mm, d.alambres_por_m)
    res.opciones.append(Opcion("Shotcrete + malla", f"f'c {d.fc_shotcrete:.0f} kg/cm², e = {d.espesor_shotcrete_cm:.1f} cm",
                               f"As = {dm.a_real:.2f} cm² (mín {dm.a_min:.2f}, máx {dm.a_max:.2f})", dm.cumple,
                               "Complemento de los pernos. El espesor lo define geomecánica; el libro solo verifica la cuantía.",
                               dibujo=dict(shotcrete_cm=d.espesor_shotcrete_cm, malla=True)))
    return res


def _agregar_pernos(res: ResultadoLabor, nombre: str, cap: float, w: float, d: DatosLabor, lp_min: float):
    mz = p.diseno_malla(w, cap, d.fs_pernos, d.ancho, d.longitud)
    practico = mz.espaciamiento >= 0.8
    long_com = next((L for L in (1.5, 1.8, 2.1, 2.4, 3.0, 3.6, 4.2, 6.0) if L >= lp_min + 0.1), lp_min + 0.1)
    res.opciones.append(Opcion(
        "Pernos", f"{nombre} L = {long_com:.1f} m, malla {mz.espaciamiento:.2f} × {mz.espaciamiento:.2f} m",
        f"{mz.pernos_por_m:.2f} pernos/m · {mz.total:,} pernos en {d.longitud:.0f} m · cap. {cap:.1f} t",
        practico, "" if practico else "Malla más cerrada que 0.8 m: poco práctica, combinar con otro sistema",
        dibujo=dict(pernos_long=long_com, pernos_esp=mz.espaciamiento, pernos_nombre=nombre)))
