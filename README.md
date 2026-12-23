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
3. **Malla y voladura**: avance, chimenea, pique y producción. En avance hay dos pestañas nuevas:
   - *Fallas en el frente*: taladros que cruzan cada falla, ajuste de carga, posición del cuele y energía que pasa.
   - *Daño y sostenimiento*: zona dañada y sobrerotura con la PPV de Holmberg–Persson.
4. **Diseño de la labor**: recibe la sección excavada y la zona dañada.
5. **Superficie**: conserva su propio macizo; se le copian datos desde «Macizo rocoso» con un botón.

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
| Umbral de daño | 1 × σt·Vp/E | teórico; calibrar con monitoreo |
| Umbral de rotura (sobrerotura) | 4 × σt·Vp/E | plantilla del curso |
| Perno | zona dañada + 1 m | extiende el criterio de anclaje del libro |

La energía que absorbe una falla es el valor medio de la tabla 17.2 del manual de López Jimeno. No es una simulación de onda.

## Límites

- Las fallas ajustan la carga solo en labores de avance; en chimenea, pique y producción subterránea aún no.
- Las fallas no modifican solas el RMR ni la carga de diseño del sostenimiento.
- No incluye elementos finitos.
- Prototipo académico: todo diseño debe revisarlo un ingeniero responsable.

## Código

`app.py` navegación · `comun/` datos compartidos, memoria y proyecto · `nucleo/` fallas y daño · `core/` malla subterránea ·
`calculos/` y `vistas/` sostenimiento · `superficie/` superficie · `paginas/` páginas · `tests/` pruebas (`pytest -q tests`)
