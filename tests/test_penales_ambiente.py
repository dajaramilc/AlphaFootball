"""El ambiente de la tanda de penales: el peso de cada tiro, las reacciones, que se pueda saltar y que ningún cuadro sea lento."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
import test_charla_rivales_penales as TC
from alpha_football import tanda as TA
from alpha_football.ui import manga as M, penales_ambiente as A, penales_vivo as PV, vinetas as V

screen, reloj = TC.screen, [1000]
G, F = 'gol', 'fuera'


def _tiro(t, res, lado='izq', vuela='der'):
    x = {'mio': TA.turno_mio(t), 'jugador': TA.cobrador(t), 'lado': lado, 'vuela': vuela, 'res': res, 'ronda': TA.ronda(t)}
    t['tiros'].append(x)
    return x


def _abrir(previos=(), empiezo=True, talla=None):
    e, a, b, t = TC._tanda(4, empiezo)
    e['mi_equipo'] = a
    for res in previos:
        _tiro(t, res)
    r = V.Reparto(a, b, e)
    r.talla = r.talla if talla is None else talla
    return e, PV.abrir(e, t, a, b, 'l', r)


def _cuadro(e, d, ms, teclas=()):
    reloj[0] = d['desde'] + ms
    return PV.paso(screen, d, e, list(teclas), None, (0, 0))


def test_peso_de_cada_tiro():
    def de(*previos, empiezo=True):
        t = TC._tanda(1, empiezo)[3]
        for r in previos:
            _tiro(t, r)
        return A.peso(t)
    assert de()[1:] == ('', None) and de()[0] < .5
    assert de(G, F, G, F, F, F) == (1.0, "¡Si lo mete, ganas la tanda!", True)
    assert de(*[G] * 9) == (1.0, "¡Si lo atajas, ganas la tanda!", True)
    assert de(*[G] * 9, empiezo=False) == (1.0, "¡Si lo falla, se acabó!", False)
    assert de(*[G] * 10, F) == (1.0, "¡Si lo mete, se acabó!", False)
    assert .5 < de(*[G] * 10)[0] < 1                                  # muerte súbita, pero todavía no define
    t = TC._tanda(1)[3]
    A.peso(t)
    assert t['tiros'] == [], "preguntar cuánto pesa no puede patear"


def test_reacciones_de_los_companeros():
    e, d = _abrir()
    amb = d['amb']
    for res in PV.CAE:
        for mio in (True, False):
            x = {'mio': mio, 'res': res}
            contento = (res == 'gol') is mio
            assert {amb.animo(contento, x, 3000, PV.SELLO, .3, i) for i in range(5)} == {'salta'}
            assert not {amb.animo(not contento, x, 3000, PV.SELLO, .3, i) for i in range(5)} & {'salta', 'espera'}
            assert 'salta' not in {amb.animo(True, x, PV.SELLO - 1, PV.SELLO, .3, i) for i in range(5)}, "nadie celebra antes de tiempo"
    assert 'no_mira' in {amb.animo(True, None, 0, PV.SELLO, 1, i) for i in range(5)}


def test_todas_las_fases_y_estadios_sin_tirones():
    for talla in ('', 'm', 'p'):
        e, d = _abrir((G, F, G, F, F, F), talla=talla)
        d['lluvia'] = talla == 'm'
        _cuadro(e, d, 0)
        V.esperar(60)
        assert d['amb'].lista and d['amb'].filas
        ts = []
        for fase in ('elige', *PV.CAE):
            if fase != 'elige':
                d['t']['tiros'] = d['t']['tiros'][:6]
                d.update(fase='tiro', x=_tiro(d['t'], fase, 'izq', 'izq' if fase == 'ataja' else 'der'), desde=reloj[0], sono=True, oidos=set())
                _cuadro(e, d, 0)
                V.esperar(60)
            for ms in range(0, 3150, 90):
                t0 = time.perf_counter()
                _cuadro(e, d, ms)
                ts.append((time.perf_counter() - t0) * 1000)
                assert d['fase'] == ('elige' if fase == 'elige' else 'tiro')
        media = sorted(ts)[len(ts) // 2]
        print(f"    estadio {talla or 'grande'}: {media:.1f} ms por cuadro")
        assert media < 16, media


def test_no_hay_que_esperar_la_caminada():
    e, d = _abrir()
    _cuadro(e, d, 50, [pygame.K_1])
    assert d['fase'] == 'tiro' and len(d['t']['tiros']) == 1
    _cuadro(e, d, PV.SELLO + 200, [pygame.K_RETURN])
    assert d['fase'] == 'tiro', "el resultado alcanza a verse"
    _cuadro(e, d, PV.SELLO + 400 + 240, [pygame.K_RETURN])      # la parada del golpe corre el sello hasta 240 ms
    assert d['fase'] == 'elige' and not d['oidos'] - {'murmullo 0'}


def test_el_heroe_del_final():
    for previos, res, gane, portero in (([G] * 9, 'ataja', True, True), ([G, F, G, F, F, F], G, True, False), ([G] * 10 + [F], G, False, False)):
        e, d = _abrir(previos)
        ultimo = _tiro(d['t'], res)
        d.update(fase='fin', desde=reloj[0])
        r = PV._elenco(d)
        assert (r['gane'], r['portero']) == (gane, portero)
        assert r['nombre'] == (d['t']['porteros'][0] if portero else ultimo['jugador'] if gane else d['t']['tiros'][-2]['jugador']).apellido
        for ms in (0, 400, 1600, 4000):
            assert not _cuadro(e, d, ms)
        assert _cuadro(e, d, 4100, [pygame.K_RETURN])


def test_resolver_sola_y_sin_animaciones():
    e, d = _abrir()
    e['animaciones'] = False
    M.fijar_lectura(quieto=True)
    try:
        _cuadro(e, d, 10)
        _cuadro(e, d, 30, [pygame.K_2])
        _cuadro(e, d, 40)
        d['fase'] = 'elige'
        _cuadro(e, d, 50, [pygame.K_a])
        assert d['fase'] == 'fin' and TA.terminada(d['t'])
        assert _cuadro(e, d, 900, [pygame.K_ESCAPE])
    finally:
        M.fijar_lectura(quieto=False)


if __name__ == '__main__':
    pygame.time.get_ticks = lambda: reloj[0]
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print(f"  {nombre}: OK")
