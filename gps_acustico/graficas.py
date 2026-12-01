"""Onda completa, distancia contra tiempo y puntos sobre una escala 1D."""
from dataclasses import dataclass
import math

from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
import numpy as np

from .config import CHIRP_DUR_S

COLORES = {'Se aleja': '#A2E6A0', 'Se acerca': '#8ADDFA',
           'Sin cambio apreciable': '#CED7E1', 'Inicio': '#CED7E1'}
TOL_MOVIMIENTO_M = 0.02


@dataclass(frozen=True)
class Punto:
    id: str
    deteccion: object
    movimiento: str

    @property
    def distancia(self):
        return self.deteccion.distancia_lagrange

    def fila(self):
        d = self.deteccion
        return (self.id, f'{d.tiempo_s:.3f}', f'{self.distancia:.6f}',
                f'{d.distancia_spline:.6f}', self.movimiento, f'{d.score:.3f}')


def construir_puntos(detecciones):
    puntos = []
    anterior = None
    for d in detecciones:
        if (d.estado != 'Estimada (relativa)' or not math.isfinite(d.distancia_lagrange)
                or not math.isfinite(d.distancia_spline)):
            continue
        delta = d.distancia_lagrange - anterior if anterior is not None else 0
        estado = ('Inicio' if anterior is None else 'Se aleja' if delta > TOL_MOVIMIENTO_M
                  else 'Se acerca' if delta < -TOL_MOVIMIENTO_M else 'Sin cambio apreciable')
        puntos.append(Punto(f'Pt{len(puntos) + 1}', d, estado))
        anterior = d.distancia_lagrange
    return puntos


def envolvente(y, fs, max_puntos=8500):
    if len(y) <= max_puntos:
        return np.arange(len(y)) / fs, y
    ancho = math.ceil(len(y) / (max_puntos // 2))
    n = len(y) // ancho
    bloques = y[:n * ancho].reshape(n, ancho)
    indices = np.column_stack((bloques.argmin(axis=1), bloques.argmax(axis=1)))
    indices.sort(axis=1)
    indices = (indices + np.arange(n)[:, None] * ancho).ravel()
    if len(y) % ancho:
        resto = y[n * ancho:]
        indices = np.r_[indices, n * ancho + np.sort([resto.argmin(), resto.argmax()])]
    return indices / fs, y[indices]


class Graficas:
    def __init__(self, figura):
        self.fig = figura
        rejilla = figura.add_gridspec(3, 1, height_ratios=[1.4, 1.1, 1.45],
                                     top=.95, bottom=.09, left=.09, right=.97, hspace=.76)
        self.audio = figura.add_subplot(rejilla[0])
        self.tiempo = figura.add_subplot(rejilla[1])
        self.recta = figura.add_subplot(rejilla[2])
        self.dispersion = self.cursor = self.resalte = self.rotulo = None
        self.xy = []

    def dibujar(self, raw, meta, detecciones, puntos, analizada):
        for ax in (self.audio, self.tiempo, self.recta):
            ax.clear()
            ax.grid(axis='both' if ax != self.recta else 'x', color='#e1e8ef', lw=.75)
            ax.set_axisbelow(True)
            ax.spines[['top','right']].set_visible(False)
            ax.tick_params(labelsize=8)
        prefijo = 'Simulación · ' if meta.get('simulado') else ''
        self.audio.set(title=prefijo + 'Señal completa y chirps detectados',
                       ylabel='ADC crudo', xlabel='Tiempo nominal (s)')
        self.tiempo.set(title='Distancia estimada en el tiempo',
                        xlabel='Tiempo nominal (s)', ylabel='Distancia (m)')
        self.recta.set(title='Puntos de la trayectoria 1D',
                       xlabel='Distancia al parlante (m)', yticks=[])
        for ax in (self.audio, self.tiempo, self.recta):
            ax.title.set_fontsize(10)
            ax.xaxis.label.set_fontsize(9)
            ax.yaxis.label.set_fontsize(9)
        self.dispersion = self.cursor = self.resalte = self.rotulo = None
        self.xy = []
        if raw is not None and len(raw):
            fs = float(meta.get('fs_nominal_hz', 32000))
            duracion = len(raw) / fs
            x, y = envolvente(raw, fs)
            self.audio.plot(x, y, color='#597D9B', lw=.65, label='Grabación completa')
            segmentos = []
            for d in detecciones:
                ini = d.indice
                fin = min(len(raw), ini + int(CHIRP_DUR_S * fs))
                if fin > ini:
                    t, valores = envolvente(raw[ini:fin], fs, 220)
                    segmentos.append(np.column_stack((ini / fs + t, valores)))
            if segmentos:
                self.audio.add_collection(LineCollection(segmentos, colors='#DD5246',
                                          linewidths=.95, label='Chirps detectados'))
            self.audio.set_xlim(0, duracion)
            self.audio.legend(loc='upper right', fontsize=8, ncol=2)
            self.tiempo.set_xlim(0, duracion)
        if not puntos:
            aviso = ('No hay distancias válidas para esta captura.' if analizada else
                     'Graba o abre una captura para empezar.' if raw is None else
                     'Pulsa Analizar y ubicar.')
            self.tiempo.text(.5, .5, aviso, transform=self.tiempo.transAxes,
                             ha='center', va='center', fontsize=9, color='#476077')
        else:
            t, lag, spl = [], [], []
            anterior = None
            for p in puntos:
                d = p.deteccion
                # No dibujar una recta sobre chirps perdidos o posiciones descartadas.
                if anterior is not None and d.numero_emision - anterior > 1:
                    t.append(np.nan); lag.append(np.nan); spl.append(np.nan)
                t.append(d.tiempo_s); lag.append(p.distancia); spl.append(d.distancia_spline)
                anterior = d.numero_emision
            self.tiempo.plot(t, lag, color='#266A9C', marker='o', ms=3, lw=1.3, label='Lagrange')
            self.tiempo.plot(t, spl, color='#BF682D', marker='.', ms=3, lw=.9, label='Spline + Brent')
            self.tiempo.legend(loc='best', fontsize=8, ncol=2)
            self.cursor = self.tiempo.axvline(0, color='#144665', lw=1.0, ls='--', visible=False)
        self._dibujar_recta(puntos)

    def _dibujar_recta(self, puntos):
        limite = max((p.distancia for p in puntos), default=1.0)
        limite = max(1.0, limite * 1.10)
        self.recta.set_xlim(-.035 * limite, limite)
        self.recta.axhline(0, color='#9AABBA', lw=1.25)
        self.recta.scatter([0], [0], marker='s', s=52, color='#294B68', zorder=3)
        self.recta.set_ylim(-5.0, 5.7)
        if not puntos:
            self.recta.legend(handles=[Line2D([], [], marker='s', ls='', color='#294B68',
                                               label='Parlante (0 m)')], loc='upper left', fontsize=8)
            return
        carriles = {n: [] for n in (0, 1, -1, 2, -2, 3, -3, 4, -4)}
        separacion = .057 * limite
        for p in puntos:
            x = p.distancia
            libre = next((k for k, xs in carriles.items()
                          if all(abs(x - otro) >= separacion for otro in xs)), None)
            if libre is not None:
                carriles[libre].append(x)
            self.xy.append((x, libre if libre is not None else 0, libre is not None))
        x, y, _ = zip(*self.xy)
        for a, b, rotular in self.xy:
            if b:
                self.recta.vlines(a, min(0,b), max(0,b), color='#c7d5e0', lw=.6, zorder=2)
        self.dispersion = self.recta.scatter(x, y, c=[COLORES[p.movimiento] for p in puntos],
                             s=31, edgecolors='#375668', linewidths=.65, zorder=4, picker=5)
        for (a,b,visible), p in zip(self.xy,puntos):
            if visible:
                self.recta.annotate(p.id, (a,b), xytext=(0,4), textcoords='offset points',
                                    ha='center', va='bottom', fontsize=7, color='#16374d')
        leyenda = [('Parlante (0 m)', '#294B68', 's'), ('Se aleja', COLORES['Se aleja'], 'o'),
                    ('Se acerca', COLORES['Se acerca'], 'o'),
                    ('Inicio / sin cambio', COLORES['Inicio'], 'o')]
        indicadores = [Line2D([], [], marker=m, ls='', markerfacecolor=c,
                               markeredgecolor='#375668', label=l) for l,c,m in leyenda]
        self.recta.legend(handles=indicadores, loc='upper right', fontsize=7, ncol=4)
        self.resalte, = self.recta.plot([], [], 'o', ms=10, mfc='none',
                                        mec='#173B57', mew=1.7, zorder=8)
        self.rotulo = self.recta.annotate('', (0,0), xytext=(0,-7), textcoords='offset points',
                        ha='center', va='top', fontsize=8, color='white', zorder=9,
                        bbox={'fc':'#173B57','ec':'none','pad':2}, visible=False)

    def seleccionar(self, i, punto):
        x, y, _ = self.xy[i]
        self.resalte.set_data([x], [y])
        self.rotulo.xy = x, y
        self.rotulo.set_text(punto.id)
        self.rotulo.set_visible(True)
        self.cursor.set_xdata([punto.deteccion.tiempo_s] * 2)
        self.cursor.set_visible(True)
