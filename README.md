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
   **Tajeo y labores (3D)**: dibuja el tajeo con sus galerías, by-pass y crucero, los corta con las familias y fallas registradas, busca las cuñas de cada
   superficie y propone pernos, cables, malla, shotcrete y cimbras. El patrón se edita y el FS se recalcula. Descarga un reporte.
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
| Tajeo: zona de falla en una labor | tramo cruzado + 1 m a cada lado | criterio propio |
| Tajeo: Q en zona de falla | Q / 2.5, o / 5 a menos de 50 m | SRF de Barton para una falla abierta |
| Tajeo: fila de cables en la caja techo | actúa como apoyo y divide la altura | hipótesis de prediseño, sin validar |
| Tajeo: falla casi paralela a la caja | la losa hasta la falla se carga completa | criterio propio |
| Tajeo: σ1 inducido en la corona | 1.85 × σh | proporción del ejemplo 17 del libro; cambiar por el modelo numérico |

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

## Reglas tomadas de publicaciones

| Dónde | Qué se añadió | Fuente |
|---|---|---|
| Malla · Contraste con publicaciones | Juntas por espaciamiento, abertura ≥ 3 mm, RQD y hastial con junta hacia la labor | Singh (2000) |
| Malla · Contraste | Vacío del cuele (1.5·Φ, CVR), alivio de chimeneas ciegas, precorte 12·D | Rouse (2024) |
| Malla · Contraste | Espacio libre al pie de la chimenea · vacíos más largos | Liu y Tran (2000) · Allen y Worsey (2015) |
| Malla · Contraste, Vibraciones | Burden de abanicos (Rustan) y ley de VPP K = 623.87, β = 1.574 | Vishwakarma y otros |
| Luz máxima y roca mala | Curva de luz, altura de falla, pega y carguío por RMR | Pakalnis y otros (2007) |
| Pernos · Fricción | Adherencia por tipo y RMR, efecto del giro | Pakalnis (2007), Barnard (2015), Reardon (2022) |
| Mathews | Clase de dilución con N′ de Potvin | Suorineni y otros (2016) |

Las curvas de luz, dilución y alivio se leyeron de figuras: no son ecuaciones de los autores. La pestaña de contraste solo informa.

## Cuadros de madera

El cuadro se ajusta al tipo de galería de la malla, con la sobrerotura si se elige. También se puede partir de la **luz libre** que se necesita: la app
calcula la excavación. Las fórmulas son las del libro; con sombrero a todo el ancho y postes verticales da el ejemplo 12.

| Qué hace | Fuente |
|---|---|
| Poste flexionado por el empuje del hastial, K·σv·L²/8, con K de Sheorey. Se usa el mayor entre ese momento y el del sombrero | Huillca, tesis UNSAAC (Chalhuane) |
| Postes a 86° (4° de la vertical), patilla de 0.30 m, espiga de 12 × 16 cm en Ø 8" | Huillca |
| Costo por metro editable. La madera se cobra completa a cada cuadro (3 puntales) | Huillca, tablas 10 a 15 |
| Vida útil con y sin corteza, en seco y en húmedo | Otiniano, tesis UNT (La Shole) |
| Resistencia a la mitad con más de 20 % de humedad, solo para los valores del libro | Otiniano (citas); IC 6691 |
| Topes en las uniones; aviso si el encribado carga al centro del sombrero | IC 6691 |
| Castillos: carga contra acortamiento, relación de aspecto de 2.5 a 5 | Barczak y Gearhart (1993) |
| Esfuerzos admisibles de los grupos A, B y C | Norma E.010 |

| Uniones: destaje y espiga, entalladura simple, con chaflán, doble y boca de lobo, con medidas de corte | MARSA; INGEMMET |
| Corte en el sombrero rebajado: V / (0.75·An) · (D / dn)² | Regla de la NDS para vigas entalladas en el apoyo |
| Espaciamiento y forma del cuadro según el RMR | MARSA, págs. 13 a 16 |
| Cuadro cojo, solera, encostillado, límite de 10 pies por pieza | MARSA |
| Chimeneas con square-set de uno y dos compartimientos: medidas, cortes y maderas de 3 m | MARSA, págs. 28 a 33 |
| Puntales: hasta 12 diámetros de largo, cabeza adelantada en labores inclinadas | MARSA, págs. 34 a 36 |

MARSA: Baca Huamán (2007), Manual de capacitación para enmaderadores. INGEMMET: INGEMMET, SOFREMINES y OIT (1980), Formación de mineros, tomo II.

El rebaje de la unión también decide el diámetro. Con «Solo el corte del libro» se vuelve a la fórmula original, que usa 0.75·A y no descuenta el rebaje.

No se usó la tabla de resistencia de puntales de MARSA (pág. 35): dice toneladas, pero un puntal de 4" y uno de 9" salen casi iguales. Los números se
comportan como esfuerzos, no como cargas. Los ensayos de flexión del INGEMMET (pág. 25) dan una rotura cercana a 800 kg/cm²: los 280 del libro dejan una
reserva de 2.8 con madera sana.

La tabla 10 de Chalhuane reparte los tres puntales de un cuadro entre 2.5 cuadros; por eso publica US$ 78.83 y la app calcula cerca de US$ 109.

Criterios propios: 5 cm para topes, aviso de vacío desde 0.60 m, contacto de 60 % del poste cuando no se elige una unión y sobre la solera, roce de 0.30 entre maderas, patilla de 0.20 m del cuadro cojo en la caja, encribado de 0.35 m, carga a 15 cm del eje cuando se
topea sobre los postes, y la dureza del eucalipto (estimada con otras maderas). La regla de la NDS es para sección rectangular y aquí se aplica al
área neta del redondo. No se calcula la rigidez conjunta de encribado
y roca. Cimbras y arcos noruegos se siguen calculando con bóveda semicircular; la app lo avisa.

## Subir una versión nueva a Streamlit Cloud

1. Borra del repositorio los archivos viejos y sube los nuevos con sus carpetas. GitHub acepta 100 archivos por carga desde el navegador.
2. En la app: Manage app → ⋮ → Reboot app.

La página de inicio muestra la versión. Si quedaron archivos de otra, la app los nombra (compara con `MANIFIESTO.txt`). Las pruebas van en un zip aparte.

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
