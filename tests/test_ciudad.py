"""Ciudad deportiva: lógica, efectos, guardado, dos temporadas y recorrido de la pantalla con teclado y ratón."""
import sys, os, json, random
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_AQUI))
sys.path.insert(0, _AQUI)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None

from alpha_football import ciudad as C, finanzas as F, energia as EN, cantera as CA, calendario as CAL
from alpha_football.models import EstadoJuego
from alpha_football.ui import ciudad_screen as S, ciudad_dibujo as D, navegacion as NAV, ayuda, salto_rapido
from test_calendario import _e


def rico(tipo='premier', idx=0, caja=900_000_000):
    e = _e(tipo, idx)
    C.asegurar(e)
    e['mi_equipo'].balance = caja
    return e


def parejo(e, n):
    """Deja las siete en nivel n tanto de herencia como de hoy (club «típico»)."""
    c = C.asegurar(e)
    for k in C.ORDEN:
        c['nivel'][k] = c['ref'][k] = n


def saltar(e, dias):
    """Hace como si hubieran pasado `dias` de calendario sobre las obras en curso."""
    from datetime import date, timedelta
    for o in C.asegurar(e)['obras']:
        o['ultimo'] = (date.fromisoformat(o['ultimo']) - timedelta(days=dias)).isoformat()
    C.revisar_jornada(e, random.Random(5))


def test_nivel_tipico_no_cambia_nada():
    for tipo, idx in (('premier', 0), ('premier', 11), ('betplay', 0)):
        e = _e(tipo, idx)
        c = C.asegurar(e)
        assert set(c['nivel']) == set(C.ORDEN) and all(1 <= v <= 4 for v in c['nivel'].values())
        for efecto in ('taquilla', 'empuje', 'desarrollo', 'recuperacion', 'lesion_dias', 'lesion_prob',
                       'camisetas', 'patrocinio'):
            assert C.factor(e, efecto) == 1.0, (tipo, efecto)
        assert all(C.extra(e, k) == 0 for k in C.ORDEN) and C.mantenimiento_anual(e) == 0
    print("  nivel típico: factores 1.0 y sin mantenimiento: OK")


def test_construir_reglas_y_efectos():
    e = rico()
    parejo(e, 3)
    mi = e['mi_equipo']
    precio, antes = C.costo(e, 'estadio'), mi.balance
    ok, msg = C.construir(e, 'estadio')
    assert ok, msg
    assert mi.balance == antes - precio and F.libro(e)['obras'] == precio
    assert not C.construir(e, 'estadio')[0], "no dos veces el mismo"
    assert C.construir(e, 'gimnasio')[0]
    ok, motivo = C.puede_construir(e, 'clinica')
    assert not ok and motivo, "máximo dos obras"
    assert C.nivel(e, 'estadio') == 3
    saltar(e, 400)
    assert C.nivel(e, 'estadio') == 4 and C.nivel(e, 'gimnasio') == 4 and not C.asegurar(e)['obras']
    assert C.factor(e, 'taquilla') > 1 and C.factor(e, 'empuje') > 1 and C.factor(e, 'recuperacion') > 1
    assert C.mantenimiento_anual(e) > 0
    asuntos = [m.get('asunto', '') for m in e['datos_carrera']['correo']]
    assert 'Obra terminada: Estadio' in asuntos and 'Obra terminada: Gimnasio' in asuntos, asuntos
    j = mi.jugadores[0]
    C.marcar(e)
    assert j.f_gimnasio > 1
    saldo = mi.balance
    r = F.procesar_jornada(e, True, 1, 0)
    assert r['mantenimiento'] > 0 and F.libro(e)['mantenimiento'] == r['mantenimiento']
    assert mi.balance < saldo + r['taquilla'] + r['patrocinio'] + 10 ** 8

    for k in C.ORDEN:
        C.asegurar(e)['nivel'][k] = 5
    C.marcar(e)
    assert C.costo(e, 'estadio') == 0 and not C.puede_construir(e, 'estadio')[0]
    assert j.f_campo > 1 and j.f_clinica_prob < 1 and EN.dias_con_clinica(j, 30) < 30
    plus = C.extra(e, 'academia')
    assert plus == 2
    con = CA.generar_canterano(e, mi, random.Random(3))
    C.asegurar(e)['nivel']['academia'] = C.asegurar(e)['ref']['academia']
    normal = CA.generar_canterano(e, mi, random.Random(3))
    assert con.potencial >= normal.potencial and con.overall >= normal.overall, (con.overall, normal.overall)
    C.asegurar(e)['nivel']['academia'] = 5
    C.desmarcar(mi)
    assert not hasattr(j, 'f_campo')

    pobre = rico(caja=10)
    assert not C.construir(pobre, 'academia')[0] and pobre['mi_equipo'].balance == 10
    print("  construir, límites, efectos y mantenimiento: OK")


def test_ficha_y_partida_vieja():
    e = rico()
    for k in C.ORDEN:
        for n in range(1, 6):
            filas = C.efectos(e, k, n)
            assert filas and all(r and v for r, v in filas), (k, n)
        assert len(C.INSTALACIONES[k]['niveles']) == 5
    vieja = _e()
    vieja['datos_carrera'].pop('ciudad', None)
    assert C.factor(vieja, 'taquilla') == 1.0 and C.extra(vieja, 'academia') == 0
    C.revisar_jornada(vieja)
    assert C.nombre_club(vieja) in vieja['datos_carrera']['ciudad']
    vieja['datos_carrera']['ciudad'] = {C.nombre_club(vieja): {'nivel': 'roto'}}
    assert set(C.asegurar(vieja)['nivel']) == set(C.ORDEN)
    print("  textos de la ficha, partida vieja y datos rotos: OK")


def test_cambiar_de_club():
    e = rico()
    parejo(e, 3)
    primero = e['mi_equipo']
    assert C.construir(e, 'tienda')[0]
    saltar(e, 400)
    nombre = C.nombre_club(e)
    otro = e['liga'].equipos[5]
    C.desmarcar(primero)
    e['mi_equipo'] = otro
    assert C.nombre_club(e) != nombre and C.asegurar(e) is not None
    assert e['datos_carrera']['ciudad'][nombre]['nivel']['tienda'] == 4
    e['mi_equipo'] = primero
    assert C.nivel(e, 'tienda') == 4
    print("  cada club guarda su ciudad: OK")


def test_capataz_y_pedido():
    from alpha_football.directiva import confianza
    e = rico()
    parejo(e, 2)
    dc = e['datos_carrera']
    assert C.construir(e, 'academia')[0]
    o = C.obra_de(e, 'academia')
    o['retraso'], total = 20, o['total']                    # la obra mala suerte
    saltar(e, total // 2 + 1)
    assert C.obra_de(e, 'academia')['total'] == total + 20
    assert 'Retraso en la obra: Academia' in [m['asunto'] for m in dc['correo']]
    saltar(e, 400)
    assert C.nivel(e, 'academia') == 3

    class Si:                                               # la directiva siempre pide
        def random(self):
            return 0.0

        def choice(self, x):
            return x[0]

    e['liga'].jornada_actual = 3
    C.revisar_jornada(e, Si())
    p = C.pedido(e)
    assert p and p['a'] == C.nivel(e, p['k']) + 1, p
    antes = confianza(e)
    assert C.construir(e, p['k'])[0]
    saltar(e, 400)
    assert C.pedido(e) is None and confianza(e) == min(100, antes + C.PEDIDO_CONFIANZA)

    e['temporada'] += 1                                     # pide otra y esta vez no se le hace caso
    C.revisar_jornada(e, Si())
    assert C.pedido(e)
    antes = confianza(e)
    e['temporada'] += 1
    C.revisar_jornada(e, Si())
    assert confianza(e) == max(0, antes + C.PEDIDO_CASTIGO)

    dc['confianza'] = 90                                    # contenta: paga una parte, una vez al año
    k = next(k for k in C.ORDEN if C.puede_construir(e, k)[0])
    precio, ayudita, saldo = C.costo(e, k), C.ayuda_directiva(e, k), e['mi_equipo'].balance
    assert ayudita > 0 and C.construir(e, k)[0]
    assert e['mi_equipo'].balance == saldo - precio + ayudita
    assert all(C.ayuda_directiva(e, x) == 0 for x in C.ORDEN)
    print("  capataz, pedido de la directiva y ayuda: OK")


def test_guardado_y_dos_temporadas():
    from test_divisiones_v235 import nuevo_estado, jugar_temporada
    from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada
    random.seed(11)
    e = nuevo_estado()
    e['datos_carrera'] = {}
    CAL.inicializar_calendario_liga(e['liga']) if hasattr(CAL, 'inicializar_calendario_liga') else None
    C.asegurar(e)
    parejo(e, 2)
    e['mi_equipo'].balance = 200_000_000
    assert C.construir(e, 'estadio')[0] and C.construir(e, 'academia')[0]
    nombre = C.nombre_club(e)
    for _t in range(2):
        jugar_temporada(e, user_pts=20)
        C.revisar_jornada(e, random.Random(_t))
        avanzar_nueva_temporada(e)
        C.revisar_jornada(e, random.Random(_t))
    c = e['datos_carrera']['ciudad'][nombre]
    assert c['nivel']['estadio'] == 3 and c['nivel']['academia'] == 3 and not c['obras'], c
    e['mi_equipo'].balance = 100_000_000                  # la temporada nueva trae presupuesto nuevo
    ok, msg = C.construir(e, 'clinica')                    # y queda una obra a medias para el guardado
    assert ok, msg
    json.dumps(e['datos_carrera']['ciudad'])
    datos = {"ligas": [e['liga'].to_dict()], "equipo_usuario_id": e['mi_equipo'].id,
             "liga_usuario_id": e['liga'].tipo, "temporada": e['temporada'], **save.campos_divisiones(e)}
    vuelta = EstadoJuego.from_dict(json.loads(json.dumps(EstadoJuego.from_dict(datos).to_dict()))).to_dict()
    assert vuelta['datos_carrera']['ciudad'] == json.loads(json.dumps(e['datos_carrera']['ciudad']))
    print("  dos temporadas y guardar/cargar: OK")


def _cuadro(e, *eventos):
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    NAV.empezar()
    r = S.render(screen, e)
    NAV.terminar(screen, e, 'ciudad_screen')
    return r


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0)


def _clic(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_pantalla():
    e = rico()
    parejo(e, 2)
    e['ciudad_hora'] = 14
    assert _cuadro(e) is None and e['ciudad_sel'] == 'estadio'
    vistos = {'estadio'}
    for _ in range(3):
        for k in (pygame.K_LEFT, pygame.K_DOWN, pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_UP,
                  pygame.K_RIGHT, pygame.K_TAB):
            assert _cuadro(e, _tecla(k)) is None
            vistos.add(e['ciudad_sel'])
    assert vistos == set(C.ORDEN), vistos

    e['ciudad_sel'] = 'gimnasio'
    saldo = e['mi_equipo'].balance
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert e['ciudad_confirma']['k'] == 'gimnasio'
    _cuadro(e, _tecla(pygame.K_ESCAPE))
    assert 'ciudad_confirma' not in e and e['mi_equipo'].balance == saldo
    _cuadro(e, _tecla(pygame.K_c))
    _cuadro(e, _tecla(pygame.K_LEFT))
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert not C.asegurar(e)['obras'], "«todavía no» no construye"
    _cuadro(e, _tecla(pygame.K_RETURN))
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert C.obra_de(e, 'gimnasio') and e['mi_equipo'].balance < saldo

    for k in C.ORDEN:                                      # cada edificio se elige con el ratón
        _cuadro(e, _clic(S.rect_edificio(k).center))
        assert e['ciudad_sel'] == k, k
        assert S.R_PANO.contains(S.rect_edificio(k).clip(S.R_PANO))
    _cuadro(e, _clic(S.rect_edificio('clinica').center))
    _cuadro(e, _clic(S.R_CONSTRUIR.center))
    _cuadro(e, _clic(S.R_SI.center))
    assert C.obra_de(e, 'clinica') and len(C.asegurar(e)['obras']) == 2
    _cuadro(e, _clic(S.rect_edificio('tienda').center))
    _cuadro(e, _clic(S.R_CONSTRUIR.center))
    assert 'ciudad_confirma' not in e, "con dos obras no deja"

    for hora in (14, 23):
        for n in range(1, 6):
            parejo(e, n)
            e['ciudad_hora'] = hora
            assert _cuadro(e) is None
    e['animaciones'] = False
    _cuadro(e)
    una = pygame.image.tobytes(screen, 'RGB')
    pygame.time.wait(300)
    _cuadro(e)
    assert pygame.image.tobytes(screen, 'RGB') == una, "sin animaciones todo quieto"

    assert _cuadro(e, _tecla(pygame.K_ESCAPE)) == 'league_screen'
    assert _cuadro(e, _clic(pygame.Rect(S.M.R_VOLVER).center)) == 'league_screen'
    assert len(ayuda.items('ciudad_screen', e)) == 4
    assert any(p[2] == 'ciudad_screen' for p in salto_rapido.PANTALLAS)
    import main
    assert main.MODULOS_PANTALLA['ciudad_screen'] == 'alpha_football.ui.ciudad_screen'
    print("  pantalla: teclado, ratón, confirmación, niveles, noche, quieto, ayuda y salto: OK")


def test_equilibrio():
    """Ni regalado ni imposible: las obras cuestan una tajada seria y el retorno no paga todo en una temporada."""
    for tipo, idx in (('premier', 0), ('premier', 11), ('betplay', 0)):
        e = _e(tipo, idx)
        C.asegurar(e)
        mi = e['mi_equipo']
        base = F.base_ingresos(mi, e['liga'].tipo, 1)
        todo = 0
        for k in C.ORDEN:
            precio = C.costo(e, k)
            todo += precio
            assert 0 < precio <= 0.25 * base, (tipo, k, precio, base)
        parejo(e, 5)
        for k in C.ORDEN:
            C.asegurar(e)['ref'][k] = 3
        mant = C.mantenimiento_anual(e)
        assert 0 < mant < 0.07 * base
        gana = base * F.TAQUILLA_FRAC * (C.factor(e, 'taquilla') - 1) \
            + base * F.PATROCINIO_FRAC * (C.factor(e, 'patrocinio') - 1) \
            + F.ingreso_anual_camisetas(e) * (1 - 1 / C.factor(e, 'camisetas'))
        siguiente = todo
        assert gana < 0.25 * base and siguiente > gana
        print(f"    {mi.nombre}: base {base / 1e6:.1f}M, un nivel más en todo {todo / 1e6:.1f}M, "
              f"+2 en todo da {gana / 1e6:.1f}M/año y cuesta mantener {mant / 1e6:.1f}M/año")
    print("  equilibrio: OK")


if __name__ == '__main__':
    print("test_ciudad")
    test_nivel_tipico_no_cambia_nada()
    test_construir_reglas_y_efectos()
    test_ficha_y_partida_vieja()
    test_cambiar_de_club()
    test_capataz_y_pedido()
    test_guardado_y_dos_temporadas()
    test_pantalla()
    test_equilibrio()
    print("TODO OK")
