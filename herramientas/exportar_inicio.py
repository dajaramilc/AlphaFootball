# -*- coding: utf-8 -*-
"""
Exporta la pantalla de inicio (index.html de la maqueta «Noche de estadio») a los archivos que lee el juego.

    python herramientas/exportar_inicio.py RUTA/inicio/index.html [--solo 0,3] [--calidad 50]

Deja en alpha_football/assets/inicio:
    clip_00.zip … clip_11.zip   los cuadros WebP de cada jugada (0000.webp, 0001.webp…), sin fondo: el estadio que
                                les toca sale de estadio.zip. La carrera, donde corre la cámara, lo lleva dentro
    estadio.zip                 el estadio en cada posición de la cámara, que se mece despacio
    datos.json                  fps, x donde va el cuadro, el vaivén de la cámara y, por clip: archivo, jugada, color
                                del corte, dura, cuadros, si lleva el estadio dentro (completo) y si da vueltas (ciclo)
    logo_tinta.png              el logo a tamaño completo, como termina la intro
    logo_blanco.png, logo_menu.png   el mismo en blanco: completo y ya reducido a su sitio en el menú

De cada cuadro se guarda solo lo que deja ver el panel del menú. La página se abre en el Chrome del sistema sin
ventana, desde un servidor local. Necesita Chrome y Pillow (el juego no).
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / 'alpha_football' / 'assets'
DESTINO = ASSETS / 'inicio'
ESPERA = 1800
X = 470                    # el panel tapa todo lo que queda a la izquierda
COLA = 0.45                # lo que el jugador que sale se sigue moviendo durante el corte
VAIVEN, PASO = 26, 0.5     # la cámara se mece 26 px a cada lado: el estadio se guarda cada medio píxel
TINTA = (9, 9, 9, 255)
CICLOS = {'0': 2.3}        # las dominadas se repiten cada 2,3 s: se guarda una vuelta y el juego la repite
COMPLETOS = ('1',)         # en la carrera la cámara corre: esos cuadros llevan el estadio dentro
MARCA = "entrar(); if(location.hash"      # última línea de la página: ahí se cuela el guion, con todo a la vista

FUENTES = """<style>
@font-face{font-family:Teko;font-weight:700;src:url(/fuentes/Teko-Bold.ttf)}
@font-face{font-family:"Archivo Narrow";font-weight:700;src:url(/fuentes/ArchivoNarrow-Bold.ttf)}
</style>"""

GUION = """
(async () => {
  const q = new URLSearchParams(location.search), fps = +q.get('fps'), X = +q.get('x'), cola = +q.get('cola'), vaiven = +q.get('vaiven'), paso = +q.get('paso'), ciclos = JSON.parse(q.get('ciclos')),
        mandar = (ruta, cuerpo) => fetch('/' + ruta, {method: 'POST', body: cuerpo});
  try {
    await document.fonts.load('700 116px Teko');
    const h = document.createElement('canvas'), hx = h.getContext('2d'), png = () => new Promise(r => h.toBlob(r, 'image/png'));
    const lienzo2 = (w, a) => { h.width = w; h.height = a; c = hx; c.lineJoin = 'round'; c.lineCap = 'round'; };
    const cuadro = async (nombre, pinta) => {
      lienzo2(W - X, H); c.save(); c.translate(-X, 0); pinta();
      c.globalCompositeOperation = 'destination-out';           // fuera lo que tapa el panel
      pol([[0, 0], [638, 0], [468, 720], [0, 720]], tinta); c.restore();
      await mandar(nombre, await png());
    };
    const jugador = (i, t) => { const j = JUG[i]; vestir(j, () => j.dib(t + (j.desde ?? 0), j)); };
    for (const i of q.get('clips').split(',').map(Number)) {
      const j = JUG[i], total = i in ciclos ? Math.round(ciclos[i] * fps) : Math.ceil((j.dura + cola) * fps) + 1;
      for (let n = 0; n < total; n++) await cuadro(`cuadro?i=${i}&n=${n}`, () => (j.cam ? escena : jugador)(i, n / fps));
      await mandar(`clip?i=${i}`, JSON.stringify({jugada: j.jugada, color: j.color.length === 4 ? j.color.replace(/[^#]/g, '$&$&') : j.color, dura: j.dura, cuadros: total, completo: !!j.cam, ciclo: i in ciclos}));
    }
    {
      for (let n = 0; n <= 2 * vaiven / paso; n++)
        await cuadro(`fondo?n=${n}`, () => estadio([640 - vaiven + n * paso, 350, 1, -1.5], true));
      // Esquina del logo en (20, 20)
      for (const [f, s, col] of [['logo_tinta.png', 1, tinta], ['logo_blanco.png', 1, '#fff'], ['logo_menu.png', .44, '#fff']]) {
        lienzo2(Math.ceil(960 * s) + 40, Math.ceil(260 * s) + 40); marca(20, 20, s, col); await mandar(`fijo?f=${f}`, await png());
      }
    }
    await mandar('fin', '');
  } catch (e) { await mandar('error', String(e && e.stack || e)); }
})();
"""


class Trabajo:
    def __init__(self, calidad: int):
        self.calidad, self.cuadros, self.fondos, self.clips, self.fijos, self.error = calidad, {}, {}, {}, {}, ''
        self.listo = threading.Event()

    def webp(self, png: bytes, fondo: str = '') -> bytes:
        salida = io.BytesIO()
        imagen = Image.open(io.BytesIO(png)).convert('RGBA')
        if fondo:
            liso = Image.new('RGBA', imagen.size, TINTA)
            liso.alpha_composite(imagen)
            imagen = liso.convert('RGB')
            imagen.save(salida, 'WEBP', quality=50 if fondo == 'fijo' else self.calidad, method=6)
        else:
            # pocos niveles de transparencia: el borde blanco del dibujo queda igual y el archivo pesa un tercio menos
            imagen.save(salida, 'WEBP', quality=self.calidad, alpha_quality=10, method=4)
        return salida.getvalue()


def _servidor(pagina: Path, t: Trabajo) -> ThreadingHTTPServer:
    html = pagina.read_text(encoding='utf-8')
    if MARCA not in html:
        raise SystemExit('La página no es la maqueta esperada: falta la línea de arranque')
    html = html[:html.index(MARCA)] + GUION + '}\n</script></body></html>'
    html = html.replace('</head>', FUENTES + '</head>', 1)
    html = '\n'.join(linea for linea in html.split('\n') if 'fonts.googleapis.com' not in linea)

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            pass

        def _responder(self, datos: bytes, tipo: str = 'application/octet-stream', codigo: int = 200):
            self.send_response(codigo)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def do_GET(self):
            ruta = urlparse(self.path).path
            if ruta == '/':
                return self._responder(html.encode('utf-8'), 'text/html; charset=utf-8')
            base = ASSETS if ruta.startswith('/fuentes/') else pagina.parent
            archivo = (base / ruta.lstrip('/')).resolve()
            if archivo.is_file() and archivo.is_relative_to(base):
                tipo = 'text/javascript; charset=utf-8' if archivo.suffix == '.js' else 'application/octet-stream'
                return self._responder(archivo.read_bytes(), tipo)
            self._responder(b'', codigo=404)

        def do_POST(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            cuerpo = self.rfile.read(int(self.headers['Content-Length']))
            if url.path == '/cuadro':
                t.cuadros[int(q['i']), int(q['n'])] = codificador.submit(t.webp, cuerpo, 'dentro' if q['i'] in COMPLETOS else '')
            elif url.path == '/fondo':
                t.fondos[int(q['n'])] = codificador.submit(t.webp, cuerpo, 'fijo')
            elif url.path == '/clip':
                t.clips[int(q['i'])] = json.loads(cuerpo)
            elif url.path == '/fijo':
                t.fijos[q['f']] = cuerpo
            else:
                t.error = cuerpo.decode('utf-8', 'replace') if url.path == '/error' else ''
                t.listo.set()
            self._responder(b'ok')
    return ThreadingHTTPServer(('127.0.0.1', 0), Manejador)


codificador = ThreadPoolExecutor(4)


def _abrir_chrome(url: str, t: Trabajo) -> None:
    chrome = next((r for r in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser')) if r), None)
    if not chrome:
        raise SystemExit('No encuentro Chrome')
    with tempfile.TemporaryDirectory(prefix='ini_', ignore_cleanup_errors=True) as perfil:
        proceso = subprocess.Popen([chrome, '--headless=new', '--disable-gpu', '--no-first-run', '--mute-audio',
                                    '--force-color-profile=srgb', f'--user-data-dir={perfil}', url],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            limite = time.monotonic() + ESPERA
            while not (a_tiempo := t.listo.wait(2)) and time.monotonic() < limite:
                if proceso.poll() is not None:
                    raise RuntimeError('Chrome se cerró solo (¿carpeta temporal con ruta muy larga?)')
        finally:
            proceso.terminate()
            proceso.wait(20)
    if t.error or not a_tiempo:
        raise RuntimeError(t.error or 'no terminó a tiempo')


def _comprimir(ruta: Path, imagenes: list) -> None:
    with zipfile.ZipFile(ruta, 'w', zipfile.ZIP_STORED) as z:
        for n, imagen in enumerate(imagenes):
            z.writestr(f'{n:04d}.webp', imagen)


def main() -> None:
    p = argparse.ArgumentParser(description='Exporta la pantalla de inicio a cuadros')
    p.add_argument('pagina', type=Path)
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--calidad', type=int, default=18)
    p.add_argument('--solo', default='', help='clips a rehacer, por número: 0,3 (sin esto, todos)')
    p.add_argument('--destino', type=Path, default=DESTINO)
    a = p.parse_args()
    clips = [int(x) for x in a.solo.split(',')] if a.solo else list(range(12))
    a.destino.mkdir(parents=True, exist_ok=True)
    t, inicio = Trabajo(a.calidad), time.monotonic()
    servidor = _servidor(a.pagina.resolve(), t)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    _abrir_chrome(f"http://127.0.0.1:{servidor.server_port}/?clips={','.join(map(str, clips))}&fps={a.fps}&x={X}"
                  f"&cola={COLA}&vaiven={VAIVEN}&paso={PASO}&ciclos={quote(json.dumps(CICLOS))}", t)
    servidor.shutdown()

    ruta_datos = a.destino / 'datos.json'
    viejos = json.loads(ruta_datos.read_text(encoding='utf-8'))['clips'] if a.solo and ruta_datos.exists() else []
    datos = {c['archivo']: c for c in viejos}
    for i, clip in t.clips.items():
        clip = {'archivo': f'clip_{i:02d}.zip', **clip}
        _comprimir(a.destino / clip['archivo'], [t.cuadros[i, n].result() for n in range(clip['cuadros'])])
        datos[clip['archivo']] = clip
    for nombre, png in t.fijos.items():
        (a.destino / nombre).write_bytes(png)
    _comprimir(a.destino / 'estadio.zip', [t.fondos[n].result() for n in range(len(t.fondos))])
    ruta_datos.write_text(json.dumps({'fps': a.fps, 'x': X, 'vaiven': VAIVEN, 'paso': PASO, 'clips': [datos[k] for k in sorted(datos)]},
                                     ensure_ascii=False, indent=1), encoding='utf-8')
    print(f"{len(t.cuadros)} cuadros en {time.monotonic() - inicio:.0f} s; "
          f"la carpeta pesa {sum(r.stat().st_size for r in a.destino.iterdir()) / 1e6:.1f} MB")


if __name__ == '__main__':
    main()
