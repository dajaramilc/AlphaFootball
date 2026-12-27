"""Reglas editables del juego (db['_reglas']). Usa archivos temporales y nunca toca alpha_football_edited_db.json."""
import json
import os
import sys
import tempfile
from types import SimpleNamespace

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from alpha_football import economia, edicion, ordenes, paises, reglas, voluntad


def _con_reglas(datos, prueba):
    """Ejecuta `prueba` con un diccionario de reglas parcheado en paises._overrides."""
    viejo = paises._overrides
    paises._overrides = lambda clave='ligas': datos if clave == 'reglas' else viejo(clave)
    try:
        prueba()
    finally:
        paises._overrides = viejo


def _con_archivo_db(contenido, prueba):
    """Ejecuta `prueba` apuntando paises.RUTA_DB_EDITADA a un archivo temporal."""
    vieja_ruta = paises.RUTA_DB_EDITADA
    viejo_cache = dict(paises._cache_overrides)
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, 'db_editada.json')
        paises.RUTA_DB_EDITADA = ruta
        paises._cache_overrides.update(mtime=None, ligas={}, copas={}, marcas={}, reglas={}, caras_dt={})
        if contenido is not None:
            with open(ruta, 'w', encoding='utf-8') as f:
                json.dump(contenido, f)
        try:
            prueba(ruta)
        finally:
            paises.RUTA_DB_EDITADA = vieja_ruta
            paises._cache_overrides.clear()
            paises._cache_overrides.update(viejo_cache)


def test_defectos_sin_archivo_y_archivo_temporal():
    def sin_archivo(_ruta):
        assert paises._overrides('reglas') == {}
        assert reglas.de('consejos') == 5 == ordenes.MAX_CONSEJOS
        assert reglas.de('pizarra') == 1
        assert reglas.de('mantenimiento') == 25
        assert economia.funcionamiento_pct() == economia.FUNCIONAMIENTO_PCT == 0.25
        assert reglas.de('ultimo_baile') == 1
        assert reglas.de('camisetas') == 100

    _con_archivo_db(None, sin_archivo)

    def con_archivo(ruta):
        assert paises._overrides('reglas') == {'consejos': 0, 'pizarra': 2, 'mantenimiento': 50}
        assert reglas.de('consejos') == 0
        assert reglas.de('pizarra') == 2
        assert reglas.de('mantenimiento') == 50
        assert reglas.de('ultimo_baile') == 1
        # Al borrar el archivo se reinicia la caché
        os.remove(ruta)
        assert paises._overrides('reglas') == {}
        assert reglas.de('consejos') == 5

    _con_archivo_db({'_reglas': {'consejos': 0, 'pizarra': 2, 'mantenimiento': 50}}, con_archivo)


def test_danado_o_fuera_de_rango_usa_defecto():
    malos = {
        'consejos': -1,
        'pizarra': 9,
        'mantenimiento': '50',
        'ultimo_baile': True,
        'camisetas': 100.5,
    }
    _con_reglas(malos, lambda: [
        (_ for _ in ()).throw(AssertionError(f"{k}={reglas.de(k)}"))
        for k, (defecto, _lo, _hi) in reglas.REGLAS.items()
        if reglas.de(k) != defecto
    ])
    _con_reglas({'consejos': 16, 'pizarra': -2, 'mantenimiento': 61, 'ultimo_baile': 2, 'camisetas': 301}, lambda: (
        None if all(reglas.de(k) == d for k, (d, _lo, _hi) in reglas.REGLAS.items())
        else (_ for _ in ()).throw(AssertionError("no volvió al defecto"))
    ))
    _con_reglas("roto", lambda: (
        None if all(reglas.de(k) == d for k, (d, _lo, _hi) in reglas.REGLAS.items())
        else (_ for _ in ()).throw(AssertionError("dict dañado no volvió al defecto"))
    ))

    viejo = paises._overrides
    def falla(clave='ligas'):
        raise RuntimeError("boom")
    paises._overrides = falla
    try:
        assert reglas.de('consejos') == 5
        assert reglas.de('inexistente') is None
    finally:
        paises._overrides = viejo


def test_cero_consejos():
    import pygame
    from alpha_football.ui import match_screen as MS, partido_visual as PV
    import test_presentacion_v410 as T

    def prueba():
        assert ordenes.max_consejos() == 0
        e = T.estado_carrera()
        p, lado = T._vivo(e)
        mi = e['mi_equipo']
        mi.estilo_dt, mi.ordenes = 'anchelottismo', {}
        ctx = e['sim_ctx']
        local = next(eq for eq in e['liga'].equipos if eq.id == p.local_id)
        visitante = next(eq for eq in e['liga'].equipos if eq.id == p.visitante_id)
        res = ordenes.banca(ctx, local, visitante, lado, -1, 30, 3, usados=0)
        assert res['lectura'] and res['consejos'] == []

        e['sim_banca_vista'] = {'datos': {'lectura': res['lectura'], 'consejos': [
            {'cambio': {'linea': 1}, 'titulo': 'Prueba', 'porque': 'prueba', 'mejora': 2}
        ]}}
        e['sim_consejos'] = 0
        MS._hacer_caso(e, mi, local, visitante, 0, 30)
        assert e['sim_consejos'] == 0 and mi.ordenes == {}

        # Comprobar que el recuadro se dibuja con los textos esperados
        textos = []
        viejo_texto = PV.M.texto
        PV.M.texto = lambda s, txt, *a, **k: (textos.append(str(txt)), viejo_texto(s, txt, *a, **k))[1]
        try:
            PV.segundo_entrenador(T.screen, res, False, (0, 0), usados=0)
        finally:
            PV.M.texto = viejo_texto
        assert "Hoy solo miro." in textos and "Los consejos están apagados." in textos
        assert "Ya te dije todo." not in textos

    _con_reglas({'consejos': 0}, prueba)


def test_pizarra_minutos_dt():
    esperados = {
        0: (46, 70),
        1: ordenes.MINUTOS_DT,
        2: (8, 14, 20, 26, 32, 39, 46, 51, 56, 61, 65, 70, 74, 79, 83),
    }
    for nivel, minutos in esperados.items():
        def prueba(m=minutos):
            assert ordenes.minutos_dt() == m
        _con_reglas({'pizarra': nivel}, prueba)


def test_mantenimiento_cero_y_cincuenta():
    from test_auditoria_logica import _base
    from alpha_football import finanzas as F

    def con_cero():
        assert economia.funcionamiento_pct() == 0.0
        assert economia.funcionamiento_anual(100_000_000) == 0
        assert all(' 0 %' not in r for m in ('realista', 'estricta') for r in economia.MODOS[m]['reglas'])
        assert any('no tiene gasto fijo' in r for r in economia.MODOS['realista']['reglas'])
        e = _base('premier', 1)
        F.asegurar_contratos(e)
        economia.elegir(e, 'realista')
        antes = e['mi_equipo'].balance
        assert economia.cobrar_funcionamiento(e, e['liga'].num_jornadas) == 0
        assert e['mi_equipo'].balance == antes
        assert economia.funcionamiento_info(e) == (0, 0)

    def con_cincuenta():
        assert economia.funcionamiento_pct() == 0.5
        assert economia.funcionamiento_anual(100_000_000) == 50_000_000
        assert any('50 %' in r for r in economia.MODOS['realista']['reglas'])
        assert any('50 %' in r for r in economia.MODOS['estricta']['reglas'])

    _con_reglas({'mantenimiento': 0}, con_cero)
    _con_reglas({'mantenimiento': 50}, con_cincuenta)
    assert economia.funcionamiento_anual(100_000_000) == 25_000_000


def test_ultimo_baile_apagado():
    viejo_renombre = voluntad.estatus.renombre
    voluntad.estatus.renombre = lambda _j: voluntad.estatus.ESTRELLA + 10
    try:
        estrella_mayor = SimpleNamespace(edad=38, promedio_nota=5.8, partidos_jugados=10, forma='mala')
        assert voluntad.cede(estrella_mayor) > 0
        _con_reglas({'ultimo_baile': 0}, lambda: (
            None if voluntad.cede(estrella_mayor) == 0.0
            else (_ for _ in ()).throw(AssertionError("ultimo_baile apagado dejó ceder"))
        ))
    finally:
        voluntad.estatus.renombre = viejo_renombre


def test_edicion_reglas_y_problemas():
    assert edicion.paginas('reglas') == [('juego', "Reglas")]
    claves = [c['clave'] for c in edicion.campos({}, 'reglas', 'juego', 'juego')]
    assert claves == ['consejos', 'pizarra', 'mantenimiento', 'ultimo_baile', 'camisetas']

    db = {}
    assert edicion.fijar(db, 'reglas', 'juego', 'consejos', 0) == ''
    assert db == {'_reglas': {'consejos': 0}}
    assert edicion.valor(db, 'reglas', 'juego', 'consejos') == 0
    assert edicion.editado(db, 'reglas', 'juego', 'consejos') is True

    assert edicion.fijar(db, 'reglas', 'juego', 'ultimo_baile', 0) == ''
    assert edicion.valor(db, 'reglas', 'juego', 'ultimo_baile') == 0
    assert edicion.fijar(db, 'reglas', 'juego', 'ultimo_baile', True) != ''
    assert edicion.fijar(db, 'reglas', 'juego', 'mantenimiento', 99) != ''
    assert edicion.fijar(db, 'reglas', 'juego', 'camisetas', 200) == ''
    assert edicion.valor(db, 'reglas', 'juego', 'camisetas') == 200

    # Volver a fábrica quita la clave y, si queda vacío, quita '_reglas'
    assert edicion.fijar(db, 'reglas', 'juego', 'consejos', None) == ''
    assert edicion.fijar(db, 'reglas', 'juego', 'ultimo_baile', None) == ''
    assert edicion.fijar(db, 'reglas', 'juego', 'camisetas', None) == ''
    assert '_reglas' not in db
    assert edicion.valor(db, 'reglas', 'juego', 'consejos') is None
    assert edicion.editado(db, 'reglas', 'juego', 'consejos') is False

    # Problemas con valores fuera de rango o dañados
    assert edicion.problemas({'_reglas': {'consejos': 0, 'pizarra': 2}}) == []
    assert edicion.problemas({'_reglas': {'consejos': 20}})
    assert edicion.problemas({'_reglas': {'mantenimiento': -5}})
    assert edicion.problemas({'_reglas': {'ultimo_baile': True}})
    assert edicion.problemas({'_reglas': {'inventada': 1}})
    assert edicion.problemas({'_reglas': 'dañado'})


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
