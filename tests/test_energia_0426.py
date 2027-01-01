"""v0.4.26.0: recuperación de energía fija por día (ítem 12) y energía de los clubes de la IA (ítem 18)."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
random.seed(26)
screen = pygame.display.set_mode((1280, 720))

from alpha_football import energia as E
from alpha_football.models import Jugador, Equipo, Liga
from alpha_football.ui.menu import load_league_teams


def jug(pos='MED', ovr=70, edad=25, res=60, **kw):
    return Jugador("Test", f"J{random.randint(0, 10**6)}", pos, ovr, ovr, ovr, ovr, ovr, edad=edad,
                   id=random.randint(10**6, 10**7), resistencia=res, **kw)


def _estado(jugadores, num_jornadas=22):
    eq = Equipo(nombre="Test FC", ciudad="C", estrellas=3.0, estilo_dt="cruyffismo", balance=1_000_000,
                jugadores=jugadores)
    liga = Liga(nombre="L", tipo="premier", equipos=[eq], num_jornadas=num_jornadas)
    return {'liga': liga, 'mi_equipo': eq, 'primera_division': {'premier': liga}, 'temporada': 1,
            'datos_carrera': {}}


# --- ítem 12: recuperación fija por día ------------------------------------------------------------

def test_la_recuperacion_diaria_es_fija_y_da_41_51_por_semana():
    assert abs(E.recuperacion(jug(res=40)) - 5.8) < 1e-9
    assert abs(E.recuperacion(jug(res=60)) - 6.3) < 1e-9
    assert abs(E.recuperacion(jug(res=80)) - 6.8) < 1e-9
    assert abs(E.recuperacion(jug(res=60, edad=33)) - 5.9) < 1e-9          # más de 30 años: −0.4 por día
    for res in (40, 60, 80, 99):
        semana = E.recuperacion(jug(res=res)) * 7
        assert 40 <= semana <= 52, (res, semana)


def test_17_dias_de_descanso_recuperan_mucho_mas_que_los_30_35_de_antes():
    j = jug(res=60)
    j.energia = 10
    E.recuperar(j, 17)
    assert j.energia >= 10 + 17 * 4.0 - 1e-9                              # antes: 26-34 en 17 días
    j.energia = 95
    E.recuperar(j, 17)
    assert j.energia == 100                                               # tope


def test_recuperar_todos_no_depende_de_la_duracion_de_la_temporada():
    ganancias = []
    for n in (20, 22, 38):
        j = jug(res=60)
        j.energia = 10
        e = _estado([j], num_jornadas=n)
        E.recuperar_todos(e, 17)
        ganancias.append(round(j.energia - 10, 6))
    assert ganancias[0] == ganancias[1] == ganancias[2] and abs(ganancias[0] - min(90, 17 * 6.3)) < 1e-6


def test_recuperar_todos_sin_dias_es_una_semana_y_con_cero_o_negativos_no_recupera():
    j = jug(res=60)
    e = _estado([j])
    j.energia = 10
    E.recuperar_todos(e)
    assert abs(j.energia - 10 - 6.3 * E.DIAS_SIN_CALENDARIO) < 1e-9
    j.energia = 10
    E.recuperar_todos(e, 0)
    E.recuperar_todos(e, -3)
    assert j.energia == 10


def test_un_partido_cansa_y_pide_cambios():
    bueno, flojo, arquero = jug(res=83), jug(res=68), jug('POR', res=68)
    assert E.energia_en_minuto(bueno, 60) >= E.UMBRAL_AMARILLO > E.energia_en_minuto(bueno, 75)      # el bueno aguanta una hora
    assert E.UMBRAL_ROJO < E.energia_en_minuto(bueno, 90) < 65
    assert E.energia_en_minuto(flojo, 90) < E.UMBRAL_ROJO < E.energia_en_minuto(flojo, 75)           # el flojo se funde al final
    assert E.energia_en_minuto(arquero, 90) > 75
    assert E.gasto_por_minuto(bueno) * 90 <= E.recuperacion(bueno) * 7                               # en una semana, como nuevo
    assert E.gasto_por_minuto(bueno) * 90 > E.recuperacion(bueno) * 3.5 + 10                         # cada tres días, no


# --- ítem 18: la IA también gasta energía, rinde menos cansada y rota ------------------------------

def test_los_clubes_de_la_ia_gastan_energia_en_sus_partidos():
    from alpha_football.engine import simular_partido
    liga = load_league_teams('premier')
    a, b = liga.equipos[0], liga.equipos[1]
    for j in a.jugadores + b.jugadores:
        j.energia = 100.0
    simular_partido(a, b, con_eventos_caoticos=False)
    for eq in (a, b):
        cansados = [j for j in eq.jugadores if j.energia < 100.0]
        assert len(cansados) >= 9, (eq.nombre, len(cansados))              # los titulares terminan cansados


def test_el_cansancio_baja_el_rendimiento_de_cualquier_jugador():
    j = jug(pos='DEL', ovr=75)
    j.energia = 100.0
    descansado = j.poder_ataque_efectivo()
    j.energia = 30.0
    assert j.poder_ataque_efectivo() < descansado * 0.95


def test_la_ia_rota_al_cansado_con_puntaje_once():
    from alpha_football.engine import _once_titular
    plantel = ([jug('POR', 80), jug('POR', 60)] + [jug('DEF', 70) for _ in range(5)]
               + [jug('MED', 70) for _ in range(4)]
               + [jug('DEL', 75), jug('DEL', 70), jug('DEL', 70), jug('DEL', 69)])
    estrella = plantel[-4]                                                 # el mejor delantero
    eq = Equipo(nombre="IA FC", ciudad="C", estrellas=3.0, estilo_dt="cruyffismo", balance=1_000_000,
                jugadores=plantel)                                         # sin alineación: la arma el motor
    assert getattr(eq, 'alineacion_activa', None) is None
    assert estrella in _once_titular(eq)                                   # descansado: juega
    estrella.energia = 10.0
    assert estrella not in _once_titular(eq)                               # cansado: entra el 4º delantero
    assert plantel[-1] in _once_titular(eq)


def test_la_barra_avisa_en_amarillo_antes_de_que_rinda_menos():
    from alpha_football.ui import manga as M
    assert [M.color_energia(e) for e in (100, 75, 74.9, 55, 54.9)] == [M.TINTA, M.TINTA, M.AMARILLO, M.AMARILLO, M.ROJO]
    assert E.factor_energia(74) == E.factor_energia(70) == 1.0 > E.factor_energia(69)


def _dos_clubes():
    liga = load_league_teams('premier')
    a, b = liga.equipos[0], liga.equipos[1]
    for j in a.jugadores + b.jugadores:
        j.energia, j.lesion_dias = 100.0, 0
    return a, b


def test_el_cansancio_pesa_dentro_del_mismo_tiempo():
    """Antes la energía se miraba solo al empezar cada tiempo: del 46 al 90 nadie se cansaba."""
    from alpha_football import engine as EN
    from alpha_football import partido_ctx as PC
    a, b = _dos_clubes()
    ctx = PC.nuevo_estado(a, b, EN._once_titular(a), EN._once_titular(b), False, False)      # sin cambios automáticos
    j = next(x for x in ctx.en_cancha['l'] if x.posicion != 'POR')
    visto, original = [], EN.procesar_minuto
    random.seed(1)                                           # sin expulsión ni lesión suya: el que sale deja de cansarse

    def espia(m, local, visitante, jl, jv, *r, **k):
        visto.append((m, j.energia_vivo))
        return original(m, local, visitante, jl, jv, *r, **k)
    EN.procesar_minuto = espia
    try:
        EN.simular_rango(a, b, 46, 90, ctx=ctx)
    finally:
        EN.procesar_minuto = original
    por_minuto = dict(visto)
    assert por_minuto[46] - por_minuto[64] > 5, (por_minuto[46], por_minuto[64])


def test_la_barra_es_la_energia_con_la_que_se_juega_y_con_la_que_se_acaba():
    from alpha_football import engine as EN, ambiente as AM, partido_ctx as PC
    a, b = _dos_clubes()
    once_a, once_b = EN._once_titular(a), EN._once_titular(b)
    ctx = PC.nuevo_estado(a, b, once_a, once_b, False, False)
    ctx.ambiente = AM.Ambiente(clima='calor')
    a.ordenes = {'presion': 5}
    j = next(x for x in once_a if x.posicion != 'POR')
    suave = E.energia_en_minuto(j, ctx.fin)
    barra = EN.energia_viva(ctx, 'l', a, j, ctx.fin)
    assert barra < suave - 5                                               # el calor y la presión se ven
    E.cerrar_partido(a, PC.minutos_por_id(ctx, 'l'), incidencias=PC.incidencias_de(ctx, 'l', a))
    assert abs(j.energia - barra) < 1e-6, (j.energia, barra)               # y es la que le queda al acabar


def test_el_que_entra_se_cansa_y_el_que_sale_deja_de_cansarse():
    """La lista de la cancha se congelaba al empezar el tiempo: el suplente jugaba siempre fresco."""
    from alpha_football import engine as EN, partido_ctx as PC
    a, b = _dos_clubes()
    once = EN._once_titular(a)
    sale = next(j for j in once if j.posicion != 'POR')
    entra = next(j for j in a.jugadores if j not in once and j.posicion != 'POR')
    ctx = PC.nuevo_estado(a, b, once, EN._once_titular(b), False, False)
    visto, original = {}, EN.procesar_minuto

    def espia(m, *r, **k):
        if m == 50:
            PC.aplicar_evento(k['ctx'], EN.evento_cambio(50, 'l', a, sale, entra))
        visto[m] = (entra.energia_vivo, sale.energia_vivo)
        return original(m, *r, **k)
    EN.procesar_minuto = espia
    try:
        EN.simular_rango(a, b, 46, 90, ctx=ctx)
    finally:
        EN.procesar_minuto = original
    assert visto[89][0] < visto[56][0] < 100, visto
    assert visto[89][1] == visto[56][1], "el que salió ya no gasta"
    assert EN.energia_viva(ctx, 'l', a, sale, 90) == EN.energia_viva(ctx, 'l', a, sale, 50)


def test_torneo_libre_guarda_la_energia_de_la_barra():
    from alpha_football import engine as EN, ambiente as AM, partido_ctx as PC, torneo_libre as TL
    a, b = _dos_clubes()
    a.estilo_dt = 'kloppismo'
    ctx = PC.nuevo_estado(a, b, EN._once_titular(a), EN._once_titular(b), False, False)
    ctx.ambiente = AM.Ambiente(clima='calor')
    j = next(x for x in ctx.en_cancha['l'] if x.posicion != 'POR')
    ctx.energia[id(j)] = -30
    t = {'reglas': {'cansancio': True, 'lesiones': True, 'tarjetas': True}, 'estado': {}}
    TL._fisico(t, a.nombre, a, ctx, 'l')
    barra = EN.energia_viva(ctx, 'l', a, j, ctx.fin)
    espera = round(min(100.0, barra + E.recuperacion(j) * TL.DIAS_ENTRE_PARTIDOS), 1)
    assert t['estado'][a.nombre][str(j.id)]['energia'] == espera


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
