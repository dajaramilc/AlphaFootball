# -*- coding: utf-8 -*-
"""Tu técnico: su ficha, el editor, y dónde sale (noticias, ruedas de prensa y alta de la carrera)."""
import os, sys, json, random
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
pygame.init(); screen = pygame.display.set_mode((1280, 720))
from alpha_football import noticias as N, prensa as PR, tecnico as T
from alpha_football.ui import laminas as L, noticias_visual as NV, personajes as P, prensa_overlay as PO, tecnico_screen as S, figuras_tinta as F
from test_hub_v240 import estado_carrera


def _img(s):
    return pygame.image.tobytes(s, 'RGB')


def _carrera():
    e = estado_carrera(); e['dt_nombre'] = 'Profe Prueba'; pygame.event.clear()
    return e


def _clic(e, pos):
    pygame.event.clear(); pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    return S.render(screen, e)


def _tecla(e, k):
    pygame.event.clear(); pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0))
    return S.render(screen, e)


def test_sin_editar_es_el_de_siempre():
    e = _carrera()
    viejo = F.persona({'id': 'dt-Profe Prueba', 'nombre': 'Profe Prueba'}, e['mi_equipo'].nombre, traje=True)
    a, b = L.retrato(viejo, 120, 140), L.retrato(L.dt_de(e), 120, 140)
    assert _img(a) == _img(b) and T.guardado(e) is None


def test_todas_las_opciones_se_dibujan_distintas():
    assert set(T.OPCIONES['pelo']) == set(P.PEINADOS) | set(P.DEL_EDITOR)
    assert set(P.NUCA_COMO) == set(P.DEL_EDITOR) and set(P.NUCA_COMO.values()) <= set(P.PEINADOS)
    base = dict(T.de_fabrica('x'), pelo='corto', barba='no', cara='normal', mirada='risuena', color='castano', labios='normales', boca='risa',
                **{x: False for x in T.EXTRAS})
    for campo, valores in T.OPCIONES.items():
        if campo == 'edad':
            valores = (35, 45, 60)
        dibujos = {_img(S.cara(dict(base, **{campo: v}), 180, 200)) for v in valores}
        assert len(dibujos) >= len(valores) - (campo == 'labios'), (campo, len(dibujos), len(valores))
    for pelo in P.DEL_EDITOR:                                     # y de espaldas también tienen nuca
        c = F.Lienzo((200, 300), (.6, 0, 0, .6, 100, 170))
        F.cuerpo(c, 0, 0, .8, L.tecnico_como(T.rasgos_de(dict(base, pelo=pelo))), 'jarra', de_espaldas=True)


def test_guardar_y_cumplir_anos():
    e = _carrera(); f = dict(T.ficha(e), pelo='tupe', barba='manubrio', edad=50, quijada=2)
    T.guardar(e, f); e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
    assert T.ficha(e) == f
    e['temporada'] += 3; assert T.edad(e) == 53 and T.rasgos(e)['anos'] == 2
    e['temporada'] += 90; assert T.edad(e) == T.EDAD_MAX
    e['datos_carrera']['tecnico']['rasgos']['pelo'] = 'no_existe'; assert T.ficha(e)['pelo'] == T.de_fabrica('Profe Prueba')['pelo']
    e['datos_carrera']['tecnico'] = 'roto'; assert T.ficha(e) == T.de_fabrica('Profe Prueba')
    T.guardar(e, T.de_fabrica('Profe Prueba')); assert T.guardado(e) is None
    for i in range(60):
        f = T.al_azar(random.Random(i)); assert all(f[c] in vs for c, vs in T.OPCIONES.items()); L.tecnico_como(T.rasgos_de(f))


def test_editor():
    e = _carrera(); S.render(screen, e)
    campos = [c for c, _r, _v in T.CAMPOS]
    for i, (c, _r, vs) in enumerate(T.CAMPOS):
        _clic(e, S.rect_campo(i).center); assert e['tecnico_campo'] == c
        rs = S.rects_opciones(len(vs)); assert all(S.R_OPCIONES.contains(r) for r in rs) and rs[-1].bottom <= 696, c
        assert all(not a.colliderect(b) for k, a in enumerate(rs) for b in rs[k + 1:])
        _clic(e, rs[-1].center); assert e['tecnico_ficha'][c] == vs[-1][0]
    assert T.guardado(e) is None, 'nada se guarda solo'
    assert _tecla(e, pygame.K_ESCAPE) is None and e['tecnico_salir']
    assert _tecla(e, pygame.K_ESCAPE) == 'league_screen' and T.guardado(e) is None and 'tecnico_ficha' not in e
    S.render(screen, e); _clic(e, S.rect_campo(campos.index('pelo')).center)
    _clic(e, S.rects_opciones(len(T.OPCIONES['pelo']))[T.OPCIONES['pelo'].index('tupe')].center)
    assert _clic(e, S.R_GUARDAR.center) == 'league_screen' and T.ficha(e)['pelo'] == 'tupe'
    S.render(screen, e); _clic(e, S.R_ORIGINAL.center); _clic(e, S.R_GUARDAR.center); assert T.guardado(e) is None
    S.render(screen, e); assert _tecla(e, pygame.K_ESCAPE) == 'league_screen', 'sin cambios sale de una'


def test_sale_en_las_noticias_de_tu_club():
    e = _carrera(); L.poner_mi_tecnico(e)
    mi, otro = e['mi_equipo'], next(x for x in e['liga'].equipos if x is not e['mi_equipo'])
    mia = N.publicar(e, 'otro', "El DT renueva", "x", categoria='entrenador', equipos=[mi])
    ajena = N.publicar(e, 'otro', "Otro DT renueva", "x", categoria='entrenador', equipos=[otro])
    vieja = json.loads(json.dumps(mia)); vieja['lamina_datos'].pop('mi_dt'); vieja['id'] += 500
    for n in (mia, ajena, vieja):
        n['lamina'] = 'dt_raya'
    antes = [_img(NV.foto(n, 300, 200)) for n in (mia, ajena, vieja)]
    T.guardar(e, dict(T.ficha(e), pelo='afro', color='rubio', barba='larga')); L.poner_mi_tecnico(e)
    despues = [_img(NV.foto(n, 300, 200)) for n in (mia, ajena, vieja)]
    assert antes[0] != despues[0] and antes[1] == despues[1] and antes[2] != despues[2]


def test_quien_habla_en_la_rueda():
    e = _carrera(); mi = e['mi_equipo']; salen = {}
    for i in range(300):
        conf = {'clave': f"p{i}", 'fase': 'pre', 'motivo': 'clasico', 'rival': 'Rival FC', 'club': mi.nombre, 'pregunta': PR._q("a", "b", "c", "d", "e"),
                'jugador': '', 'jugador_id': '', 'respuesta': None, 'resultado': None, 'marcador': None, 'rival_id': ''}
        otra = dict(PR._sentar(e, dict(conf), None)); PR._sentar(e, conf, None)
        assert conf == otra; salen[conf['habla']] = salen.get(conf['habla'], 0) + 1
        assert (conf['habla'] == 'dt') == (not conf['orador'])
        if conf['habla'] == 'jugador':
            assert PR.orador(e, conf) in mi.jugadores and conf['pregunta']['texto'] != 'a'
    assert set(salen) == {'dt', 'jugador', 'dos'} and salen['dt'] > salen['dos'], salen
    for motivo in ('titulo', 'descendido', 'figura'):               # eso lo explica el técnico
        for i in range(60):
            assert PR._sentar(e, dict(conf, clave=f"q{i}", motivo=motivo), None)['habla'] != 'jugador'


def test_el_banco_del_jugador():
    for grupo in PR.BANCO_JUGADOR.values():
        for q in grupo:
            assert set(q['respuestas']) == {'motivador', 'provocador', 'humilde', 'agresivo'}
            for t in (q['texto'], *q['respuestas'].values()):
                assert '{' not in t.replace('{rival}', '').replace('{club}', '') and len(t) < 110, t


def test_la_noticia_dice_quien_hablo():
    for habla in ('dt', 'jugador', 'dos'):
        e = _carrera(); mi = e['mi_equipo']; j = mi.jugadores[5]
        conf = {'clave': habla, 'fase': 'pre', 'motivo': 'clasico', 'rival': 'Rival FC', 'club': mi.nombre, 'pregunta': PR._q("a", "b", "c", "d", "e"),
                'jugador': '', 'jugador_id': '', 'respuesta': None, 'habla': habla, 'orador': '' if habla == 'dt' else j.nombre_completo,
                'orador_id': '' if habla == 'dt' else str(j.id), 'rival_id': ''}
        e['prensa_overlay'] = conf; PO.dibujar(screen, e)
        gente = PO.quienes(e, conf); assert len(gente) == (2 if habla == 'dos' else 1)
        assert PR.responder(e, conf, 'humilde')['texto'] == 'd'; PO.dibujar(screen, e)
        assert not PR.siguiente(e); PO.dibujar(screen, e)               # la noticia sale al cerrar la rueda
        n = N.lista(e)[0]
        assert n['lamina'] == 'rueda_prensa' and n['lamina_datos']['habla'] == habla
        assert (j.nombre_completo in n['cuerpo']) == (habla == 'jugador') and ('el DT de' in n['cuerpo']) == (habla != 'jugador')
        json.dumps(n); NV.foto(n, 300, 200)
        assert PR._prensa(e)['ultimo_en_hablar'] == habla


def test_al_crear_la_carrera():
    from alpha_football.ui import menu, menu_pasos
    base = _carrera(); equipo = base['mi_equipo']
    e = {'menu_step': 'dt_setup', 'pending_equipo': equipo, 'selected_liga_obj': base['liga'], 'dt_nombre': 'Nuevo Profe', 'dt_nac_sel': 'Colombia',
         'dt_focus': 'name', 'current_screen': 'menu'}
    pygame.event.clear(); pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=menu_pasos.R_DT_CONFIRMAR.center))
    assert menu.render(screen, e) == 'tecnico_screen'
    S.render(screen, e); _clic(e, S.rect_campo(0).center); _clic(e, S.rects_opciones(8)[7].center)
    assert _tecla(e, pygame.K_ESCAPE) == 'menu' and not e.get('dt_empezar'), 'volver no empieza la carrera'
    pygame.event.clear(); menu.render(screen, e); assert e['menu_step'] == 'dt_setup' and e.get('mi_equipo') is None
    e['tecnico_retorno'] = 'menu'; S.render(screen, e); assert e['tecnico_ficha']['piel'] == 7
    assert _clic(e, S.R_GUARDAR.center) == 'menu' and e['tecnico_borrador']['piel'] == 7 and e['menu_step'] == 'dt_setup'
    pygame.event.clear(); assert menu.render(screen, e) == 'contrato_dt_screen'
    assert e['mi_equipo'] is equipo and T.ficha(e)['piel'] == 7 and 'tecnico_borrador' not in e


if __name__ == '__main__':
    fallas = 0
    for k, t in sorted((k, v) for k, v in globals().items() if k.startswith('test_') and callable(v)):
        try:
            t(); print(f"  {k}: OK")
        except Exception as ex:
            import traceback; traceback.print_exc(); fallas += 1; print(f"  {k}: FALLÓ {ex!r}")
    sys.exit(1 if fallas else 0)
