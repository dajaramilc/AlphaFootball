# -*- coding: utf-8 -*-
"""
Nombres de los estadios: «marca + nombre propio». La marca sale del patrocinio de estadio (no se puede quitar ni
escribir a mano) y el nombre propio es el de data/estadios_nombres.py o el que le pongas a tu club.
Estado en datos_carrera['estadio_nombre'] = {'club', 'propio', 'anteriores': {club: propio}}.
"""
from __future__ import annotations

import difflib
import logging
import random
import re
import unicodedata
from typing import Any

from alpha_football.data.estadios_nombres import NOMBRES

logger = logging.getLogger(__name__)

MAX = 22


def _nombre_club(equipo: Any) -> str:
    return str(getattr(equipo, 'nombre', '') or '')


def propio_original(equipo: Any) -> str:
    """El nombre propio de fábrica; el club creado por el user, el que escogió al fundarlo."""
    try:
        extras = getattr(equipo, 'extras', None) or {}
        if extras.get('estadio'):
            return str(extras['estadio'])[:MAX].strip()
        club = str(getattr(equipo, 'nombre_original', '') or '') or _nombre_club(equipo)
        if club in NOMBRES:
            return NOMBRES[club]
        puesto = str((getattr(equipo, 'identidad', None) or {}).get('estadio') or '').strip()
        ciudad = str(getattr(equipo, 'ciudad', '') or '').strip()
        return (puesto or (f"Municipal de {ciudad}" if ciudad else "La Cancha"))[:MAX].strip()
    except Exception as e:
        logger.error(f"estadios: sin nombre de fábrica: {e}")
        return "La Cancha"


def _es_mio(estado: Any, equipo: Any) -> bool:
    mi = (estado or {}).get('mi_equipo')
    return mi is not None and _nombre_club(mi) == _nombre_club(equipo)


def _guardado(estado: Any) -> dict:
    d = ((estado or {}).get('datos_carrera') or {}).get('estadio_nombre')
    return d if isinstance(d, dict) else {}


def _propio(estado: Any, equipo: Any) -> str:
    club, d = _nombre_club(equipo), _guardado(estado)
    puesto = d.get('propio') if d.get('club') == club else (d.get('anteriores') or {}).get(club)
    if not puesto and _es_mio(estado, equipo):
        from alpha_football import club_propio
        puesto = (club_propio.activo(estado) or {}).get('estadio')
    de_fabrica, puesto = propio_original(equipo), str(puesto or '').strip()
    return de_fabrica if puesto == de_fabrica else puesto[:MAX] or de_fabrica


def _marca(estado: Any, equipo: Any) -> str:
    """La del contrato vigente en tu club; en los demás, la del editor o la real."""
    from alpha_football import patrocinios as P
    if _es_mio(estado, equipo) and estado.get('liga') is not None:
        contrato = P.datos(estado)['contratos'].get('estadio')
        return str(contrato['marca']) if contrato else ''
    return P.marca_de(estado, equipo, 'estadio')


def partes(estado: Any, equipo: Any) -> tuple:
    """(marca, propio); marca '' si el estadio no tiene patrocinio."""
    try:
        marca = _marca(estado, equipo)
    except Exception as e:
        logger.error(f"estadios: sin marca para {_nombre_club(equipo)}: {e}")
        marca = ''
    try:
        return marca, _propio(estado, equipo)
    except Exception as e:
        logger.error(f"estadios: sin nombre propio para {_nombre_club(equipo)}: {e}")
        return marca, propio_original(equipo)


def nombre(estado: Any, equipo: Any) -> str:
    return ' '.join(p for p in partes(estado, equipo) if p)


_CON_EL = frozenset("Estadio Parque Muelle Hipódromo Monumental Monumentalito Coliseo Coloso Techo Nuevo Olímpico Complejo "
                    "Campus Campo Templo Municipal Velódromo Cementerio Patio Reino Oasis Domo Gigante Gran Bosque Paraíso "
                    "Centenario Cilindro Infierno Banco Postre".split())
_CON_LA = frozenset("Arena Isla Ciudad Casa Fossa República".split())


def con_articulo(estadio: str) -> str:
    """El nombre listo para ir después de «en»: «el Parque de los Principitos», «la Arena Averiada», «Old Trasto»."""
    primera = estadio.split(' ', 1)[0]
    return f"el {estadio}" if primera in _CON_EL else f"la {estadio}" if primera in _CON_LA else estadio


def en(estado: Any, equipo: Any) -> str:
    """El estadio de `equipo` como se dice en una frase (con artículo si lo pide)."""
    return con_articulo(nombre(estado, equipo))


def de(estadio: str) -> str:
    """«de Old Trasto», «del Parque…», «del Emirato Frío» (recibe lo que devuelve `en`)."""
    return f"del {estadio[3:]}" if estadio.startswith(('el ', 'El ')) else f"de {estadio}"


def a(estadio: str) -> str:
    return f"al {estadio[3:]}" if estadio.startswith(('el ', 'El ')) else f"a {estadio}"


def puede_renombrar(estado: Any, equipo: Any) -> bool:
    return bool(estado and not estado.get('torneo_libre') and not estado.get('reto_partido') and _es_mio(estado, equipo))


def _plano(texto: str) -> str:
    """Minúsculas sin tildes ni signos, con los números que se hacen pasar por letras traducidos."""
    t = unicodedata.normalize('NFKD', str(texto).lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z ]+', '', t.translate(str.maketrans('013457@$', 'oieastas')))


def _imita(texto: str, marca: str) -> bool:
    t, m = _plano(texto), _plano(marca).replace(' ', '')
    if not m:
        return False
    junto = t.replace(' ', '')
    if m == junto or (len(m) >= 4 and m in junto):
        return True
    palabras = t.split()
    trozos = palabras + [a + b for a, b in zip(palabras, palabras[1:])]
    claves = [m] + [p for p in _plano(marca).split() if len(p) >= 5]
    return any(p == c or (len(c) >= 4 and difflib.SequenceMatcher(None, p, c).ratio() >= 0.75)
               for p in trozos for c in claves)


def original(estado: Any, equipo: Any) -> str:
    """Al que vuelve el renombrado: en tu club fundado, el que le pusiste."""
    from alpha_football import club_propio
    puesto = (club_propio.activo(estado) or {}).get('estadio') if _es_mio(estado, equipo) else ''
    return str(puesto or '').strip()[:MAX] or propio_original(equipo)


def lamina_noticia(estado: Any, equipo: Any, nivel: int) -> dict:
    """Lo que se le pasa a noticias.publicar para que la foto sea el estadio (ui/laminas.foto)."""
    club = {'nombre': _nombre_club(equipo), 'nombre_original': getattr(equipo, 'nombre_original', None),
            'identidad': getattr(equipo, 'identidad', None)}
    return {'lamina': 'estadio_vivo', 'estadio': {'club': club, 'nivel': int(nivel), 'partes': list(partes(estado, equipo))}}


def renombrar(estado: dict, texto: str) -> tuple:
    """(ok, mensaje). Texto vacío = vuelve al nombre original."""
    try:
        mi = (estado or {}).get('mi_equipo')
        if not puede_renombrar(estado, mi):
            return False, "Solo puedes renombrar el estadio de tu club en la carrera."
        nuevo = ' '.join(str(texto or '').split())
        if len(nuevo) > MAX:
            return False, f"Máximo {MAX} letras."
        marca, antes = partes(estado, mi)
        if nuevo and _imita(nuevo, marca):
            return False, f"{marca} ya va en el letrero por contrato: no la escribas."
        de_fabrica = original(estado, mi)
        final = nuevo or de_fabrica
        if final == antes:
            return True, f"El estadio sigue siendo {nombre(estado, mi)}."
        dc = estado.setdefault('datos_carrera', {})
        d = _guardado(estado)
        anteriores = dict(d.get('anteriores') or {})
        if d.get('club') and d['club'] != mi.nombre:
            anteriores[d['club']] = d.get('propio', '')
        anteriores.pop(mi.nombre, None)
        dc['estadio_nombre'] = {'club': mi.nombre, 'propio': final, 'anteriores': anteriores}
        _contar(estado, 'nombre', nombre(estado, mi), 1)
        if final != de_fabrica:
            from alpha_football import logros
            logros.desbloquear(estado, 'padrino_cemento')
        return True, f"Listo: ahora es {nombre(estado, mi)}."
    except Exception as e:
        logger.error(f"estadios: no se pudo renombrar: {e}", exc_info=True)
        return False, "No se pudo cambiar el nombre."


_TEXTOS = {
    'nombre': (("Estrenan letrero: {e}", "El pintor cobró por letra y {c} no discutió. Desde hoy la casa se llama {e}."),
               ("{e}: así se llama ahora", "La directiva de {c} asegura que el nombre nuevo suma puntos. Nadie lo ha comprobado."),
               ("Bautizo en {c}: nace {e}", "Hubo cinta, tijeras y un señor que todavía dice el nombre viejo. Bienvenido, {e}.")),
    'firma': (("Letrero nuevo: {e}", "{c} vendió el apellido del estadio. La tribuna promete decirle como siempre."),
              ("El estadio ya es {e}", "Llegó la marca con su letrero gigante. En {c} dicen que la plata no huele a pintura."),
              ("{c} juega ahora en {e}", "El patrocinio manda: nombre nuevo, mismas goteras.")),
    'sale': (("Bajan la marca: vuelve {e}", "Se acabó el patrocinio y {c} recupera su nombre. Sobran tornillos."),
             ("Otra vez {e}", "El letrero de la marca salió en camioneta. La hinchada de {c} no la despidió."),
             ("{e}, sin apellido comercial", "En {c} vuelven a decir el nombre completo sin cobrarle a nadie.")),
}


def _contar(estado: dict, motivo: str, estadio: str, animo: int) -> None:
    """Noticia, correo y un empujón a la popularidad (máximo uno por temporada)."""
    try:
        from alpha_football import correo, noticias
        club = estado['mi_equipo'].nombre
        titular, cuerpo = (t.format(e=estadio, c=club) for t in random.choice(_TEXTOS[motivo]))
        from alpha_football import ciudad
        mi = estado['mi_equipo']
        noticias.publicar(estado, 'otro', titular, cuerpo, importancia=3, categoria='club', equipos=[mi],
                          **lamina_noticia(estado, mi, ciudad.nivel_estadio(estado, mi)))
        correo.enviar(estado, 'presidente', titular, cuerpo)
        dc = estado.setdefault('datos_carrera', {})
        temporada = int(estado.get('temporada', 1) or 1)
        if dc.get('estadio_aficion') != temporada:
            from alpha_football import finanzas
            finanzas._cambiar_popularidad(estado, animo)
            dc['estadio_aficion'] = temporada
    except Exception as e:
        logger.error(f"estadios: no se pudo contar el cambio de nombre: {e}", exc_info=True)


def cambio_letrero(estado: dict, marca_antes: str) -> None:
    """Lo llama patrocinios al firmar, vencer o rescindir el contrato del estadio."""
    mi = estado.get('mi_equipo')
    marca = partes(estado, mi)[0]
    if marca != marca_antes:
        _contar(estado, 'firma' if marca else 'sale', nombre(estado, mi), -1 if marca else 1)
