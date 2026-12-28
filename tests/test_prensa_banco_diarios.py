"""Pruebas de integridad y reglas editoriales para prensa_banco_diarios."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alpha_football import prensa_banco, prensa_banco_contexto, prensa_banco_medios
from alpha_football.prensa_banco_diarios import BANCO_DIARIOS, TITULARES
from alpha_football.prensa_medios import MEDIOS

TONOS_VALIDOS = {
    'motivador', 'provocador', 'humilde', 'agresivo',
    'ironico', 'diplomatico', 'elogioso', 'evasivo',
}
CANTIDADES = {'pre': 4, 'gana': 2, 'empata': 2, 'pierde': 2}
MARCAS_PERMITIDAS = {'rival', 'club'}
PROHIBIDAS_PRE = ('ganar', 'vamos a por', 'vamos con todo', 'el título', 'imponer')
PATRON_MARCA = re.compile(r'\{([^{}]*)\}')


def _extraer_textos(obj, preguntas, respuestas):
    """Recoge recursivamente textos y respuestas de los bancos existentes."""
    if isinstance(obj, dict):
        if isinstance(obj.get('texto'), str) and isinstance(obj.get('respuestas'), dict):
            preguntas.add(obj['texto'].strip())
            for r in obj['respuestas'].values():
                if isinstance(r, str):
                    respuestas.add(r.strip())
            return
        for v in obj.values():
            _extraer_textos(v, preguntas, respuestas)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _extraer_textos(item, preguntas, respuestas)


def _textos_existentes():
    preguntas, respuestas = set(), set()
    for mod in (prensa_banco, prensa_banco_contexto, prensa_banco_medios):
        for nombre, val in vars(mod).items():
            if nombre.isupper():
                _extraer_textos(val, preguntas, respuestas)
    try:
        from alpha_football import prensa
        for nombre in ('BANCO', 'BANCO_JUGADOR', 'BANCO_PRE', 'BANCO_POST'):
            if hasattr(prensa, nombre):
                _extraer_textos(getattr(prensa, nombre), preguntas, respuestas)
    except Exception as exc:
        print(f"Aviso al leer alpha_football.prensa: {exc}")
    return preguntas, respuestas


def _validar_marcas(texto, permitidas):
    for m in PATRON_MARCA.findall(texto):
        assert m in permitidas, f"Marca no permitida {{{m}}} en: {texto}"
    sin_marcas = PATRON_MARCA.sub('', texto)
    assert '{' not in sin_marcas and '}' not in sin_marcas, f"Llaves sueltas en: {texto}"


def test_estructura_y_cantidades():
    assert set(BANCO_DIARIOS) == set(MEDIOS), (
        f"Claves distintas: {set(BANCO_DIARIOS) ^ set(MEDIOS)}"
    )
    assert set(TITULARES) == set(MEDIOS), (
        f"Claves de TITULARES distintas: {set(TITULARES) ^ set(MEDIOS)}"
    )
    total = 0
    for clave, bloques in BANCO_DIARIOS.items():
        assert set(bloques) == set(CANTIDADES), f"{clave}: bloques {set(bloques)}"
        for momento, esperado in CANTIDADES.items():
            lista = bloques[momento]
            assert len(lista) == esperado, f"{clave}.{momento}: {len(lista)} != {esperado}"
            total += len(lista)
    assert total == 90, f"Total preguntas: {total}"


def test_reglas_de_preguntas_y_tonos():
    vistas_preguntas = set()
    vistas_respuestas = set()
    exist_preguntas, exist_respuestas = _textos_existentes()

    for clave, bloques in BANCO_DIARIOS.items():
        medio = MEDIOS[clave]
        gustan = set(medio['gustan'])
        molestan = set(medio['molestan'])
        tonos_del_diario = set()

        for momento, lista in bloques.items():
            for q in lista:
                assert set(q) == {'texto', 'respuestas'}, f"{clave}.{momento}: claves {set(q)}"
                texto = q['texto']
                respuestas = q['respuestas']

                assert isinstance(texto, str) and texto.strip(), f"{clave}.{momento}: pregunta vacía"
                assert len(texto) <= 130, f"{clave}.{momento}: pregunta larga ({len(texto)}): {texto}"
                assert '—' not in texto, f"Raya larga en pregunta: {texto}"
                _validar_marcas(texto, MARCAS_PERMITIDAS)

                assert texto not in vistas_preguntas, f"Pregunta repetida en banco: {texto}"
                assert texto not in exist_preguntas, f"Pregunta repetida con banco existente: {texto}"
                vistas_preguntas.add(texto)

                assert len(respuestas) == 4, f"{clave}.{momento}: {len(respuestas)} respuestas en {texto}"
                tonos = set(respuestas)
                assert tonos <= TONOS_VALIDOS, f"Tonos inválidos en {clave}.{momento}: {tonos - TONOS_VALIDOS}"
                assert tonos & gustan, f"{clave}.{momento}: falta tono que guste en: {texto}"
                assert tonos & (molestan | {'evasivo'}), (
                    f"{clave}.{momento}: falta tono que moleste o evasivo en: {texto}"
                )
                tonos_del_diario.update(tonos)

                for tono, resp in respuestas.items():
                    assert isinstance(resp, str) and resp.strip(), f"Respuesta vacía en {clave}.{momento}.{tono}"
                    assert len(resp) <= 75, (
                        f"{clave}.{momento}.{tono}: respuesta larga ({len(resp)}): {resp}"
                    )
                    assert '—' not in resp, f"Raya larga en respuesta: {resp}"
                    _validar_marcas(resp, MARCAS_PERMITIDAS)
                    assert resp not in vistas_respuestas, f"Respuesta repetida en banco: {resp}"
                    assert resp not in exist_respuestas, f"Respuesta repetida con existente: {resp}"
                    vistas_respuestas.add(resp)

                    if momento == 'pre' and tono in ('motivador', 'provocador'):
                        baja = resp.lower()
                        for prohibida in PROHIBIDAS_PRE:
                            assert prohibida not in baja, (
                                f"Palabra prohibida '{prohibida}' en pre.{clave}.{tono}: {resp}"
                            )

        assert gustan <= tonos_del_diario, f"{clave}: faltan gustos {gustan - tonos_del_diario}"
        assert molestan <= tonos_del_diario, f"{clave}: faltan molestias {molestan - tonos_del_diario}"

    assert len(vistas_preguntas) == 90
    assert len(vistas_respuestas) == 360


def test_titulares():
    vistos = set()
    for clave, grupos in TITULARES.items():
        assert set(grupos) == {'malo', 'bueno'}, f"TITULARES.{clave}: claves {set(grupos)}"
        for tipo in ('malo', 'bueno'):
            lista = grupos[tipo]
            assert len(lista) == 6, f"TITULARES.{clave}.{tipo}: {len(lista)} != 6"
            for t in lista:
                assert isinstance(t, str) and t.strip()
                assert '{q}' in t, f"Falta {{q}} en titular: {t}"
                _validar_marcas(t, {'q'})
                assert not t.endswith('.'), f"Titular con punto final: {t}"
                largo_real = len(t.replace('{q}', 'X' * 20))
                assert largo_real <= 60, f"Titular largo ({largo_real}): {t}"
                assert '—' not in t, f"Raya larga en titular: {t}"
                assert t not in vistos, f"Titular repetido: {t}"
                vistos.add(t)
    assert len(vistos) == 108


def main():
    test_estructura_y_cantidades()
    test_reglas_de_preguntas_y_tonos()
    test_titulares()
    print("OK: prensa_banco_diarios paso todas las pruebas (90 preguntas, 360 respuestas, 108 titulares).")


if __name__ == '__main__':
    main()
