# -*- coding: utf-8 -*-
"""Pruebas de relevos en la cantera y topes de media/potencial en regens."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football import cantera as K, correo as C, finanzas as F, prestamos as P, retiros as R, save
from alpha_football.models import EstadoJuego, Jugador
from alpha_football.ui.promo_releg_screen import _texto_retiros

save.guardar_en_slot = lambda *a, **k: None


class _Siempre(random.Random):
    """Azar que siempre devuelve 0.0 en random() para forzar los retiros de 35+."""

    def random(self):
        return 0.0


def _estado(liga='premier'):
    from test_revision_v291 import estado_carrera
    e = estado_carrera()
    if liga != 'premier' and liga in (e.get('primera_division') or {}):
        e['liga'] = e['primera_division'][liga]
        e['equipos'] = e['liga'].equipos
        e['mi_equipo'] = e['liga'].equipos[0]
    for eq in e['liga'].equipos:
        for j in eq.jugadores:
            j.edad = min(j.edad, 30)
    return e


def _hacer_titular(eq, j):
    alin = eq.alineacion_activa
    idx = eq.jugadores.index(j)
    if idx not in alin.titulares:
        alin.titulares[0] = idx


def test_relevo_a_cantera_y_sobrevive_renovacion():
    e = _estado()
    mi = e['mi_equipo']
    K.cantera(e)
    n_antes = len(mi.jugadores)
    assert n_antes > F.PLANTILLA_MINIMA
    viejo = next(j for j in mi.jugadores if j.posicion == 'DEF')
    _hacer_titular(mi, viejo)
    viejo.edad = 40
    nombre_viejo = viejo.nombre_completo

    retiros = R.procesar_retiros(e, _Siempre(1))
    r = next(x for x in retiros if x['nombre'] == nombre_viejo)
    assert r['es_user'] and r['a_cantera'] is True
    assert all(j.nombre_completo != nombre_viejo for j in mi.jugadores)
    assert len(mi.jugadores) == n_antes - 1

    # El relevo está en la cantera con ficha/origen y no en el primer equipo
    assert all(j.nombre_completo != r['regen'] for j in mi.jugadores)
    en_cantera = K.cantera(e)
    relevo = next(j for j in en_cantera if j.nombre_completo == r['regen'])
    assert relevo.salario == 0 and relevo.contrato_anios == 0
    edad0, ovr0 = relevo.edad, relevo.overall
    assert relevo.id in e['datos_carrera']['cantera_regens_nuevos']
    from alpha_football import cantera_vida as VIDA
    assert 'origen' in VIDA.ficha(e, relevo)

    # Correo de despedida y panel de retiros mencionan la cantera
    carta = next(m for m in C.bandeja(e) if m['remitente'] == 'jugador' and nombre_viejo in m['asunto'])
    assert 'cantera' in carta['cuerpo'].lower()
    _titulo, detalle = _texto_retiros(e)
    assert 'llega a la cantera' in detalle

    # La renovación del mismo cierre no borra, envejece ni gradúa al relevo recién llegado
    e['temporada'], e['liga'].jornada_actual = 2, 1
    res = K.renovar(e, random.Random(5))
    ids_idos = {j.id for j, _m in res['se_van']}
    assert relevo.id not in ids_idos
    tras = next(j for j in K.cantera(e) if j.id == relevo.id)
    assert tras.edad == edad0 and tras.overall == ovr0
    assert not e['datos_carrera'].get('cantera_regens_nuevos')

    # Alineación sana (11 titulares únicos válidos y banco válido)
    alin = mi.alineacion_activa
    assert len(alin.titulares) == 11 and len(set(alin.titulares)) == 11
    assert all(0 <= i < len(mi.jugadores) for i in alin.titulares + alin.convocados)
    print("  test_relevo_a_cantera_y_sobrevive_renovacion: OK")


def test_cantera_llena_no_pierde_relevo():
    e = _estado()
    mi = e['mi_equipo']
    lista = K.cantera(e)
    while len(lista) < K.TAMANO_MAX:
        lista.append(K.generar_canterano(e, mi, random.Random(len(lista) + 10)))
    K._guardar(e, lista)
    peor_id = min(lista, key=lambda x: x.potencial).id
    viejo = next(j for j in mi.jugadores if j.posicion == 'MED')
    viejo.edad = 41
    r = next(x for x in R.procesar_retiros(e, _Siempre(2)) if x['nombre'] == viejo.nombre_completo)
    ahora = K.cantera(e)
    assert len(ahora) == K.TAMANO_MAX
    assert any(j.nombre_completo == r['regen'] for j in ahora)
    assert all(j.id != peor_id for j in ahora)
    print("  test_cantera_llena_no_pierde_relevo: OK")


def test_minimo_plantilla_y_ultimo_portero():
    # Caso 1: plantilla en el mínimo -> el relevo entra al primer equipo
    e = _estado()
    mi = e['mi_equipo']
    while len(mi.jugadores) > F.PLANTILLA_MINIMA:
        sobra = next(j for j in reversed(mi.jugadores) if j.posicion not in ('POR', 'DEL'))
        F.quitar_de_plantilla(mi, sobra)
    viejo = next(j for j in mi.jugadores if j.posicion == 'DEL')
    viejo.edad = 40
    r = next(x for x in R.procesar_retiros(e, _Siempre(3)) if x['nombre'] == viejo.nombre_completo)
    assert r['a_cantera'] is False
    assert len(mi.jugadores) == F.PLANTILLA_MINIMA
    assert any(j.nombre_completo == r['regen'] for j in mi.jugadores)
    assert all(j.nombre_completo != r['regen'] for j in K.cantera(e))
    carta = next(m for m in C.bandeja(e) if m['remitente'] == 'jugador' and viejo.nombre_completo in m['asunto'])
    assert 'primer equipo' in carta['cuerpo'].lower()
    _titulo, detalle = _texto_retiros(e)
    assert 'primer equipo' in detalle

    # Caso 2: último portero con plantilla holgada -> entra al primer equipo
    e2 = _estado()
    mi2 = e2['mi_equipo']
    porteros = [j for j in mi2.jugadores if j.posicion == 'POR']
    for por in porteros[1:]:
        F.quitar_de_plantilla(mi2, por)
    assert len(mi2.jugadores) > F.PLANTILLA_MINIMA
    ultimo = porteros[0]
    ultimo.edad = 40
    r2 = next(x for x in R.procesar_retiros(e2, _Siempre(4)) if x['nombre'] == ultimo.nombre_completo)
    assert r2['a_cantera'] is False
    assert any(j.nombre_completo == r2['regen'] and j.posicion == 'POR' for j in mi2.jugadores)
    carta2 = next(m for m in C.bandeja(e2) if m['remitente'] == 'jugador' and ultimo.nombre_completo in m['asunto'])
    assert 'portero' in carta2['cuerpo'].lower()
    print("  test_minimo_plantilla_y_ultimo_portero: OK")


def test_prestamos_conserva_a_dueno():
    e = _estado()
    mi = e['mi_equipo']
    otro = e['liga'].equipos[1]
    cedido = min(mi.jugadores, key=lambda j: j.overall)
    P.iniciar(e, cedido, mi, otro, 12, 50)
    cedido.edad = 42
    r = next(x for x in R.procesar_retiros(e, _Siempre(5)) if x['nombre'] == cedido.nombre_completo)
    assert r['equipo'] == mi.nombre and r['es_user'] is True and r['a_cantera'] is False
    assert any(j.nombre_completo == r['regen'] for j in mi.jugadores)
    assert all(j.nombre_completo != r['regen'] for j in K.cantera(e))
    print("  test_prestamos_conserva_a_dueno: OK")


def test_topes_5000_regens_por_edad():
    rng = random.Random(2026)
    usados = set()
    por_edad = {16: (48, 60), 17: (50, 62), 18: (52, 65)}
    sobre_92 = 0
    for i in range(5000):
        media = rng.choice([62, 68, 74, 80, 86, 90, 95])
        ret = Jugador(nombre='Vet', apellido=f'R{i}', posicion=rng.choice(('POR', 'DEF', 'MED', 'DEL')),
                      ataque=media, defensa=media, fisico=media, tecnica=media, mental=media,
                      id=i + 1, edad=37, potencial=max(media, 95), nacionalidad='España')
        rg = R.generar_regen(ret, rng, 750000 + i, usados, pais_club='España')
        lo, hi = por_edad[rg.edad]
        assert 62 <= rg.potencial <= min(99, max(62, media + 1))
        assert rg.overall <= rg.potencial - 12
        assert rg.overall <= hi
        if rg.potencial - 12 >= lo:
            assert rg.overall >= lo
        if rg.potencial > 92:
            sobre_92 += 1
    assert sobre_92 < 50, f"Demasiados >92: {sobre_92}"
    print("  test_topes_5000_regens_por_edad: OK")


def test_techo_canterano_16_17():
    e = _estado()
    mi = e['mi_equipo']
    # Simulamos academia al máximo subiendo el nivel del club
    from alpha_football import ciudad
    dc = e.setdefault('datos_carrera', {})
    dc.setdefault('ciudad', {})[mi.nombre] = {'nivel': {'academia': ciudad.NIVEL_MAX}, 'ref': {'academia': 1}}
    assert ciudad.extra(e, 'academia') > 0
    rng = random.Random(99)
    for _ in range(120):
        n = K.generar_canterano(e, mi, rng, joya=False)
        if n.edad in (16, 17):
            assert n.overall <= 68, (n.edad, n.overall)
        jy = K.generar_canterano(e, mi, rng, joya=True)
        if jy.edad in (16, 17):
            assert jy.overall <= 72, (jy.edad, jy.overall)
    print("  test_techo_canterano_16_17: OK")


def test_guardar_y_cargar_relevo():
    e = _estado()
    mi = e['mi_equipo']
    viejo = next(j for j in mi.jugadores if j.posicion == 'DEF')
    viejo.edad = 41
    r = next(x for x in R.procesar_retiros(e, _Siempre(6)) if x['nombre'] == viejo.nombre_completo)
    assert r['a_cantera'] is True
    # Ida y vuelta JSON de EstadoJuego y datos_carrera (como al guardar/cargar partida)
    alin = mi.alineacion_activa
    raw = json.dumps({
        "ligas": [e['liga'].to_dict()],
        "copas": [],
        "equipo_usuario_id": mi.id,
        "liga_usuario_id": e['liga'].tipo,
        "temporada": e.get('temporada', 1),
        "alineacion_activa": {"titulares": list(alin.titulares), "formacion": str(alin.formacion),
                              "convocados": list(alin.convocados)},
    })
    ej = EstadoJuego.from_dict(json.loads(raw))
    dc_cargado = json.loads(json.dumps(e['datos_carrera']))
    e2 = {
        'liga': ej.ligas[0], 'mi_equipo': ej.ligas[0].equipos[0],
        'equipos': ej.ligas[0].equipos, 'temporada': ej.temporada,
        'datos_carrera': dc_cargado, 'retiros_ultimos': json.loads(json.dumps(e['retiros_ultimos'])),
    }
    en_c = K.cantera(e2)
    assert any(j.nombre_completo == r['regen'] for j in en_c)
    assert all(0 <= i < len(e2['mi_equipo'].jugadores) for i in ej.alineacion_activa.titulares)
    # Partida vieja sin cantera_regens_nuevos ni a_cantera sigue abriendo y renovando sin fallos
    e2['datos_carrera'].pop('cantera_regens_nuevos', None)
    e2['retiros_ultimos'][0].pop('a_cantera', None)
    assert 'primer equipo' in _texto_retiros(e2)[1]
    assert K.renovar(e2, random.Random(7))
    print("  test_guardar_y_cargar_relevo: OK")


TESTS = [
    test_relevo_a_cantera_y_sobrevive_renovacion,
    test_cantera_llena_no_pierde_relevo,
    test_minimo_plantilla_y_ultimo_portero,
    test_prestamos_conserva_a_dueno,
    test_topes_5000_regens_por_edad,
    test_techo_canterano_16_17,
    test_guardar_y_cargar_relevo,
]

if __name__ == '__main__':
    fail = 0
    for t in TESTS:
        try:
            t()
        except Exception as ex:
            fail += 1
            import traceback
            traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    if fail:
        sys.exit(1)
