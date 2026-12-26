"""La pantalla de la rueda de prensa: teclado, control y ratón, las tres fases, textos largos y tiempo por cuadro."""
import sys, os, time, logging
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado, _clasico, screen   # noqa: E402 (arma pygame)
import pygame
from alpha_football import noticias as N, prensa as P, prensa_efectos as E
from alpha_football.ui import manga as M, navegacion as NAV, prensa_overlay as PO, prensa_portada as PP, prensa_sala as PS, vinetas as V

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
    NAV.empezar()
    PO.dibujar(screen, e, raton)
    NAV.terminar(screen, e, 'prepartido_screen')
    assert not FALLOS, FALLOS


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
    assert not PO.activo(e) and set(P.trato(e).values()) == {46}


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


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print(f"  {n}: OK")
