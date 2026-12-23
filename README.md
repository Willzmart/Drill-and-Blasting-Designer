# Voladura y sostenimiento

Una sola app con las tres anteriores: perforación y voladura subterránea, diseño de sostenimiento y voladura de superficie.

## Ejecutar

    pip install -r requirements.txt
    streamlit run app.py

Desde el celular: con la PC y el celular en la misma red, abre la dirección «Network URL» que muestra la consola.
Necesita ese servidor encendido; no funciona sin conexión.

## Orden de trabajo

1. **Macizo rocoso**: se escribe una vez y lo usan la malla, las vibraciones y el sostenimiento.
2. **Discontinuidades y fallas**: mapeo tipo Dips, familias, cuñas y fallas con su posición en el frente.
3. **Malla y voladura**: avance, chimenea, pique y producción. Pestañas de estructuras (*Daño y sostenimiento* solo en avance):
   - *Fallas en el frente*: taladros que cruzan cada falla, ajuste de carga, posición del cuele y energía que pasa.
   - *Juntas en la malla*: las familias del mapeo proponen cerrar el contorno por lado y las ayudas; tú lo apruebas comparando.
   - En chimenea, pique, slot y producción también están *Fallas* y *Juntas en la malla*. Ahí ubicas cada falla con las coordenadas de esa malla y das el
     azimut de su eje, propio de cada labor (si no lo escribes usa el rumbo de avance). El avance en veta funciona como el de avance.
   - *Daño y sostenimiento*: zona dañada y sobrerotura con la PPV de Holmberg–Persson.
4. **Diseño de la labor**: recibe la sección excavada y la zona dañada.
5. **Superficie**: conserva su propio macizo; se le copian datos desde «Macizo rocoso» con un botón.
6. **Vibraciones de superficie**: puntos a proteger con su norma, ley del sitio, onda elemental y búsqueda de retardos, onda aérea y daño al talud.
7. **Sostenimiento de taludes**: planos, cuñas, vuelco (solo si es posible), rotura circular, SMR, anclajes, shotcrete, bermas y reporte.
   Recibe de la voladura la profundidad de roca dañada y el método de excavación.

El proyecto completo se guarda y se abre como un solo JSON desde Inicio. La malla vuelve a calcularse al entrar en su página.

## Vistas 3D

- **Superficie**: banco con cargas (Diseño), fallas y familias (Macizo), secuencia animada (Salida), energía y daño en volumen (Análisis),
  bolo y corte de roca ornamental. Cada una se alterna con su vista 2D.
- **Malla subterránea**: vista general con fallas, fallas en el frente, daño y rotura a lo largo del disparo.
- **Sostenimiento**: labor, pernos, cimbras, arcos, madera, puntales, shotcrete, tajeo de Mathews, cables, intersección, cargas y eyección.
- **Otros**: discontinuidades con la labor, chimenea slot, VPP según distancia y carga.

Los volúmenes de energía y daño usan los mismos cálculos de los mapas 2D. Con más de 90 taladros se calcula el centro del frente.
Clasificación, Macizo rocoso y mezcla de shotcrete no tienen 3D porque no definen una geometría.

## Criterios propios por validar (todos editables)

| Criterio | Valor inicial | Origen |
|---|---|---|
| Material inerte a cada lado de la falla | 0.25 m | criterio práctico |
| Tramo mínimo de carga | 6 diámetros | criterio práctico |
| Influencia de la falla en el contorno | 0.60 m | criterio práctico |
| Carga del contorno junto a la falla | × 0.6 | un solo caso publicado (0.12 contra 0.20 kg/m) |
| Contorno según el ángulo con las juntas | × 0.90, 0.80 y 0.70 (< 60°, 45° y 20°) | sentido de Worsey (1981); la magnitud es propia |
| Ayudas según la separación de juntas | hasta × 0.70 | casos del cap. 18 del manual; el límite es propio |
| Malla interior según la separación de juntas (chimenea, pique, slot, producción) | hasta × 0.70 | el mismo caso del cap. 18; la carga por taladro baja hasta igualar los kg/m³ |
| Umbral de daño | 1 × σt·Vp/E | teórico; calibrar con monitoreo |
| Umbral de rotura (sobrerotura) | 4 × σt·Vp/E | plantilla del curso |
| Perno | zona dañada + 1 m | extiende el criterio de anclaje del libro |

La energía que absorbe una falla es el valor medio de la tabla 17.2 del manual de López Jimeno. No es una simulación de onda.

## Costo y perforación en producción

Volumen, explosivo, taladros, perforación y costo son de **una sola voladura**. La app original sumaba el costo y la perforación de toda la malla dibujada
y del slot, y los dividía entre el volumen de una voladura. El slot se informa aparte y no entra en ese costo. En taladros largos por tramos (chimeneas, slot
y VCR), a cada pega le toca la perforación de su altura; los accesorios se cuentan completos en cada pega.

## Taludes y vibraciones: de dónde sale cada criterio

- Límites de PPV: USBM RI 8507, DIN 4150-3 y OSMRE 30 CFR 816.67. Daño al talud: Bauer y Calder (1971). Onda aérea: forma de AS 2187.2.
- Planos y cuñas: Hoek y Bray. Circular: Bishop simplificado con Hoek–Brown 2002. SMR: Romana (1985), valores discretos.
- FS objetivo: Wesseloo y Read (2009), extremo alto del rango. Bermas: Ritchie modificado, 0,2·H + 4,5 m.
- Criterios propios: adherencia inicial de 10 % de la UCS con tope de 4 MPa, bulbo mínimo de 1 m en barras y 3 m en cables, y la pirámide de
  roca entre anclajes para revisar el shotcrete.

## Límites

- El vuelco no tiene FS ni fuerza de anclaje. El agua se simplifica como un porcentaje; no hay flujo ni superficie freática.
- La superposición de ondas compara secuencias; no reemplaza el monitoreo.
- En VCR y cuele cráter el espaciamiento y la carga los fija el cráter: las juntas y las fallas solo generan avisos.
- En tajeos sin recorte, las juntas casi paralelas a las cajas solo se avisan. El ELOS y la dilución se calculan antes del ajuste por fallas.
- El ajuste por fallas vale para la pega dibujada: en chimeneas y piques hay que repetirlo en cada pega.
- Las fallas no modifican solas el RMR ni la carga de diseño del sostenimiento.
- No incluye elementos finitos.
- Prototipo académico: todo diseño debe revisarlo un ingeniero responsable.

## Código

`app.py` navegación · `comun/` datos compartidos, memoria y proyecto · `nucleo/` fallas y daño · `core/` malla subterránea ·
`calculos/` y `vistas/` sostenimiento · `superficie/` superficie · `paginas/` páginas · `tests/` pruebas (`pytest -q tests`)
