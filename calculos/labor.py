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
from . import cuadros as cq
from . import madera_practica as mp
from . import pernos as p
from . import shotcrete as sh
from nucleo import evidencia as ev


@dataclass
class DatosLabor:
    nombre: str = "Labor"
    ancho: float = 4.0          # m
    alto: float = 4.0           # m
    tipo: str = cq.GALLERY_TYPES[1]  # tipo de galería, el de las mallas de voladura
    radio: float | None = None  # m, solo baúl
    techo: float | None = None  # m, solo trapezoidal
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
    sigma_c_madera: float | None = None     # compresión paralela; None = la de flexión (libro)
    sigma_perp_madera: float | None = None  # solo para avisar del aplastamiento
    tipo_cuadro: str = cq.MODOS[0]
    ensamble: str | None = None             # ensambles.TIPOS; None = solo el corte del libro
    solera: bool = False
    cojo: int = 0
    holgura_madera: float = 0.05            # m, bloqueo contra la roca
    galibo: tuple = (0.0, 0.0)              # ancho y alto del equipo, m
    k_hastial: float | None = None          # σh/σv sobre los postes; None = Sheorey con RMR y profundidad
    metodo_poste: str = cq.METODOS[0]
    apoyo_encribado: str = cq.APOYOS[0]
    angulo_max: float = cq.ANG_MAX
    patilla: float = 0.30
    # arcos noruegos
    espaciamiento_arcos: float = 1.0
    fc_arcos: float = 1.7        # factor de carga: E.060 usa 1.7 para empujes de terreno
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
    nota_criterio: str = ""
    h_carga: float = 0.0   # m, altura equivalente de roca cargada
    lp_min: float = 0.0    # m
    opciones: list = field(default_factory=list)
    biron: ci.ResultadoBiron | None = None
    perfiles: list = field(default_factory=list)
    cuadro: object = None      # cuadros.Cuadro y su verificación
    cuadro_v: object = None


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
    nota_criterio = ""
    if cargas[usado] <= 1e-6:                    # p. ej. Martin sin zona plástica, o Unal con RMR 100
        otro = max(cargas, key=cargas.get)
        nota_criterio = f"«{usado}» no da carga en este caso. Se diseña con «{otro}», la mayor de las demás."
        usado = otro
    pres = cargas[usado]
    w = pres * d.ancho  # t por metro de avance
    # Longitud mínima de perno: altura de la zona que genera la carga + 1 m de
    # anclaje (criterio del libro con Martin, Lp = Sexc + 1, aplicado a la
    # altura equivalente h = presión/γ del método usado).
    h_carga = pres / d.gamma_t
    lp_min = max(h_carga, d.dano) + 1.0

    res = ResultadoLabor(sv, s1, s2, direc, clase, q, cargas, pres, usado, martin, w, h_carga, lp_min)
    res.nota_criterio = nota_criterio

    # 3a. Pernos helicoidales
    fy = p.ACEROS_HELICOIDAL[d.acero_helicoidal]
    helic = p.perno_helicoidal(d.perno_helicoidal_mm, fy, 200, p.diametro_taladro_recomendado(d.perno_helicoidal_mm, True), 285)
    _agregar_pernos(res, f"Perno helicoidal {d.perno_helicoidal_mm:.0f} mm {d.acero_helicoidal.split(' (')[0]}",
                    helic.capacidad_kg / 1000, w, d, lp_min, 0.1 * 285 * 3.1416 * p.diametro_taladro_recomendado(d.perno_helicoidal_mm, True) / 10 * 100 / 1000)

    # 3b. Pernos de fricción
    fr = p.perno_tubular(**p.PERNOS_FRICCION[d.perno_friccion])
    adh, _ = ev.adherencia("Split Set 39 mm" if d.perno_friccion.startswith("Split") else "Inflable tipo Swellex", d.rmr)
    _agregar_pernos(res, d.perno_friccion.split(" (")[0], fr.capacidad_kg / 1000, w, d, lp_min, adh, 3.0 if d.perno_friccion.startswith("Split") else 6.0)

    # 3c. Cimbras H (Biron)
    r = d.ancho / 2
    h_hast = d.alto - r
    aprox = "" if d.tipo.startswith("Medio") else "Se calcula con bóveda semicircular; en esta sección es una aproximación"
    sigma_sf = ci.ACEROS_CIMBRA[d.acero_cimbra]
    if h_hast > 0:
        b = ci.biron(pres * d.espaciamiento_cimbras, r, h_hast, sigma_sf)
        perfiles = ci.verificar_perfiles(b, sigma_sf)
        res.biron, res.perfiles = b, perfiles
        ok = [f for f in perfiles if f["cumple"]]
        libro = next((f for f in perfiles if f["cumple_libro"]), None)
        nota = f"Criterio del libro (solo flexión): {libro['perfil'].split(' ')[0]}" if libro else ""
        nota = " · ".join(t for t in (nota, aprox) if t)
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
    m = cq.disenar(d.tipo, d.ancho, d.alto, pres, d.espaciamiento_cuadros, d.radio, d.techo, modo=d.tipo_cuadro,
                   holgura=d.holgura_madera, galibo=d.galibo, sigma=d.sigma_madera, tau=d.tau_madera,
                   sigma_c=d.sigma_c_madera, metodo=d.metodo_poste, apoyo=d.apoyo_encribado, ang_max=d.angulo_max,
                   patilla=d.patilla, ensamble=d.ensamble, espiga=.05 if d.ensamble else .04, solera=d.solera, cojo=d.cojo, k_lat=mp.k_hastial(d.rmr, d.profundidad) if d.k_hastial is None else d.k_hastial)
    if m is None:
        res.opciones.append(Opcion("Cuadros de madera", "—", "Ningún cuadro cabe en la sección", False))
    else:
        pulg, cu, v, cumple = m
        res.cuadro, res.cuadro_v = cu, v
        nota = ("Usual en labores pequeñas" if d.ancho <= 3 else "Labor ancha: revisar la viabilidad") if cumple else \
            "Reducir espaciamiento o cambiar de sistema"
        res.opciones.append(Opcion(
            "Cuadros de madera", f'Cuadro {cu.tipo} Ø {pulg}" @ {d.espaciamiento_cuadros:.2f} m' if cumple else f'Ni con Ø {pulg}"',
            f"Sombrero {cu.largo_sombrero:.2f} m, postes {cu.largo_poste:.2f} m" + (f" a {cu.angulo:.0f}°" if cu.angulo > .5 else "") +
            f" · sección libre {cu.libre_techo:.2f}/{cu.libre_piso:.2f} × {cu.libre_alto:.2f} m · uso poste {v.uso_poste:.0%}, "
            f"sombrero {v.uso_sombrero:.0%}, corte {max(v.uso_corte, v.uso_ensamble):.0%}",
            cumple and cu.galibo_ok is not False, " · ".join([nota] + cq.avisos(cu, v, d.sigma_perp_madera)),
            dibujo=dict(madera_pulg=pulg, madera_esp=d.espaciamiento_cuadros, madera_geom=cu) if cumple else {}))

    # 3e. Arco noruego (sección mínima que resiste el |M| máximo de Biron)
    if h_hast > 0:
        bn = ci.biron(pres * d.espaciamiento_arcos, r, h_hast, sigma_sf)
        mu = d.fc_arcos * bn.m_max_abs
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
                                       f"Mu = {d.fc_arcos:.1f}·M = {mu:.2f} t·m · {n} Ø 5/8\" en tracción (As {sec.as_traccion:.2f} cm²)", True,
                                       "Para roca mala a muy mala; reemplaza a las cimbras" + (f" · {aprox}" if aprox else ""),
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


LARGOS = (1.5, 1.8, 2.1, 2.4, 3.0, 3.6, 4.2, 6.0)


def _agregar_pernos(res: ResultadoLabor, nombre: str, acero: float, w: float, d: DatosLabor, lp_min: float, adh: float,
                   largo_max: float = 6.0):
    """acero: capacidad del acero (t); adh: adherencia (t por metro anclado fuera de la zona suelta). Manda la menor.
    Toma el perno más corto con malla de 0.8 m o más; si ninguno llega, el más largo."""
    zona = lp_min - 1.0
    largos = [L for L in LARGOS if lp_min + 0.1 <= L <= largo_max]
    if not largos:
        res.opciones.append(Opcion("Pernos", nombre, f"Se necesitan {lp_min + 0.1:.1f} m para anclar 1 m fuera de la zona suelta", False,
                                   f"No se fabrican de más de {largo_max:.1f} m: usa pernos cementados o cables"))
        return
    for long_com in largos:
        ancl = long_com - 0.1 - zona             # 10 cm quedan fuera para platina y tuerca
        cap = min(acero, adh * ancl)
        mz = p.diseno_malla(w, cap, d.fs_pernos, d.ancho, d.longitud)
        if mz.espaciamiento >= 0.8:
            break
    practico = mz.espaciamiento >= 0.8
    manda = "acero" if acero <= adh * ancl else f"adherencia: {adh:.1f} t/m en {ancl:.1f} m anclados"
    res.opciones.append(Opcion(
        "Pernos", f"{nombre} L = {long_com:.1f} m, malla {mz.espaciamiento:.2f} × {mz.espaciamiento:.2f} m",
        f"{mz.pernos_por_m:.2f} pernos/m · {mz.total:,} pernos en {d.longitud:.0f} m · cap. {cap:.1f} t ({manda})",
        practico, "" if practico else "Malla más cerrada que 0.8 m: poco práctica, combinar con otro sistema",
        dibujo=dict(pernos_long=long_com, pernos_esp=mz.espaciamiento, pernos_nombre=nombre)))
