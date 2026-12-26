"""Duraciones, compatibilidad e hitos de las obras."""
import json
from test_ciudad import C, rico, parejo, saltar


def test_tabla_y_textos():
    grupos = {
        ('estadio',): (90, 150, 230, 320),
        ('entrenamiento', 'academia', 'tienda', 'residencia'): (50, 75, 110, 150),
        ('clinica', 'gimnasio'): (40, 60, 90, 125),
        ('ojeadores', 'analisis', 'plaza'): (25, 40, 60, 90),
    }
    e = rico()
    for instalaciones, tiempos in grupos.items():
        for k in instalaciones:
            for nivel, esperado in enumerate(tiempos, 2):
                C.asegurar(e)['nivel'][k] = nivel - 1
                assert C.dias(e, k) == esperado
    c = C.asegurar(e)
    c['nivel']['estadio'] = 1
    c['encargados']['estadio'] = {'bueno': 'rapido'}
    assert C.dias(e, 'estadio') == round(90 * .85)
    assert C.texto_duracion(40) == '40 días'
    assert C.texto_duracion(150) == '5 meses'
    assert C.texto_duracion(545) == '1 año y 6 meses'


def test_vieja_hitos_y_bandeja():
    e = rico()
    parejo(e, 2)
    c = C.asegurar(e)
    c['obras'] = [{'k': 'estadio', 'a': 3, 'total': 60, 'hechos': 0, 'ultimo': C.hoy(e).isoformat()}]
    obra = c['obras'][0]
    base = C.factor(e, 'taquilla')
    assert dict(C.efectos(e, 'estadio', 2))['Aforo'] == '9.000'
    saltar(e, 15)
    assert obra['total'] == 60 and C.factor(e, 'taquilla') == base
    saltar(e, 15)
    assert abs(C.factor(e, 'taquilla') - base - .06) < 1e-9
    assert dict(C.efectos(e, 'estadio', 2))['Aforo'] == '15.500'
    c.update(json.loads(json.dumps(c)))
    saltar(e, 15)
    C._avanzar_obras(e, c)
    asuntos = [m['asunto'] for m in e['datos_carrera']['correo']]
    for p in (25, 50, 75):
        assert asuntos.count(f'Estadio: {p}% de obra') == 1
    saltar(e, 15)
    assert not c['obras'] and C.nivel(e, 'estadio') == 3
    assert abs(C.factor(e, 'taquilla') - base - .12) < 1e-9


def test_vieja_ya_avanzada_no_repite():
    e = rico()
    parejo(e, 2)
    c = C.asegurar(e)
    c['obras'] = [{'k': 'estadio', 'a': 3, 'total': 60, 'hechos': 40, 'ultimo': C.hoy(e).isoformat()}]
    C._avanzar_obras(e, c)
    saltar(e, 5)
    asuntos = [m['asunto'] for m in e['datos_carrera']['correo']]
    assert 'Estadio: 25% de obra' not in asuntos and 'Estadio: 50% de obra' not in asuntos
    assert asuntos.count('Estadio: 75% de obra') == 1


if __name__ == '__main__':
    test_tabla_y_textos()
    test_vieja_hitos_y_bandeja()
    test_vieja_ya_avanzada_no_repite()
    print('TODO OK')
