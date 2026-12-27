# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Campos ampliados del editor (sin pygame). La base es el dict de siempre; todo lo nuevo es
opcional y JSON puro. En el dict del club: ciudad, nombre_corto, estrellas, estilo_dt, capitan, cobra_libres,
cobra_corners, rival, rivales_extra, identidad y `extras` (estilo, formacion, estadio, obras, clima,
clasicos, dt_cara). En el jugador: puesto, puestos_sec, cinta, aspecto. En el DT libre: cara. En la liga de
1ª: _ligas[tipo] = sueldos, presupuesto, premio, cupos.

API: paginas(seccion) da solo las páginas NUEVAS; campos, valor, fijar, editado y problemas.
"""
from __future__ import annotations

import logging

from alpha_football import paises as _paises

logger = logging.getLogger(__name__)

PALETA = ('#FFFFFF', '#111111', '#8A8D91', '#C8102E', '#7B1831', '#F15A22', '#FFD100', '#C9A227',
          '#8CC63F', '#007A33', '#00A3A1', '#6CB4EE', '#0057B8', '#0B1F4D', '#5B2A86', '#F06EAA')
COLORES = dict(zip(PALETA, ("Blanco", "Negro", "Gris", "Rojo", "Vinotinto", "Naranja", "Amarillo", "Dorado", "Verde claro",
                          "Verde", "Turquesa", "Celeste", "Azul", "Azul oscuro", "Morado", "Rosado")))
CLIMAS = (('normal', "Sin clima propio"), ('lluvia', "Lluvioso"), ('calor', "Caluroso"), ('altura', "Altura"),
          ('potrero', "Potrero"))
MULTIPLICADORES = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0)
MAX_CORTO, MAX_CIUDAD, MAX_RIVALES, MAX_PREMIO, MAX_CUPOS = 14, 24, 4, 1_000_000_000, 7
DETALLES = (('', "Sin adorno"), ('borde', "Con borde"), ('corona', "Con corona"), ('estrellas1', "Con estrella"))
ESCUDO = ('escudo_forma', 'escudo_division', 'escudo_motivo', 'escudo_detalle')
RASGOS_CARA = ('piel', 'pelo', 'color', 'barba', 'cejas', 'cara', 'nariz', 'cuerpo', 'talla',
               'ojos', 'mirada', 'labios', 'mandibula', 'orejas')

_PAGINAS = {
    'clubes': [('club', "Club"), ('estadio', "Estadio"), ('rivales', "Clásicos"), ('escudo', "Escudo")],
    'jugadores': [('puesto', "Puesto"), ('cara', "Cara"), ('fama', "Estatus")],
    'dts': [('cara', "Cara"), ('fama', "Estatus")],
    'ligas': [('economia', "Economía")],
    'reglas': [('juego', "Reglas")],
}


def paginas(seccion: str) -> list:
    return list(_PAGINAS.get(seccion, []))


# ── lectura tolerante ───────────────────────────────────────────────────────
def entero(x, defecto: int = 0) -> int:
    try:
        return int(x)
    except (TypeError, ValueError, OverflowError):
        return defecto


def _color_parecido(rgb) -> str:
    lejos = lambda h: sum((int(h[i:i + 2], 16) - c) ** 2 for i, c in zip((1, 3, 5), rgb))
    return COLORES[min(PALETA, key=lejos)].lower()


def nombre_de_fabrica(equipo) -> str:
    """El nombre con el que salió el club: por él se buscan estadio, ciudad, escudo, técnico y marcas."""
    leer = equipo.get if isinstance(equipo, dict) else lambda k: getattr(equipo, k, '')
    return str(leer('nombre_original') or leer('nombre') or '')


def formacion_de(equipo) -> str:
    from alpha_football.formaciones import FORMACIONES
    f = (getattr(equipo, 'extras', None) or {}).get('formacion')
    return f if f in FORMACIONES else "4-3-3"


def limpiar(extras) -> dict:
    """Los `extras` de un club sin lo dañado (avisa en el log; nunca falla)."""
    if not extras:
        return {}
    if not isinstance(extras, dict):
        logger.warning(f"edición: datos extra dañados, se ignoran: {extras!r}")
        return {}
    from alpha_football.estadios import MAX
    from alpha_football.formaciones import FORMACIONES
    bien = {
        'estilo': lambda v: v is True,
        'formacion': lambda v: v in FORMACIONES,
        'estadio': lambda v: isinstance(v, str) and 0 < len(v.strip()) <= MAX,
        'obras': lambda v: isinstance(v, dict) and all(1 <= entero(n) <= 5 for n in v.values()),
        'clima': lambda v: v in dict(CLIMAS),
        'clasicos': lambda v: v is True,
        'dt_cara': lambda v: isinstance(v, dict),
        'dt_huella': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100,
    }
    salida = {}
    for k, v in extras.items():
        try:
            if k in bien and bien[k](v):
                salida[k] = v
                continue
        except Exception:
            pass
        logger.warning(f"edición: se ignora «{k}» dañado: {v!r}")
    return salida


def rasgos_cara(cara) -> dict:
    """Lo guardado de una cara, como lo entiende ui/personajes (solo lo válido)."""
    if not isinstance(cara, dict) or not cara:
        return {}
    from alpha_football import tecnico
    from alpha_football.aspecto import EXTRAS, GESTOS, VOCABULARIO
    r = {}
    for k in RASGOS_CARA + ('boca',):
        validos = tuple(VOCABULARIO.get(k, ())) + tuple(GESTOS.get(k, ())) + tuple(tecnico.OPCIONES.get(k, ()))
        if cara.get(k) is not None and cara[k] in validos:
            r[k] = cara[k]
    extras = cara.get('extras')
    if isinstance(extras, (list, tuple)):
        r['extras'] = tuple(e for e in extras if e in EXTRAS)
    elif any(e in cara for e in tecnico.EXTRAS):
        r['extras'] = tuple(e for e in tecnico.EXTRAS if cara.get(e) is True)
    if any(k in cara for k in tecnico.AJUSTES):
        r['ajuste'] = tuple(max(-3, min(3, entero(cara.get(k)))) for k in tecnico.AJUSTES)
    return r


def caras_dt(db: dict) -> dict:
    """{nombre normalizado del DT: cara} de los técnicos a los que se les cambió la cara."""
    from alpha_football.aspecto import normal
    from alpha_football.data.entrenadores import DT_REALES
    salida = {}
    for lista in db.values() if isinstance(db, dict) else ():
        for x in lista if isinstance(lista, list) else ():
            if not isinstance(x, dict):
                continue
            extras = x.get('extras') if isinstance(x.get('extras'), dict) else {}
            cara = extras.get('dt_cara') if 'jugadores' in x else x.get('cara')
            if not isinstance(cara, dict):
                continue
            if 'jugadores' in x:
                real = DT_REALES.get(nombre_de_fabrica(x))
                nombre = x.get('dt_nombre') or (real[0] if real else '')
            else:
                nombre = x.get('nombre')
            if nombre:
                salida[normal(nombre)] = cara
    return salida


# ── campos ──────────────────────────────────────────────────────────────────
def _campo(clave, rotulo, tipo, opciones=(), minimo=0, maximo=0, vacio="Automático", ayuda=''):
    return {'clave': clave, 'rotulo': rotulo, 'tipo': tipo, 'opciones': list(opciones), 'min': minimo,
            'max': maximo, 'vacio': vacio, 'ayuda': ayuda}


def _equipo(ficha: dict):
    from alpha_football.models import Equipo
    return Equipo.from_dict(ficha)


def _clubes(db: dict) -> list:
    return [str(e.get('nombre', '')) for k, lst in db.items() if not k.startswith('_') and isinstance(lst, list)
            for e in lst if isinstance(e, dict) and 'jugadores' in e]


def _rivales_posibles(db: dict, ficha: dict) -> list:
    """Los demás clubes: primero los de su país (su división delante) y después el resto, cada grupo por orden alfabético."""
    pais, _div = _liga_de(db, ficha)
    cerca = {}
    for orden, clave in ((1, pais), (1, 'segunda_' + pais), (0, _clave_de(db, ficha))):
        cerca.update({str(e.get('nombre', '')): orden for e in db.get(clave) or () if isinstance(e, dict)})
    return sorted((n for n in _clubes(db) if n != ficha.get('nombre')), key=lambda n: (cerca.get(n, 2), n))


def _clave_de(db: dict, ficha: dict) -> str:
    return next((k for k, lista in db.items() if isinstance(lista, list) and any(e is ficha for e in lista)), '')


def _opciones_jugadores(ficha: dict) -> list:
    return [(j.get('id'), f"{j.get('nombre', '')} {j.get('apellido', '')}".strip())
            for j in ficha.get('jugadores') or []]


def _liga_de(db: dict, ficha: dict) -> tuple:
    for clave, lista in db.items():
        if isinstance(lista, list) and any(e is ficha for e in lista):
            seg = clave.startswith('segunda_')
            return (clave[len('segunda_'):] if seg else clave), 2 if seg else 1
    return '', int(ficha.get('division', 1) or 1)


def _campos_club(db, pagina, ficha) -> list:
    if pagina == 'club':
        from alpha_football.estilos import ESTILOS_UI, NOMBRE_ESTILO
        from alpha_football.formaciones import lista_formaciones
        eq = _equipo(ficha)
        jugadores = _opciones_jugadores(ficha)
        return [
            _campo('ciudad', "Ciudad", 'texto', maximo=MAX_CIUDAD, vacio=eq.ciudad,
                   ayuda="En las ciudades altas el visitante se ahoga."),
            _campo('nombre_corto', "Nombre corto", 'texto', maximo=MAX_CORTO, vacio=f"Automático: {eq.corto}"),
            _campo('estrellas', "Prestigio", 'opcion', [(n / 10, f"{n / 10:.1f}".replace('.', ',')) for n in range(10, 51)],
                   1.0, 5.0, f"{eq.estrellas:.1f}".replace('.', ',') + " estrellas",
                   "Pesa en el presupuesto, el estadio, el técnico y quién quiere venir."),
            _campo('estilo', "Estilo de juego", 'opcion', [(e, NOMBRE_ESTILO.get(e, e)) for e in ESTILOS_UI],
                   vacio="El de su técnico"),
            _campo('formacion', "Formación", 'opcion', [(f, f) for f in lista_formaciones()], vacio="Automática: 4-3-3"),
            _campo('capitan', "Capitán", 'opcion', jugadores, vacio="El de más liderazgo"),
            _campo('cobra_libres', "Tiros libres", 'opcion', jugadores, vacio="El de mejor técnica"),
            _campo('cobra_corners', "Córners", 'opcion', jugadores, vacio="El de mejor técnica"),
        ]
    if pagina == 'estadio':
        from alpha_football import ciudad, estadios
        eq = _equipo(ficha)
        eq.extras = {}
        eq.nombre_original = nombre_de_fabrica(ficha)
        niveles = ciudad.niveles_de_club(eq, *_liga_de(db, ficha))
        salida = [_campo('estadio', "Nombre del estadio", 'texto', maximo=estadios.MAX,
                         vacio=estadios.propio_original(eq), ayuda="Sin marcas: el patrocinador ya pone la suya.")]
        for k in ciudad.ORDEN:
            rotulo = "Cantera" if k == 'academia' else ciudad.INSTALACIONES[k]['nombre']
            salida.append(_campo('obra_' + k, rotulo, 'opcion', [(n, f"Nivel {n}") for n in range(1, 6)], 1, 5,
                                 f"Automático: nivel {niveles[k]}"))
        salida.append(_campo('clima', "Clima en casa", 'opcion', CLIMAS, vacio="El de su ciudad",
                             ayuda="El clima que más suele tocar cuando juega en casa."))
        return salida
    if pagina == 'rivales':
        return [_campo('rivales', "Clásicos", 'lista', [(n, n) for n in _rivales_posibles(db, ficha)],
                       maximo=MAX_RIVALES, vacio="Los de siempre", ayuda="El clásico vale para los dos clubes. Con la lista abierta, escribe el nombre para saltar a él.")]
    if pagina == 'escudo':
        from alpha_football import identidad
        from alpha_football.ui import escudos
        ident = dict(ficha, identidad={k: v for k, v in (ficha.get('identidad') or {}).items() if k != 'escudo'})
        fabrica = dict(zip(ESCUDO, escudos.ficha({'nombre': nombre_de_fabrica(ident)})))
        opciones = {'escudo_forma': [(k, k.capitalize()) for k in escudos.SILUETAS],
                    'escudo_division': [(k, k.capitalize()) for k in escudos.DIVISIONES],
                    'escudo_motivo': [('ninguno', "Ninguno"), ('iniciales', "Iniciales")]
                    + [(k, k.replace('_', ' ').capitalize()) for k in escudos.MOTIVOS],
                    'escudo_detalle': list(DETALLES)}
        rotulos = dict(zip(ESCUDO, ("Forma", "División", "Símbolo", "Adorno")))
        salida = [_campo(k, rotulos[k], 'opcion', opciones[k],
                         vacio="Original: " + dict(opciones[k]).get(fabrica[k], fabrica[k])) for k in ESCUDO]
        colores = identidad.de(ficha)
        for clave, rotulo in (('pantalon', "Pantalón"), ('medias', "Medias")):
            salida.append(_campo(clave, rotulo, 'opcion', list(COLORES.items()),
                                 vacio="Original: " + _color_parecido(colores[clave])))
        return salida
    return []


def _campos_jugador(pagina, ficha) -> list:
    if pagina == 'puesto':
        from alpha_football.posiciones import MAX_SECUNDARIOS, PUESTOS
        ops = [(p, p) for p in PUESTOS]
        return [
            _campo('puesto', "Puesto", 'opcion', ops, vacio=f"Automático ({ficha.get('posicion', '')})",
                   ayuda="Cambia también su línea."),
            _campo('puestos_sec', "También juega de", 'lista', ops, maximo=MAX_SECUNDARIOS),
            _campo('cinta', "Partidos de capitán", 'entero', minimo=0, maximo=999, vacio="0",
                   ayuda="Suben su liderazgo en el vestuario."),
        ]
    if pagina == 'cara':
        from alpha_football import tecnico
        from alpha_football.aspecto import EXTRAS, GESTOS, VOCABULARIO
        rotulos = {c: r for c, r, _v in tecnico.CAMPOS}
        rotulos.update(cuerpo="Cuerpo", talla="Estatura")
        salida = []
        for k in RASGOS_CARA:
            valores = VOCABULARIO.get(k) or tuple(GESTOS[k])
            ops = [(v, tecnico.nombre_opcion(k, v) or str(v).replace('_', ' ').capitalize()) for v in valores]
            salida.append(_campo('cara_' + k, rotulos.get(k, k.capitalize()), 'opcion', ops))
        nombres = {'vincha': "Vincha", 'pecas': "Pecas", 'tatuajes_brazos': "Tatuajes en los brazos",
                   'tatuajes_cuello': "Tatuaje en el cuello", 'aretes': "Arete", 'mascara': "Máscara",
                   'casco': "Casco", 'gafas': "Gafas"}
        salida.append(_campo('cara_extras', "Extras", 'lista', [(e, nombres.get(e, e)) for e in EXTRAS],
                             maximo=len(EXTRAS)))
        return salida
    if pagina == 'fama':
        from alpha_football.models import Jugador
        from alpha_football import estatus
        fuente = ficha if isinstance(ficha, dict) else {}
        base = {k: v for k, v in fuente.items()
                if k not in ('legado', 'legado_fijo', 'carino_extra', 'carino_de', 'de_casa', '_fabrica', 'lider_fijo')}
        try:
            j = Jugador.from_dict(base)
            auto = estatus.texto_fama(estatus.fama(j), estatus.historia(j))
        except Exception as e:
            logger.error(f"edición: no se pudo leer la fama automática: {e}")
            auto = "Poco conocido"
        from alpha_football import capitan
        lider = capitan.nombre_rango(Jugador.from_dict(base))
        return [
            _campo('historia', "Lugar en la historia", 'opcion',
                   [(99, "Leyenda mundial: la cima"), (94, "Leyenda mundial"), (88, "Mito"),
                    (80, "Crack"), (68, "Estrella"), (52, "Conocido"),
                    (34, "De la casa"), (0, "Sin historia")],
                   vacio="Automático: " + auto,
                   ayuda="Su fama nunca baja de aquí. Mueve camisetas, prensa y a qué clubes escucha."),
            _campo('lider', "Nivel de líder", 'opcion', list(capitan.RANGO.items()), vacio=f"Automático: {lider}",
                   ayuda="Con cuánto mando llega al vestuario. Con la cinta puesta puede subir."),
            _campo('carino', "Cariño de la hinchada", 'opcion',
                   [(40, "Intocable desde el primer día"), (20, "Lo quieren más"),
                    (-20, "Les cuesta quererlo"), (-40, "Resistido")],
                   vacio="Automático", ayuda="Vale mientras siga en este club."),
            _campo('de_casa', "Formado en el club", 'opcion', [(True, "Sí")],
                   ayuda="La hinchada quiere más a sus canteranos."),
        ]
    return []


def _campos_dt(pagina) -> list:
    if pagina == 'fama':
        return [_campo('huella', "Como jugador fue", 'opcion', [(95, "Leyenda mundial"), (88, "Mito")],
                       vacio="Automático", ayuda="La prensa lo nombra como leyenda.")]
    if pagina != 'cara':
        return []
    from alpha_football import tecnico
    return [_campo('cara_' + c, r, 'opcion', ops) for c, r, ops in tecnico.CAMPOS if c != 'edad']


def _campos_liga(clave: str, pagina: str) -> list:
    if pagina != 'economia' or clave not in _paises.ECONOMIA:
        return []
    eco = _paises.ECONOMIA[clave]
    x = lambda v: f"x{v:g}".replace('.', ',')
    mult = [(v, x(v)) for v in MULTIPLICADORES]
    salida = [
        _campo('sueldos', "Sueldos", 'opcion', mult, 0.5, 5,
               f"Como viene: {x(_paises.SUELDO_LIGA.get(clave, 1.0))}", "Multiplica los sueldos de la 1ª."),
        _campo('presupuesto', "Presupuestos", 'opcion', mult, 0.5, 5, "Como viene: x1",
               "Multiplica el dinero para fichar de los clubes de 1ª."),
        _campo('premio', "Premio al campeón ($)", 'entero', minimo=0, maximo=MAX_PREMIO,
               vacio=f"Automático: ${int(eco['bono'][0][0])}M"),
    ]
    if eco['cupos']:
        salida.append(_campo('cupos', "Cupos a la copa internacional", 'entero', minimo=1, maximo=MAX_CUPOS,
                             vacio=f"Automático: {eco['cupos']}"))
    return salida


def _campos_reglas(pagina: str) -> list:
    if pagina != 'juego':
        return []
    return [
        _campo('consejos', "Consejos por partido", 'opcion',
               [(0, "Ninguno")] + [(n, str(n)) for n in (1, 2, 3, 5, 8, 10, 15)], 0, 15,
               "Como viene: 5", "Cuántas veces le puedes hacer caso a tu segundo entrenador."),
        _campo('pizarra', "El rival cambia de táctica", 'opcion',
               [(0, "Poco"), (1, "Normal"), (2, "Mucho")], 0, 2,
               "Como viene: normal", "Con «Mucho», revisa la pizarra unas quince veces por partido."),
        _campo('mantenimiento', "Mantener el club", 'opcion',
               [(n, f"{n} %") for n in (0, 10, 15, 20, 25, 30, 40, 50, 60)], 0, 60,
               "Como viene: 25 %", "De los ingresos, al año. No aplica en la economía holgada. En tu club, desde la próxima temporada."),
        _campo('ultimo_baile', "Último baile", 'opcion',
               [(1, "Sí"), (0, "No")], 0, 1,
               "Como viene: sí", "Una estrella mayor o en mal nivel acepta un club más modesto."),
        _campo('camisetas', "Camisetas de las estrellas", 'opcion',
               [(n, f"{n} %") for n in (0, 50, 100, 150, 200, 300)], 0, 300,
               "Como viene: 100 %", "Lo que vende de más un club por tener cracks y leyendas."),
    ]


def campos(db: dict, seccion: str, pagina: str, ficha) -> list:
    try:
        if seccion == 'clubes':
            return _campos_club(db, pagina, ficha)
        if seccion == 'jugadores':
            salida = _campos_jugador(pagina, ficha)
            libre = pagina == 'fama' and any(ficha is x for x in db.get('_libres') or ())
            return salida[:2] if libre else salida              # sin club no hay hinchada que lo quiera
        if seccion == 'dts':
            return _campos_dt(pagina)
        if seccion == 'ligas':
            return _campos_liga(ficha, pagina)
        if seccion == 'reglas':
            return _campos_reglas(pagina)
    except Exception as e:
        logger.error(f"edición: no se pudieron armar los campos de {seccion}/{pagina}: {e}")
    return []


def _buscar_campo(db, seccion, ficha, clave):
    for pagina, _t in paginas(seccion):
        for c in campos(db, seccion, pagina, ficha):
            if c['clave'] == clave:
                return c
    return None


# ── valor y fijar ───────────────────────────────────────────────────────────
def _caja_cara(seccion, ficha) -> tuple:
    """(dict que la contiene, clave) de la cara editada."""
    if seccion == 'jugadores':
        return ficha, 'aspecto'
    if 'jugadores' in ficha:
        if not isinstance(ficha.get('extras'), dict):
            ficha['extras'] = {}
        return ficha['extras'], 'dt_cara'
    return ficha, 'cara'


def valor(db: dict, seccion: str, ficha, clave: str):
    """Lo editado, o None si va con lo de fábrica."""
    if seccion == 'reglas':
        d = db.get('_reglas')
        return d.get(clave) if isinstance(d, dict) else None
    if seccion == 'ligas':
        d = (db.get('_ligas') or {}).get(ficha)
        return d.get(clave) if isinstance(d, dict) else None
    extras = ficha.get('extras') if isinstance(ficha.get('extras'), dict) else {}
    if clave.startswith('cara_'):
        cara = ficha.get('aspecto') if seccion == 'jugadores' else extras.get('dt_cara') if 'jugadores' in ficha else ficha.get('cara')
        v = cara.get(clave[5:]) if isinstance(cara, dict) else None
        return list(v) if isinstance(v, (list, tuple)) else v
    if clave.startswith('obra_'):
        return (extras.get('obras') or {}).get(clave[5:])
    if clave in ('formacion', 'estadio', 'clima'):
        return extras.get(clave)
    if clave == 'estilo':
        return ficha.get('estilo_dt') if extras.get('estilo') else None
    if clave == 'rivales':
        if not extras.get('clasicos'):
            return None
        return [r for r in [ficha.get('rival')] + list(ficha.get('rivales_extra') or []) if r]
    ident = ficha.get('identidad') or {}
    if clave in ESCUDO:
        esc = ident.get('escudo')
        return esc[ESCUDO.index(clave)] if isinstance(esc, (list, tuple)) and len(esc) == 4 else None
    if clave in ('pantalon', 'medias'):
        return ident.get(clave)
    if seccion == 'dts' and clave == 'huella':
        v = extras.get('dt_huella') if 'jugadores' in ficha else ficha.get('huella')
        return v or None
    if seccion == 'jugadores':
        if clave == 'historia':
            if not ficha.get('legado_fijo'):
                return None
            try:
                n = float(ficha.get('legado', 0) or 0)
            except (TypeError, ValueError):
                n = 0.0
            n = max(0.0, min(100.0, n))
            return int(n) if n.is_integer() else n
        if clave == 'lider':
            v = ficha.get('lider_fijo')
            return v if isinstance(v, int) and v >= 0 else None
        if clave == 'carino':
            return ficha.get('carino_extra') or None
        return ficha.get(clave) or None
    original = ficha.get('_fabrica') if isinstance(ficha.get('_fabrica'), dict) else {}
    if clave in ('ciudad', 'estrellas'):
        return ficha.get(clave) if clave in original else None
    return ficha.get(clave) or None


def editado(db: dict, seccion: str, ficha, clave: str) -> bool:
    return valor(db, seccion, ficha, clave) is not None


def _validar(campo: dict, v):
    """(valor limpio, '') o (None, motivo)."""
    rotulo, tipo = campo['rotulo'], campo['tipo']
    ops = [o[0] for o in campo['opciones']]
    if tipo == 'texto':
        v = str(v).strip()
        if not v:
            return None, ''
        if len(v) > campo['max']:
            return None, f"{rotulo}: máximo {campo['max']} letras."
    elif tipo == 'entero':
        n = entero(v, None)
        if n is None or not campo['min'] <= n <= campo['max']:
            return None, f"{rotulo}: va de {campo['min']} a {campo['max']}."
        v = n
    elif tipo == 'opcion':
        if v not in ops:
            return None, f"{rotulo}: esa opción no existe."
    elif tipo == 'lista':
        if not isinstance(v, (list, tuple)) or any(x not in ops for x in v):
            return None, f"{rotulo}: hay una opción que no existe."
        v = list(dict.fromkeys(v))
        if len(v) > campo['max']:
            return None, f"{rotulo}: máximo {campo['max']}."
    return v, ''


def _poner(d: dict, clave: str, v) -> None:
    if v is None:
        d.pop(clave, None)
    else:
        d[clave] = v


def _con_fabrica(ficha: dict, clave: str, v) -> None:
    """Para lo que el club ya traía: recuerda el de fábrica y sabe volver a él."""
    original = ficha.get('_fabrica') if isinstance(ficha.get('_fabrica'), dict) else {}
    if v is None:
        if clave in original:
            ficha[clave] = original.pop(clave)
    else:
        original.setdefault(clave, ficha.get(clave, 'Ciudad' if clave == 'ciudad' else 3.0))
        ficha[clave] = v
    _poner(ficha, '_fabrica', original or None)


def fijar(db: dict, seccion: str, ficha, clave: str, v) -> str:
    """Guarda `v` ('' si quedó, o el motivo en una frase). None = volver al de fábrica."""
    campo = _buscar_campo(db, seccion, ficha, clave)
    if campo is None:
        return "Ese dato no se puede editar."
    if v is not None:
        v, motivo = _validar(campo, v)
        if motivo:
            return motivo
    if seccion == 'reglas':
        if v is not None and (isinstance(v, bool) or not isinstance(v, int)):
            return f"{campo['rotulo']}: esa opción no existe."
        reglas = db.get('_reglas')
        if not isinstance(reglas, dict):
            reglas = {}
            db['_reglas'] = reglas
        _poner(reglas, clave, v)
        if not reglas:
            db.pop('_reglas', None)
        return ''
    if seccion == 'ligas':
        ligas = db.setdefault('_ligas', {})
        d = ligas.setdefault(ficha, {})
        _poner(d, clave, v)
        if not d:
            ligas.pop(ficha)
        if not ligas:
            db.pop('_ligas')
        return ''
    if clave.startswith('cara_'):
        d, k = _caja_cara(seccion, ficha)
        cara = dict(d[k]) if isinstance(d.get(k), dict) else {}
        _poner(cara, clave[5:], v)
        _poner(d, k, cara or None)
        if 'extras' in ficha and not ficha['extras']:
            ficha.pop('extras')
    elif clave in ('formacion', 'estadio', 'clima', 'estilo', 'rivales') or clave.startswith('obra_'):
        extras = dict(ficha['extras']) if isinstance(ficha.get('extras'), dict) else {}
        if clave.startswith('obra_'):
            obras = dict(extras.get('obras') or {})
            _poner(obras, clave[5:], v)
            _poner(extras, 'obras', obras or None)
        elif clave == 'estadio':
            if v is not None:
                from alpha_football import estadios
                from alpha_football.data.patrocinadores import MARCAS
                if any(estadios._imita(v, m[0]) for m in MARCAS):
                    return "Ese nombre se parece demasiado a una marca."
            _poner(extras, clave, v)
        elif clave == 'estilo':
            _con_fabrica(ficha, 'estilo_dt', v)
            _poner(extras, 'estilo', True if v is not None else None)
        elif clave == 'rivales':
            _poner(extras, 'clasicos', True if v is not None else None)
            _poner(ficha, 'rival', v[0] if v else None)
            _poner(ficha, 'rivales_extra', v[1:] if v and len(v) > 1 else None)
        else:
            _poner(extras, clave, v)
        _poner(ficha, 'extras', extras or None)
    elif clave in ESCUDO or clave in ('pantalon', 'medias'):
        ident = dict(ficha.get('identidad') or {})
        if clave in ('pantalon', 'medias'):
            _poner(ident, clave, v)
        elif v is None:
            ident.pop('escudo', None)       # las cuatro piezas van juntas: volver a una vuelve al original
        else:
            esc = ident.get('escudo')
            if not (isinstance(esc, (list, tuple)) and len(esc) == 4):
                from alpha_football.ui import escudos
                esc = escudos.ficha({'nombre': nombre_de_fabrica(ficha)})
            esc = list(esc)
            esc[ESCUDO.index(clave)] = v
            ident['escudo'] = esc
        _poner(ficha, 'identidad', ident or None)
    elif seccion == 'dts' and clave == 'huella':
        if 'jugadores' in ficha:
            extras = dict(ficha['extras']) if isinstance(ficha.get('extras'), dict) else {}
            _poner(extras, 'dt_huella', v)
            _poner(ficha, 'extras', extras or None)
        else:
            _poner(ficha, 'huella', v)
    elif seccion == 'jugadores':
        _fijar_jugador(ficha, clave, v)
    elif clave in ('ciudad', 'estrellas'):
        _con_fabrica(ficha, clave, v)
    else:
        _poner(ficha, clave, v)
    return ''


def _fijar_historia(j: dict, v) -> None:
    original = dict(j.get('_fabrica')) if isinstance(j.get('_fabrica'), dict) else {}
    if v is None:
        if '_legado_antes' in original:
            antes = original.pop('_legado_antes')
            if antes is None:
                j.pop('legado', None)
            else:
                j['legado'] = antes
        else:
            j.pop('legado', None)
        j.pop('legado_fijo', None)
        _poner(j, '_fabrica', original or None)
    else:
        if '_legado_antes' not in original:
            original['_legado_antes'] = j['legado'] if 'legado' in j else None
        j['legado'] = v
        j['legado_fijo'] = True
        _poner(j, '_fabrica', original or None)


def _fijar_jugador(j: dict, clave: str, v) -> None:
    from alpha_football.posiciones import PUESTOS
    if clave == 'puesto':
        original = dict(j.get('_fabrica')) if isinstance(j.get('_fabrica'), dict) else {}
        if v is None:
            for k in ('puesto', 'posicion', 'puestos_sec'):
                if k in original:
                    j[k] = original.pop(k)
            _poner(j, '_fabrica', original or None)
        else:
            for k, d in (('puesto', ''), ('posicion', 'MED'), ('puestos_sec', [])):
                if k not in original:
                    original[k] = j.get(k, d)
            j['puesto'], j['posicion'] = v, PUESTOS[v][1]
            j['puestos_sec'] = [p for p in j.get('puestos_sec') or [] if p != v]
            _poner(j, '_fabrica', original or None)
    elif clave == 'puestos_sec':
        j['puestos_sec'] = [p for p in v or [] if p != j.get('puesto')]
        if v is None:
            j['puestos_sec'] = []
    elif clave == 'historia':
        _fijar_historia(j, v)
    elif clave == 'lider':
        _poner(j, 'lider_fijo', v)
    elif clave == 'carino':
        _poner(j, 'carino_extra', v)
    elif clave == 'de_casa':
        _poner(j, 'de_casa', v)
    else:
        _poner(j, clave, v)


def problemas(db: dict) -> list:
    """Lo que está mal en los campos ampliados (vacío = todo bien)."""
    from alpha_football import estadios
    malos = []
    for clave, lista in db.items():
        if clave.startswith('_') or not isinstance(lista, list):
            continue
        for eq in lista:
            if not isinstance(eq, dict):
                continue
            nombre = str(eq.get('nombre', ''))
            extras = eq.get('extras') or {}
            if extras and (not isinstance(extras, dict) or len(limpiar(extras)) != len(extras)):
                malos.append(f"{nombre}: hay datos ampliados dañados.")
            elif len(str(extras.get('estadio', ''))) > estadios.MAX:
                malos.append(f"{nombre}: nombre de estadio demasiado largo.")
            extra = eq.get('rivales_extra') or []
            if not isinstance(extra, list):
                malos.append(f"{nombre}: lista de clásicos dañada.")
            elif len(extra) >= MAX_RIVALES:
                malos.append(f"{nombre}: máximo {MAX_RIVALES} clásicos.")
    for tipo, d in (db.get('_ligas') or {}).items():
        if not isinstance(d, dict):
            continue
        for k, lo, hi in (('sueldos', 0.5, 5), ('presupuesto', 0.5, 5), ('premio', 0, MAX_PREMIO), ('cupos', 1, MAX_CUPOS)):
            v = d.get(k)
            if v is not None and not (isinstance(v, (int, float)) and lo <= v <= hi):
                malos.append(f"Liga {tipo}: {k} fuera de rango.")
    from alpha_football import reglas as _reglas
    raw_reglas = db.get('_reglas')
    if raw_reglas is not None and not isinstance(raw_reglas, dict):
        malos.append("Reglas: datos dañados.")
    elif isinstance(raw_reglas, dict):
        for k, v in raw_reglas.items():
            if v is None:
                continue
            if k not in _reglas.REGLAS:
                malos.append(f"Reglas: «{k}» no existe.")
            else:
                _d, lo, hi = _reglas.REGLAS[k]
                if isinstance(v, bool) or not isinstance(v, int) or not (lo <= v <= hi):
                    malos.append(f"Reglas: {k} fuera de rango.")
    return malos
