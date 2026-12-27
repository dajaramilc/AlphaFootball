"""La pantalla de la rueda de prensa: teclado, control y ratón, las tres fases, textos largos y tiempo por cuadro."""
import sys, os, time, logging
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado, _clasico, screen   # noqa: E402 (arma pygame)
import pygame
from contextlib import contextmanager
from unittest.mock import patch
from alpha_football import aspecto, noticias as N, prensa as P, prensa_efectos as E, prensa_medios as PM, tecnico
from alpha_football.ui import manga as M, navegacion as NAV, personajes as PJ, prensa_gente as PG, prensa_overlay as PO, prensa_portada as PP, prensa_sala as PS, vinetas as V

FALLOS = []


class _Oido(logging.Handler):
    """dibujar y manejar atrapan sus errores y los anotan: aquí un error anotado es una falla."""
    def emit(self, r):
        if r.levelno >= logging.ERROR:
            FALLOS.append(r.getMessage())


logging.getLogger().addHandler(_Oido())
CUADRO = pygame.Rect(0, 0, 1280, 697)


def _tecla(k, mando=None):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0, mando=mando)


def cuadro(e, eventos=(), raton=(0, 0)):
    """Un cuadro como el de main.py: navegación, manejar, dibujar y foco."""
    eventos = NAV.procesar(e, list(eventos), 'prepartido_screen')
    clic = next((ev.pos for ev in eventos if ev.type == pygame.MOUSEBUTTONDOWN), None)
    PO.manejar(e, [ev.key for ev in eventos if ev.type == pygame.KEYDOWN], clic)
    fin = pygame.time.get_ticks() + 5500
    while True:                  # las pruebas de interacción actúan cuando se ve la rueda
        NAV.empezar()
        PO.dibujar(screen, e, raton)
        NAV.terminar(screen, e, 'prepartido_screen')
        assert not FALLOS, FALLOS
        if not PO.activo(e) or PO._al_dia(e['prensa_overlay'])['desde'] is not None:
            break
        assert pygame.time.get_ticks() < fin, 'la rueda no abre'
        pygame.time.wait(15)


def _previa():
    e = _estado()
    p, local, visit = _clasico(e)
    conf = P.evaluar_pre(e, local, visit, 'liga')
    NAV.reiniciar()
    return e, conf


def _posterior(gf, gc):
    e = _estado()
    p, local, visit = _clasico(e)
    mio = local.id == e['mi_equipo'].id
    conf = P.evaluar_post(e, local, visit, gf if mio else gc, gc if mio else gf, 'liga')
    NAV.reiniciar()
    return e, conf


def test_flechas_y_enter():
    e, conf = _previa()
    cuadro(e)
    assert NAV.enfocado()['rect'] == PO.rect_respuesta(0), "el foco arranca en la primera respuesta, no en Saltar"
    cuadro(e, [_tecla(pygame.K_RIGHT)]); cuadro(e, [_tecla(pygame.K_RIGHT)]); cuadro(e)
    i = next(k for k in range(4) if NAV.enfocado()['rect'] == PO.rect_respuesta(k))
    assert i > 0 and PO._vista['cursor'] == i
    tono = PO.tonos_de(conf)[i]
    cuadro(e, [_tecla(pygame.K_RETURN)])
    assert conf['respuesta']['tono'] == tono
    cuadro(e, [_tecla(pygame.K_RETURN, 'A')])                            # con el control, A sigue
    assert conf['i'] == 1 and conf['respuesta'] is None
    e, conf = _previa()                                                  # sin navegación de por medio también se entiende
    cuadro(e)
    PO.manejar(e, [pygame.K_LEFT], None)
    PO.manejar(e, [pygame.K_RETURN], None)
    assert conf['respuesta']['tono'] == PO.tonos_de(conf)[-1]


def test_numeros_escape_y_saltar():
    for i, k in enumerate((pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)):
        e, conf = _previa()
        cuadro(e); cuadro(e, [_tecla(k)])
        assert conf['respuesta']['tono'] == PO.tonos_de(conf)[i]
    e, conf = _previa()
    assert conf['grande']
    cuadro(e)
    assert any(b['texto'] == "Saltar y quedar mal" for b in NAV.blancos()), "avisa que a la prensa no le gusta"
    cuadro(e, [_tecla(pygame.K_ESCAPE)])
    assert not PO.activo(e) and sorted(P.trato(e).values()) == [46] * 3 + [50] * 6


def test_raton_de_principio_a_fin():
    e, conf = _previa()
    antes = len(N.lista(e))
    for n in range(len(conf['preguntas'])):
        cuadro(e, raton=PO.rect_respuesta(2).center)
        assert PO._vista['cursor'] == 2
        PO.manejar(e, [], PO.rect_respuesta(2).center)
        assert conf['respuesta'] and conf['i'] == n
        cuadro(e)
        PO.manejar(e, [], PO.R_SEGUIR.center)
    assert conf['cierre'] and PO.activo(e)
    cuadro(e)
    trato = P.trato(e)
    PO.manejar(e, [], PP.R_CERRAR.center)
    assert not PO.activo(e) and P.trato(e) == trato, "cerrar la portada no castiga"
    assert len(N.lista(e)) > antes


def test_cada_fase_dibuja_lo_suyo_y_nada_se_pisa():
    fijos = [PO.rect_respuesta(i) for i in range(4)] + [PO.R_SALTAR, PS.R_ESCENA]
    assert all(CUADRO.contains(r) for r in fijos + [PO.R_SEGUIR, PO.R_CLAVE, PP.R_CERRAR, PP.R_BALANCE, PP.R_PORTADA])
    assert not any(a.colliderect(b) for i, a in enumerate(fijos) for b in fijos[i + 1:])
    assert not PP.R_BALANCE.colliderect(PP.R_CERRAR) and not PP.R_PORTADA.colliderect(PP.R_BALANCE) and not PO.R_SEGUIR.colliderect(PO.R_CLAVE)
    for marcador in ((3, 0), (1, 1), (0, 4)):
        e, conf = _posterior(*marcador)
        cuadro(e)
        for tono in PO.tonos_de(conf)[-1:]:
            P.responder(e, conf, tono)
            cuadro(e)


def test_todos_los_gestos_salas_y_portadas():
    talla = PS.talla_estadio
    try:
        for i, tono in enumerate(P.TONOS):
            e, conf = _previa()
            cual, medio, trato = ('p', 'm', '')[i % 3], list(P.MEDIOS)[i % 3], (10, 50, 90)[i % 3]
            PS.talla_estadio = PP.talla_estadio = lambda *_a: cual
            j = e['mi_equipo'].jugadores[3]
            conf.update(habla=('dt', 'dos', 'jugador')[i % 3], orador=j.nombre_completo, orador_id=str(j.id))
            P.trato(e)
            for m in E._datos(e)['medios'].values():
                m['trato'] = trato
            conf['preguntas'] = [dict(conf['preguntas'][0], medio=medio)]
            conf['pregunta'] = {'texto': "¿Y ahora?", 'respuestas': {tono: "Vamos a ganar este partido."}}
            cuadro(e); V.esperar(30); cuadro(e)
            PO.manejar(e, [pygame.K_1], None)
            assert conf['respuesta']['tono'] == tono
            cuadro(e); V.esperar(30); cuadro(e)
            PO.manejar(e, [pygame.K_RETURN], None)
            assert conf['cierre']['favorable'] == (trato > 60) - (trato < 40)
            cuadro(e)
    finally:
        PS.talla_estadio = PP.talla_estadio = talla


def test_textos_largos():
    e, conf = _previa()
    e['dt_nombre'] = "Maximiliano Echeverría-Santisteban de la Fuente"
    conf.update(club="Wolverhampton Metropolitano W", rival="Wolverhampton Metropolitano W", declaracion="palabra larga " * 8, dt_rival="Bartolomé Etxeberria-Goikoetxea")
    larga, frase = ("¿Cómo explica esta situación tan complicada " * 4)[:149] + "?", ("Vamos a trabajar muchísimo para ganar " * 4)[:129] + "."
    for grande in (False, True):
        M.fijar_lectura(texto_grande=grande, daltonicos=grande)
        try:
            conf['pregunta'] = {'texto': larga, 'respuestas': {t: frase for t in list(P.TONOS)[:4]}}
            PO._vista['paso'] = None
            assert not any(ln.endswith('…') for ln in M.lineas_que_caben(larga, 594, 27, 'negrita', 3, 16)[0])
            assert not any(ln.endswith('…') for ln in M.lineas(frase, 261, 17, 'negrita', 5)), "la respuesta entera cabe en su tarjeta"
            cuadro(e)
            conf['preguntas'][0]['recuerda'] = frase
            cuadro(e)
            conf['preguntas'][0]['recuerda'] = ''
        finally:
            M.fijar_lectura(texto_grande=False, daltonicos=False)
    P.responder(e, conf, 'motivador')
    cuadro(e)
    conf['cierre'] = {'titular': "Wolverhampton Metropolitano W se burla y no responde a nada", 'medio': 'aficion', 'favorable': -1, 'cuerpo': frase * 6,
                      'tonos': ['motivador'], 'reacciones': {'plantel': -2.0, 'contentos': ["Uno-Dos", "X", "Y"], 'molestos': ["Echeverría-Santisteban", "Z", "W"],
                                                             'rival_nombre': "No Existe", 'rival': 3}}
    cuadro(e)


def test_conferencia_vieja_y_animaciones_apagadas():
    e, conf = _previa()
    for k in ('preguntas', 'i', 'dadas', 'grande', 'cierre', 'acum'):
        conf.pop(k, None)
    e['animaciones'] = False
    cuadro(e); V.esperar(30); cuadro(e)
    a = pygame.image.tobytes(screen, 'RGB'); pygame.time.wait(120); cuadro(e)
    assert a == pygame.image.tobytes(screen, 'RGB'), "sin animaciones no se mueve nada"
    conf['respuesta'] = {'tono': 'humilde', 'texto': "Poco a poco.", 'efectos': []}      # respondida antes de actualizar el juego
    cuadro(e)
    conf['respuesta'] = None
    cuadro(e)
    PO.manejar(e, [pygame.K_1], None)
    cuadro(e)
    PO.manejar(e, [pygame.K_RETURN], None)
    cuadro(e)
    assert conf['cierre']
    PO.manejar(e, [pygame.K_ESCAPE], None)
    assert not PO.activo(e)


def test_tiempo_por_cuadro():
    e, conf = _previa()
    j = e['mi_equipo'].jugadores[3]
    conf.update(habla='dos', orador=j.nombre_completo, orador_id=str(j.id))
    for fase in ('pregunta', 'respuesta'):
        if fase == 'respuesta':
            PO.manejar(e, [pygame.K_1], None)
        cuadro(e); V.esperar(30); cuadro(e)
        ts = []
        for _ in range(60):
            a = time.perf_counter(); cuadro(e); ts.append((time.perf_counter() - a) * 1000)
            pygame.time.wait(8)
        medio = sorted(ts)[len(ts) // 2]
        print(f"  {fase}: {medio:.1f} ms por cuadro, el peor {max(ts):.1f}")
        assert medio < 25, medio


ANTERIOR = (200, 160, 120)
SALA = (220, 210, 200)


@contextmanager
def rueda(fase='pre', quieto=False, lista=False):
    ov = {'clave': 'prueba', 'fase': fase, 'i': 0, 'respuesta': None,
          'pregunta': {'respuestas': {'humilde': 'Sí'}},
          'preguntas': [{'medio': 'serio'}, {'medio': 'aficion'}]}
    e = {'prensa_overlay': ov, 'animaciones': not quieto}
    datos = {'ms': 100, 'lista': lista, 'tiempos': [], 'pedidos': []}

    def pintar(s, estado, conf, medio, raton, v, t, quieto):
        datos['tiempos'].append(t)
        s.fill(SALA)
        NAV.registrar(PO.rect_respuesta(0), 'Humilde', principal=True)

    def cuadro(ms):
        datos['ms'] = ms
        NAV.empezar()
        PO.dibujar(screen, e)
        NAV.terminar(screen, e, 'prepartido_screen')

    NAV.reiniciar()
    screen.fill(ANTERIOR)
    with patch.object(pygame.time, 'get_ticks', side_effect=lambda: datos['ms']), \
         patch.object(PO.PS, 'alistar', side_effect=lambda *a: datos['lista']), \
         patch.object(PO.PP, 'alistar', side_effect=lambda *a: datos['lista']), \
         patch.object(PO, '_dibujar_rueda', side_effect=pintar), \
         patch.object(PO, '_adelantar', side_effect=lambda *a: datos['pedidos'].append(a)), \
         patch.object(PO, '_responder') as responder, patch.object(PO.prensa, 'saltar') as saltar:
        yield e, ov, datos, cuadro, responder, saltar


def test_fundido_y_reloj():
    for fase in ('pre', 'post'):
        with rueda(fase) as (e, ov, d, cuadro, responder, saltar):
            cuadro(100)
            assert screen.get_at((0, 0))[:3] == ANTERIOR
            cuadro(225)
            assert all(abs(a - b / 2) <= 1 for a, b in zip(screen.get_at((0, 0))[:3], ANTERIOR))
            cuadro(350)
            assert screen.get_at((0, 0))[:3] == M.TINTA
            assert screen.get_at((640, 390))[:3] in (M.PAPEL, (80, 80, 80))
            assert not d['tiempos'] and not d['pedidos'] and PO._vista['desde'] is None
            d['lista'] = True
            cuadro(800)
            assert screen.get_at((0, 0))[:3] == M.TINTA and d['tiempos'] == [0]
            cuadro(950)
            assert all(abs(a - b / 2) <= 1 for a, b in zip(screen.get_at((0, 0))[:3], SALA))
            assert PO._vista['desde'] is None and not d['pedidos']
            cuadro(1100)
            assert screen.get_at((0, 0))[:3] == SALA
            assert PO._vista['desde'] == 1100 and len(d['pedidos']) == 1
            cuadro(1140)
            assert d['tiempos'] == [0, 0, 0, 40]


def test_bloquea_teclas_control_y_clics():
    with rueda() as (e, ov, d, cuadro, responder, saltar):
        PO.manejar(e, [pygame.K_1], PO.R_SALTAR.center)
        for ms in (100, 350, 600):
            cuadro(ms)
            assert not NAV.blancos()
            PO.manejar(e, [pygame.K_RIGHT, pygame.K_RETURN, pygame.K_1, pygame.K_ESCAPE], None)
            PO.manejar(e, [], PO.rect_respuesta(0).center)
            ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mando='A')
            salida = NAV.procesar(e, [ev], 'prepartido_screen')
            PO.manejar(e, [ev.key for ev in salida if ev.type == pygame.KEYDOWN],
                       next((ev.pos for ev in salida if ev.type == pygame.MOUSEBUTTONDOWN), None))
        d['lista'] = True
        cuadro(700); cuadro(850)
        PO.manejar(e, [pygame.K_1], None)
        assert not responder.called and not saltar.called and not NAV.blancos()
        cuadro(1000)
        PO.manejar(e, [pygame.K_1], None)
        responder.assert_called_once()
        assert NAV.blancos()


def test_tope_de_cuatro_segundos():
    with rueda() as (e, ov, d, cuadro, responder, saltar):
        cuadro(100); cuadro(4099)
        assert PO._vista['desde'] is None and not d['tiempos']
        cuadro(4100)
        assert screen.get_at((0, 0))[:3] == SALA and PO._vista['desde'] == 4100
        PO.manejar(e, [pygame.K_1], None)
        responder.assert_called_once()

    with rueda() as (e, ov, d, cuadro, responder, saltar), \
         patch.object(PO.PS, 'alistar', side_effect=RuntimeError('taller roto')) as alistar:
        cuadro(100); cuadro(350); cuadro(4100)
        assert PO._vista['desde'] == 4100 and screen.get_at((0, 0))[:3] == SALA
        alistar.assert_called_once()


def test_lista_sin_espera_y_otra_pregunta():
    with rueda(lista=True) as (e, ov, d, cuadro, responder, saltar):
        cuadro(100)
        assert PO._vista['desde'] == 100 and screen.get_at((0, 0))[:3] == SALA
        assert len(d['pedidos']) == 1
        ov['respuesta'] = {'tono': 'humilde'}
        d['lista'] = False
        cuadro(200); cuadro(450)
        PO.manejar(e, [pygame.K_RETURN], PO.R_SEGUIR.center)
        assert PO._vista['desde'] is None
        assert screen.get_at((0, 0))[:3] == M.TINTA
        d['lista'] = True
        cuadro(500); cuadro(800)
        assert PO._vista['desde'] == 800
        ov.update(i=1, respuesta=None)
        cuadro(900)
        assert PO._vista['desde'] == 900  # la siguiente estaba adelantada
        ov['cierre'] = {'favorable': 1}
        cuadro(1000)
        assert PO._vista['desde'] == 1000


def test_quieto_y_animaciones_apagadas():
    for quieto in (True, False):
        with patch.dict(M.LECTURA, quieto=not quieto):
            with rueda(quieto=quieto) as (e, ov, d, cuadro, responder, saltar):
                cuadro(100)
                assert screen.get_at((0, 0))[:3] == M.TINTA
                muestra = pygame.image.tobytes(screen, 'RGB')
                cuadro(550)
                assert pygame.image.tobytes(screen, 'RGB') == muestra
                d['lista'] = True
                cuadro(600)
                assert screen.get_at((0, 0))[:3] == SALA
                assert PO._vista['desde'] == 600 and d['tiempos'] == [10000]


def test_adelanta_reacciones_pregunta_y_fotos():
    ov = {'pregunta': {'respuestas': {'humilde': 'Sí', 'agresivo': 'No'}},
          'preguntas': [{'medio': 'serio'}, {'medio': 'aficion'}], 'i': 0}
    with patch.object(PO.PS, 'alistar') as sala, patch.object(PO.PP, 'alistar') as foto, \
         patch.object(PO, 'quienes', return_value=['personaje']):
        PO._adelantar({}, ov, 'serio')
        assert sala.call_args_list[0].args[2] == 'aficion'
        reacciones = [c.args[1] for c in sala.call_args_list[1:]]
        assert {(r['respuesta']['tono'], r['dadas'][0]['reacciones']['medio']) for r in reacciones} == {
            (tono, gusto) for tono in ('humilde', 'agresivo') for gusto in (-1, 0, 1)}
        assert {c.args[2] for c in foto.call_args_list} == {-1, 0, 1}
        assert all(c.kwargs['turno'] == 2 for c in sala.call_args_list + foto.call_args_list)
        assert 'respuesta' not in ov


def _contraste_wcag(c1, c2):
    def lum(c):
        canales = []
        for v in c:
            x = v / 255.0
            canales.append(x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4)
        return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]
    a, b = lum(c1), lum(c2)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def test_veintisiete_periodistas_validos_y_distintos():
    assert set(PG.DIARIOS) == set(PM.MEDIOS) == set(PG.GENTE)
    assert len(PG.DIARIOS) == 9
    pelos_validos = set(PJ.PEINADOS) | set(PJ.DEL_EDITOR)
    barbas_validas = set(tecnico.OPCIONES['barba'])
    bocas_validas = set(tecnico.OPCIONES['boca'])
    perfiles = set()
    objetos = set()
    for clave, diario in PG.DIARIOS.items():
        assert {'color', 'tinta', 'papel', 'objeto'} <= set(diario)
        objetos.add(diario['objeto'])
        grupo = PG.GENTE[clave]
        assert len(grupo) == 3 == len(PM.MEDIOS[clave]['periodistas'])
        for idx, ficha in enumerate(grupo):
            assert 'ropa' in ficha and 'rasgos' in ficha
            p = PS.periodista(clave, idx)
            r = p.rasgos
            assert r['piel'] in aspecto.VOCABULARIO['piel']
            assert r['pelo'] in pelos_validos, (clave, idx, r['pelo'])
            assert r['color'] in PJ.COLORES, (clave, idx, r['color'])
            assert r['barba'] in barbas_validas, (clave, idx, r['barba'])
            assert r['cara'] in PJ._Molde.FORMAS, (clave, idx, r['cara'])
            assert r['mandibula'] in PJ.MANDIBULAS, (clave, idx, r['mandibula'])
            assert r['orejas'] in PJ.OREJAS, (clave, idx, r['orejas'])
            assert r['ojos'] in PJ.OJOS, (clave, idx, r['ojos'])
            assert r['mirada'] in PJ.MIRADAS, (clave, idx, r['mirada'])
            assert r['cejas'] in PJ.CEJAS, (clave, idx, r['cejas'])
            assert r['nariz'] in aspecto.VOCABULARIO['nariz'], (clave, idx, r['nariz'])
            assert r['labios'] in aspecto.GESTOS['labios'], (clave, idx, r['labios'])
            assert r['boca'] in bocas_validas, (clave, idx, r['boca'])
            assert r['cuerpo'] in aspecto.VOCABULARIO['cuerpo'], (clave, idx, r['cuerpo'])
            assert r['talla'] in aspecto.VOCABULARIO['talla'], (clave, idx, r['talla'])
            assert r['anos'] in (0, 1, 2), (clave, idx, r['anos'])
            assert all(x in aspecto.EXTRAS for x in r['extras']), (clave, idx, r['extras'])
            # Silueta y cara únicas entre los 27
            firma = (r['pelo'], r['color'], r['barba'], r['extras'], r['piel'], r['cuerpo'], ficha['ropa'])
            perfiles.add(firma)
    assert len(perfiles) == 27, "los 27 periodistas deben distinguirse entre sí"
    assert len(objetos) == 9, "cada diario debe tener su propio objeto"


def test_colores_de_diarios_legibles_y_distintos():
    colores = [(k, d['color'], d['tinta']) for k, d in PG.DIARIOS.items()]
    for k, color, tinta in colores:
        ratio = _contraste_wcag(color, tinta)
        assert ratio >= 4.5, f"{k}: contraste insuficiente ({ratio:.2f})"
    for i, (k1, c1, _) in enumerate(colores):
        for k2, c2, _ in colores[i + 1:]:
            dist = sum((a - b) ** 2 for a, b in zip(c1, c2)) ** 0.5
            assert dist >= 55, f"{k1} y {k2} se parecen demasiado (dist={dist:.1f})"


def test_escena_distinta_al_cambiar_periodista_y_asiento():
    e, conf = _previa()
    e['animaciones'] = False
    conf.update(medios=['serio', 'economia', 'datos'], gente={'serio': 0, 'economia': 0, 'datos': 0}, cierre=None, respuesta=None, i=0)
    conf['preguntas'] = [dict(conf['preguntas'][0], medio='serio')]
    cuadro(e); V.esperar(30); cuadro(e)
    img_a = pygame.image.tobytes(screen, 'RGB')
    clave_a, _ = PS._escena(e, conf, 'serio')

    # Mismo diario, otro periodista: debe cambiar la clave de caché y la imagen dibujada
    conf['gente'] = {'serio': 1, 'economia': 2, 'datos': 1}
    PO._vista['paso'] = None
    cuadro(e); V.esperar(30); cuadro(e)
    img_b = pygame.image.tobytes(screen, 'RGB')
    clave_b, _ = PS._escena(e, conf, 'serio')
    assert clave_a != clave_b and img_a != img_b, "al cambiar de periodista debe cambiar la escena"

    # Mismos diarios en otro orden de asiento: también cambia clave e imagen
    conf['medios'] = ['datos', 'serio', 'economia']
    PO._vista['paso'] = None
    cuadro(e); V.esperar(30); cuadro(e)
    img_c = pygame.image.tobytes(screen, 'RGB')
    clave_c, _ = PS._escena(e, conf, 'serio')
    assert clave_b != clave_c and img_b != img_c, "al cambiar de asiento debe cambiar la escena"


def test_partida_vieja_sin_medios_y_datos_malos():
    assert PS.presentes({}) == [('serio', 0), ('sensacionalista', 0), ('aficion', 0)]
    assert PS.presentes({'medios': ['no_existe', 99], 'gente': {'serio': 99}}) == [('serio', 0), ('sensacionalista', 0), ('aficion', 0)]
    assert PS.presentes({'medios': ['mundo', 'humor', 'datos'], 'gente': {'mundo': True, 'humor': -1, 'datos': 2}}) == [
        ('mundo', 0), ('humor', 0), ('datos', 2)]
    e, conf = _previa()
    conf.pop('medios', None)
    conf.pop('gente', None)
    conf['preguntas'] = [dict(conf['preguntas'][0], medio='serio')]
    cuadro(e)
    assert PS.presentes(conf) == [('serio', 0), ('sensacionalista', 0), ('aficion', 0)]


def test_recuadro_letrero_no_preselecciona_ni_roba_foco():
    e, conf = _previa()
    conf.update(medios=['historia', 'humor', 'mundo'], gente={'historia': 0, 'humor': 1, 'mundo': 2}, cierre=None, respuesta=None, i=0)
    conf['preguntas'] = [dict(conf['preguntas'][0], medio='mundo')]
    # Aunque el ratón ya esté sobre un letrero al abrir, no debe salir preseleccionado
    p_let = PO.rect_letrero(1).center
    cuadro(e, raton=p_let)
    assert PO._vista['rect_ficha'] is None, "no debe salir nada preseleccionado al entrar"
    assert NAV.enfocado()['rect'] == PO.rect_respuesta(0), "el foco sigue en las respuestas"
    # Al mover el ratón dentro del letrero, aparece el recuadro sin pisar pregunta ni respuestas ni robar foco
    p_movido = (p_let[0] + 6, p_let[1])
    cuadro(e, raton=p_movido)
    ficha = PO._vista['rect_ficha']
    assert ficha is not None, "debe mostrarse el recuadro al pasar el ratón por el letrero"
    assert not ficha.colliderect(PO._vista['rect_globo']), "no puede tapar el globo de pregunta"
    assert not any(ficha.colliderect(PO.rect_respuesta(i)) for i in range(4)), "no puede tapar las respuestas"
    assert NAV.enfocado()['rect'] == PO.rect_respuesta(0), "el recuadro no roba el foco de teclado ni control"


def test_portadas_de_los_nueve_diarios():
    e, conf = _previa()
    imagenes = []
    for i, clave in enumerate(PM.MEDIOS):
        conf['cierre'] = {
            'titular': "El entrenador marca el pulso de una semana clave para el club",
            'medio': clave,
            'periodista': PM.MEDIOS[clave]['periodistas'][i % 3],
            'favorable': (-1, 0, 1)[i % 3],
            'cuerpo': "Antes del partido dijo varias frases contundentes sobre el trabajo del plantel y el apoyo de la hinchada. " * 2,
            'tonos': ['motivador'],
            'reacciones': {'plantel': 1.0, 'contentos': [], 'molestos': [], 'aficion': 0.5, 'directiva': 1, 'rival': 0, 'medio': 2},
        }
        PO._vista['paso'] = None
        cuadro(e)
        imagenes.append(pygame.image.tobytes(screen, 'RGB'))
    assert len(set(imagenes)) == 9, "las nueve portadas deben verse distintas"
    # También sin campo 'periodista' (partidas viejas o cierre parcial)
    conf['cierre'].pop('periodista', None)
    PO._vista['paso'] = None
    cuadro(e)


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print(f"  {n}: OK")
