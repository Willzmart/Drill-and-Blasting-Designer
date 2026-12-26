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
8. **Simulación**:
   - *Elementos finitos en frentes*: el disparo de avance completo, salida por salida, con tus taladros, vacíos, secuencia y fallas.
   - *Elementos finitos en taludes*: una franja del banco con tus filas, retardos, taco, precorte y fallas.
   - *Daño empírico*: Holmberg–Persson, Heelan y energía para varios perfiles de carga a la vez.
9. **Onda elemental** (en Vibraciones de superficie): sintética, de un solo taladro o extraída de una voladura completa, y mapa de vibración en planta.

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

## Elementos finitos: cómo funciona y qué se comprobó

Necesita `numba` (está en requirements.txt); corre en el procesador, sin tarjeta gráfica. Malla de cubos de 8 nodos, un punto de integración, tiempo explícito y
bordes de Lysmer.

| Comprobación (tests/test_simulacion.py) | Resultado |
|---|---|
| Onda plana contra v = P/(ρ·cp) | diferencia de 0.01 %; velocidad de onda, 0.6 % |
| Agujero circular con esfuerzo in situ contra Lamé | menos de 6 % a 1.7, 2.1 y 2.9 radios |
| Ensayo 1 de NIOSH (Iverson y otros, 2009), a 0.23, 0.46, 0.69, 0.91 y 1.14 m | 21.9, 11.9, 5.3, 2.7 y 1.6 m/s; midieron 20.1, 4.9, 2.1, 1.0 y 0.9 |
| Ensayo 2 de NIOSH (Onederra y otros, 2013), a 0.30, 0.46 y 0.61 m | 14.5, 6.4 y 3.2 m/s; midieron 25.1, 9.9 y 4.9. Daño denso hasta 1.6 m; midieron 1.45 visible |
| Seis voladuras tamizadas de Bårarp (Ouchterlony y Moser, 2006), sin ajustar | P50 entre 23 % menor y 10 % mayor |
| Velocidad de la cara en cinco voladuras de El Aljibe (Franco, 2022), sin ajustar | 9 a 13 m/s; midieron de 4 a 27 m/s según el punto y la voladura |
| Bloque natural de El Aljibe con 2 fracturas por metro (Bernardini y otros, 2022) | mediana de 0.79 m; FracMan da 0.72 |
| Roca fracturada: Kevitsa y El Aljibe | tabla «Fracturas naturales» |
| Precorte en Chambishi (Huo y otros, 2025) | ver abajo |

Iverson obtuvo la velocidad de la deformación radial (v = c·ε); la comparación usa la misma medida. La amortiguación se ajustó con los dos ensayos de NIOSH: el error
típico es un factor de 2.

| Chambishi, taladro de 76 mm y carga de 46 mm | Límite que dan los autores (m) | App (m) |
|---|---|---|
| Agua, 45 MPa perpendicular | 1.0 | 0.96 |
| Agua, 60 MPa perpendicular | 0.8 | 0.80 |
| Aire, 45 MPa perpendicular | 0.8 | 0.78 |
| Aire, 60 MPa perpendicular | 0.6 | 0.48 |

| Qué incluye | Cómo |
|---|---|
| Amortiguación | viscosidad = 1.0·ρ·Cp·diámetro del taladro; no depende de la malla |
| Esfuerzo in situ | esfuerzo inicial equilibrado por relajación antes del disparo y tras cada salida |
| Agua | presión que descarga el esfuerzo efectivo de la roca y las juntas; en el taladro, el anular se comprime como agua (Tait) |
| Familias de juntas | planos de un elemento, con 5 % de la resistencia y 20 % de puentes si la persistencia es corta; separación mínima 2.5 elementos |
| Resistencia dinámica | 2.5·(tasa)^(1/3) a tracción; 1.5 a compresión |
| Tamaño de fragmento | el menor entre la distancia libre entre grietas y Grady–Kipp, con K_Ic = σt/6.88. Los finos, con Swebrec de b = 2.5 por el P20 y el P80; en roca fracturada, con ley de potencia bajo el P40 |
| Fracturas naturales | cortan los fragmentos con el método de tres líneas de Bernardini y otros (2022); ver abajo |
| Cebo a media columna | ajuste empírico de Chi y otros (2024): −7.7 % en P50; no se simula |
| Pila | esferas con choques, rozamiento 0.7, aire y esponjamiento de 1.35 |
| Proyección accidental | Richards y Moore (2004), tope de Lundborg; reproduce sus tres incidentes |
| Precorte | modelo aparte de unos 3 cm: 0.8 del mayor espaciamiento que une, sin pasar de 1 a 1.6 veces la fórmula de Hustrulid según el esfuerzo (1.6 desde 15 MPa) |
| Carga mínima del precorte | Konya y Konya (2020), ecuaciones 4 a 6 |

| Supuesto propio o por calibrar | Valor inicial |
|---|---|
| Velocidad de grieta | 0.38·Cp |
| Drucker–Prager | pendiente 1.6 la roca sana y 1.2 la rota |
| Caída de la presión entre el taladro y el elemento | exponente 1.5 |
| Gases | exponente 3 sobre 200 MPa y 1.3 debajo; 300 m/s por las grietas |
| Variación de la resistencia | 20 % al azar, siempre la misma semilla |
| Se desprende | roca que sigue a más de 1 m/s en frentes y 2 m/s en taludes; un bloque aislado del banco, desde la mitad, o al final por su peso |
| Heelan | subida de presión de 0.1 ms en 45 mm, proporcional al diámetro |

**Fracturas naturales.** Desde un punto de cada fragmento se busca la primera fractura en tres direcciones; caen al azar, agrupadas en zonas (forma gamma 0.5). Con RQD se
usa Priest y Hudson y cuentan todas; las familias mapeadas y el bloque natural vistos en la cara cuentan el doble, porque la voladura abre fracturas que ahí no se ven. Hasta la v15 se
contaba la mitad. El cambio sale de la tabla «Prueba en minas nuevas», que incluye a Kevitsa y El Aljibe: ya no queda ninguna fila sin usar. La roca de El Aljibe no tiene resistencia publicada: se supuso UCS de 130 MPa y E de 60 GPa. Lo medido en B4, B8, B10 y B12 es el rango de su campaña.

| Voladura | P50 medido (cm) | Sin fracturas | Con fracturas | P80 medido | Con fracturas |
|---|---|---|---|---|---|
| Kevitsa 4.2 × 4.8 | 23–31 | 46 | 23 | 44–56 | 40 |
| El Aljibe B9 | 18 | 41 | 28 | 43 | 45 |
| Kevitsa 3.7 × 4.3 | 21–28 | 40 | 21 | 41–49 | 36 |
| El Aljibe B8, B10, B12 | 16–29 | 41–54 | 28–38 | 40–53 | 45–62 |
| El Aljibe B4, B6 | 9–15 | 31 | 28–29 | 25–43 | 43–44 |
| Tajeo en abanico (Lapčević y otros, 2023), con taladros paralelos equivalentes | 45–51 | 26 | 24 | 66–73 | 37 |

El Aljibe usa las fracturas por metro medidas en la pared, sin el factor de 2.

**Prueba en minas nuevas.** Las 104 voladuras de banco de Hudaverdi, Kuzu y Fisne (2012), con ANFO y P50 medido en fotos, se simularon con la v15 sin tocarla. Salió 1.75 veces más
grueso que lo medido. Se supuso UCS = E/300, σt = UCS/10 y 2.6 t/m³, porque el artículo solo da E. P50 calculado entre medido, mediana por sitio:

| Sitio | v15 | v16 |
|---|---|---|
| Bårarp (masiva, no cambia) | 0.83 | 0.83 |
| Kevitsa | 1.07 | 0.85 |
| El Aljibe | 1.65 | 1.35 |
| Miami | 2.19 | 1.26 |
| Dongri-Buzurg | 0.62 | 0.55 |
| Özmert | 1.56 | 1.29 |
| Akdağlar | 1.64 | 1.47 |
| Soma | 2.17 | 1.78 |
| Mrica | 2.68 | 2.26 |
| Error típico, cada sitio pesa igual | factor 1.92 | factor 1.69 |

Al elegir el número de fracturas con ocho sitios y probar en el noveno, el error también es 1.69. Contar 3 o 4 veces daría 1.63, pero empeora Kevitsa y Dongri-Buzurg.
Corregir por resistencia, energía o factor de carga empeoró los sitios no usados, así que no se incluyó. El rango probable de la app (0.45 a 1.2) contiene 83 % de las 111 voladuras en roca
fracturada, pero ninguna de Dongri-Buzurg y 42 % de Mrica.

**Hudaverdi y otros (2012)** está en «Voladura de superficie» para roca de E entre 9.5 y 32 GPa. En las 104 voladuras, el error típico es un factor de 1.31 con sus dos ecuaciones, pero se
ajustó con esas mismas minas. La ecuación para roca de módulo alto no se incluyó: en Kevitsa da 4.5 cm y midieron 23 a 31.

**Triturado, Esen y otros (2003)** está en «Daño empírico». En El Aljibe es cerca de 0.3 % de la roca: no explica los finos que faltan en B4 y B6.

**Tajeos en abanico.** «Fragmentación (P80)» puede simular una fila de taladros paralelos equivalentes a los anillos. Se comparó sin ajustar con dos estudios españoles de tajeos por
subniveles con taladros de 89 y 102 mm (Rocha y otros, 2017; Cebrián y otros, 2017, mina MATSA). No publican E ni densidad: se supusieron 40 a 60 GPa y 3.5 t/m³. En MATSA tampoco dan el
RQD: se supuso 45 %. En Rocha no dan la malla: se usó la estándar de MATSA.

| Caso | P20 medido / calculado (cm) | P50 | P80 |
|---|---|---|---|
| Rocha, RQD 36 % | 2.8 / 2.8 | 12.6 / 10.5 | 30.3 / 21.2 |
| Rocha, RQD 55 % | 7.0 / 3.4 | 18.2 / 12.3 | 32.2 / 23.3 |
| MATSA, malla estándar | 1.5 / 3.1 | 9.3 / 11.7 | 24.4 / 22.9 |
| MATSA, alta energía | 1.2 / 2.8 | 6.6 / 10.3 | 18.1 / 19.8 |

En MATSA el P50 bajó 29 % con alta energía; el modelo solo da 12 % y Kuz-Ram, 21 %. Cambiar E entre 25 y 70 GPa o la densidad entre 3.0 y 4.5 t/m³ mueve el P50 menos de 10 %. Con roca muy fracturada mandan las juntas y la carga pesa poco en el cálculo.

**Finos en roca fracturada.** Bajo el P40 la curva sigue P = 0.4·(x/x40)^(2/3), de Lownds (1996). El exponente sale de su teoría, no de un ajuste. En doce casos el error típico del P20 bajó de
un factor de 2.71 a 2.11. Empeora en Kevitsa y en la roca con RQD de 55 %. En roca masiva se mantiene Swebrec.

**Cebo doble (Zhang, 2014).** Solo se cita como recomendación: no midió fragmentos. La rotura de la ceja sí: de 3.0 a 2.1 m con burden de 3.5 m, en pruebas anteriores de la misma mina.

**Edificios de varios pisos.** «Vibraciones de superficie» estima la deformación del muro. Con los datos de Dowding y otros (2015) da cerca de 14 microdeformaciones; midieron unas 12.

**Carga según Q, Chakraborty y otros (1994)** está en la simulación de frentes, como referencia de campo. El artículo no mide fragmentos en labores.

**xP-frag** (Ouchterlony y Sanchidrián, 2019; Sanchidrián y Ouchterlony, 2017) está en «Voladura de superficie». Los parámetros se leyeron de las figuras 15 y 16 del
artículo, así que llevan un error de lectura de pocos por ciento. En Bårarp, con 25 ms supuestos entre taladros, el error mediano es de 20 %.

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

## Correcciones de la versión 18

| Dónde | Qué cambió |
|---|---|
| Kuz-Ram de «Taladros largos (libro)» | Usa Kt^(−0.8), la forma de Kuznetsov. El libro imprime +0.8: con 0.35 kg/m³ daba 6.5 cm en vez de 34.7 |
| Burden con cartuchos (Langefors, Torbica, Pearse, Rustan) | Diámetro equivalente a la carga que entra, √(4q/(π·ρe)). Antes usaba el del taladro |
| Pernos de fricción en «Diseño de la labor» y en cuñas | Manda la menor entre el acero y la adherencia de Pakalnis y otros (2007) y Barnard y otros (2015). Split Set hasta 3 m. El de 35 mm toma la adherencia del de 39 mm |
| Altos esfuerzos | Demanda en kJ/m², con el área del bloque. En el piso la demanda no baja de cero |
| Arcos noruegos | Mu = 1.7 × momento de servicio (E.060, empuje de terreno); se puede cambiar |
| Daño al shotcrete | d = √Q·(K/Vcrit)^(1/α), la ley del secuenciamiento |
| Abanicos | El primer anillo queda a un burden completo de la cara libre |
| Shotcrete con aire incorporado | Aire total de ACI 211.1, exposición moderada |
| Castillos de madera | No calcula sobre 3.1 m: la correlación daba resistencias negativas |
| Proyecto guardado | Incluye la sección de la labor |

## Modelo de finos en todas las mallas (versión 19)

Bajo el P40 la curva sigue P = 0.4·(x/x40)^(2/3) (Lownds, 1996). Casi siempre da más finos que Kuz-Ram; si la uniformidad n es menor que 2/3 (mallas fuera de rango) da menos. No cambia el P50, el P80, el P99 ni el burden óptimo. Se puede apagar en cada pantalla.

- **Subterránea** (avance, chimenea, pique y producción): Kuz-Ram, KCO y la ruta de aprendizaje automático, en «Fragmentación (P80)».
- **Superficie**: Kuz-Ram en todos los módulos con malla. En la rampa se calcula fila por fila y se mezcla por volumen; en la escollera se usa el reparto de la tabla 20.10 y la ley solo reparte los finos (menos de 50 kg); en la prevoladura la curva es orientativa. xP-frag se ajustó con finos medidos hasta el P5: solo debajo sigue la ley. Roca ornamental y taqueo no tienen malla de voladura con granulometría.
- **Elementos finitos**: encendido con roca fracturada y apagado en roca masiva, donde los tamices de Bårarp dan la razón a la curva sin la ley.

Contraste: diez curvas medidas (Kevitsa, El Aljibe, Rocha y MATSA), cada una con su P50 y su P80 medidos. El P20 calculado entre el medido pasa de 1.25 a 1.00 en promedio, pero el error típico por voladura casi no cambia (factor 1.32 a 1.31): mejora en siete y empeora en las dos de Kevitsa y en Rocha con RQD de 55 %. No hay granulometrías medidas de avances, chimeneas ni piques.

## Elementos finitos en chimeneas, piques y producción (versión 20)

Dos páginas nuevas en «Simulación». Usan los taladros, cargas, vacíos, secuencia, fallas y juntas del último diseño hecho en «Malla y voladura».

- **Chimeneas, piques y slot**: los siete métodos de chimenea, los siete de pique y el slot. Las cargas de más de 5 m se cortan a los 4 m de abajo. En el banqueo de pique la otra mitad del fondo va más baja; en la espiral, el escalón se representa con una ranura.
- **Producción**: los nueve métodos. Abanico con anillos completos y galería; VCR con las cargas del fondo y el patrón repetido a lo largo; paralelos de hasta 9 m con su largo completo; más largos, una rebanada a media columna entre dos planos de simetría y con la columna corrida.
- Rompiendo hacia arriba (chimenea, VCR, realce), los cuerpos de roca rota de dos elementos o más caen por su peso.

**Sensibilidad** (diseños por defecto). LBH: P50 de 40, 39 y 32 cm con elementos de 30, 20 y 15 cm. Abanico: P50 de 46, 43 y 34 cm con 27, 24 y 17 cm, y entre 69 y 75 % de roca arrancada. Realce en 2 m de ancho con taladros de 38 mm: con burden de 1.32 m casi no rompe y con 0.55 a 0.7 m sí.

Tiempo calculado: en producción se usan 20 ms; con 40 ms casi no cambia, pero con 10 ms el modelo cuenta como suelta roca que solo vibra y exagera la rotura de cajas. En piques y chimeneas, la roca arrancada cambia de 5 a 20 puntos según el tiempo y el umbral de velocidad. La página no calcula hasta dónde sube el escombro en un pique.

**Sin contraste** con mediciones: chimeneas con cuele, banqueo, corte y relleno, y rotura de cajas. Cajas y mineral usan la misma roca. En ejes inclinados se omite el esfuerzo cortante in situ.

## Contraste con ensayos publicados (versión 21)

| Caso | Medido | Elementos finitos |
|---|---|---|
| Cráter de 3 kg, skarn (Liu y otros, 2018): profundidad crítica | 1.7 a 1.9 m | 1.1 a 1.5 m con la tracción de laboratorio; 1.7 a 1.9 m con el 70 % (ajustado aquí) |
| Mismo ensayo: volumen a la profundidad óptima | 2.0 m³ | 6.8 m³ con umbral de 1 m/s; 2.6 m³ con 2 m/s |
| Cráter de 0.15 kg, gneis fracturado (Huang y otros, 2025): profundidad crítica | 1.05 a 1.15 m | 0.35 a 0.55 m con el 100 %; 0.75 a 0.95 m con el 30 % |
| VCR de Luossavaara, 165 mm (Niklasson, 1985): avance por disparo en cuatro módulos | 2.4, 3.1, 3.0 y 2.6 m | 2.1, 2.5, 2.9 y 2.4 m con el 70 % (sin ajustar) |
| Misma VCR: K50 | 0.10 a 0.18 m | 0.20 a 0.24 m con RQD de 90 % (la mina informa 80 a 100 %); 0.34 a 0.42 m como roca masiva |
| Pique de 4.6 m, URL (Mohanty y otros, 1990): avance | 90 a 96 % | 93 a 96 % de roca arrancada |
| Chimenea de 12 m en cuatro rebanadas (Liu y otros, 2018): sección a 3, 6 y 9 m | 44, 32 y 9 m² | 83, 73 y 83 m²: no reproduce el congelamiento |

En el pique se supusieron las densidades de carga y las propiedades del granito, que el paper no da; en la VCR, el orden de salida, la VOD, el módulo (de Vp = 6000 m/s) y un esfuerzo de 3 MPa. Las secciones medidas de la chimenea se leyeron de la figura 7d.

Por eso los métodos por cráter usan el 70 % de la tracción de laboratorio y los demás, el 100 %. La chimenea VCR de ejemplo ya no depende de la malla: 96 a 97 % de roca arrancada con elementos de 9 a 15 cm; antes, de 1 a 92 %.

También son nuevos el cálculo de E_t y Δo desde un ensayo de cráter propio, la alerta de confinamiento en vetas (An y otros, 2018; modelo numérico, taladro de 45 mm, escalado con la raíz de la carga por metro, lo que es un criterio propio) y el retardo mínimo entre rebanadas.

## Límites

- El vuelco no tiene FS ni fuerza de anclaje. El agua se simplifica como un porcentaje; no hay flujo ni superficie freática.
- La superposición de ondas compara secuencias; no reemplaza el monitoreo.
- En VCR y cuele cráter el espaciamiento y la carga los fija el cráter: las juntas y las fallas solo generan avisos.
- En tajeos sin recorte, las juntas casi paralelas a las cajas solo se avisan. El ELOS y la dilución se calculan antes del ajuste por fallas.
- El ajuste por fallas vale para la pega dibujada: en chimeneas y piques hay que repetirlo en cada pega.
- Las fallas no modifican solas el RMR ni la carga de diseño del sostenimiento.
- Elementos finitos: el daño se ajustó con concreto, no con tu roca. Las grietas y juntas tienen el ancho de un elemento. En roca
  fracturada el P50 medido fue de 0.45 a 1.2 veces el calculado en 83 % de las voladuras de banco y de 0.6 a 2 veces en cinco casos de tajeo; no hay fragmentos medidos en frentes; faltan finos cuando la roca es friable. La simulación no recoge el
  efecto de iniciar a media columna, ni con elementos de 16 cm. Bajo el piso del banco excava de 1 a 2 m más que el fondo de los taladros en las filas de atrás. El agua es una presión fija: no fluye ni se drena con el disparo.
- Las simulaciones no se guardan en el JSON del proyecto: hay que repetirlas.
- Prototipo académico: todo diseño debe revisarlo un ingeniero responsable.

## Código

`app.py` navegación · `comun/` datos compartidos, memoria y proyecto · `nucleo/` fallas y daño · `core/` malla subterránea ·
`calculos/` y `vistas/` sostenimiento · `superficie/` superficie · `paginas/` páginas · `tests/` pruebas (`pytest -q tests`)
