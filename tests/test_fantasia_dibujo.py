"""Las jugadas de fantasía: cada clave existe, el relato lleva a la suya, se dibujan enteras (aunque falte gente) y sin trabar.
Uso: python tests/test_fantasia_dibujo.py"""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_presentacion_v410 as T
from alpha_football import engine as EN
from alpha_football.ui import esqueleto as E, gol_animado as G, jugadas_vivas as J, partido_visual as PV, vineta_viva as VV, vinetas as V

screen = T.screen
SOLO = {"saca la elástica": 'elastica', "hace la croqueta": 'croqueta', "le tira el arcoíris": 'arcoiris', "se va a cabecitas": 'foca', "le hace la cola de vaca": 'cola_vaca',
        "frena en seco": 'freno', "tira dos caños seguidos": 'doble_cano', "se la pasa de espuela": 'espuela', "la esconde con la suela": 'suela'}
CON_PASE = {"Ruiz la pone de rabona": 'rabona_pase', "Ruiz la mete de tres dedos": 'trivela_pase', "Ruiz la da sin mirar": 'sin_mirar', "Ruiz la pasa de espalda": 'de_espalda',
            "tiran una pared de taco": 'tacos', "Ruiz la pica de cuchara": 'cuchara'}
DESENLACES = {'tiro': {"tropieza con la pelota": 'se_cae', "la deja en el techo de la red": 'techo'}, 'defensa': {"le roba la fantasía": 'burla', "se barre y la saca": 'barrida'},
              'atajada': {"la saca a lo escorpión": 'escorpion_po', "la tapa con la cara": 'con_la_cara', "la baja a una mano": 'una_mano'}}
CIERRES = ('escorpion', 'rabona', 'trivela', 'taconazo', 'tijera', 'pecho')
NUEVOS = ('malabares', 'ole', 'amarra', 'indica', 'disputa_aire', 'corre_banda', 'agua')


def _partido():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    return e['sim_ctx'], lado, PV._partido(e, *e['liga'].equipos[:2])


def _gente(ctx, lado, p) -> dict:
    otro, r = 'v' if lado == 'l' else 'l', p['reparto']
    mios, suyos = [[j for j in ctx.en_cancha[x] if j.posicion != 'POR'] for x in (lado, otro)]
    po = next(j for j in ctx.en_cancha[otro] if j.posicion == 'POR')
    return {'at': r.de(mios[-1], lado), 'cobrador': r.de(mios[-2], lado), 'socio': r.de(mios[-3], lado), 'compa': r.de(mios[-4], lado),
            'df': r.de(suyos[0], otro), 'otro': r.de(suyos[1], otro), 'tercero': r.de(mios[-5], lado), 'po': r.de(po, otro)}


def test_el_relato_lleva_a_cada_una():
    for frase, clave in {**SOLO, **CON_PASE}.items():
        uno, dos = J.partes({'tipo': 'tiro', 'detalle': f"Pérez {frase} y remata... por encima"})
        assert uno == clave and clave in J.ARRANQUES and dos == 'alto', (frase, uno, dos)
        assert (clave in J.CON_PASE) == (frase in CON_PASE), clave
        assert J.partes({'tipo': 'tiro', 'lujo': True, 'como': clave, 'detalle': 'recibe de espaldas y la manda por encima'}) == (clave, 'alto')
    for tipo, frases in DESENLACES.items():
        for frase, clave in frases.items():
            assert J.partes({'tipo': tipo, 'detalle': f"Gómez {frase}"})[1] == clave and clave in J.DESENLACES, (tipo, frase)


def test_las_de_siempre_siguen_igual():
    nuevas = {*SOLO.values(), *CON_PASE.values()}
    busca = lambda t: J._busca(J._DICE_ARRANQUE, t.lower(), '?')
    for frase, clave in (("recibe de espaldas, gira", 'giro'), ("la deja de taco", 'taco'), ("le hace un caño", 'cano'), ("tira una pared", 'pared'), ("baja el balon con el pecho", 'pecho')):
        assert busca(frase) == clave, (frase, busca(frase))
    assert not {busca(a) for a in EN._ATAQUE[:EN._N_ATAQUE + 10]} & nuevas
    de = lambda tipo, t: J.partes({'tipo': tipo, 'detalle': t})[1]
    assert de('atajada', "la saca de puños") == 'punos' and de('defensa', "le quita el balon sin falta") == 'roba' and de('tiro', "da en la red lateral") == 'red_lateral'


def test_los_que_salen_son_los_de_la_jugada():
    ctx, lado, _p = _partido()
    at, pasa = ctx.en_cancha[lado][9], ctx.en_cancha[lado][7]
    for frase, clave in CON_PASE.items():
        v = PV.vineta_de({'tipo': 'tiro', 'minuto': 9, 'lado': lado, 'jugador': at, 'pasador': pasa, 'detalle': frase}, ctx)
        assert v['partes'][0] == clave and v['mas']['cobrador'][0] is pasa and v['mas']['at'][0] is at
        v = PV.vineta_de({'tipo': 'tiro', 'minuto': 9, 'lado': lado, 'jugador': at, 'pasador': pasa, 'lujo': True, 'como': clave, 'detalle': 'remata'}, ctx)
        assert v['partes'][0] == clave and v['mas']['cobrador'][0] is pasa
    v = PV.vineta_previa({'tipo': 'gol', 'minuto': 9, 'lado': lado, 'jugador': at, 'asistente': None, 'como': 'doble_cano', 'clase': 'rabona', 'detalle': 'GOL'}, ctx)
    assert v['mas']['otro'][0] is not v['mas']['df'][0], "dos caños, dos defensas distintos"
    po = next(j for j in ctx.en_cancha[lado] if j.posicion == 'POR')
    for tipo in ('atajada', 'defensa'):
        for frase in DESENLACES['atajada']:
            assert PV.vineta_de({'tipo': tipo, 'minuto': 9, 'lado': lado, 'jugador': po, 'detalle': frase}, ctx)['mas']['po'][0] is po, (tipo, frase)


def _recorre(funcion, camara, hasta: int, gente: dict, ms: list, n: int = 0) -> None:
    trio = [gente.get(k) for k in ('at', 'df', 'po')]

    def actua(c, t):
        c.mas = gente
        funcion(c, *trio, t, n)
    VV.ensayar(actua, hasta, camara)
    for t in range(0, hasta + 1, 50):
        t0 = time.perf_counter()
        actua(VV.Cuadro(screen, PV.R_ESCENA, camara), t)
        ms.append((time.perf_counter() - t0) * 1000)


def _sin_trabar(ms: list, que: str) -> None:
    p95 = sorted(ms)[int(len(ms) * .95)]
    print(f"  {que}: {len(ms)} cuadros, p95 {p95:.1f} ms")
    assert p95 < 16, (que, p95)


def test_se_dibujan_enteras_y_sin_trabar():
    ctx, lado, p = _partido()
    gente, ms, solos = _gente(ctx, lado, p), [], []
    for clave in (*SOLO.values(), *CON_PASE.values()):
        corte, camara, f = J.ARRANQUES[clave]
        for n in (0, 1):
            _recorre(f, camara, corte, gente, ms, n)
        _recorre(f, camara, corte, {k: gente[k] for k in ('at', 'df', 'po')}, solos)         # sin acompañantes
        _recorre(f, camara, corte, {}, solos)                                                 # y sin nadie
    for clave in (c for frases in DESENLACES.values() for c in frases.values()):
        camara, f = J.DESENLACES[clave]
        for n in (0, 1):
            _recorre(f, camara, 2600, gente, ms, n)
        _recorre(f, camara, 2600, {k: gente[k] for k in ('at', 'df', 'po')}, solos)
        _recorre(f, camara, 2600, {}, solos)
    _sin_trabar(ms, "arranques y desenlaces")
    _sin_trabar(solos, "arranques y desenlaces sin acompañantes")


def test_los_ratos_libres():
    ctx, lado, p = _partido()
    gente, ms, nada = _gente(ctx, lado, p), [], []
    for g in NUEVOS:
        f, camara = VV.GUIONES[g], VV.CAMARA_GUION[g]
        assert g in J.LIBRES
        for quien, mide in ((gente, ms), ({k: gente[k] for k in ('at', 'df')}, nada), ({}, nada)):
            for n in (0, 1):
                _recorre(lambda c, at, df, po, t, m, f=f: f(c, at, df, t, m), camara, 4300, quien, mide, n)
    _sin_trabar(ms, "ratos libres")
    _sin_trabar(nada, "ratos libres sin acompañantes")
    for quien in (ctx, None):
        salen = [J.libre(quien, tramo, lado).get('guion') for tramo in range(40)]
        assert salen == [J.libre(quien, tramo, lado).get('guion') for tramo in range(40)], "siempre la misma rueda"
        assert all(a not in (b, c) for a, b, c in zip(salen, salen[1:], salen[2:])), salen
        assert quien is None or set(salen) == {None, *J.LIBRES}, salen
    v = next(v for v in (J.libre(ctx, tramo, lado) for tramo in range(12)) if v.get('guion') == 'ole')
    assert len({id(q[0]) for q in (v['a'], *v['mas'].values())}) == 3, "el triángulo es de tres distintos"


def test_la_pelota_no_se_despega_ni_salta():
    """De un cuadro al otro (16 ms) ni la pelota ni el cuerpo pegan brincos."""
    ctx, lado, p = _partido()
    gente = _gente(ctx, lado, p)

    class Espia(VV.Cuadro):
        def balon(self, x, y, giro=0, s=.74):
            self.bola = (x, y)

        def muneco(self, q, pose, x, sube=0, espejo=False):
            self.cuerpos[id(q)] = (pose, x, sube, espejo)
    casos = [(k, *J.ARRANQUES[k][1:], J.ARRANQUES[k][0]) for k in (*SOLO.values(), *CON_PASE.values())]
    casos += [(k, *J.DESENLACES[k], 2600) for frases in DESENLACES.values() for k in frases.values()]
    casos += [(g, VV.CAMARA_GUION[g], lambda c, at, df, po, t, n, g=g: VV.GUIONES[g](c, at, df, t, n), 4000) for g in NUEVOS if g != 'disputa_aire']     # esa se repite con la pelota fuera del cuadro
    for clave, camara, f, hasta in casos:
        for n in (0, 1):
            antes = None
            for t in range(0, hasta, 16):
                c = Espia(None, (0, 0, 10, 10), camara)
                c.mas, c.bola, c.cuerpos = gente, None, {}
                f(c, gente['at'], gente['df'], gente['po'], t, n)
                if antes:
                    assert abs(c.bola[0] - antes.bola[0]) + abs(c.bola[1] - antes.bola[1]) < 130, (clave, n, t, antes.bola, c.bola)
                    for q, (pose, x, sube, espejo) in c.cuerpos.items():
                        pose0, x0, sube0, espejo0 = antes.cuerpos[q]
                        assert abs(x - x0) + abs(sube - sube0) < 60, (clave, n, t, 'se corre', x0, x)
                        if espejo != espejo0:
                            assert abs(pose0['gi']) < 20, (clave, n, t, 'se voltea de perfil')
                        else:
                            gira = max(E.CANALES[5:], key=lambda k: abs(pose[k] - pose0[k]) * (k[0] in 'mrbc' and k not in ('bo', 'ca')))
                            assert abs(pose[gira] - pose0[gira]) < 52, (clave, n, t, gira, pose0[gira], pose[gira])
                antes = c


def test_los_goles_nuevos():
    from alpha_football.ui.menu import load_league_teams
    a, b = load_league_teams('premier').equipos[:2]
    rep = V.Reparto(a, b, {})
    j, g = next(x for x in a.jugadores if x.posicion == 'DEL'), next(x for x in b.jugadores if x.posicion == 'POR')
    ms = []
    for clase in CIERRES:
        for tabla in (G._PEGA, G.DESDE, G.ENTRA, G.CORRE, G.ARCO, G.SELLOS):
            assert clase in tabla, clase
        for atacante, portero in (((j, 'l'), g), ((j, 'l'), None), (None, g), (None, None)):
            p = G.plan({'minuto': 40, 'portero': portero, 'detalle': '', 'clase': clase}, atacante, 'l', (0, 0), 'l')
            assert p['clase'] == clase
            G.preparar(p, rep)
            for t in range(0, p['ms'], 50):
                t0 = time.perf_counter()
                G.dibujar(screen, p, rep, (a, b), t)
                ms.append((time.perf_counter() - t0) * 1000)
            G.dibujar(screen, p, rep, (a, b), 500, False)
    _sin_trabar(ms, "goles")


def test_la_pelota_sale_de_donde_le_pegan():
    """En el instante del golpe la pelota toca el talón, la punta o el pecho de verdad."""
    from alpha_football.ui.menu import load_league_teams
    a, b = load_league_teams('premier').equipos[:2]
    rep = V.Reparto(a, b, {})
    j = next(x for x in a.jugadores if x.posicion == 'DEL')
    quien = rep.de(j, 'l')
    golpes = {'escorpion': 'talon1', 'rabona': 'punta2', 'trivela': 'punta1', 'taconazo': 'talon1', 'tijera': 'punta1', 'pecho': 'pecho'}
    for clase, parte in golpes.items():
        p = G.plan({'clase': clase}, (j, 'l'), 'l', (0, 0), 'l')
        pose = G._entre_poses(G._de_clase(clase), G.GOLPE)
        x, y = J._hueso(quien, pose, parte, G.DESDE[clase], espejo=clase in G.AL_REVES)
        z = .78 if clase in ('escorpion', 'tijera') else .84
        q = (G.W / 2 + (x - (G.DESDE[clase] - 560) - G.W / 2) * z, G.PISO + (y - VV.SUELO) * z)
        bx, by = G._jugada(screen, p, (quien, None), rep, p['tiempos'][0] * G.GOLPE)
        distancia = ((bx - q[0]) ** 2 + (by - q[1]) ** 2) ** .5 / z
        assert 20 < distancia < 75, (clase, distancia)


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
