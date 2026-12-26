"""Ejecutable (PyInstaller): datos en la carpeta del usuario, nunca pip y yt-dlp/ffmpeg solo del PATH.
Congelado se simula con sys.frozen y sys._MEIPASS; sin red y sin programas reales."""
import sys, os, types, tempfile, contextlib, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path

from alpha_football import rutas, audio, actualizador
import main

RAIZ = Path(__file__).resolve().parent.parent


@contextlib.contextmanager
def congelado(paquete=None):
    """Simula el ejecutable; subprocess queda anotado en `llamadas` y no ejecuta nada."""
    llamadas = []
    originales = subprocess.run, subprocess.Popen

    def correr(cmd, *a, **k):
        llamadas.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout='{"entries": []}', stderr='')
    subprocess.run = correr
    subprocess.Popen = lambda cmd, *a, **k: llamadas.append(cmd)
    sys.frozen = True
    if paquete:
        sys._MEIPASS = str(paquete)
    try:
        yield llamadas
    finally:
        subprocess.run, subprocess.Popen = originales
        del sys.frozen
        if paquete:
            del sys._MEIPASS


@contextlib.contextmanager
def entorno(**valores):
    antes, cwd = dict(os.environ), os.getcwd()
    os.environ.update(valores)
    try:
        yield
    finally:
        os.chdir(cwd)
        os.environ.clear()
        os.environ.update(antes)


class _Sync:
    def __init__(self, target, args=(), daemon=None):
        self.target, self.args = target, args

    def start(self):
        self.target(*self.args)


@contextlib.contextmanager
def programas(*disponibles):
    """Finge qué programas hay en el PATH y corre los hilos de audio en el acto."""
    originales = audio.shutil.which, audio.threading.Thread, audio._actualizar_playlist
    audio.shutil.which = lambda p: f"/usr/bin/{p}" if p in disponibles else None
    audio.threading.Thread = _Sync
    audio._actualizar_playlist = lambda: None
    audio._DOWNLOAD_STATUS = {"activo": False, "mensaje": ""}
    audio._SEARCH_STATUS = {"activo": False, "mensaje": ""}
    try:
        yield
    finally:
        audio.shutil.which, audio.threading.Thread, audio._actualizar_playlist = originales


def test_desde_el_codigo_no_cambia_nada():
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as otra:
        os.chdir(otra)
        try:
            rutas.preparar()
            assert os.getcwd() == os.path.realpath(otra) and not os.listdir(otra)
        finally:
            os.chdir(cwd)
    assert rutas.carpeta_datos() == RAIZ == Path(audio.PROJECT_ROOT)


def test_la_carpeta_de_datos_depende_del_sistema():
    plataforma = sys.platform
    casa = Path(os.path.expanduser('~'))
    try:
        with congelado(), entorno(XDG_DATA_HOME='/tmp/xdg', LOCALAPPDATA='/tmp/local'):
            sys.platform = 'linux'
            assert rutas.carpeta_datos() == Path('/tmp/xdg/AlphaFootball')
            os.environ['XDG_DATA_HOME'] = 'relativa'              # la norma XDG manda ignorarla
            assert rutas.carpeta_datos() == casa / '.local/share/AlphaFootball'
            sys.platform = 'win32'
            assert rutas.carpeta_datos() == Path('/tmp/local/AlphaFootball')
            sys.platform = 'darwin'
            assert rutas.carpeta_datos() == casa / 'Library/Application Support/AlphaFootball'
    finally:
        sys.platform = plataforma


def test_preparar_copia_las_semillas_una_sola_vez():
    with tempfile.TemporaryDirectory() as tmp:
        paquete, datos = Path(tmp) / 'paquete', Path(tmp) / 'datos'
        paquete.mkdir()
        for nombre in rutas.SEMILLAS:
            (paquete / nombre).write_text('original', encoding='utf-8')
        with congelado(paquete), entorno(XDG_DATA_HOME=str(datos), LOCALAPPDATA=str(datos),
                                         LD_LIBRARY_PATH='/paquete', LD_LIBRARY_PATH_ORIG='/sistema'):
            destino = rutas.carpeta_datos()
            rutas.preparar()
            assert Path.cwd() == destino.resolve()
            if sys.platform == 'linux':
                assert os.environ['LD_LIBRARY_PATH'] == '/sistema'
            base = destino / 'alpha_football_edited_db.json'
            assert base.read_text(encoding='utf-8') == 'original'
            base.write_text('del jugador', encoding='utf-8')
            rutas.preparar()
            assert base.read_text(encoding='utf-8') == 'del jugador'     # nunca se pisa
            base.unlink()
            rutas.preparar()
            assert not base.exists()                                     # «restaurar base» no se deshace


def test_la_base_sin_editar_se_renueva_y_la_editada_no():
    import gzip, hashlib
    raiz = Path(rutas.__file__).resolve().parent
    fabrica = gzip.decompress((raiz / 'data' / 'base_de_fabrica.json.gz').read_bytes())
    assert fabrica == (raiz.parent / rutas.BASE_EDITADA).read_bytes(), "falta regenerar base_de_fabrica.json.gz"
    assert hashlib.md5(fabrica).hexdigest() not in rutas.BASES_ANTERIORES
    antes = rutas.BASES_ANTERIORES
    with tempfile.TemporaryDirectory() as d:
        final = Path(d) / rutas.BASE_EDITADA
        assert not rutas.renovar_base(Path(d)) and not final.exists()        # quien la borró no la quiere
        final.write_bytes(b'{"vieja":\r\n 1}')
        assert not rutas.renovar_base(Path(d))                               # editada: se respeta
        rutas.BASES_ANTERIORES = {hashlib.md5(b'{"vieja":\n 1}').hexdigest()}
        try:
            assert rutas.renovar_base(Path(d)) and final.read_bytes() == fabrica
            assert (Path(d) / (rutas.BASE_EDITADA + '.anterior.bak')).read_bytes() == b'{"vieja":\r\n 1}'
            assert not rutas.renovar_base(Path(d))
        finally:
            rutas.BASES_ANTERIORES = antes


def test_congelado_nunca_llama_a_pip():
    with congelado() as llamadas:
        assert main.instalar_dependencia('pygame-ce') is False
        assert audio._intentar_instalar_ytdlp() is False
        assert audio._intentar_instalar_ytdlp(actualizar=True) is False
        assert audio._intentar_instalar_imageio_ffmpeg() is False
        assert actualizador.instalar_requisitos(RAIZ) is False
        assert llamadas == [], llamadas


def test_congelado_el_actualizador_solo_avisa():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'VERSION').write_text('1.0.0.0', encoding='utf-8')
        pedidos = []

        def descargar(url, espera):
            pedidos.append(url)
            return b'9.0.0.0'
        with congelado() as llamadas:
            res = actualizador.revisar(Path(tmp), descargar=descargar)
        assert res['estado'] == 'aviso' and res['reiniciar'] is False and '9.0.0.0' in res['aviso'], res
        assert pedidos == [actualizador.URL_VERSION] and llamadas == []   # ni ZIP, ni git, ni pip
        assert os.listdir(tmp) == ['VERSION']


def test_reiniciar_congelado_no_repite_el_ejecutable():
    hechos = []
    argv = sys.argv
    sys.argv = ['juego', '--x']
    try:
        with congelado():
            actualizador.reiniciar(lambda cmd, cwd: hechos.append(cmd), lambda c: None)
    finally:
        sys.argv = argv
    assert hechos == [[sys.executable, '--x']], hechos


def test_sin_programas_hay_un_mensaje_claro():
    with congelado() as llamadas, programas():
        audio.descargar_url_async('https://www.youtube.com/watch?v=x')
        assert audio.estado_descarga()['mensaje'] == 'Instala yt-dlp y ffmpeg para descargar música.'
        audio.buscar_canciones_async('himno')
        assert 'yt-dlp' in audio.estado_busqueda()['mensaje']
        assert audio._configurar_ffmpeg_path() is None
        assert llamadas == []
    with congelado() as llamadas, programas('yt-dlp'):
        audio.descargar_url_async('https://www.youtube.com/watch?v=x')
        assert audio.estado_descarga()['mensaje'] == 'Instala ffmpeg para descargar música.'
        assert llamadas == []


def test_con_programas_del_path_descarga_y_busca():
    with tempfile.TemporaryDirectory() as tmp:
        musica = audio.MUSIC_DIR
        audio.MUSIC_DIR = tmp
        try:
            with congelado() as llamadas, programas('yt-dlp', 'ffmpeg'):
                audio.descargar_url_async('https://www.youtube.com/watch?v=x')
                assert 'Listo' in audio.estado_descarga()['mensaje'], audio.estado_descarga()
                audio.buscar_canciones_async('himno')
                assert audio.estado_busqueda()['mensaje'] == 'Sin resultados.'
        finally:
            audio.MUSIC_DIR = musica
        assert [c[0] for c in llamadas] == ['/usr/bin/yt-dlp'] * 2, llamadas
        assert '-x' in llamadas[0] and llamadas[0][-2:] == ['--', 'https://www.youtube.com/watch?v=x']
        assert llamadas[1][-2:] == ['--', 'ytsearch5:himno']
        assert not any('pip' in str(x) or x == sys.executable for c in llamadas for x in c)


def test_en_mac_se_ven_los_programas_de_homebrew():
    plataforma = sys.platform
    try:
        with entorno(PATH='/usr/bin:/usr/local/bin'):
            sys.platform = 'linux'
            rutas._buscar_programas_mac()
            assert os.environ['PATH'] == '/usr/bin:/usr/local/bin'
            sys.platform = 'darwin'
            rutas._buscar_programas_mac()
            assert os.environ['PATH'] == '/usr/bin:/usr/local/bin:/opt/homebrew/bin'
    finally:
        sys.platform = plataforma


def test_el_spec_lleva_todo_lo_necesario():
    spec = (RAIZ / 'empaquetado' / 'AlphaFootball.spec').read_text(encoding='utf-8')
    for pieza in ('hiddenimports=MODULOS', "rglob('*.py')", "'assets'", "'VERSION'", 'console=False',
                  'alpha_football_edited_db.json', 'musica.txt', 'icono.png', 'icono.ico'):
        assert pieza in spec, pieza
    # el ejecutable se arma con pygame-ce; requirements.txt no cambia: con otro texto, el actualizador de quien ya
    # juega instalaría pygame-ce encima de su pygame (en Windows, con los archivos en uso)
    assert 'pygame-ce' in (RAIZ / '.github' / 'workflows' / 'compilar.yml').read_text(encoding='utf-8')
    assert (RAIZ / 'requirements.txt').read_text(encoding='utf-8').split() == ['pygame>=2.6']


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fail = 0
    for t in TESTS:
        try:
            t()
        except Exception as ex:
            fail += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    if fail:
        sys.exit(1)
