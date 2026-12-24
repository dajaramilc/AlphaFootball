"""El segundo entrenador en el partido en vivo: lee, aconseja, se le hace caso y no piensa en cada cuadro.
Uso: python tests/test_segundo_entrenador.py"""
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import test_presentacion_v410 as T
from alpha_football import ordenes as O
from alpha_football.ui import match_screen as MS
from alpha_football.ui import navegacion
from alpha_football.ui import partido_visual as PV

screen = T.screen
CAMBIO = {'linea': 1}
CONSEJO = {'cambio': CAMBIO, 'titulo': "Adelantemos la línea", 'porque': "necesitamos llegar más", 'mejora': 2}


def _partido():
    """Un partido en el minuto 10, sin nada por delante y con el reloj quieto."""
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    e['sim_eventos'], e['sim_minuto'], e['sim_pausa_hasta'], e['sim_flash_goles'] = [], 10, 0, 0
    e['mi_equipo'].estilo_dt, e['mi_equipo'].ordenes = 'anchelottismo', {}
    _cuadro(e)
    return e, lado


def _cuadro(e, *eventos):
    e['sim_last_tick'] = pygame.time.get_ticks()
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    navegacion.empezar()
    MS.render(screen, e)


def _con_banca(consejos, prueba):
    """Corre `prueba(llamadas)` con un segundo entrenador que siempre dice lo mismo."""
    llamadas, vieja = [], O.banca

    def banca(*a):
        llamadas.append(a)
        return {'lectura': ["Están metidos atrás."], 'consejos': list(consejos), 'puede_doler': []}
    O.banca = banca
    try:
        prueba(llamadas)
    finally:
        O.banca = vieja


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='')


def _clic(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_piensa_solo_cuando_cambia_algo():
    def prueba(llamadas):
        e, lado = _partido()
        otro = 'v' if lado == 'l' else 'l'
        n = len(llamadas)
        assert n >= 1 and llamadas[-1][3] == lado
        for _ in range(8):
            _cuadro(e)
        assert len(llamadas) == n, "pensó de nuevo sin que pasara nada"
        e['sim_goles_' + otro] += 1
        _cuadro(e)
        assert len(llamadas) == n + 1 and llamadas[-1][4] == -1                       # vamos perdiendo
        e['sim_ctx'].planes[otro] = {'presion': 1}
        _cuadro(e)
        assert len(llamadas) == n + 2
        e['sim_ctx'].en_cancha[otro] = e['sim_ctx'].en_cancha[otro][:-1]               # un expulsado o un cambio
        _cuadro(e)
        assert len(llamadas) == n + 3
        e['sim_minuto'] += MS.MINUTOS_BANCA
        _cuadro(e)
        assert len(llamadas) == n + 4
    _con_banca([CONSEJO], prueba)


def test_hacerle_caso_con_tecla_clic_y_control():
    def prueba(_llamadas):
        for modo in ('tecla', 'clic', 'segundo'):
            e, _lado = _partido()
            mi, viejos = e['mi_equipo'], MS._resimular
            desde = []
            MS._resimular = lambda *a, **k: (desde.append(a[4]), viejos(*a, **k))
            try:
                _cuadro(e, {'tecla': _tecla(pygame.K_6), 'clic': _clic(PV.rects_consejo()[0].center), 'segundo': _tecla(pygame.K_7)}[modo])
            finally:
                MS._resimular = viejos
            assert desde == [10] and mi.ordenes == ({'ritmo': 1} if modo == 'segundo' else CAMBIO), (modo, desde, mi.ordenes)
            assert any(c.startswith("Min 10: » DT: ") for c in e['sim_comentarios'])
        # con el control se llega a los dos botones
        e, _lado = _partido()
        rects = [b['rect'] for b in navegacion._cuadro.blancos]
        assert all(r in rects for r in PV.rects_consejo())
    _con_banca([CONSEJO, {**CONSEJO, 'cambio': {'ritmo': 1}, 'titulo': "Balón largo a la espalda"}], prueba)


def test_sin_consejos_no_hay_botones():
    def prueba(_llamadas):
        e, _lado = _partido()
        _cuadro(e, _tecla(pygame.K_6), _clic(PV.rects_consejo()[0].center))
        assert e['mi_equipo'].ordenes == {}
        assert not any(b['rect'] in PV.rects_consejo() for b in navegacion._cuadro.blancos)
    _con_banca([], prueba)


def test_el_plan_del_rival_va_al_relato_y_avisa():
    e, lado = _partido()
    otro, ctx = 'v' if lado == 'l' else 'l', e['sim_ctx']
    e['sim_eventos'] = [{'minuto': 11, 'tipo': 'plan', 'lado': otro, 'equipo_id': ctx.ids_equipo[otro], 'cambio': {'presion': 1},
                         'detalle': "El DT manda a morder arriba."}]
    e['sim_last_tick'] = -10 ** 9
    pygame.event.clear()
    MS.render(screen, e)
    linea = "Min 11: El DT manda a morder arriba."
    assert linea in e['sim_comentarios'] and e['sim_filas'][linea] == 'plan'
    assert ctx.planes[otro]['presion'] == 1 and e['sim_cambiaron'] == 11
    cabecera = (PV.R_SEGUNDO.right - 10, PV.R_SEGUNDO.y + 14)
    _cuadro(e)
    assert screen.get_at(cabecera)[:3] == PV.M.ROJO
    e['sim_minuto'] = 11 + MS.MINUTOS_AVISO_PLAN + 1
    _cuadro(e)
    assert screen.get_at(cabecera)[:3] == PV.M.TINTA


def test_las_ordenes_valen_solo_este_partido():
    e, _lado = _partido()
    mi = e['mi_equipo']
    antes = {'esquina': 'corto'}
    foto = {**e['sim_alin_partido'], 'ordenes': dict(antes)}
    mi.ordenes = dict(antes)
    O.aplicar(mi, CAMBIO)
    assert mi.ordenes == {**antes, **CAMBIO}
    MS._restaurar_alineacion(mi, mi.alineacion_activa, foto)
    assert mi.ordenes == antes


def test_no_tapa_nada():
    zonas = [PV.R_MARCADOR, PV.R_VINETA, PV.R_TRANSMISION, PV.R_VELOCIDAD, PV.R_TACTICA, PV.R_RIVAL, PV.R_NUMEROS, *PV.rects_mentalidad()]
    assert not any(PV.R_SEGUNDO.colliderect(z) for z in zonas)
    assert all(PV.R_SEGUNDO.contains(r) for r in PV.rects_consejo())
    todos = zonas + PV.rects_velocidad()
    assert all(pygame.Rect(0, 0, 1280, 720).contains(z) for z in todos)


if __name__ == '__main__':
    mal = 0
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in pruebas:
        try:
            f()
            print("OK", n)
        except Exception as ex:
            mal += 1
            import traceback
            traceback.print_exc()
            print("FALLO", n, ex)
    print(f"{len(pruebas) - mal}/{len(pruebas)} tests pasaron")
    sys.exit(1 if mal else 0)
