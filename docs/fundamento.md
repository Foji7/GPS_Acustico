# Fundamento matemático · Un parlante

[Volver al README](../README.md)

## 1. Detectar el chirp en la grabación

El emisor produce un pulso de frecuencia creciente, de 2 a 5 kHz, durante 0,12 s. El mismo patrón se usa como referencia para buscarlo en el audio crudo. Las cuentas ADC representan la salida eléctrica del MAX9814 después de su ganancia analógica; la amplitud no se usa como fórmula de distancia.

La correlación normalizada compara una ventana de la señal centrada $y$ y un patrón centrado $q$ de longitud $M$:

$$
C[k]=\frac{\left|\sum_{i=0}^{M-1}y[k+i]q[i]\right|}
{\sqrt{\sum_{i=0}^{M-1}y[k+i]^2\,\sum_{i=0}^{M-1}q[i]^2}}.
$$

La normalización reduce la dependencia del volumen. Se buscan máximos compatibles con el umbral y el ritmo de emisión. Aun así, un eco o un sonido parecido puede alterar una detección. Que el programa resalte un tramo significa que encontró allí un candidato, no que el ruido externo haya sido eliminado del archivo.

## 2. Refinar el instante de llegada con dos métodos

**Lagrange cuadrático.** Se interpola una parábola por los valores de correlación $C[k-1]$, $C[k]$ y $C[k+1]$. El vértice corrige la posición del pico:

$$
\delta=\frac{C[k-1]-C[k+1]}{2(C[k-1]-2C[k]+C[k+1])},\qquad
n_{\mathrm{L}}=k+\delta.
$$

**Spline cúbico + Brent.** Se ajusta una spline $S$ en cinco valores alrededor del pico. La estimación $n_{\mathrm{S}}$ se obtiene resolviendo $S'(n_{\mathrm{S}})=0$ con Brent en el intervalo local y comprobando $S''(n_{\mathrm{S}})<0$. Si el vecindario no permite un refinamiento confiable, se conserva el máximo discreto.

Ambos métodos obtienen un índice con fracción de muestra. El refinamiento busca un mejor máximo **dentro de la misma grabación**. No agrega muestras físicas ni corrige pérdidas, ecos o problemas de sincronización.

## 3. Calibrar antes de medir el desplazamiento

El receptor y la salida de audio no comparten un reloj calibrado. Durante la toma, el parlante y el micrófono permanecen quietos al inicio y separados por una distancia conocida $d_0$. En esa parte, la propagación tarda aproximadamente lo mismo en cada emisión, así que el número de muestras entre llegadas refleja el intervalo entre pulsos.

Los chirps se programan cada $P=0{,}60$ s. Se ajusta una recta $n_j\approx a+bj$ a los índices de las llegadas iniciales, usando su número de emisión $j$. Así, $f_s^{\mathrm{ef}}\approx b/P$. Es una calibración local del reloj de captura respecto al ritmo del emisor, no una medición independiente de ninguno de los dos relojes. Se requieren al menos cuatro detecciones en la fase inmóvil. Si los tiempos no son compatibles con una secuencia estable, hay que repetir la toma.

## 4. Obtener distancia relativa a una referencia

Sea $D$ el retraso constante desconocido (desfase entre relojes y latencia fija de reproducción). El tiempo de llegada de la emisión $k$, con distancia $d_k$, cumple aproximadamente:

$$
t_k = D + kP + \frac{d_k}{c}.
$$

Al restar el tiempo de la primera llegada, $D$ se cancela. Con $t_k-t_0\approx(n_k-n_0)/f_s^{\mathrm{ef}}$ se obtiene:

$$
t_k-t_0-kP\approx\frac{d_k-d_0}{c},\qquad
d_k\approx d_0+c\left(\frac{n_k-n_0}{f_s^{\mathrm{ef}}}-kP\right).
$$

Aplicamos la ecuación una vez con índices de Lagrange y otra con los de spline. Para aire a temperatura $T$ en °C, usamos $c\approx331{,}3+0{,}606T$ m/s. Por ejemplo, si el tiempo corregido se reduce 2,0 ms a 20 °C, la distancia baja aproximadamente 0,69 m. Partiendo de 2,00 m, la estimación sería de 1,31 m. Es un ejemplo teórico, no un resultado de laboratorio.

Si la latencia cambia durante la toma, deja de cancelarse. Un cambio espurio de 1 ms equivale a unos 34 cm en el modelo de un parlante. El tiempo nominal de una muestra a 32 kHz, 31,25 µs, representa unos 10,7 mm de propagación unidireccional a 20 °C. Ninguno de estos números es una garantía de precisión.

## 5. Comparar con una medición física

Mantener el parlante en una posición conocida para pruebas de desplazamiento del receptor. Anotar con flexómetro la distancia de partida y los puntos de control; repetir cada recorrido y registrar detecciones omitidas y falsas. Comprobar la continuidad de la captura antes de comparar los resultados. Comparar cada método contra la referencia medida, además de comparar los métodos entre sí.

La recta del panel muestra distancia a la fuente en la dirección acordada para la toma. Una fuente aislada no permite distinguir direcciones angulares ni estimar la distancia inicial a partir de la grabación sin referencia o sincronización.

**Referencias de implementación:** [Correlación por convolución FFT](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.fftconvolve.html) · [Spline cúbico](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.CubicSpline.html) · [Brent](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html).
