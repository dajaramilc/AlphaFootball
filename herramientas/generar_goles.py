# -*- coding: utf-8 -*-
"""Arma los gritos de gol de la hinchada (alpha_football/assets/sonidos/gol_*.ogg) con grabaciones reales de tribuna.
Cada grito es una mezcla de cortes de esas grabaciones: aquí está la receta. Los créditos y las licencias, en
assets/sonidos/CREDITOS.txt. Hace falta ffmpeg y la carpeta con las grabaciones (<número de freesound>.mp3):
    python herramientas/generar_goles.py <carpeta de las grabaciones> [nombre ...]"""
import array
import subprocess
import sys
import tempfile
from pathlib import Path

HZ = 44100
SALIDA = Path(__file__).resolve().parent.parent / 'alpha_football' / 'assets' / 'sonidos'
SALE = 1.5                      # s que tarda en desvanecerse
PICO = 10 ** (-1.5 / 20)
# las grabaciones
CANTADO, OCASION, OVACION, GOL, CANTOS, UUUH = '189821', '189823', '397434', '196461', '196284', '237684'
# dónde estalla cada una (segundos)
E_CANTADO, E_GOL, E_GOL2 = 23.29, 4.71, 34.99
# cómo suena desde cada sitio (filtros de ffmpeg)
CERCA, GRADA = 'highpass=f=70', 'highpass=f=130,equalizer=f=1800:t=q:w=1:g=3'
BARRIO = 'highpass=f=380,highpass=f=380,equalizer=f=2200:t=q:w=1:g=4'
LEJOS, ESQUINA = 'highpass=f=90,lowpass=f=850,lowpass=f=1400', 'highpass=f=150,lowpass=f=2300'


def corte(fuente, desde, en=0.0, peso=1.0, tono=1.0, filtro=CERCA, dura=None, entra=.004):
    """Un trozo de `fuente` desde el segundo `desde`, que suena en el segundo `en` del grito. `tono`: más agudo (>1) o más grave (<1);
    `dura`: si se corta antes del final; `entra`: segundos en que aparece."""
    return dict(fuente=fuente, desde=desde, en=en, peso=peso, tono=tono, filtro=filtro, dura=dura, entra=entra)


# nombre -> (segundos, fuerza, cortes). El primer corte manda; el estallido va en seco.
GRITOS = {
    'gol_tribuna': (7.0, .15, [corte(GOL, E_GOL), corte(CANTADO, E_CANTADO, peso=.6, tono=.97)]),
    'gol_estallido': (6.5, .15, [corte(CANTADO, E_CANTADO), corte(GOL, E_GOL2, peso=.6, tono=1.04)]),
    'gol_grada_1': (6.0, .14, [corte(OVACION, 1.6, filtro=GRADA), corte(CANTADO, E_CANTADO, peso=.55, tono=1.05, filtro=GRADA)]),
    'gol_grada_2': (6.0, .14, [corte(CANTOS, 20.58, filtro=GRADA), corte(OVACION, 4.0, peso=.6, tono=.95, filtro=GRADA)]),
    'gol_barrio_1': (5.0, .10, [corte(CANTADO, E_CANTADO, tono=1.06, filtro=BARRIO)]),
    'gol_barrio_2': (5.0, .10, [corte(CANTOS, 11.2, filtro=BARRIO, tono=1.04), corte(OVACION, 9.0, peso=.35, tono=1.06, filtro=BARRIO)]),
    'gol_golazo': (7.5, .16, [corte(GOL, E_GOL, en=.75, tono=1.03), corte(OVACION, 2.0, en=.75, peso=.7), corte(UUUH, 11.2, peso=.4, dura=.95, entra=.12)]),
    'gol_ronco': (9.0, .18, [corte(GOL, E_GOL, tono=.95), corte(CANTADO, E_CANTADO, peso=.8, tono=1.02), corte(GOL, E_GOL2, en=3.2, peso=.8, tono=1.0, entra=.8)]),
    'gol_empate': (6.5, .15, [corte(GOL, E_GOL2, tono=.97), corte(CANTOS, 24.5, en=2.2, peso=.7, entra=.6)]),
    'gol_descuento': (5.0, .14, [corte(CANTADO, E_CANTADO, tono=.94, dura=3.0), corte(CANTOS, 37.0, en=1.4, peso=.6, tono=1.03, filtro=GRADA, entra=.4)]),
    'gol_goleada': (8.0, .15, [corte(OVACION, 1.6, tono=.98, dura=4.0), corte(CANTOS, 11.2, en=1.8, peso=.9, entra=.8), corte(GOL, E_GOL + 4, peso=.35)]),
    'gol_penal': (7.0, .15, [corte(CANTADO, E_CANTADO, en=.8, tono=1.03), corte(GOL, E_GOL, en=.8, peso=.7, tono=1.06), corte(UUUH, 14.2, peso=.28, tono=.96, dura=.95, entra=.15)]),
    'gol_cabeza': (5.0, .14, [corte(OVACION, 1.0, tono=1.05), corte(CANTADO, E_CANTADO, peso=.8, tono=1.0, dura=2.2)]),
    'gol_rival_1': (6.0, .10, [corte(GOL, E_GOL, filtro=LEJOS, tono=.97)]),
    'gol_rival_2': (5.5, .10, [corte(CANTADO, E_CANTADO, filtro=LEJOS), corte(OVACION, 5.0, peso=.4, tono=.95, filtro=LEJOS)]),
    'gol_visita_1': (6.5, .12, [corte(CANTADO, E_CANTADO, filtro=ESQUINA, tono=1.02), corte(CANTOS, 11.2, en=1.5, peso=.5, filtro=ESQUINA, entra=.5)]),
    'gol_visita_2': (6.0, .12, [corte(CANTOS, 36.8, filtro=ESQUINA, tono=1.03), corte(GOL, E_GOL, peso=.5, tono=1.06, filtro=ESQUINA)]),
    'gol_contra': (5.0, .13, [corte(OCASION, 23.6, dura=3.0), corte(CANTOS, 24.6, en=1.3, peso=.6, tono=1.05, filtro=GRADA, entra=.5)]),
}


def _ffmpeg(*partes, entra: bytes = b'') -> bytes:
    return subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, partes)], input=entra, stdout=subprocess.PIPE, check=True).stdout


def _muestras(datos: bytes) -> array.array:
    x = array.array('f')
    x.frombytes(datos)
    return x


def fuerte(x) -> float:
    """El promedio (rms) del segundo más ruidoso."""
    paso = HZ // 4
    trozos = [sum(v * v for v in x[i:i + paso]) for i in range(0, len(x) - paso + 1, paso)]
    return (max(sum(trozos[i:i + 4]) for i in range(max(1, len(trozos) - 3))) / HZ) ** .5 or 1.0


def _corte(carpeta: Path, c: dict, total: float) -> array.array:
    dura = min(c['dura'] or 99, total - c['en'])
    filtro = f"asetrate={round(HZ * c['tono'])},aresample={HZ},{c['filtro']},atrim=0:{dura},afade=t=in:d={c['entra']}"
    if c['dura']:                                               # se va por debajo de lo que sigue
        filtro += f",afade=t=out:st={dura * .6}:d={dura * .4}"
    x = _muestras(_ffmpeg('-ss', c['desde'], '-t', dura * c['tono'] + .2, '-i', carpeta / f"{c['fuente']}.mp3", '-af', f'aformat=channel_layouts=mono,aresample={HZ},' + filtro,
                          '-ac', 1, '-f', 'f32le', '-'))
    k = c['peso'] / fuerte(x)
    return array.array('f', (v * k for v in x))


def generar(carpeta: Path, nombre: str, destino: Path) -> None:
    dura, fuerza, cortes = GRITOS[nombre]
    n = int(dura * HZ)
    s = array.array('f', bytes(4 * n))
    for c in cortes:
        i0 = int(c['en'] * HZ)
        for i, v in enumerate(_corte(carpeta, c, dura)[:n - i0], i0):
            s[i] += v
    k = fuerza / fuerte(s)
    tope = PICO * .88                                           # al comprimir a .ogg los picos crecen un poco
    af = f'alimiter=limit={tope}:attack=3:release=60:level=0,afade=t=in:d=0.004,afade=t=out:st={dura - SALE}:d={SALE}'
    _ffmpeg('-f', 'f32le', '-ar', HZ, '-ac', 1, '-i', '-', '-af', af, '-c:a', 'libvorbis', '-q:a', 4, '-map_metadata', -1, destino,
            entra=array.array('f', (v * k for v in s)).tobytes())


if __name__ == '__main__':
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    for nombre in sys.argv[2:] or GRITOS:
        with tempfile.TemporaryDirectory() as t:                # solo reemplaza al de antes si salió bien
            nuevo = Path(t) / f'{nombre}.ogg'
            generar(Path(sys.argv[1]), nombre, nuevo)
            (SALIDA / nuevo.name).write_bytes(nuevo.read_bytes())
        x = _muestras(_ffmpeg('-i', SALIDA / f'{nombre}.ogg', '-f', 'f32le', '-'))
        e = [round(100 * (sum(v * v for v in x[i:i + 11025]) / 11025) ** .5) for i in range(0, len(x) - 11024, 11025)]
        print(f"{nombre}: {len(x) / HZ:.1f} s, pico {max(map(abs, x)):.2f}, fuerza {fuerte(x):.3f}, {e}", flush=True)
