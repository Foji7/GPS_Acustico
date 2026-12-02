# GPS acústico · Un parlante

![GPS acústico: estimación de distancia con un parlante](docs/portada.svg)

**Proyecto de Métodos Numéricos · Escuela Politécnica Nacional**  
**Integrantes:** Sebastián Oña - Josué Flores - Matías Morillo - Nayeli Preciado

El proyecto estima cómo cambia la distancia entre un parlante y un micrófono. El parlante emite pulsos de frecuencia variable (**chirps**) y el ESP32-S3 envía la señal del micrófono por USB al computador. Python guarda las cuentas ADC originales, detecta la señal buscada y compara dos métodos numéricos para calcular los instantes de llegada.

La prueba actual usa **un solo parlante**, una distancia inicial **medida con flexómetro** y los primeros pulsos con el micrófono quieto. La recta muestra distancia al parlante, no una ubicación en el plano. El cálculo no fija un límite geométrico de 8 m; el alcance útil se determina mediante pruebas.

## Tabla de contenido

- [GPS acústico · Un parlante](#gps-acústico--un-parlante)
  - [Tabla de contenido](#tabla-de-contenido)
  - [Componentes](#componentes)
  - [Montaje](#montaje)
  - [Firmware de Arduino](#firmware-de-arduino)
  - [Instalación en Windows](#instalación-en-windows)
  - [Uso de la interfaz](#uso-de-la-interfaz)
    - [Cómo leer los resultados](#cómo-leer-los-resultados)
  - [Fundamento matemático](#fundamento-matemático)
  - [Casos de prueba](#casos-de-prueba)
  - [Librerías](#librerías)
  - [Estructura del repositorio](#estructura-del-repositorio)

## Componentes

| Componente | Función |
| --- | --- |
| [ESP32-S3](https://www.espressif.com/en/products/socs/esp32-s3) | Digitaliza la señal analógica con el ADC y manda las cuentas al computador por USB. |
| [Módulo MAX9814](https://www.analog.com/en/products/max9814.html) | Entrega la señal analógica del micrófono con control automático de ganancia (AGC). El enlace apunta al fabricante del integrado. |

También se necesita una protoboard, jumpers, un cable USB de datos, un parlante y un flexómetro. No se utiliza microSD.

## Montaje

<img src="docs/prototipo.jpg" alt="ESP32-S3 y MAX9814 cableados en la protoboard del grupo" width="390">

**Fotografía del montaje documentado en el primer avance. El módulo microSD que aparece en la foto no se usa en esta versión.**

![Conexiones del módulo MAX9814 al ESP32-S3 y del ESP32-S3 al computador](docs/montaje.svg)

| MAX9814 | ESP32-S3 |
| --- | --- |
| `VDD` | `3V3` |
| `GND` | `GND` |
| `OUT` | `GPIO4` (ADC1, canal 3) |
| `GAIN` y `AR` | Sin conectar en este montaje |

Identificar los pines por la etiqueta de cada placa. Hacer las conexiones con el USB desconectado y revisar que no haya un corto entre `3V3` y `GND` antes de alimentar el circuito.

## Firmware de Arduino

**[Abrir o descargar el sketch del receptor](Arduino/Receptor_ESP32S3_USB/Receptor_ESP32S3_USB.ino)**

1. Instalar [Arduino IDE](https://docs.arduino.cc/software/ide/) y el paquete [esp32 by Espressif Systems](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html) 3.x.
2. Abrir el archivo `.ino` dentro de su carpeta del mismo nombre. En **Tools → Board**, seleccionar **ESP32S3 Dev Module** si corresponde a la placa.
3. Conectar la placa con un USB de datos. En **Tools → Port**, seleccionar el puerto que aparece en Windows y pulsar **Upload**. El número COM puede variar.
4. Cerrar **Serial Monitor** y **Serial Plotter** antes de grabar en Python. El firmware transmite tramas binarias, no texto, y Python necesita abrir el puerto.

La frecuencia del ADC está configurada a **32 kHz nominales**. El enlace USB-UART del sketch trabaja a **921600 baudios**.

## Instalación en Windows

Descargar el repositorio completo (**Code → Download ZIP**), descomprimirlo y abrir la carpeta en [VS Code](https://code.visualstudio.com/docs/python/python-tutorial). En **Terminal → New Terminal**, ejecutar:

```powershell
py -m pip install -r requirements.txt
py interfaz_gps.py
```

Si no abre la ventana, `py -m tkinter` permite comprobar que la instalación de Python incluye Tcl/Tk.

## Uso de la interfaz

1. Conectar el parlante Bluetooth y seleccionarlo en **Configuración → Sistema → Sonido → Salida** de Windows. El programa reproduce por la salida predeterminada; no empareja ni selecciona el parlante por su cuenta. Si no suena, revisar primero la salida y el volumen de Windows.
2. Colocar el parlante fijo. Medir desde el parlante hasta el micrófono la distancia de partida, por ejemplo, **2 m**. Escribir esa distancia en la interfaz y elegir el puerto del ESP32-S3.
3. Pulsar **Grabar**. La aplicación captura por USB y emite los chirps. Mantener el micrófono quieto durante las primeras seis emisiones (espera unos 6 s desde que empieza a grabar, incluido el silencio inicial). Después, moverlo sobre la recta procurando mantener despejada la trayectoria del sonido.
4. Al terminar, el programa conserva la onda en `.raw` y los datos de la captura en el `.json` del mismo nombre. También guarda el WAV exacto que se reprodujo, con su ficha de emisión. El análisis comienza automáticamente. Para repetirlo con otro umbral o temperatura, pulsar **Analizar y ubicar**. **Abrir grabación** permite volver a usar archivos anteriores sin conectar el receptor.

### Cómo leer los resultados

![Ejemplo simulado de la señal, la distancia en el tiempo y los puntos de la trayectoria 1D](docs/graficas-simuladas.png)

***Vista de las gráficas con datos simulados, no mediciones del prototipo.**

- **Onda completa:** muestra lo que captó el micrófono, con los tramos correspondientes a los chirps detectados resaltados. El ruido externo sigue en la grabación; el programa busca coincidencias con una forma conocida.
- **Distancia frente al tiempo:** si la curva baja desde la referencia de 2 m, los resultados indican que se redujo la distancia al parlante. Una curva que sube indica lo contrario. Una variación pequeña puede deberse al ruido de la estimación.
- **Recta y tabla:** `Pt1`, `Pt2`, etc., identifican las posiciones válidas en orden de detección. **Celeste** indica acercamiento; **verde** indica alejamiento; **gris** corresponde al primer punto o a un cambio de hasta 0,02 m respecto a la posición válida anterior. La recta usa Lagrange como coordenada horizontal; los desplazamientos verticales solo separan etiquetas. En tomas con muchos puntos, selecciona una fila para resaltar su punto aunque el rótulo no esté visible inicialmente. La tabla compara la distancia obtenida con Lagrange y con spline en metros, con seis decimales. Los decimales permiten comparar métodos; no certifican la exactitud de la medición.

- **Reproducir recorrido:** mueve el resaltado de acuerdo con el tiempo de la grabación ya analizada. La barra permite saltar a otro instante; no es una lectura en vivo ni interpola mediciones ausentes.
- **CSV:** la versión anterior permitía guardar las posiciones calculadas en un archivo de columnas para abrirlo en Excel o Python. En esta versión los resultados se consultan en la tabla, y la grabación original sigue guardándose.

## Fundamento matemático

La correlación localiza el chirp en la grabación. Lagrange y spline refinan el máximo para estimar cuándo llegó; los dos alimentan **la misma ecuación de distancia**:

$$
d_k=d_0+c\left(\frac{n_k-n_0}{f_s^{\mathrm{ef}}}-kP\right).
$$

Aquí $d_0$ es la distancia medida al inicio, $n_k$ es el índice de llegada ajustado, $f_s^{\mathrm{ef}}$ es la frecuencia efectiva y $P$ es el intervalo nominal entre chirps (0,60 s). Se resta el tiempo transcurrido entre emisiones para conservar el cambio de tiempo de propagación. [Ver deducción, interpolación y límites de la medición →](docs/fundamento.md)

## Casos de prueba

| Caso | Qué observar |
| --- | --- |
| **Micrófono inmóvil** en la referencia | Los puntos deberían permanecer cerca de esa distancia después de calibrar. Es la primera comprobación si se usa Bluetooth. |
| **Acercamiento** desde 2 m | Con la fuente fija, la curva debería bajar durante el acercamiento y los puntos deberían ir hacia el origen. Registrar el punto final con el flexómetro. También cambia la distancia si se mueve el parlante hacia un micrófono fijo, siempre que ambos estén quietos durante la calibración. |
| **Alejamiento** sobre la misma línea | La curva debería subir y los puntos desplazarse en el sentido opuesto. Repetir con marcas medidas para comparar los métodos. |
| **Alcance** | Repite tomas quietas en 2, 4, 6, 8, 10 y 12 m, o en las marcas que permita la sala, y anota cuántos chirps se detectan frente a los programados. Reporta la última marca repetible y contrasta con los errores de distancia; detectar no garantiza medir bien. |
| **Ruido sin emisión** | La onda sí cambia, pero debería haber pocas o ninguna detección. Registrar falsas detecciones antes de ajustar el umbral. |
| **Captura con pérdidas o calibración insuficiente** | Revisar puerto, tramas, volumen y quietud inicial. No interpretar una gráfica de posición de esa toma como un resultado válido. |

Con Bluetooth un retraso **constante** se cancela al restar tiempos; el retraso variable, las interrupciones y la deriva de reloj pueden parecer movimiento. Probar primero al menos una toma quieta y, si hay saltos, comparar con una salida cableada. La similitud entre los dos métodos no reemplaza la comparación con el flexómetro.

Para ejecutar las pruebas sin hardware, usa `py -m unittest discover -v`. El ejemplo de `tests/fixtures/` es sintético y no representa el alcance real.

## Librerías

| Documentación oficial | Uso |
| --- | --- |
| [Arduino-ESP32](https://docs.espressif.com/projects/arduino-esp32/en/latest/) y [ADC continuo](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/adc/adc_continuous.html) | Firmware y adquisición ADC con DMA. |
| [NumPy](https://numpy.org/doc/stable/) | Lectura binaria, arreglos y operaciones numéricas. |
| [SciPy](https://docs.scipy.org/doc/scipy/) | Correlación, detección de picos, spline y búsqueda de raíces. |
| [pySerial](https://pyserial.readthedocs.io/en/latest/) | Comunicación por USB serie con el receptor. |
| [python-sounddevice](https://python-sounddevice.readthedocs.io/en/latest/) | Reproducción de los chirps por la salida del sistema. |
| [Matplotlib](https://matplotlib.org/stable/) | Visualización de la onda y la distancia estimada. |
| [Tkinter](https://docs.python.org/3/library/tkinter.html) | Ventana, controles y tabla de resultados. |

## Estructura del repositorio

```text
GPS_Acustico/
├── README.md
├── interfaz_gps.py        # Inicia la aplicación
├── requirements.txt      # Dependencias de Python
├── Arduino/              # Sketch del ESP32-S3
├── gps_acustico/
│   ├── ui.py              # Ventana, controles y tabla
│   ├── graficas.py        # Gráficas, colores y puntos
│   ├── captura.py         # Puerto serie y reproducción de la señal
│   ├── emision.py         # Construcción del chirp y el WAV
│   ├── analisis.py        # Detección, calibración y distancia
│   ├── metodos.py         # Lagrange, spline cúbico y Brent
│   └── config.py          # Parámetros compartidos
├── docs/                 # Foto, esquema, gráficas y teoría
└── tests/                # Pruebas con datos sintéticos, no mediciones
```
