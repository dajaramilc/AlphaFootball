# -*- coding: utf-8 -*-
"""Aspecto de los jugadores: todo el vocabulario se dibuja, la cara es estable, la ficha manda y se sabe de dónde salió."""
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collections import Counter
from types import SimpleNamespace

import pygame

pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football import aspecto as A
from alpha_football.data.aspectos import FICHAS
from alpha_football.models import Jugador
from alpha_football.ui import figuras_tinta as F, muneco as Y, personajes as P

BASE = dict(piel=2, pelo='corto', color='negro', barba='no', cejas='normales', cara='normal', nariz='normal', cuerpo='normal',
            talla='media', extras=(), ojos='normales', mirada='seria', labios='normales', mandibula='normal', orejas='normales',
            boca='seria', anos=0)
FICHA = dict(BASE, real='Fulano Real', confianza='alta', pelo='rastas', color='rubio', extras=('vincha',))


def _j(i=1, nombre='Nadie Conocido', pais='', media=70):
    n, a = nombre.split(' ', 1)
    return Jugador(n, a, 'DEL', *[media] * 5, id=i, nacionalidad=pais, dorsal=9)


def _cara(r):
    c = P.Pluma(P.CAMPO, .6)
    P.pelo_atras(c, r)
    P._torso(c, ((255, 255, 255), (0, 0, 0), 'lisa'), P.PIELES[r['piel']])
    P.cuello_tatuado(c, r)
    P.cabeza(c, r)
    return c.s


def test_todo_el_vocabulario_se_dibuja_y_se_distingue():
    assert len(P.PIELES) == 8 and set(P.PEINADOS) == set(A.VOCABULARIO['pelo']) and set(P.COLORES) == set(A.VOCABULARIO['color'])
    for campo, valores in A.VOCABULARIO.items():
        if campo in ('cuerpo', 'talla'):                    # son del cuerpo, no de la cara
            continue
        dibujos = {pygame.image.tobytes(_cara(dict(BASE, **{campo: v})), 'RGBA') for v in valores}
        assert len(dibujos) == len(valores), campo
    risa = dict(BASE, boca='risa')                          # los dientes solo se ven al reír
    for campo, valores in A.GESTOS.items():
        dibujos = {pygame.image.tobytes(_cara(dict(risa if campo == 'labios' else BASE, **{campo: v})), 'RGBA') for v in valores}
        assert len(dibujos) >= len(valores) - (campo == 'labios'), campo     # riendo, labios finos y normales son iguales
    bocas = {b for v in A.BOCAS.values() for b in v}
    assert len({pygame.image.tobytes(_cara(dict(BASE, boca=b)), 'RGBA') for b in bocas}) == len(bocas) == 5
    assert len({pygame.image.tobytes(_cara(dict(BASE, anos=n)), 'RGBA') for n in (0, 1, 2)}) == 3
    normal = pygame.image.tobytes(_cara(BASE), 'RGBA')
    for e in A.EXTRAS:
        if e != 'tatuajes_brazos':
            assert pygame.image.tobytes(_cara(dict(BASE, extras=(e,))), 'RGBA') != normal, e


def test_nada_se_corta_arriba():
    for pelo in P.PEINADOS:
        s = _cara(dict(BASE, pelo=pelo, cara='alargada'))
        assert not any(s.get_at((x, 0)).a for x in range(s.get_width())), pelo


def test_tambien_en_los_cuerpos_y_de_espaldas():
    for pelo in P.PEINADOS:
        for extras in ((), ('casco', 'vincha')):
            r = dict(BASE, pelo=pelo, extras=extras, barba='larga')
            for de_espaldas in (False, True):
                c = F.Lienzo((200, 300), (.6, 0, 0, .6, 100, 170))
                F.cuerpo(c, 0, 0, .8, F.Persona(r, dict(F.ROPA_DT)), 'festejo', de_espaldas=de_espaldas)
            t = Y.Tinta((120, 120), (.4, 0, 0, .4, 60, 60))
            Y.cabeza(t, r, 1)
            assert t.s.get_bounding_rect().width > 30


def test_la_tinta_se_lee_en_todas_las_pieles():
    def luz(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    assert P.PIELES == sorted(P.PIELES, reverse=True) and min(a - b for a, b in zip(P.PIELES, P.PIELES[1:])) >= 12
    assert all((luz(p) + .05) / (luz(9) + .05) >= 3 for p in P.PIELES)


def test_fichas_y_genericas_validas():
    assert FICHAS and 35 <= len(A.GENERICAS) <= 50
    for quien, r in [*FICHAS.items(), *((f'generica {i}', g) for i, (_z, g) in enumerate(A.GENERICAS))]:
        for campo, valores in A.VOCABULARIO.items():
            assert r[campo] in valores, (quien, campo, r[campo])
        assert isinstance(r['extras'], tuple) and set(r['extras']) <= set(A.EXTRAS), (quien, r['extras'])
    for k, f in FICHAS.items():
        assert all(f[c] in v for c, v in A.GESTOS.items() if c in f), (k, f)
        assert k == A.normal(k) and f['real'] and f['confianza'] in A.CONFIANZAS, k
    assert {g['pelo'] for _z, g in A.GENERICAS} == set(A.VOCABULARIO['pelo'])
    assert all(set(z) <= set(A.ZONAS) for z, _g in A.GENERICAS)


def test_la_misma_persona_la_misma_cara():
    for i in range(1, 60):
        a, b = _j(i, pais='Colombia'), _j(i, pais='Colombia', media=88)
        assert A.de(a) == A.de(b) and A.origen(a) == A.origen(b) and A.origen(a).startswith('generico:')
        hash(tuple(A.de(a).values()))                      # va en las claves de las imágenes guardadas
    A.de(_j(3))['pelo'] = 'otro'                           # cambiar lo que devuelve no daña el set
    assert all(g['pelo'] != 'otro' for _z, g in A.GENERICAS)
    assert A.origen(_j(5), 99999).startswith('generico:')  # un salto raro de una partida vieja


def test_mismo_peinado_distinta_cara():
    conocidos = [f for f in FICHAS.values() if 'mirada' in f]
    assert len(conocidos) > 300
    for caras in (conocidos, [A.de(_j(i)) for i in range(1, 1500)]):
        miradas = Counter(c['mirada'] for c in caras)
        assert set(miradas) == set(A.GESTOS['mirada']) and max(miradas.values()) < len(caras) * .4, miradas
        assert miradas['fiera'] < len(caras) * .25 < miradas['risuena'] + miradas['tranquila'], miradas
    # entre dos del mismo peinado casi siempre cambian al menos dos gestos
    caras = [A.de(_j(i)) for i in range(1, 400)]
    pares = [sum(a[k] != b[k] for k in A.GESTOS) for i, a in enumerate(caras) for b in caras[:i] if a['pelo'] == b['pelo']]
    assert sum(p >= 2 for p in pares) > len(pares) * .95
    for quien, mirada in (('Ousmane Dembelesión', 'risuena'), ('Lamine Yabien', 'risuena'), ('Lionel Pecsi', 'tranquila'),
                          ('Antonio Lokiger', 'fiera')):
        assert A.de(_j(1, quien))['mirada'] == mirada, quien


def test_la_edad_solo_pone_arrugas():
    for edad, anos in ((18, 0), (32, 0), (33, 1), (36, 1), (37, 2), (None, 0)):
        j = _j(12)
        j.edad = edad
        lampino = {'barba': 'no'} if edad and edad < A.SIN_BARBA else {}
        assert A.de(j) == dict(A.de(_j(12)), anos=anos, **lampino), edad


def test_la_nacionalidad_pesa_sin_mandar():
    for pais, zona in (('Noruega', 'n'), ('Senegal', 'a'), ('Japón', 'o')):
        caras = [int(A.origen(_j(i, pais=pais)).split(':')[1]) for i in range(1, 1500)]
        encajan = sum(zona in A.GENERICAS[x][0] for x in caras) / len(caras)
        azar = sum(zona in z for z, _g in A.GENERICAS) / len(A.GENERICAS)
        assert azar * 1.7 < encajan < .85, (pais, encajan)
        assert len(set(caras)) == len(A.GENERICAS), pais    # en todo país puede salir cualquiera
    assert max(Counter(A.origen(_j(i)) for i in range(1, 1500)).values()) < 90


def test_la_ficha_manda_sobre_el_salto():
    k = A.normal('Fúlano De-Prueba')
    FICHAS[k] = FICHA
    try:
        j = _j(7, 'Fúlano De-Prueba', media=60)             # aunque ya no pase de 75
        assert A.origen(j) == A.origen(j, 4) == 'ficha:Fulano Real:alta'
        assert P.rasgos(j, 0) == P.rasgos(j, 5) and P.rasgos(j)['pelo'] == 'rastas'
        assert 'real' not in P.rasgos(j)
        equipos = [SimpleNamespace(nombre=f'Club {i}', jugadores=[x]) for i, x in enumerate([j, _j(8), _j(9), _j(10)])]
        e = {'datos_carrera': {'caras_salto': {'7': 3}}}    # partida vieja: a él también le habían cambiado el peinado
        assert P.salto(e, j, equipos) == 0
        otros = [P.rasgos(x, P.salto(e, x, equipos))['pelo'] for x in (_j(8), _j(9), _j(10))]
        assert len(set(otros + ['rastas'])) == 4, otros
        for raro in ({'8': 'x'}, {'8': 500}, 'dañado', None):
            P.rasgos(_j(8), P.salto({'datos_carrera': {'caras_salto': raro}}, _j(8), equipos))
    finally:
        del FICHAS[k]


def test_la_noticia_lleva_la_misma_cara():
    j = _j(41, pais='Senegal')
    j.edad = 35
    d = {'id': j.id, 'nombre': j.nombre_completo, 'dorsal': 9, 'pos': 'DEL', 'pais': j.nacionalidad, 'edad': j.edad, 'salto': 2}
    assert F.persona(d, 'Club', 2).rasgos == P.rasgos(j, 2)


def test_todos_los_de_mas_de_75_tienen_su_cara():
    """Regla de Diego: con más de 75 de media, la cara es la del futbolista que parodia."""
    import json
    with open(os.path.join(os.path.dirname(__file__), '..', 'alpha_football_edited_db.json'), encoding='utf8') as f:
        base = json.load(f)
    faltan = [f"{j['nombre']} {j.get('apellido', '')} ({q['nombre']})" for eqs in base.values() if isinstance(eqs, list)
              for q in eqs for j in q.get('jugadores', []) if j.get('overall', 0) > 75
              and A.normal(f"{j['nombre']} {j.get('apellido', '')}") not in FICHAS]
    assert not faltan, (len(faltan), faltan[:10])


def test_cambiar_el_nombre_en_el_editor_no_cambia_la_cara():
    from alpha_football.ui import edit_screen as ED
    jug = {'id': 5, 'nombre': 'Lamine', 'apellido': 'Yabien', 'posicion': 'DEL', 'overall': 90}
    antes = A.de(Jugador.from_dict(jug))
    estado = {'edit_input_activo': 'player_apellido', 'edited_db': {}}
    for _ in range(4):                                                  # borra letras, como al teclear
        ED._escribir(estado, {'equipo': {}, 'jugador': jug, 'dt': None, 'libres': False},
                     pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, unicode=''))
    assert jug['apellido'] == 'Ya', jug
    j = Jugador.from_dict(Jugador.from_dict(jug).to_dict())             # también tras guardar y cargar
    assert A.de(j) == antes and A.origen(j).startswith('ficha:')


if __name__ == '__main__':
    pruebas = [v for k, v in list(globals().items()) if k.startswith('test_') and callable(v)]
    mal = 0
    for t in pruebas:
        try:
            t()
            print(f"OK    {t.__name__}")
        except Exception as e:
            mal += 1
            print(f"FALLA {t.__name__}: {type(e).__name__}: {e}")
    print(f"{len(pruebas) - mal}/{len(pruebas)} pruebas")
    sys.exit(1 if mal else 0)
