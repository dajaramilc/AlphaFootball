"""Conversaciones del vestuario: 40 decisiones y 30 charlas sueltas en formato chat."""
import sys, os, random, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None

from alpha_football import correo as C, eventos as EV, eventos_chat as CH, noticias as N
from test_eventos import _base   # noqa: E402
from alpha_football.ui.league_screen import inicializar_calendario_liga   # noqa: E402

CLASES = {'moral', 'energia', 'forma', 'sancion', 'lesion', 'progreso', 'dinero', 'confianza', 'texto', 'azar', 'promesa', 'capitan'}
FOTOS = {'', 'pelota', 'perro', 'comida', 'botin', 'camiseta', 'avion', 'playa', 'meme'}


def _mundo():
    """Estado con todo lo que despierta las condiciones y las elecciones."""
    e = _base()
    js = e['mi_equipo'].jugadores
    js[0].edad, js[1].edad = 19, 33
    for j in js[2:5]:
        j.jornadas_sin_jugar = 4
    js[5].lesion_dias = 14
    js[6].personalidad = 'polemico'
    js[7].nacionalidad = 'Japón'
    js[8].posicion, js[9].posicion = 'DEL', 'DEL'
    e['liga'].calendario = []
    inicializar_calendario_liga(e['liga'])
    return e


def test_catalogo():
    assert len(CH.DECISIONES) == 40 and len(CH.CHARLAS) == 33
    ids = [ev['id'] for ev in CH.DECISIONES + CH.CHARLAS]
    assert len(set(ids)) == 73 and not set(ids) & set(EV.POR_ID)
    quienes = {ev['quien'] for ev in CH.DECISIONES}
    assert {'jugador', 'rep', 'utilero', 'presidente', 'hincha', 'familia', 'mama', 'dt'} <= quienes
    for ev in CH.DECISIONES:
        assert len(ev['formas']) == 3 and 2 <= len(ev['opciones']) <= 4, ev['id']
        assert ev['opciones'][ev['defecto']]['texto'] == CH.VISTO and ev['opciones'][ev['defecto']]['digo'] == ''
    for ev in CH.CHARLAS:
        assert 2 <= len(ev['opciones']) <= 3, ev['id']
    for ev in CH.DECISIONES + CH.CHARLAS:
        assert ev['foto'] in FOTOS
        for forma in ev['formas']:
            assert 2 <= len(forma) <= 5 and all(g and '—' not in g and '…' not in g for g in forma), ev['id']
        for op in ev['opciones']:
            assert len(op['texto']) <= 24 and op['texto'] == op['texto'].upper(), op['texto']
            assert 1 <= len(op['contesta']) <= 3 and op['efectos']
            if ev in CH.DECISIONES:
                assert op['titular'] and op['noticia']
            for ef in op['efectos']:
                assert ef[0] in CLASES, (ev['id'], ef)
                if ev in CH.CHARLAS and ef[0] == 'moral':
                    assert 1 <= abs(ef[2]) <= 3, (ev['id'], ef)
                if ev in CH.CHARLAS:
                    assert ef[0] == 'moral', (ev['id'], ef)


def test_cada_decision_manda_chat_y_cada_opcion_se_aplica():
    for ev in CH.DECISIONES:
        for i in range(len(ev['opciones'])):
            e = _mundo()
            e['mi_equipo'].jugadores[5].lesion_dias = 14
            m = EV.sortear(e, random.Random(i + 3), forzar=ev['id'])
            assert m, ev['id']
            evd = m['evento']
            assert m['canal'] == 'mensaje' and m['contacto']['clave'] and m['contacto']['nombre'] and m['contacto']['rol']
            assert m['cuerpo'] == "\n".join(m['globos']) and 2 <= len(m['globos']) <= 5
            assert len(evd['digo']) == len(evd['contesta']) == len(evd['opciones'])
            assert '{' not in json.dumps(m['globos'] + evd['digo'] + evd['contesta'] + [m['asunto']])
            assert EV.pendiente(e) is m
            lineas = EV.resolver(e, m['id'], i, random.Random(1))
            assert lineas and evd['resuelto'] == i
            n = EV.noticias(e)[0]
            assert '{' not in n['titular'] + n['cuerpo'] and '…' not in n['titular'], (ev['id'], n['titular'])
            json.dumps(e['datos_carrera'])


def test_titulares_caben_con_nombres_largos():
    for ev in CH.DECISIONES + CH.CHARLAS:                      # los nombres más largos del juego: 27 letras
        for op in ev['opciones']:
            if op.get('titular'):
                t = op['titular'].format(j='x' * 27, club='y' * 27)
                assert len(t) <= N.MAX_TITULAR, (ev['id'], op['titular'])


def test_efectos_que_dice_el_texto():
    e = _mundo()
    m = EV.sortear(e, random.Random(1), forzar='chat_boda')
    j = next(x for x in e['mi_equipo'].jugadores if x.id == m['evento']['protagonistas'][0])
    EV.resolver(e, m['id'], 0)
    assert j.lesion_dias == 7 and j.moral == 82                      # permiso: se pierde una semana
    e = _mundo()
    m = EV.sortear(e, random.Random(1), forzar='chat_veterano_renovar')
    EV.resolver(e, m['id'], 0)
    assert e['datos_carrera']['promesas'][0]['tipo'] == 'aumento'
    e = _mundo()
    m = EV.sortear(e, random.Random(1), forzar='chat_suplente_minutos')
    EV.resolver(e, m['id'], 0)
    assert e['datos_carrera']['promesas'][0]['tipo'] == 'minutos'


def _charlas_que_salen(e, veces=60):
    vistas = set()
    for s in range(veces):
        ctx = CH.contexto(e)
        for ev in CH.CHARLAS:
            if ev['cond'](ctx):
                vistas.add(ev['id'])
    return vistas


def test_condiciones_partida_nueva_y_vieja():
    e = _base()
    nuevas = _charlas_que_salen(e, 1)
    assert 'ch_victoria' not in nuevas and 'ch_doblete' not in nuevas and 'ch_regreso' not in nuevas
    e['datos_carrera'] = {'chat': None, 'ult_res': None, 'historial_pases': None}     # partida vieja o rota
    assert CH.cierre_charlas(e, random.Random(1), forzar=2) is not None
    json.dumps(e['datos_carrera'])
    assert CH.cierre_charlas({'datos_carrera': {}}, random.Random(1)) == []


def _jugar(e, gf, gc, jornada):
    mi = e['mi_equipo']
    p = next(x for x in e['liga'].calendario if x.jornada == jornada and mi.id in (x.local_id, x.visitante_id))
    casa = p.local_id == mi.id
    p.jugado, p.goles_local, p.goles_visitante = True, (gf if casa else gc), (gc if casa else gf)
    e['liga'].jornada_actual = jornada + 1


def test_condiciones_a_mitad_de_temporada():
    e = _mundo()
    js = e['mi_equipo'].jugadores
    CH.cierre_charlas(e, random.Random(1), forzar=0)             # foto de partida
    _jugar(e, 4, 0, 1)
    js[8].goles += 2
    js[5].lesion_dias = 0
    e['datos_carrera']['ult_res'] = ['G', 'G']
    e['datos_carrera']['historial_pases'] = [
        {'temporada': 1, 'jornada': 2, 'jugador': 'Nuevo Fichaje', 'posicion': 'DEL', 'de': 'x', 'a': e['mi_equipo'].nombre, 'propio': True},
        {'temporada': 1, 'jornada': 2, 'jugador': 'Se Fue', 'posicion': 'DEF', 'de': e['mi_equipo'].nombre, 'a': 'x', 'propio': True}]
    salen = _charlas_que_salen(e, 1)
    for ident in ('ch_victoria', 'ch_goleada_favor', 'ch_racha_buena', 'ch_doblete', 'ch_regreso', 'ch_refuerzo', 'ch_vendido'):
        assert ident in salen, (ident, salen)
    assert 'ch_derrota' not in salen and 'ch_goleada_contra' not in salen


def test_limites_por_jornada_y_enfriamiento():
    e = _mundo()
    _jugar(e, 1, 0, 1)
    azar, total, ultima = random.Random(5), 0, {}
    for n in range(1, 121):
        nuevas = CH.cierre_charlas(e, azar)
        assert len(nuevas) <= 2
        claves = [m['contacto']['clave'] for m in nuevas]
        assert len(set(claves)) == len(claves)
        for m in nuevas:
            ident = m['evento']['id']
            assert n - ultima.get(ident, -99) >= CH.ENFRIAMIENTO_CHARLA, ident
            ultima[ident] = n
        total += len(nuevas)
        EV.resolver_pendientes(e, random.Random(1))      # si no contestas, esperan y dejan de llegar
    assert 0.7 <= total / 120 <= 1.3, total / 120      # mundo quieto; en la simulación de temporadas da ~0,95


def test_charla_no_bloquea_y_se_cierra_en_visto():
    e = _mundo()
    _jugar(e, 1, 0, 1)
    charlas = CH.cierre_charlas(e, random.Random(2), forzar=2)
    assert len(charlas) == 2 and EV.pendiente(e) is None
    m = EV.sortear(e, random.Random(1), forzar='chat_boda')
    assert m and EV.pendiente(e) is m
    antes = len(EV.noticias(e))
    EV.resolver_pendientes(e, random.Random(1))
    assert all(c['evento']['resuelto'] == -1 and "visto" in c['evento']['resumen'][0] for c in charlas)
    assert len(EV.noticias(e)) == antes + 1                      # solo la decisión deja noticia
    assert EV.resolver(e, charlas[0]['id'], 0) == []             # ya cerrada


def test_las_charlas_esperan_y_no_se_amontonan():
    e = _mundo()
    for s in range(30):
        EV.cierre_jornada(e, random.Random(s))
    abiertas = [m for m in C.bandeja(e) if (m.get('evento') or {}).get('charla')]
    claves = [m['contacto']['clave'] for m in abiertas]
    assert len(abiertas) == CH.MAX_CHARLAS_ABIERTAS and len(set(claves)) == len(claves), claves
    assert all(m['evento']['resuelto'] is None for m in abiertas)


def test_cada_opcion_de_charla_se_aplica():
    e = _mundo()
    for ev in CH.CHARLAS:
        for i in range(len(ev['opciones'])):
            e = _mundo()
            prot = [e['mi_equipo'].jugadores[0]] if ev['quien'] == 'jugador' else []
            m = CH.enviar(e, ev, prot, random.Random(1), charla=True)
            assert '{' not in json.dumps(m['globos'] + m['evento']['digo'] + m['evento']['contesta'])
            assert EV.resolver(e, m['id'], i, random.Random(1)), (ev['id'], i)
            assert m['evento']['resuelto'] == i
            assert len(EV.noticias(e)) == (1 if ev['opciones'][i].get('titular') else 0)


def test_cierre_de_jornada_y_json():
    e = _mundo()
    for s in range(15):
        EV.cierre_jornada(e, random.Random(s))
    assert any(m.get('contacto') for m in C.bandeja(e))
    d = json.loads(json.dumps(e['datos_carrera']))
    assert d['chat']['n'] == 15 and d['chat']['foto']


def test_visto_de_contacto_sin_jugador_no_le_cuesta_a_nadie():
    e = _mundo()
    ev = next(x for x in CH.CHARLAS if x['quien'] == 'utilero')
    m = CH.enviar(e, ev, [], random.Random(1), charla=True)
    antes = sum(j.moral for j in e['mi_equipo'].jugadores)
    EV.resolver_pendientes(e, random.Random(1))
    assert sum(j.moral for j in e['mi_equipo'].jugadores) == antes
    assert m['evento']['resuelto'] == -1 and not EV.noticias(e)


def test_balance_tres_temporadas():
    decisiones, cierre = CH.DECISIONES, CH.cierre_charlas
    def simular(semilla, nuevo):
        e = _mundo()
        azar, resultados = random.Random(semilla), random.Random(semilla + 1000)
        CH.DECISIONES = decisiones if nuevo else []
        CH.cierre_charlas = cierre if nuevo else lambda *a, **k: []
        for temporada in range(1, 4):
            e['temporada'] = temporada
            for p in e['liga'].calendario:
                p.jugado = False
            for jornada in range(1, 23):
                _jugar(e, resultados.randrange(4), resultados.randrange(4), jornada)
                EV.cierre_jornada(e, azar)
                for m in list(C.bandeja(e)):
                    ev = m.get('evento') or {}
                    if ev and ev.get('resuelto') is None:
                        EV.resolver(e, m['id'], azar.randrange(len(ev['opciones'])), azar)
        return sum(j.moral for j in e['mi_equipo'].jugadores) / len(e['mi_equipo'].jugadores)
    try:
        diferencias = [simular(s, True) - simular(s, False) for s in range(12)]
    finally:
        CH.DECISIONES, CH.cierre_charlas = decisiones, cierre
    media = sum(diferencias) / len(diferencias)
    print(f'  diferencia de moral media en tres temporadas: {media:+.2f}')
    assert abs(media) < 3


def test_borrar_un_chat_lo_deja_en_visto():
    """Borrar no puede aceptar por ti la primera opción."""
    from alpha_football import chats
    e = _mundo()
    msg = EV.sortear(e, random.Random(1), forzar='chat_lesionado_volver')
    evd = msg['evento']
    chats.borrar(e, {'mensajes': [msg]})
    assert evd['resuelto'] == CH.POR_ID['chat_lesionado_volver']['defecto'] and msg not in C.bandeja(e)


def test_el_que_ya_sano_no_se_arriesga():
    e = _mundo()
    msg = EV.sortear(e, random.Random(1), forzar='chat_lesionado_volver')
    j = EV.protagonistas(e, msg['evento'])[0]
    j.lesion_dias = 0
    EV.resolver(e, msg['id'], 1, random.Random(1))
    assert msg['evento']['resuelto'] == -1 and j.lesion_dias == 0


def test_un_fichaje_con_el_mismo_id_no_hereda_el_asunto():
    e = _mundo()
    msg = EV.sortear(e, random.Random(1), forzar='chat_penal_mio')
    j = EV.protagonistas(e, msg['evento'])[0]
    j.nombre, j.apellido, moral = 'Otro', 'Distinto', j.moral          # ocupa su id en el plantel
    EV.resolver(e, msg['id'], 0, random.Random(1))
    assert msg['evento']['resuelto'] == -1 and j.moral == moral and not C.vigente(e, msg)


def test_lo_que_dijiste_en_la_rueda_llega_al_chat():
    e = _mundo()
    j = e['mi_equipo'].jugadores[3]
    N.publicar(e, 'otro', "El DT habló", f"El DT dijo: «{j.apellido} es clave»", 2, clave='prensa:x:post')
    assert j in CH._mencionados(e, e['mi_equipo'].jugadores)[0]


if __name__ == '__main__':
    import arranque
    arranque.correr(globals())
