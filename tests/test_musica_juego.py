"""Las canciones que vienen con el juego, quitarlas y recuperarlas, la vista «Mi música» y la pantalla que la presenta."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
pygame.mixer.pre_init(44100, -16, 2, 2048); pygame.init()
screen = pygame.display.set_mode((1280, 720))
from pathlib import Path
from alpha_football import audio, rutas
from alpha_football.ui import opciones_musica as Q, options_screen as O, presenta_musica as P

REPO = audio.MUSICA_DEL_JUEGO
TONO = os.path.join(os.path.dirname(REPO), 'intro', 'A.ogg')


def preparar(propias=(), originales=3):
    """Carpetas de mentira: nunca se toca la música ni las preferencias de verdad."""
    d = tempfile.mkdtemp()
    audio.MUSIC_DIR, audio._PREFS_PATH, audio.MUSICA_DEL_JUEGO = d + '/music', d + '/prefs.json', d + '/juego'
    os.makedirs(audio.MUSIC_DIR); os.makedirs(audio.MUSICA_DEL_JUEGO)
    datos = [{'archivo': f'c{i}.ogg', 'titulo': f'Canción {i}', 'artista': 'Alguien'} for i in range(originales)]
    Path(audio.MUSICA_DEL_JUEGO, 'canciones.json').write_text(json.dumps(datos), encoding='utf-8')
    for x in datos:
        shutil.copy(TONO, os.path.join(audio.MUSICA_DEL_JUEGO, x['archivo']))
    for n in propias:
        shutil.copy(TONO, os.path.join(audio.MUSIC_DIR, n))
    audio.stop_music(); audio._LAST_PLAYED_TRACK = None; audio.reset_cola_musica(); audio._actualizar_playlist()
    return d


def clic(e, pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)); O.render(screen, e)


def test_las_del_juego_suenan_sin_descargar_nada():
    preparar(); assert len(audio.PLAYLIST) == 3 and audio.hay_musica()
    audio.start_music(); assert audio.es_original(audio.pista_actual()) and audio.cancion_actual().startswith('Canción')
    preparar(['mía.ogg']); assert len(audio.PLAYLIST) == 4
    assert [c['original'] for c in audio.canciones()] == [False, True, True, True]


def test_quitar_una_del_juego_no_borra_el_archivo_y_no_vuelve():
    preparar(); audio.start_music(); ruta = audio.pista_actual()
    assert audio.eliminar_pista(ruta) and os.path.exists(ruta) and ruta not in audio.PLAYLIST
    assert audio.pista_actual() not in ('', ruta)                    # sigue otra
    audio._actualizar_playlist(); assert ruta not in audio.PLAYLIST   # ni al volver a abrir
    for d in audio.originales():
        audio.eliminar_pista(d['ruta'])
    assert audio.PLAYLIST == [] and audio.pista_actual() == '' and not audio.hay_musica()
    audio.recuperar_originales(); assert len(audio.PLAYLIST) == 3 and audio.pista_actual()


def test_quitar_una_propia_borra_el_archivo():
    preparar(['a.ogg', 'b.ogg']); ruta = os.path.join(audio.MUSIC_DIR, 'a.ogg')
    audio.poner_pista(ruta); assert audio.pista_actual() == ruta
    assert audio.eliminar_pista(ruta) and not os.path.exists(ruta) and audio.pista_actual() != ruta
    assert audio.cargar_preferencias()['canciones_quitadas'] == []


def test_mi_musica_pide_seguro_antes_de_quitar():
    preparar(['a.ogg']); e = {'opt_view': 'playlist'}; pygame.event.clear(); O.render(screen, e)
    f = Q.rects_fila(0); clic(e, f['poner'].center); assert audio.pista_actual().endswith('a.ogg')
    clic(e, f['quitar'].center); assert len(audio.PLAYLIST) == 4                      # primer toque: pregunta
    clic(e, (Q.R_LISTA.x + 60, 640)); clic(e, f['quitar'].center); assert len(audio.PLAYLIST) == 4      # otro clic la olvida
    clic(e, f['quitar'].center); assert len(audio.PLAYLIST) == 3
    clic(e, f['quitar'].center); clic(e, f['quitar'].center); assert len(audio.originales()) == 2
    clic(e, Q.rects()['recuperar'].center); assert len(audio.originales()) == 3


def test_paginas_vacia_y_archivos_nuevos():
    preparar([f'{i:02d}.ogg' for i in range(12)]); e = {'opt_view': 'playlist'}; pygame.event.clear(); O.render(screen, e)
    clic(e, Q.rects()['next'].center); clic(e, Q.rects()['next'].center); assert e['playlist_page'] == 2
    clic(e, Q.rects()['next'].center); assert e['playlist_page'] == 2
    clic(e, Q.rects()['prev'].center); assert e['playlist_page'] == 1
    preparar(originales=0); e = {'opt_view': 'playlist'}; Q.abrir(e); pygame.event.clear(); O.render(screen, e); assert audio.PLAYLIST == []
    shutil.copy(TONO, os.path.join(audio.MUSIC_DIR, 'nueva.ogg')); Q._carpeta['visto'] = -9999; O.render(screen, e)
    assert len(audio.PLAYLIST) == 1 and audio.pista_actual()          # la copió con la pantalla abierta


def test_nada_se_pisa():
    r = Q.rects(); filas = [Q.rects_fila(i) for i in range(Q.POR_PAGINA)]
    assert all(f['fila'].contains(f['poner']) and f['fila'].contains(f['quitar']) and f['poner'].right < f['quitar'].x for f in filas)
    assert filas[-1]['fila'].bottom < r['prev'].y and r['next'].right < r['recuperar'].x
    assert Q.rect_resultado(4).bottom < 610 and Q.R_LISTA.bottom <= 696 and Q.R_AGREGAR.bottom <= 696
    o = O.rects_opciones(); piezas = [o[k] for k in ('importar', 'playlist', 'siguiente')]
    assert all(o['suena'].contains(p) for p in piezas) and not o['guardar'].colliderect(o['volver'])


def _mostrar(teclas=(), cada=.05):
    """Corre la pantalla con un reloj de mentira; `teclas`: {cuadro: evento}."""
    n = [0]

    def reloj():
        n[0] += 1; return n[0] * cada
    vistos = [0]

    def leer():
        vistos[0] += 1; return [teclas[vistos[0]]] if vistos[0] in dict(teclas or {}) else []
    return P.mostrar(screen, leer, forzar=True, reloj=reloj), vistos[0]


def test_presentacion():
    preparar(); assert P.mostrar(screen) is False                                     # sin ventana no sale
    visto, cuadros = _mostrar({}); assert visto and cuadros > 200                     # sola, a los once segundos
    enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode='\r', mod=0)
    visto, cuadros = _mostrar({5: enter}); assert visto and cuadros < 20 and P.toca()
    ene = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_n, unicode='n', mod=0)
    _mostrar({5: ene}); assert not P.toca() and _mostrar({})[0] is False              # no vuelve a salir
    preparar()
    for d in audio.originales():
        audio.eliminar_pista(d['ruta'])
    assert not P.toca()                                                               # las quitó todas


def test_la_lista_vieja_se_cambia_y_la_del_jugador_no():
    d = Path(tempfile.mkdtemp()); f = d / 'musica.txt'
    f.write_text('https://ejemplo.test/mia\n'); assert not rutas.renovar_lista(d) and 'mia' in f.read_text()
    antes, rutas.LISTA_ANTERIOR = rutas.LISTA_ANTERIOR, __import__('hashlib').md5(f.read_bytes()).hexdigest()
    try:
        assert rutas.renovar_lista(d) and 'http' not in f.read_text(encoding='utf-8')
    finally:
        rutas.LISTA_ANTERIOR = antes
    assert not rutas.renovar_lista(d / 'nada')


def test_archivos_del_juego():
    """Cada canción de canciones.json está, pesa poco, se puede leer y tiene su crédito."""
    datos = json.loads(Path(REPO, 'canciones.json').read_text(encoding='utf-8')); creditos = Path(REPO, 'CREDITOS.txt').read_text(encoding='utf-8')
    assert len(datos) == 3
    for d in datos:
        f = Path(REPO, d['archivo']); assert f.stat().st_size < 6_000_000, d
        assert pygame.mixer.Sound(str(f)).get_length() > 40, d
        assert d['titulo'] in creditos and d['artista'] in creditos


if __name__ == '__main__':
    fallas = 0
    for n, t in list(globals().items()):
        if n.startswith('test_'):
            try:
                t(); print(f"  {n}: OK")
            except Exception:
                import traceback; traceback.print_exc(); fallas += 1; print(f"  {n}: FALLA")
    sys.exit(1 if fallas else 0)
