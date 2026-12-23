"""Cuadros de chimenea (square-set) con las medidas estándar de MARSA para uno y dos compartimientos."""
from __future__ import annotations

import math
from dataclasses import dataclass

CHUTE, CAMINO, FONDO = 1.00, 1.20, 1.30     # m de luz
JUNTA = 0.10                                 # m entre poste y poste, dentro del nudo
BARRA = 3.00                                 # m, largo comercial
# Largo total que hay que cortar menos la luz (págs. 30 a 33): espigas en ambos extremos; los tirantes entran 4 cm por lado.
ESPIGA_POSTE, ESPIGA_SOMBRERO, ENTRADA_TIRANTE = 0.05, 0.16, 0.04


@dataclass
class SquareSet:
    doble: bool
    seccion: tuple          # m, ancho × fondo de la excavación
    luz_poste: float
    paso: float             # m de chimenea por cuadro
    piezas: list            # (nombre, cantidad, luz o largo nominal, largo de corte)
    barras: list            # piezas que salen de cada madera de 3 m


def barras(largos, L=BARRA):
    """Reparte los cortes en maderas de L metros, de mayor a menor."""
    o = []
    for x in sorted(largos, reverse=True):
        b = next((b for b in o if sum(b) + x <= L + 1e-9), None)
        if b is None:
            o.append([x])
        else:
            b.append(x)
    return o


def square_set(rmr, doble=False):
    """Con RMR hasta 40 el poste baja de 1.28 a 1.00 m de luz para flexionarse menos."""
    h = 1.00 if rmr <= 40 else 1.28
    p = [("Poste", 6 if doble else 4, h, h + 2 * ESPIGA_POSTE), ("Sombrero", 3 if doble else 2, FONDO, FONDO + 2 * ESPIGA_SOMBRERO),
         ("Tirante del chute", 2, CHUTE, CHUTE + 2 * ENTRADA_TIRANTE)]
    if doble:
        p.append(("Tirante del camino", 2, CAMINO, CAMINO + 2 * ENTRADA_TIRANTE))
    return SquareSet(doble, (2.80, 1.70) if doble else (1.40, 1.70), h, h + JUNTA, p, barras([c for _, n, _, c in p for _ in range(n)]))


@dataclass
class Esfuerzo:
    pieza: str
    carga: float      # kg/m
    mu: float         # kg·cm
    sigma: float
    tau: float


def verificar(s, presion, lado_cm, redondo=False):
    """Piezas como vigas simplemente apoyadas bajo la presión de las cajas (t/m²).

    Del lado seguro, cada familia toma sola toda la franja que le corresponde: las horizontales un paso completo y los postes media pared
    a cada lado."""
    w = lado_cm
    S, A = (math.pi * w ** 3 / 32, .75 * math.pi * w * w / 4) if redondo else (w ** 3 / 6, w * w / 1.5)
    casos = [("Sombrero", s.paso, FONDO), ("Tirante", s.paso, CAMINO if s.doble else CHUTE),
             ("Poste", (CHUTE + CAMINO) / 2 if s.doble else FONDO / 2, s.luz_poste)]
    o = []
    for n, franja, L in casos:
        q = presion * franja * 1000
        m = q * L * L / 8 * 100
        o.append(Esfuerzo(n, q, m, m / S, q * L / 2 / A))
    return o
