"""Cap. 4 - Sostenimiento en zonas de altos esfuerzos (estallido de rocas)."""
from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.81

# Cuadro N°26: intensidad del daño por energía cinética total (kJ/m2)
INTENSIDAD = [(5, "Bajo"), (10, "Moderado"), (25, "Alta"), (50, "Muy alta")]

# Cuadros N°27 y N°28: energía de diseño (kJ/m2), rango (mín, máx)
ELEMENTOS_ENERGIA = {
    "Shotcrete con malla reforzada": (6, 6),
    "Shotcrete con fibra de acero": (1, 2),
    "Perno cementado / resina 22 mm": (2, 5),
    "Perno cementado / resina 19 mm": (1, 4),
    "Perno mecánico 16 mm (2 m)": (2, 4),
    "Barra cementada 16 mm": (4, 10),
    "Cable bolt 16 mm": (2, 6),
    "Split Set": (5, 15),
    "Yielding Swellex": (8, 12),
    "Yielding Super Swellex": (18, 25),
}


def intensidad_dano(ekt_kj: float) -> str:
    for lim, txt in INTENSIDAD:
        if ekt_kj < lim:
            return txt
    return "Extremo"


def energia_deformacion(s1: float, s2: float, s3: float, e_mpa: float, nu: float) -> float:
    """Ec. (56) energía de deformación por unidad de volumen (MJ/m3 = MPa).

    Se usa la forma elástica estándar 1/(2E); el libro imprime 1/E.
    """
    return (s1 ** 2 + s2 ** 2 + s3 ** 2 - 2 * nu * (s1 * s2 + s3 * s1 + s2 * s3)) / (2 * e_mpa)


@dataclass
class ResultadoEstallido:
    r0: float       # m
    ppv: float      # m/s
    ek: float       # kJ (componente cinética)
    eg: float       # kJ (componente gravitatoria)
    ekt: float      # kJ/m²
    intensidad: str
    demanda: float  # kJ/m² (FS · Ekt)


# q según la ubicación del bloque (Gráfico N°57)
Q_UBICACION = {"Techo (corona)": 1.0, "Hastial": 0.0, "Piso": -1.0}


def estallido(ml: float, r: float, masa_kg: float, di: float, q: float,
              ci: float = 0.4, phi: float = 0.53, fs: float = 2.0, area: float = 1.0) -> ResultadoEstallido:
    """Ec. (57)-(61). area (m²): superficie que cubre la masa; la energía se compara por metro cuadrado, como la capacidad.
    En el piso la gravedad frena el bloque: si la energía cinética no alcanza para levantarlo di, la demanda es cero."""
    r0 = phi * 10 ** (0.333 * (ml + 1.5))
    ppv = ci * math.sqrt(10 ** (ml + 1.5)) / (r + r0)
    ek = 0.5 * masa_kg * ppv ** 2 / 1000
    eg = q * masa_kg * G * di / 1000
    ekt = max(ek + eg, 0.0) / area
    return ResultadoEstallido(r0, ppv, ek, eg, ekt, intensidad_dano(ekt), fs * ekt)


def capacidad_sistema(elementos: dict[str, float]) -> float:
    """Suma de energías de diseño de los elementos elegidos (kJ/m2)."""
    return sum(elementos.values())
