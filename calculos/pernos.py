"""Cap. 3.1 - Sostenimiento con pernos de anclaje.

Unidades del libro: diámetros en cm (entradas en mm), esfuerzos en kg/cm2,
fuerzas en kg; capacidades en t (1 t = 1000 kg).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MPA_A_KGCM2 = 10.1972

# Aceros de pernos helicoidales (fy en kg/cm2)
ACEROS_HELICOIDAL = {
    "Grado 60 (ASTM A615)": 4200.0,
    "Grado 75 (ASTM A615)": 5270.0,
}

# Pernos de fricción: diámetro instalado (mm), espesor (mm), fy (kg/cm2)
PERNOS_FRICCION = {
    "Split Set (taladro 35 mm)": dict(d_ext_mm=35.0, t_mm=2.4, fy=4180.84),
    "Hydrabolt": dict(d_ext_mm=42.0, t_mm=2.0, fy=4200.0),
    "Swellex Pm12": dict(d_ext_mm=41.0, t_mm=2.0, fy=4200.0),
    "Swellex Pm16 / Pm24 (54 mm)": dict(d_ext_mm=54.0, t_mm=2.0, fy=4200.0),
}

G_ACERO_KGCM2 = 805_563.0  # 79 GPa


def area_circulo_cm2(d_mm: float) -> float:
    d = d_mm / 10.0
    return math.pi * d ** 2 / 4.0


# ---------------------------------------------------------------- helicoidal
@dataclass
class ResultadoHelicoidal:
    area: float         # cm2
    capacidad_kg: float  # T1 = A fy
    tau_min: float      # kg/cm2, ec. (24)
    tau_lechada: float  # kg/cm2 = 0.1 f'c
    long_desarrollo: float  # cm, ec. (25)
    adherencia_ok: bool


def perno_helicoidal(dp_mm: float, fy: float, lp_cm: float, d_taladro_mm: float,
                     fc: float) -> ResultadoHelicoidal:
    a1 = area_circulo_cm2(dp_mm)
    t1 = a1 * fy
    tau_min = (dp_mm / 10.0) * fy / (4.0 * lp_cm)
    tau_l = 0.1 * fc
    ld = t1 / (math.pi * (d_taladro_mm / 10.0) * tau_l)
    return ResultadoHelicoidal(a1, t1, tau_min, tau_l, ld, tau_l >= tau_min)


def diametro_taladro_recomendado(dp_mm: float, lechada: bool) -> float:
    """3.1.2: +15 mm con cartuchos de cemento/resina, +18 mm con lechada."""
    return dp_mm + (18.0 if lechada else 15.0)


@dataclass
class ResultadoLechada:
    volumen_taladro_l: float
    agua_por_bolsa_l: float
    volumen_mezcla_bolsa_l: float
    taladros_por_bolsa: float


def lechada(d_taladro_mm: float, dp_mm: float, lp_cm: float, a_c: float = 0.305,
            peso_bolsa: float = 42.5, densidad_cemento: float = 3.1,
            factor_llenado: float = 1.25, factor_perdidas: float = 0.80) -> ResultadoLechada:
    """3.1.3 y 3.1.4: volumen por taladro y rendimiento por bolsa."""
    v_cm3 = (area_circulo_cm2(d_taladro_mm) - area_circulo_cm2(dp_mm)) * lp_cm * factor_llenado
    v_l = v_cm3 / 1000.0
    agua = peso_bolsa * a_c
    vm = (agua + peso_bolsa / densidad_cemento) * factor_perdidas
    return ResultadoLechada(v_l, agua, vm, vm / v_l)


# ---------------------------------------------------------------- fricción
@dataclass
class ResultadoFriccion:
    area: float         # cm2
    capacidad_kg: float
    capacidad_por_cm2: float  # t/cm2


def perno_tubular(d_ext_mm: float, t_mm: float, fy: float) -> ResultadoFriccion:
    """3.1.6 - 3.1.8: área neta de acero del tubo y T1 = A fy."""
    a = area_circulo_cm2(d_ext_mm) - area_circulo_cm2(d_ext_mm - 2 * t_mm)
    cap = a * fy
    return ResultadoFriccion(a, cap, cap / 1000.0 / a)


def fuerza_friccion_t(d_taladro_mm: float, l_m: float, q_mpa: float,
                      phi_deg: float, i_deg: float) -> float:
    """Ec. (26) Hakansson & Li (1997): F = 2 pi Ri L q tan(phi + i)  -> t."""
    ri = d_taladro_mm / 2000.0
    f_mn = 2 * math.pi * ri * l_m * q_mpa * math.tan(math.radians(phi_deg + i_deg))
    return f_mn * 1000.0 / 9.81


# ---------------------------------------------------------------- torsión
@dataclass
class ResultadoTorsion:
    j: float             # cm4
    tau_max: float       # kg/cm2
    p_max_kg: float
    angulo_falla_deg: float
    angulo_actual_deg: float | None
    estable: bool | None


def torsion_perno(d_ext_mm: float, fy: float, lp_cm: float, t_mm: float | None = None,
                  peso_bloque_kg: float | None = None, factor_corte: float = 0.53,
                  g: float = G_ACERO_KGCM2) -> ResultadoTorsion:
    """Ec. (26-a) a (26-d). t_mm=None -> perno macizo."""
    c2 = d_ext_mm / 20.0
    if t_mm:
        c1 = c2 - t_mm / 10.0
        j = math.pi * (c2 ** 4 - c1 ** 4) / 2.0
    else:
        j = math.pi * c2 ** 4 / 2.0
    tau = 0.5 * fy
    pmax = factor_corte * tau * j / c2 ** 2

    def ang(p):
        return math.degrees(p * c2 * lp_cm / (j * g))

    if peso_bloque_kg is None:
        return ResultadoTorsion(j, tau, pmax, ang(pmax), None, None)
    return ResultadoTorsion(j, tau, pmax, ang(pmax), ang(peso_bloque_kg), peso_bloque_kg <= pmax)


# ---------------------------------------------------------------- malla
@dataclass
class ResultadoMalla:
    pernos_por_m: float
    pernos_por_m_redondeado: int
    densidad: float      # pernos/m2
    espaciamiento: float  # m (malla cuadrada)
    total: int
    fs_real: float


def diseno_malla(peso_t_por_m: float, capacidad_t: float, fs: float,
                 ancho_sostener: float, longitud: float) -> ResultadoMalla:
    """Ejemplo 5: FS = N * C / W -> N pernos/m; densidad y malla cuadrada."""
    n = fs * peso_t_por_m / capacidad_t
    n_red = math.ceil(n)
    dens = n / ancho_sostener
    esp = math.sqrt(1.0 / dens) if dens > 0 else float("inf")
    total = math.ceil(n * longitud)
    fs_real = n_red * capacidad_t / peso_t_por_m if peso_t_por_m > 0 else float("inf")
    return ResultadoMalla(n, n_red, dens, esp, total, fs_real)
