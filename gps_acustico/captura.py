"""Captura GPA1 por USB y emite un WAV mono por la salida predeterminada."""
from datetime import datetime
import json
from pathlib import Path
import struct
import time
import wave

import numpy as np

from .config import BAUDIOS, FS_ADC_NOMINAL, FS_WAV, MAGIA
from .emision import generar_wav


def leer_exacto(serie, n):
    datos = bytearray()
    while len(datos) < n:
        parte = serie.read(n - len(datos))
        if not parte:
            raise TimeoutError('Se interrumpió la lectura USB del ESP32-S3.')
        datos.extend(parte)
    return bytes(datos)


def leer_trama(serie):
    ventana = bytearray()
    limite = time.monotonic() + 3
    while ventana != MAGIA:
        if time.monotonic() >= limite:
            raise TimeoutError('No llega una trama GPA1 válida. Revisa firmware y puerto.')
        parte = serie.read(1)
        if not parte:
            raise TimeoutError('No llegan tramas GPA1. Revisa firmware, puerto y cable USB.')
        ventana = (ventana + parte)[-4:]
    numero, overflow, n = struct.unpack('<III', leer_exacto(serie, 12))
    if not 1 <= n <= 256:
        raise ValueError(f'Encabezado GPA1 dañado: {n} muestras.')
    return numero, overflow, n, leer_exacto(serie, n * 2)


def grabar(puerto, duracion, carpeta, reportar):
    import serial
    import sounddevice as sd

    salida = sd.query_devices(kind='output')
    sd.check_output_settings(channels=1, dtype='int16', samplerate=FS_WAV)
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    base = carpeta / datetime.now().strftime('grabacion_%Y%m%d_%H%M%S_%f')
    ruta_raw = base.with_suffix('.raw')
    # Guarda la señal exacta de esta prueba y reserva un segundo de captura al final.
    audio, emisiones = generar_wav(base.with_name(base.name + '_emision').with_suffix('.wav'),
                                   duracion - 1)
    with wave.open(str(audio), 'rb') as wav:
        fs = wav.getframerate()
        muestras_wav = np.frombuffer(wav.readframes(wav.getnframes()), dtype='<i2').copy()
    muestras = perdidas = overflow = 0
    previa = None
    error = ''
    try:
        reportar('Abriendo el puerto del ESP32-S3…')
        with serial.Serial(puerto, BAUDIOS, timeout=1.5, write_timeout=2) as serie:
            time.sleep(1.2)
            serie.reset_input_buffer()
            serie.write(b'START\n')
            serie.flush()
            try:
                trama = leer_trama(serie)
                inicio = time.monotonic()
                sd.play(muestras_wav, samplerate=fs, blocking=False)
                reportar(f'Grabando · salida: {salida["name"]} · mantén el receptor quieto al inicio.')
                siguiente_aviso = 0.0
                with ruta_raw.open('wb') as archivo:
                    while True:
                        num, ov, n, contenido = trama
                        if previa is None:
                            perdidas += num
                        else:
                            salto = (num - previa) & 0xffffffff
                            if salto == 0 or salto > 0x7fffffff:
                                raise ValueError('Secuencia de tramas inválida.')
                            perdidas += salto - 1
                        previa = num
                        overflow = max(ov, overflow)
                        archivo.write(contenido)
                        muestras += n
                        transcurrido = time.monotonic() - inicio
                        if transcurrido >= siguiente_aviso:
                            reportar(f'Grabando… {transcurrido:.0f}/{duracion:g} s · {muestras:,} muestras')
                            siguiente_aviso += 1
                        if transcurrido >= duracion:
                            break
                        trama = leer_trama(serie)
            finally:
                try:
                    serie.write(b'STOP\n')
                    serie.flush()
                except serial.SerialException:
                    pass
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    finally:
        sd.stop()
    meta = {
        'tipo': 'grabacion_cruda_ESP32S3_MAX9814',
        'archivo': ruta_raw.name,
        'fs_nominal_hz': FS_ADC_NOMINAL, 'fs_real_hz': None,
        'adc_bits_utiles': 12, 'archivo_tipo': 'uint16 little-endian sin procesar',
        'entrada_analogica': 'GPIO4 ADC1_CH3',
        'muestras_recibidas': muestras, 'duracion_nominal_s': muestras / FS_ADC_NOMINAL,
        'tramas_perdidas': perdidas, 'desbordamientos_adc': overflow,
        'temporizacion_valida_sin_perdidas': bool(muestras and not (perdidas or overflow or error)),
        'error_captura': error,
        'audio_emisor': audio.name, 'numero_emisiones_programadas': emisiones,
        'salida_audio': salida['name'],
    }
    base.with_suffix('.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False),
                                         encoding='utf-8')
    return base, meta
