# -*- coding: utf-8 -*-
"""Pruebas completas de Parte 2: el que está en rojo vende barato (usuario + IA en apuros)
y medición en 6 temporadas (holgada y realista)."""
import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import (
    contraofertas as CO,
    dia_final as DF,
    dias as DI,
    finanzas as F,
    market,
    mercado_ia as MI,
    negociacion as N,
    noticias as NO,
    rebajas as REB,
    rescate as RES,
    rumores,
    salidas,
    save,
    temporada as T,
)
from alpha_football.models import Jugador, alineacion_por_defecto
from alpha_football.ui import buscador_screen as BS, menu as MENU, ofertas_screen as OS

save.guardar_en_slot = lambda *a, **k: None


def _estado(modo='realista', tipo='premier', idx=0):
    liga = MENU.load_league_teams(tipo)
    mi = liga.equipos[idx]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segundas = MENU._ligas_por_division(liga, {}, {})
    e = {
        'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
        'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras,
        'segunda_division': segundas, 'datos_carrera': {'economia': modo}, 'historial': [],
    }
    F.asegurar_contratos(e)
    market.asignar_valores_iniciales(e)
    MI.asignar_presupuestos_realistas(e, incluir_usuario=False, rng=random.Random(11))
    return e


def test_ofertas_user_rojo_rescate_suplente_y_techo_contraoferta():
    e = _estado('realista')
    mi = e['mi_equipo']
    caro = max(mi.jugadores, key=F._valor)
    caro.valor = 40_000_000
    barato = min(mi.jugadores, key=F._valor)
    barato.valor = 2_000_000      # < 15% de 40M (6M)

    # Normal: factor 1.0
    mi.balance = 50_000_000
    assert REB.factor_oferta_user(e, caro)[0] == 1.0

    # Oferta que ya estaba en la mesa antes del rojo NO cambia
    of_vieja = {'jugador': caro, 'comprador': e['liga'].equipos[1], 'monto': 45_000_000}
    e['ofertas_recibidas'] = [of_vieja]

    # 1.ª jornada en rojo: 80 % normal; suplente barato: 90 % (mitad del recorte)
    mi.balance = -5_000_000
    e['datos_carrera']['jornadas_en_rojo'] = 1
    assert REB.factor_oferta_user(e, caro)[0] == 0.80
    assert REB.factor_oferta_user(e, barato)[0] == 0.90
    assert of_vieja['monto'] == 45_000_000 and 'rebaja_caja_pct' not in of_vieja

    # 2.ª jornada: 70 % (suplente 85 %)
    e['datos_carrera']['jornadas_en_rojo'] = 2
    assert REB.factor_oferta_user(e, caro)[0] == 0.70
    assert REB.factor_oferta_user(e, barato)[0] == 0.85

    # 3.ª jornada: 60 % (suplente 80 %)
    e['datos_carrera']['jornadas_en_rojo'] = 3
    assert REB.factor_oferta_user(e, caro)[0] == 0.60
    assert REB.factor_oferta_user(e, barato)[0] == 0.80

    # Con deuda de rescate y caja positiva: 90 % (suplente 95 %)
    mi.balance = 20_000_000
    e['datos_carrera']['jornadas_en_rojo'] = 0
    e['datos_carrera']['rescate'] = {mi.nombre: dict(RES._reg_por_defecto(), deuda=5_000_000, cuotas_restantes=20)}
    assert REB.factor_oferta_user(e, caro)[0] == 0.90
    assert REB.factor_oferta_user(e, barato)[0] == 0.95

    # Todas las fuentes de oferta aplican la rebaja y techo de contraoferta
    mi.balance = -10_000_000
    e['datos_carrera']['jornadas_en_rojo'] = 2
    rivales = [eq for eq in e['liga'].equipos if eq is not mi]
    of_ui = market.crear_oferta_ui(mi, rivales, 1, 22, rng=random.Random(3), prob=1.0, estado=e)
    assert of_ui is not None and of_ui.get('rebaja_caja_pct', 0) > 0 and of_ui['monto'] < of_ui['monto_normal']

    of_ext = market.crear_oferta_exterior(mi, e, rng=random.Random(3), prob=1.0)
    assert of_ext is not None and of_ext.get('rebaja_caja_pct', 0) > 0 and of_ext['monto'] < of_ext['monto_normal']

    caro.pide_salir = True
    e['ofertas_recibidas'] = []
    gar = salidas.ofertas_garantizadas(e, rng=random.Random(3))
    assert gar and gar[0].get('rebaja_caja_pct', 0) > 0 and gar[0]['monto'] < gar[0]['monto_normal']

    # Contraoferta por encima del techo: dice su tope y la oferta sigue en la mesa
    of_c = dict(of_ui)
    e['ofertas_recibidas'] = [of_c]
    res_c, msg_c = CO.contraofertar(e, of_c, of_c['monto_normal'], rng=random.Random(1))
    assert res_c == 'invalida' and 'No paga más de' in msg_c and of_c in e['ofertas_recibidas']
    print("  test_ofertas_user_rojo_rescate_suplente_y_techo_contraoferta: OK")


def test_en_apuros_cache_y_rebajas_ia():
    e = _estado('realista')
    DI.hoy(e)
    liga = e['liga']
    eq = liga.equipos[1]
    eq.balance = -5_000_000
    assert MI.en_apuros(e, eq, liga.tipo, liga.division) is True
    assert MI.en_apuros(e, eq, liga.tipo, liga.division) is True   # desde caché
    assert MI.en_apuros(e, e['mi_equipo'], liga.tipo, liga.division) is False

    # Generar rebajas en ventana abierta
    items = REB.actualizar_mercado(e, rng=random.Random(5), forzar=True)
    assert 6 <= len(items) <= 25
    assert any(j.overall >= 78 for j, *_ in items)

    # Club en apuros tiene 1..3 rebajados (nunca toda la plantilla ni último portero)
    reb_eq = [j for j in eq.jugadores if j.rebaja_pct > 0]
    assert 1 <= len(reb_eq) <= 3
    for j in reb_eq:
        assert 15 <= j.rebaja_pct <= 30 and j.rebaja_motivo
        assert not MI._ultimo_portero(eq, j)
        # Persistencia en Jugador.to_dict / from_dict
        j2 = Jugador.from_dict(j.to_dict())
        assert j2.rebaja_pct == j.rebaja_pct and j2.rebaja_motivo == j.rebaja_motivo
        # precio_fichaje y negociación usan la rebaja
        antes = REB.precio_sin_rebaja(j)
        ahora = N.precio_fichaje(j)
        assert ahora < antes
        assert N.minimo_club(j, eq) == ahora
        # Acepta más rápido (al 95% del mínimo rebajado)
        e['mi_equipo'].balance = 200_000_000
        j.moral = 80
        # Test directo sin bloqueo de voluntad (si el jugador quiere venir)
        resp, _msg, _contra = N.evaluar_compra(e, j, eq, int(ahora * 0.96))
        if 'quiere' not in _msg.lower() and 'clásico' not in _msg.lower() and 'liga' not in _msg.lower():
            assert resp == 'acepta', (_msg, resp)

    # Ventaja del usuario activa recién abiertas las rebajas
    j_reb = reb_eq[0]
    assert REB.en_ventaja_usuario(e, j_reb) is True

    # No se puede comprar rebajado y revender en la misma ventana
    mi = e['mi_equipo']
    mi.balance = 300_000_000
    j_comp = min(reb_eq, key=lambda x: x.overall)
    j_comp.ataque = j_comp.defensa = j_comp.fisico = j_comp.tecnica = j_comp.mental = min(j_comp.overall, market.nivel_club(mi))
    ok_f, msg_f = N.fichar(e, j_comp, eq)
    assert ok_f, msg_f
    assert j_comp.rebaja_pct == 0 and j_comp.rebaja_motivo == ""   # se borra al cambiar de club
    assert market.traspasado_en_ventana(e, j_comp) is True
    assert CO.vender(e, {'jugador': j_comp, 'comprador': liga.equipos[2], 'monto': 50_000_000}) is False

    # Al cerrar la ventana se borran todas las rebajas
    cal = e['datos_carrera']['calendario']
    cal['dia'] = T.ventanas(e)['inicio'][1].isoformat()
    DF.abrir(e)
    DF.cerrar(e, rng=random.Random(5))
    assert not REB._contar_en_oferta(e)
    print("  test_en_apuros_cache_y_rebajas_ia: OK")


def test_noticias_y_ui_buscador_y_ofertas():
    e = _estado('realista')
    DI.hoy(e)
    items = REB.actualizar_mercado(e, rng=random.Random(9), forzar=True)
    nots = NO.lista(e)
    apertura = next((n for n in nots if "arrancan la ventana" in n['cuerpo']), None)
    assert apertura is not None and apertura['tipo'] == 'economia'
    assert len(apertura['jugadores_ids']) == min(5, len(items))
    sueltas = [n for n in nots if n['tipo'] == 'economia' and "arrancan la ventana" not in n['cuerpo']]
    assert 1 <= len(sueltas) <= 2
    assert all(n['jugadores_ids'] for n in sueltas)

    # Buscador: botón EN OFERTA filtra rebajas y remates ordenados por media y dibuja sin errores
    j_rem = e['liga'].equipos[3].jugadores[0]
    j_rem.remate = True
    pygame.event.clear()
    BS.render(screen, e)
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=BS.R_EN_OFERTA.center))
    BS.render(screen, e)
    res = e['busq_resultados']
    assert len(res) >= len(items)
    assert all(getattr(j, 'remate', False) or j.rebaja_pct > 0 for j, _c, _et in res)
    ovrs = [j.overall for j, _c, _et in res]
    assert ovrs == sorted(ovrs, reverse=True)
    # Ficha grande del jugador rebajado
    e['ficha_mercado'] = True
    pygame.event.clear()
    BS.render(screen, e)
    e.pop('ficha_mercado', None)

    # Pantalla de ofertas con oferta rebajada por caja en rojo
    e['mi_equipo'].balance = -10_000_000
    e['datos_carrera']['jornadas_en_rojo'] = 2
    of = {'jugador': e['mi_equipo'].jugadores[1], 'comprador': e['liga'].equipos[1], 'monto': 10_000_000}
    REB.aplicar_oferta_user(e, of)
    e['ofertas_recibidas'] = [of]
    pygame.event.clear()
    OS.render(screen, e)
    print("  test_noticias_y_ui_buscador_y_ofertas: OK")


def test_medicion_6_temporadas_holgada_y_realista():
    """Mide rebajados por ventana en 6 temporadas completas (inicio e invierno) en holgada y realista."""
    for modo in ('holgada', 'realista'):
        e = _estado(modo)
        conteos = []
        rng = random.Random(100 if modo == 'holgada' else 200)
        for temp in range(1, 7):
            e['temporada'] = temp
            # Simula fin de temporada de la IA entre temporadas
            if temp > 1:
                MI.ingresos_fin_temporada(e, rng)
            for ventana in ('inicio', 'invierno'):
                v_ini, _v_fin = T.ventanas(e)[ventana]
                e.setdefault('datos_carrera', {}).setdefault('calendario', {})['dia'] = v_ini.isoformat()
                items = REB.actualizar_mercado(e, rng=rng, forzar=True)
                n_reb = len(items)
                max_ovr = max((j.overall for j, *_ in items), default=0)
                conteos.append((temp, ventana, n_reb, max_ovr))
                assert 6 <= n_reb <= 25, f"{modo} T{temp} {ventana}: {n_reb} fuera de 6..25"
                assert max_ovr >= 78, f"{modo} T{temp} {ventana}: max_ovr={max_ovr} < 78"
                # Avanza más allá de la ventaja del usuario para que la IA haga su ronda
                e['datos_carrera']['calendario']['dia'] = (v_ini + timedelta(days=10)).isoformat()
                MI.ronda_fichajes_ia(e, 'ventana', rng)
                REB.limpiar_todo(e)
        mins = min(c[2] for c in conteos)
        maxs = max(c[2] for c in conteos)
        prom = sum(c[2] for c in conteos) / len(conteos)
        print(f"  Medición 6 temporadas ({modo}): {len(conteos)} ventanas, rebajados min={mins}, max={maxs}, prom={prom:.1f}, todos con media >=78")


if __name__ == '__main__':
    print("=== test_rebajas ===")
    test_ofertas_user_rojo_rescate_suplente_y_techo_contraoferta()
    test_en_apuros_cache_y_rebajas_ia()
    test_noticias_y_ui_buscador_y_ofertas()
    test_medicion_6_temporadas_holgada_y_realista()
    print("=== TODOS LOS TESTS DE REBAJAS OK ===")
