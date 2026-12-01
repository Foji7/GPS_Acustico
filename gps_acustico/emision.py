"""Referencia de correlación y generación interna del audio mono."""
from pathlib import Path
import json
import wave

import numpy as np

from .config import CHIRP_DUR_S, F_FIN, F_INICIO, FS_WAV, PERIODO_S


def sonido_chirp(fs: int) -> np.ndarray:
    """Referencia chirp lineal conocida. Apodizada, sin silencio lateral."""
    n = int(round(CHIRP_DUR_S * fs))
    t = np.arange(n, dtype=np.float64) / fs
    fase = 2 * np.pi * (F_INICIO * t + 0.5 * (F_FIN - F_INICIO) / CHIRP_DUR_S * t*t)
    rampa = max(2, int(fs * 0.008))
    ventana = np.ones(n)
    borde = 0.5 - 0.5*np.cos(np.linspace(0, np.pi, rampa))
    ventana[:rampa] = borde
    ventana[-rampa:] = borde[::-1]
    return (np.sin(fase) * ventana).astype(np.float64)


def generar_wav(ruta: Path, duracion: float = 20.0) -> tuple[Path, int]:
    """Emisiones chirp en MONO (un solo parlante), intervalo de 0.6 s."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    n_total = int(round(duracion * FS_WAV))
    y = np.zeros(n_total, dtype=np.float64)
    pulso = sonido_chirp(FS_WAV) * 0.55
    emisiones = 0
    # Un segundo de silencio al inicio del WAV.
    for instante in np.arange(1.0, duracion - CHIRP_DUR_S - 0.1, PERIODO_S):
        pos = int(round(float(instante) * FS_WAV))
        y[pos:pos+len(pulso)] += pulso
        emisiones += 1
    audio = np.round(np.clip(y, -1, 1)*32767).astype('<i2')
    with wave.open(str(ruta), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(FS_WAV)
        wf.writeframes(audio.tobytes())
    ruta.with_suffix('.json').write_text(json.dumps({
        'tipo':'audio_emisor_1_parlante', 'fs_wav_hz': FS_WAV,
        'chirp_inicio_hz': F_INICIO, 'chirp_fin_hz': F_FIN,
        'chirp_duracion_s': CHIRP_DUR_S, 'periodo_emision_s': PERIODO_S,
        'primera_emision_relativa_al_wav_s':1.0,
        'numero_emisiones': emisiones,
        'nota':'Usar un único parlante. El retardo Bluetooth variable puede afectar las distancias.'
    },indent=2,ensure_ascii=False),encoding='utf-8')
    return ruta, emisiones


