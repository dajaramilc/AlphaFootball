"""Sin cambios, una lesión te da uno extra: uno por partido, solo para el lesionado, y también al rival."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_energia_0426 import _dos_clubes   # noqa: E402 (arma pygame)
import pygame
from alpha_football import engine as EN, partido_ctx as PC
from alpha_football.ui import match_screen as MS, partido_visual as PV


def _ctx(auto_l):
    a, b = _dos_clubes()
    return a, b, PC.nuevo_estado(a, b, EN._once_titular(a), EN._once_titular(b), auto_l, True)


def _lesionar(ctx, eq, lado, m):
    j = next(x for x in ctx.en_cancha[lado] if x.posicion != 'POR')
    PC.aplicar_evento(ctx, {'tipo': 'lesion', 'minuto': m, 'lado': lado, 'equipo_id': eq.id, 'jugador': j, 'jugador_id': j.id, 'dias': 5})
    return j


def test_la_ia_usa_el_extra_una_sola_vez():
    a, b, ctx = _ctx(True)
    ctx.cambios['l'] = PC.MAX_CAMBIOS
    evs = []
    j = _lesionar(ctx, a, 'l', 70)
    assert len(ctx.en_cancha['l']) == 10
    EN._relevo_lesion(ctx, evs, 'l', a, 70, j)
    assert len(ctx.en_cancha['l']) == 11 and evs[0]['extra'] and 'extra' in evs[0]['detalle']
    assert ctx.cambios['l'] == ctx.tope('l') == PC.MAX_CAMBIOS + 1 and ctx.tope('v') == PC.MAX_CAMBIOS
    assert ctx.copia().extra_lesion == {'l'}
    j = _lesionar(ctx, a, 'l', 80)
    EN._relevo_lesion(ctx, evs, 'l', a, 80, j)
    assert len(ctx.en_cancha['l']) == 10 and len(evs) == 1, "el segundo lesionado ya no tiene relevo"
    ctx.a_la_prorroga()
    assert ctx.cambios['l'] < ctx.tope('l'), "la prórroga sigue dando el suyo"


def test_con_cambios_no_se_gasta_el_extra():
    a, b, ctx = _ctx(True)
    evs = []
    EN._relevo_lesion(ctx, evs, 'l', a, 30, _lesionar(ctx, a, 'l', 30))
    assert not evs[0]['extra'] and not ctx.extra_lesion


def test_el_tuyo_se_elige_en_la_ventana():
    a, b, ctx = _ctx(False)
    ctx.cambios['l'] = PC.MAX_CAMBIOS
    e = {'mi_equipo': a, 'sim_ctx': ctx, 'sim_subs_realizadas': PC.MAX_CAMBIOS, 'sim_minuto': 70, 'sim_eventos': [],
         'sim_eventos_procesados': [], 'sim_comentarios': [], 'sim_fin': 93, 'sim_goles_l': 0, 'sim_goles_v': 0, 'sim_estado': 'segundo_tiempo'}
    from alpha_football.models import alineacion_por_defecto
    a.alineacion_activa = alineacion_por_defecto(a)
    ctx.en_cancha['l'] = list(EN._once_titular(a))
    j = _lesionar(ctx, a, 'l', 70)
    assert ctx.puede_relevar('l', PC.MAX_CAMBIOS)
    e['sim_cambio_forzado'], e['sim_cambio_sel'] = PC.clave(j), 0
    pantalla = pygame.display.get_surface() or pygame.display.set_mode((1280, 720))
    MS_f = next(getattr(MS, n) for n in dir(MS) if n.endswith('cambio_forzado') and callable(getattr(MS, n)))
    MS_f(pantalla, e, a, b, a, [pygame.K_RETURN], None, (0, 0))
    assert e['sim_subs_realizadas'] == PC.MAX_CAMBIOS + 1 and len(ctx.en_cancha['l']) == 11
    assert ctx.extra_lesion == {'l'} and ctx.tope_usuario == PC.MAX_CAMBIOS + 1
    assert not ctx.puede_relevar('l', e['sim_subs_realizadas'])


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
