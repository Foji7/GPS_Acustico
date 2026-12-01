"""Datos artificiales SOLO para probar interfaz y ecuaciones; no son mediciones."""
import json
from pathlib import Path
import numpy as np
from gps_acustico.config import FS_ADC_NOMINAL, PERIODO_S, CHIRP_DUR_S
from gps_acustico.emision import sonido_chirp


def generar():
    base=Path(__file__).resolve().parent
    ruta=base/'fixtures'/'DEMO_SIMULADA'
    ruta.parent.mkdir(parents=True,exist_ok=True)
    fs=FS_ADC_NOMINAL; dur=20
    rng=np.random.default_rng(7147)
    arr=1550.+rng.normal(0,8,size=fs*dur)
    chirp=sonido_chirp(fs)
    verdad=[]
    for k,t0 in enumerate(np.arange(1.0,dur-CHIRP_DUR_S-.1,PERIODO_S)):
        # primeros 4 segundos de detecciones: distancia estacionaria 2 m.
        # despues se aleja hasta 6m y vuelve.
        if k<=5: distancia=2.0
        elif k<=19:distancia=2+4*(k-5)/14
        else:distancia=6-3.6*(k-19)/11
        distancia=max(.5, distancia)
        llegada=float(t0)+.12+distancia/(331.3+0.606*20)
        i=int(round(llegada*fs))
        n=min(len(chirp),len(arr)-i)
        if n<=0:break
        arr[i:i+n]+=370*chirp[:n]
        # Eco debil distinto de la llegada directa
        eco=i+int(round(.011*fs))
        m=min(len(chirp),len(arr)-eco)
        if m>0:arr[eco:eco+m]+=55*chirp[:m]
        verdad.append([k,round(t0,3),round(distancia,5)])
    arr=np.clip(np.round(arr),0,4095).astype('<u2')
    ruta.with_suffix('.raw').write_bytes(arr.tobytes())
    ruta.with_suffix('.json').write_text(json.dumps({
        'simulado':True,'tipo':'DEMOSTRACION_SINTETICA_NO_EXPERIMENTO',
        'archivo':ruta.name+'.raw', 'fs_nominal_hz':fs,
        'fs_real_hz':fs,'adc_bits_utiles':12,
        'muestras_recibidas':len(arr),'tramas_perdidas':0,
        'desbordamientos_adc':0,'temporizacion_valida_sin_perdidas':True,
        'nota':'Datos generados por un modelo matematico, NO del ESP32.'
    },ensure_ascii=False,indent=2),encoding='utf-8')
    (ruta.parent/'VERDAD_DEMO.csv').write_text('indice_emision,t_emision_s,distancia_verdadera_m\n'+
        '\n'.join(','.join(map(str,row)) for row in verdad),encoding='utf-8')
    return ruta,verdad

if __name__=='__main__':
    print(generar()[0])
