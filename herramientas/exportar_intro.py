# -*- coding: utf-8 -*-
"""
Exporta la intro (index.html con window.cuadro(t, variante)) a los archivos que lee el juego.

    python herramientas/exportar_intro.py RUTA/intro/index.html [--fps 24] [--variantes DEF]

Deja en alpha_football/assets/intro:
    cuadros.zip            (cuadros_DEF.zip si se exportan solo esas) cuadros WebP de 1280x720 y datos.json: {fps, entrada, variantes: {A: [archivo de cada
                           cuadro], …}}. El cierre con el logo es igual en todas y se guarda una sola vez por archivo
    A.ogg … F.ogg          la música y los efectos ya mezclados

Los cuadros van en pocas tintas y sin pérdida: a este peso el trazo queda limpio (con pérdida se ensucia) y el
juego los lee en 2 ms.

La página se abre en el Chrome del sistema sin ventana, desde un servidor local: ella misma dibuja cada
cuadro y se lo manda a este guion, que lo codifica. Necesita Chrome, ffmpeg y Pillow (el juego no).
"""
from __future__ import annotations

import argparse
import hashlib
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
from urllib.parse import parse_qs, urlparse

from PIL import Image

DESTINO = Path(__file__).resolve().parent.parent / 'alpha_football' / 'assets' / 'intro'
# Segundos que se sostiene el primer cuadro mientras la pantalla aclara desde el negro; la música y los
# efectos se corren lo mismo, así los golpes siguen cayendo en su cuadro
ENTRADA = 0.6
SUBIDA_MUSICA = 1.2        # fundido de entrada de la música
VARIANTES = 'ABCDEF'
TINTAS = ((9, 9, 9), (255, 255, 255), (179, 0, 36), (34, 34, 34), (108, 108, 108), (168, 168, 168), (223, 223, 223))
ESPERA = 1800              # segundos como mucho por variante

# Corre dentro de la página. `audio`, `efecto` y MUSICA son los suyos: el sonido sale igual que en el original
GUION = """
<script>
(async () => {
  const q = new URLSearchParams(location.search), v = q.get('v'), fps = +q.get('fps'), entrada = +q.get('entrada'),
        subida = +q.get('subida'), mandar = (ruta, cuerpo) => fetch(`/${ruta}&v=${v}`, {method: 'POST', body: cuerpo});
  try {
    const total = Math.round(DURACION * fps) + 1;
    for (let i = 0; i < total; i++) {
      window.cuadro(i / fps, v);
      const png = await new Promise(r => lienzo.toBlob(r, 'image/png'));
      await mandar(`cuadro?i=${i}`, png);
    }
    const hz = 44100, off = new OfflineAudioContext(2, Math.ceil((entrada + DURACION + 2) * hz), hz);
    const pista = off.createBufferSource(), nivel = off.createGain();
    pista.buffer = await off.decodeAudioData(await (await fetch(MUSICA)).arrayBuffer());
    nivel.gain.setValueAtTime(0, 0); nivel.gain.linearRampToValueAtTime(musica.volume, subida);
    pista.connect(nivel).connect(off.destination); pista.start(entrada);
    // Mientras aclara suena el arranque de la pista al revés: crece hasta el primer golpe y empalma sin salto
    const n = Math.round(entrada * hz), previa = off.createBufferSource();
    previa.buffer = off.createBuffer(pista.buffer.numberOfChannels, n, hz);
    for (let k = 0; k < pista.buffer.numberOfChannels; k++)
      previa.buffer.copyToChannel(pista.buffer.getChannelData(k).slice(0, n).reverse(), k);
    previa.connect(nivel); previa.start(0);
    conSonido = true;
    for (const s of window.SONIDOS[v]) {
      audio = {currentTime: s.t + entrada, sampleRate: hz, destination: off.destination,
               createBuffer: (...a) => off.createBuffer(...a), createBufferSource: () => off.createBufferSource(),
               createBiquadFilter: () => off.createBiquadFilter(), createGain: () => off.createGain(),
               createOscillator: () => off.createOscillator()};
      efecto(s.tipo);
    }
    const mezcla = await off.startRendering(), a = mezcla.getChannelData(0), b = mezcla.getChannelData(1);
    const pcm = new Float32Array(a.length * 2);
    for (let i = 0; i < a.length; i++) { pcm[2 * i] = a[i]; pcm[2 * i + 1] = b[i]; }
    await mandar(`fin?n=${total}`, pcm.buffer);
  } catch (e) { await mandar('error?x=1', String(e && e.stack || e)); }
})();
</script>
"""


class Trabajo:
    """Lo que llega de una variante."""
    def __init__(self):
        self.cuadros, self.pcm, self.error, self.listo = {}, b'', '', threading.Event()


PALETA = Image.new('P', (1, 1))
PALETA.putpalette([c for tinta in TINTAS + TINTAS[-1:] * (256 - len(TINTAS)) for c in tinta])


def _webp(png: bytes) -> bytes:
    salida = io.BytesIO()
    imagen = Image.open(io.BytesIO(png)).convert('RGB').quantize(palette=PALETA, dither=Image.Dither.NONE)
    imagen.convert('RGB').save(salida, 'WEBP', lossless=True, quality=100, method=6)
    return salida.getvalue()


def _servidor(pagina: Path, trabajos: dict, imagenes: dict) -> ThreadingHTTPServer:
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            pass

        def _responder(self, datos: bytes, tipo: str = 'text/plain', codigo: int = 200):
            self.send_response(codigo)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def do_GET(self):
            ruta = urlparse(self.path).path
            if ruta == '/':
                html = pagina.read_text(encoding='utf-8').replace('</html>', '') + GUION
                return self._responder(html.encode('utf-8'), 'text/html; charset=utf-8')
            archivo = (pagina.parent / ruta.lstrip('/')).resolve()
            if archivo.is_file() and archivo.is_relative_to(pagina.parent):
                return self._responder(archivo.read_bytes(), 'application/octet-stream')
            self._responder(b'', codigo=404)

        def do_POST(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            cuerpo = self.rfile.read(int(self.headers['Content-Length']))
            t = trabajos[q['v']]
            if url.path == '/cuadro':
                huella = hashlib.sha1(cuerpo).hexdigest()
                if huella not in imagenes:
                    imagenes[huella] = _webp(cuerpo)
                t.cuadros[int(q['i'])] = huella
            elif url.path == '/fin':
                t.pcm = cuerpo
                t.listo.set()
            else:
                t.error = cuerpo.decode('utf-8', 'replace')
                t.listo.set()
            self._responder(b'ok')
    return ThreadingHTTPServer(('127.0.0.1', 0), Manejador)


def _exportar(v: str, puerto: int, trabajo: Trabajo, chrome: str, fps: int, destino: Path) -> str:
    inicio = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='intro_', ignore_cleanup_errors=True) as perfil:
        url = f'http://127.0.0.1:{puerto}/?v={v}&fps={fps}&entrada={ENTRADA}&subida={SUBIDA_MUSICA}'
        proceso = subprocess.Popen([chrome, '--headless=new', '--disable-gpu', '--no-first-run', '--mute-audio',
                                    '--force-color-profile=srgb', f'--user-data-dir={perfil}', url],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            limite = time.monotonic() + ESPERA
            while not (a_tiempo := trabajo.listo.wait(2)) and time.monotonic() < limite:
                if proceso.poll() is not None:
                    raise RuntimeError(f'variante {v}: Chrome se cerró solo (¿carpeta temporal con ruta muy larga?)')
        finally:
            proceso.terminate()
            proceso.wait(20)
    if trabajo.error or not a_tiempo:
        raise RuntimeError(f"variante {v}: {trabajo.error or 'no terminó a tiempo'}")
    n = len(trabajo.cuadros)
    if sorted(trabajo.cuadros) != list(range(n)):
        raise RuntimeError(f'variante {v}: faltan cuadros')
    # el limitador evita que un golpe sobre la música sature; la cola se apaga sola
    fin = ENTRADA + 11 + 2
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', '-',
                    '-af', f'alimiter=limit=0.95:level=disabled,afade=t=out:st={fin - 1.5}:d=1.5',
                    '-c:a', 'libvorbis', '-q:a', '5', str(destino / f'{v}.ogg')], input=trabajo.pcm, check=True)
    return f'{v}: {n} cuadros, {time.monotonic() - inicio:.0f} s'


def _guardar_cuadros(trabajos: dict, imagenes: dict, fps: int, destino: Path) -> None:
    nombres = {}
    archivo = 'cuadros.zip' if 'A' in trabajos else f"cuadros_{''.join(trabajos)}.zip"
    with zipfile.ZipFile(destino / archivo, 'w', zipfile.ZIP_STORED) as z:
        for v, t in trabajos.items():
            for i in range(len(t.cuadros)):
                if t.cuadros[i] not in nombres:
                    nombres[t.cuadros[i]] = f'{v}{i:03d}.webp'
                    z.writestr(nombres[t.cuadros[i]], imagenes[t.cuadros[i]])
        z.writestr('datos.json', json.dumps({
            'fps': fps, 'entrada': ENTRADA,
            'variantes': {v: [nombres[t.cuadros[i]] for i in range(len(t.cuadros))] for v, t in trabajos.items()}}))


def main() -> None:
    p = argparse.ArgumentParser(description='Exporta la intro a cuadros y audio')
    p.add_argument('pagina', type=Path)
    p.add_argument('--fps', type=int, default=24)
    p.add_argument('--destino', type=Path, default=DESTINO)
    p.add_argument('--variantes', default=VARIANTES)
    p.add_argument('--procesos', type=int, default=3)
    a = p.parse_args()
    chrome = next((r for r in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser')) if r), None)
    if not chrome:
        raise SystemExit('No encuentro Chrome')
    a.destino.mkdir(parents=True, exist_ok=True)
    trabajos = {v: Trabajo() for v in a.variantes}
    imagenes: dict = {}
    servidor = _servidor(a.pagina.resolve(), trabajos, imagenes)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    with ThreadPoolExecutor(max(1, min(3, a.procesos))) as grupo:
        for texto in grupo.map(lambda v: _exportar(v, servidor.server_port, trabajos[v], chrome, a.fps, a.destino),
                               a.variantes):
            print(texto)
    servidor.shutdown()
    _guardar_cuadros(trabajos, imagenes, a.fps, a.destino)
    print(f"Total: {sum(r.stat().st_size for r in a.destino.iterdir()) / 1e6:.1f} MB")


if __name__ == '__main__':
    main()
