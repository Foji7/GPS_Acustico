"""Refinamiento submuestra: Lagrange y spline cúbico con Brent."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq


def refinar_lagrange(c: np.ndarray, k: int) -> float:
    """Interpolacion cuadratica Lagrange: vertice de los tres puntos locales."""
    if not 1 <= k < len(c)-1:
        return float(k)
    a,b,d = float(c[k-1]),float(c[k]),float(c[k+1])
    denominador = a - 2*b + d
    if abs(denominador) < 1e-12:
        return float(k)
    delta = 0.5*(a-d)/denominador
    return float(k + np.clip(delta,-0.5,0.5))


def refinar_spline_raiz(c: np.ndarray, k: int) -> float:
    """Spline cubico local; busca la raiz de la derivada con Brent."""
    if k < 2 or k+2 >= len(c):
        return float(k)
    xx = np.arange(k-2, k+3, dtype=np.float64)
    spline = CubicSpline(xx, np.asarray(c[k-2:k+3],dtype=np.float64))
    df = spline.derivative()
    izq,dcha = k-0.5,k+0.5
    if df(izq)*df(dcha) >= 0:
        return float(k)
    raiz = float(brentq(df,izq,dcha,xtol=1e-10))
    if float(spline.derivative(2)(raiz)) < 0:
        return raiz
    return float(k)


