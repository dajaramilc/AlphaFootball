# -*- coding: utf-8 -*-
"""Pruebas de la pantalla ampliada del editor: pestañas de página, dibujante genérico, vistas previas vivas,
marcas de editado, reinicio individual y por página, conteo por club, nombres largos y límites 1280×720."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import aspecto, posiciones, save, tecnico
from alpha_football.data.patrocinadores import MARCAS
from alpha_football.estilos import ESTILOS_UI, NOMBRE_ESTILO
from alpha_football.models import Jugador
from alpha_football.ui import ayuda as AY
from alpha_football.ui import edit_screen as E
from alpha_football.ui import editor_datos as D
from alpha_football.ui import editor_fichas as F
from alpha_football.ui import escudos, navegacion

save.guardar_en_slot = lambda *a, **k: None


# ════════════════════════════════════════════════════════════ doble de alpha_football/edicion.py (contrato completo)

class DobleEdicion:
    """Doble fiel al contrato de r7-editor-contrato.txt para probar la pantalla mientras llega edicion.py."""

    _PAGINAS = {
        'clubes': [('club', "Club"), ('estadio', "Estadio"), ('marcas', "Marcas"),
                   ('rivales', "Rivales"), ('escudo', "Escudo")],
        'jugadores': [('puesto', "Puesto"), ('cara', "Cara")],
        'dts': [('cara', "Cara")],
        'ligas': [('economia', "Economía")],
        'copas': [('formato', "Formato")],
        'marcas': [],
    }

    @classmethod
    def paginas(cls, seccion: str) -> list:
        return list(cls._PAGINAS.get(seccion, ()))

    @classmethod
    def _bolsa(cls, db: dict, seccion: str, ficha, crear: bool = False):
        if seccion in ('ligas', 'copas', 'marcas'):
            raiz = db.setdefault('_edicion_extra', {}) if crear else (db.get('_edicion_extra') or {})
            sub = raiz.setdefault(seccion, {}) if crear else (raiz.get(seccion) or {})
            return sub.setdefault(str(ficha), {}) if crear else (sub.get(str(ficha)) or {})
        if isinstance(ficha, dict):
            clave = '_ed_dt' if seccion == 'dts' else '_ed'
            return ficha.setdefault(clave, {}) if crear else (ficha.get(clave) or {})
        return {}

    @classmethod
    def campos(cls, db: dict, seccion: str, pagina: str, ficha) -> list:
        if seccion == 'clubes' and isinstance(ficha, dict):
            jugs = [(f"{j.get('nombre', '')} {j.get('apellido', '')}".strip(),
                     f"{j.get('nombre', '')} {j.get('apellido', '')}".strip())
                    for j in (ficha.get('jugadores') or [])]
            if pagina == 'club':
                return [
                    {'clave': 'ciudad', 'rotulo': "Ciudad", 'tipo': 'texto', 'opciones': [], 'min': 0, 'max': 26,
                     'vacio': f"Automático: {ficha.get('ciudad') or 'Sin ciudad'}",
                     'ayuda': "Ciudad de origen del club."},
                    {'clave': 'nombre_corto', 'rotulo': "Nombre corto", 'tipo': 'texto', 'opciones': [], 'min': 0, 'max': 14,
                     'vacio': "Automático: sigla", 'ayuda': "Cómo aparece en marcadores estrechos."},
                    {'clave': 'prestigio', 'rotulo': "Prestigio (estrellas)", 'tipo': 'entero', 'opciones': [],
                     'min': 1.0, 'max': 5.0, 'vacio': f"Automático: {ficha.get('estrellas', 3.0)}",
                     'ayuda': "Estrellas de 1,0 a 5,0 de a 0,1."},
                    {'clave': 'estilo', 'rotulo': "Estilo de juego", 'tipo': 'opcion',
                     'opciones': [(e, NOMBRE_ESTILO.get(e, e)) for e in ESTILOS_UI],
                     'min': None, 'max': None, 'vacio': "Automático: estilo del DT",
                     'ayuda': "Estilo base del club al arrancar la carrera."},
                    {'clave': 'formacion', 'rotulo': "Formación", 'tipo': 'opcion',
                     'opciones': [('4-3-3', '4-3-3'), ('4-4-2', '4-4-2'), ('3-5-2', '3-5-2'), ('4-2-3-1', '4-2-3-1')],
                     'min': None, 'max': None, 'vacio': "Automático: 4-3-3",
                     'ayuda': "Dibujo táctico con el que inicia el club."},
                    {'clave': 'capitan', 'rotulo': "Capitán", 'tipo': 'opcion', 'opciones': jugs,
                     'min': None, 'max': None, 'vacio': "Automático: más liderazgo",
                     'ayuda': "Jugador que lleva la cinta al empezar."},
                    {'clave': 'penales', 'rotulo': "Tirador de penales", 'tipo': 'opcion', 'opciones': jugs,
                     'min': None, 'max': None, 'vacio': "Automático: mejor penalero",
                     'ayuda': "Encargado de patear los penales."},
                ]
            if pagina == 'estadio':
                return [
                    {'clave': 'estadio_nombre', 'rotulo': "Nombre del estadio", 'tipo': 'texto', 'opciones': [],
                     'min': 0, 'max': 22, 'vacio': "Automático: estadio original",
                     'ayuda': "Hasta 22 letras y sin imitar nombres de marcas."},
                    {'clave': 'nivel_estadio', 'rotulo': "Nivel del estadio", 'tipo': 'entero', 'opciones': [],
                     'min': 1, 'max': 5, 'vacio': "Automático: nivel 2",
                     'ayuda': "Nivel inicial del estadio (1 a 5)."},
                    {'clave': 'nivel_entrenamiento', 'rotulo': "Campo de entrenamiento", 'tipo': 'entero', 'opciones': [],
                     'min': 1, 'max': 5, 'vacio': "Automático: nivel 1",
                     'ayuda': "Nivel de salida de la ciudad deportiva."},
                    {'clave': 'nivel_academia', 'rotulo': "Nivel de cantera", 'tipo': 'entero', 'opciones': [],
                     'min': 1, 'max': 5, 'vacio': "Automático: nivel 1",
                     'ayuda': "Calidad inicial de los juveniles del club."},
                    {'clave': 'nivel_clinica', 'rotulo': "Clínica médica", 'tipo': 'entero', 'opciones': [],
                     'min': 1, 'max': 5, 'vacio': "Automático: nivel 1",
                     'ayuda': "Recuperación de lesionados desde el día uno."},
                ]
            if pagina == 'marcas':
                ops_m = [('ninguno', "Ninguno")] + [(m[0], m[0]) for m in MARCAS[:24]]
                return [
                    {'clave': 'patro_camiseta', 'rotulo': "Espacio: Camiseta", 'tipo': 'opcion', 'opciones': ops_m,
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Patrocinador principal del frente."},
                    {'clave': 'patro_manga', 'rotulo': "Espacio: Manga", 'tipo': 'opcion', 'opciones': ops_m,
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Marca de indumentaria o manga."},
                    {'clave': 'patro_estadio', 'rotulo': "Espacio: Estadio", 'tipo': 'opcion', 'opciones': ops_m,
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Marca que bautiza el estadio."},
                ]
            if pagina == 'rivales':
                clubes = [(eq['nombre'], eq['nombre']) for eq in (db.get('premier') or []) if eq is not ficha]
                return [
                    {'clave': 'rival_1', 'rotulo': "Clásico 1 (club)", 'tipo': 'opcion', 'opciones': clubes,
                     'min': None, 'max': None, 'vacio': "Sin clásico", 'ayuda': "Rival principal en liga y copa."},
                    {'clave': 'clasico_1', 'rotulo': "Nombre del clásico 1", 'tipo': 'texto', 'opciones': [],
                     'min': 0, 'max': 28, 'vacio': "Automático: Clásico", 'ayuda': "Cómo lo llama la prensa."},
                    {'clave': 'rival_2', 'rotulo': "Clásico 2 (club)", 'tipo': 'opcion', 'opciones': clubes,
                     'min': None, 'max': None, 'vacio': "Sin clásico", 'ayuda': "Segundo rival histórico."},
                ]
            if pagina == 'escudo':
                return [
                    {'clave': 'silueta', 'rotulo': "Forma del escudo", 'tipo': 'opcion',
                     'opciones': [(k, k.capitalize()) for k in escudos.SILUETAS],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Silueta exterior del escudo."},
                    {'clave': 'division', 'rotulo': "División interior", 'tipo': 'opcion',
                     'opciones': [(k, k.capitalize()) for k in escudos.DIVISIONES],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Reparto de colores dentro del escudo."},
                    {'clave': 'motivo', 'rotulo': "Símbolo central", 'tipo': 'opcion',
                     'opciones': [('iniciales', "Iniciales"), ('ninguno', "Ninguno")]
                     + [(k, k.capitalize()) for k in sorted(escudos.MOTIVOS)[:16]],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Motivo principal del escudo."},
                    {'clave': 'letras', 'rotulo': "Siglas (máx. 3)", 'tipo': 'texto', 'opciones': [],
                     'min': 0, 'max': 3, 'vacio': "Automático", 'ayuda': "Letras cuando el símbolo es iniciales."},
                ]
        if seccion == 'jugadores' and isinstance(ficha, dict):
            if pagina == 'puesto':
                ops_p = [(p, f"{p} ({nom})") for p, (nom, _lin) in posiciones.PUESTOS.items()]
                return [
                    {'clave': 'puesto', 'rotulo': "Posición exacta", 'tipo': 'opcion', 'opciones': ops_p,
                     'min': None, 'max': None, 'vacio': f"Automático: {ficha.get('posicion', 'MED')}",
                     'ayuda': "Puesto natural donde rinde al 100%."},
                    {'clave': 'puestos_secundarios', 'rotulo': "Posiciones que domina", 'tipo': 'lista',
                     'opciones': ops_p, 'min': 0, 'max': 4, 'vacio': "Automático",
                     'ayuda': "Hasta 4 puestos adicionales que conoce."},
                    {'clave': 'liderazgo', 'rotulo': "Liderazgo", 'tipo': 'entero', 'opciones': [],
                     'min': 1, 'max': 99, 'vacio': "Automático: 68", 'ayuda': "Peso para llevar la cinta de capitán."},
                    {'clave': 'pie', 'rotulo': "Pie hábil", 'tipo': 'opcion',
                     'opciones': [('der', "Derecho"), ('izq', "Izquierdo"), ('ambos', "Ambidiestro")],
                     'min': None, 'max': None, 'vacio': "Automático: Derecho", 'ayuda': "Pierna dominante del jugador."},
                ]
            if pagina == 'cara':
                return [
                    {'clave': 'piel', 'rotulo': "Tono de piel", 'tipo': 'opcion',
                     'opciones': [(i, f"Tono {i + 1}") for i in range(8)],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Tez del rostro del jugador."},
                    {'clave': 'pelo', 'rotulo': "Peinado", 'tipo': 'opcion',
                     'opciones': [(p, p.replace('_', ' ').capitalize()) for p in aspecto.VOCABULARIO['pelo']],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Estilo de cabello."},
                    {'clave': 'color', 'rotulo': "Color de pelo", 'tipo': 'opcion',
                     'opciones': [(c, c.replace('_', ' ').capitalize()) for c in aspecto.VOCABULARIO['color']],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Color del cabello y la barba."},
                    {'clave': 'barba', 'rotulo': "Barba", 'tipo': 'opcion',
                     'opciones': [(b, b.replace('_', ' ').capitalize()) for b in aspecto.VOCABULARIO['barba']],
                     'min': None, 'max': None, 'vacio': "Automático", 'ayuda': "Tipo de barba o afeitado."},
                    {'clave': 'extras', 'rotulo': "Extras", 'tipo': 'lista',
                     'opciones': [(x, x.replace('_', ' ').capitalize()) for x in aspecto.EXTRAS],
                     'min': 0, 'max': 3, 'vacio': "Automático", 'ayuda': "Vincha, aretes, gafas o tatuajes."},
                ]
        if seccion == 'dts' and pagina == 'cara':
            salida = []
            for campo, rotulo, valores in tecnico.CAMPOS:
                if campo == 'edad':
                    continue
                if campo in tecnico.EXTRAS:
                    salida.append({'clave': campo, 'rotulo': rotulo, 'tipo': 'si_no', 'opciones': [],
                                   'min': None, 'max': None, 'vacio': "Automático", 'ayuda': f"Activa o quita {rotulo.lower()}."})
                else:
                    salida.append({'clave': campo, 'rotulo': rotulo, 'tipo': 'opcion', 'opciones': list(valores),
                                   'min': None, 'max': None, 'vacio': "Automático", 'ayuda': f"Rasgo facial del técnico: {rotulo.lower()}."})
            return salida
        if seccion == 'ligas' and pagina == 'economia':
            return [
                {'clave': 'mult_sueldos', 'rotulo': "Multiplicador de sueldos", 'tipo': 'entero', 'opciones': [],
                 'min': 0.5, 'max': 5.0, 'vacio': "Automático: 1.0", 'ayuda': "Escala salarial de la liga (0,5 a 5,0)."},
                {'clave': 'mult_presupuesto', 'rotulo': "Multiplicador de presupuesto", 'tipo': 'entero', 'opciones': [],
                 'min': 0.5, 'max': 5.0, 'vacio': "Automático: 1.0", 'ayuda': "Escala de presupuestos iniciales."},
                {'clave': 'premio_campeon', 'rotulo': "Premio al campeón ($M)", 'tipo': 'entero', 'opciones': [],
                 'min': 1, 'max': 200, 'vacio': "Automático: 25", 'ayuda': "Millones que cobra el campeón."},
                {'clave': 'cupos_copa', 'rotulo': "Cupos internacionales", 'tipo': 'entero', 'opciones': [],
                 'min': 1, 'max': 6, 'vacio': "Automático: 4", 'ayuda': "Clubes que clasifican a la copa."},
            ]
        if seccion == 'copas' and pagina == 'formato':
            return [
                {'clave': 'ida_vuelta', 'rotulo': "Eliminatorias a ida y vuelta", 'tipo': 'si_no', 'opciones': [],
                 'min': None, 'max': None, 'vacio': "Automático: Sí", 'ayuda': "Si los cruces tienen dos partidos."},
                {'clave': 'premio_copa', 'rotulo': "Premio al campeón ($M)", 'tipo': 'entero', 'opciones': [],
                 'min': 1, 'max': 200, 'vacio': "Automático: 40", 'ayuda': "Millones al campeón del torneo."},
            ]
        return []

    @classmethod
    def valor(cls, db: dict, seccion: str, ficha, clave: str):
        return cls._bolsa(db, seccion, ficha, False).get(clave)

    @classmethod
    def editado(cls, db: dict, seccion: str, ficha, clave: str) -> bool:
        return clave in cls._bolsa(db, seccion, ficha, False)

    @classmethod
    def fijar(cls, db: dict, seccion: str, ficha, clave: str, valor) -> str:
        bolsa = cls._bolsa(db, seccion, ficha, crear=True)
        if valor is None:
            bolsa.pop(clave, None)
            return ''
        if clave == 'estadio_nombre' and 'naik' in str(valor).lower():
            return "El nombre del estadio no puede imitar una marca."
        bolsa[clave] = valor
        return ''

    @classmethod
    def problemas(cls, db: dict) -> list:
        return []


# ════════════════════════════════════════════════════════════ utilidades de prueba

def _jugador(i=1, nombre="Santiago", apellido="Domínguez Valdivia", **kw):
    base = dict(nombre=nombre, apellido=apellido, posicion="MED", ataque=74, defensa=68, fisico=72,
                tecnica=76, mental=73, moral=75, id=i, edad=26, nacionalidad="Colombia")
    base.update(kw)
    d = Jugador(**base).to_dict()
    d['potencial'] = 82
    return d


def _db_prueba():
    return {
        'premier': [
            {'nombre': 'Wolverhampton Metropolitano W', 'ciudad': 'Wolverhampton', 'balance': 85_000_000,
             'estrellas': 4.2, 'jugadores': [_jugador(i) for i in range(1, 18)]},
            {'nombre': 'Manchester Billete', 'ciudad': 'Manchester', 'balance': 180_000_000,
             'estrellas': 5.0, 'jugadores': [_jugador(100 + i, nombre="Mateo", apellido=f"Castro {i}") for i in range(1, 18)]},
        ],
        'segunda_premier': [
            {'nombre': 'Bristol Norte Unido', 'ciudad': 'Bristol', 'balance': 15_000_000,
             'estrellas': 2.5, 'jugadores': [_jugador(200 + i) for i in range(1, 18)]},
        ],
        '_libres': [_jugador(90001, nombre="Lucas", apellido="Libres")],
        '_dts_libres': [{'nombre': 'Carlos Almirante', 'estilo': 'cruyffismo', 'calif': 74,
                         'nacionalidad': 'Argentina', 'edad': 54}],
    }


def _estado(seccion='clubes', **extra):
    e = {'edited_db': _db_prueba(), 'edit_seccion': seccion, 'edit_liga_sel': 'premier',
         'edit_equipo_idx': 0, 'edit_jugador_idx': -1, '_edicion': DobleEdicion, 'animaciones': False}
    e.update(extra)
    return e


def _clic(pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def _tecla(key, mod=0, unicode=''):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod, unicode=unicode))


def _cuadro(e):
    r = E.render(screen, e)
    pygame.event.clear()
    return r


# ════════════════════════════════════════════════════════════ pruebas

def test_con_la_logica_y_la_base_de_verdad():
    """Nada sale como editado sin tocarlo, y cada campo de cada página nueva se guarda y se puede devolver."""
    import json
    from alpha_football import edicion as ED
    e = _estado('clubes', edited_db=json.loads(D.base_de_fabrica()))
    del e['_edicion']
    D._backfill_potenciales(e['edited_db'])
    db = e['edited_db']
    for liga in ('premier', 'betplay', 'segunda_premier'):
        e['edit_liga_sel'] = liga
        for eq in db[liga]:
            assert F.contar_editados_club(db, eq, e) == 0, eq['nombre']
    assert not F.liga_renombrada(db, 'premier', 'nombre')
    api = {'entrenadores': 'dts'}
    for sec in ('clubes', 'jugadores', 'entrenadores', 'ligas'):
        e.update(edit_seccion=sec, edit_liga_sel='premier', edit_equipo_idx=2, edit_jugador_idx=0 if sec == 'jugadores' else -1)
        _cuadro(e)
        s = E._resolver(e)
        if sec == 'jugadores':
            for clave in ('player_name', 'player_ovr', 'player_age', 'player_dorsal', 'posicion', 'p2:energia', 'p2:clausula'):
                assert not F.campo_base_editado(e, s, clave), clave
        for pid, _rot in F.paginas_de_ficha(e, s):
            e.setdefault('edit_paginas', {})[api.get(sec, sec)] = pid
            _cuadro(e)
            s = E._resolver(e)
            assert F.pagina_activa(e, s) == pid
            seccion, ficha, _l = F.contexto_ficha(e, s)
            for c in ED.campos(db, seccion, pid, ficha):
                v = {'opcion': lambda: c['opciones'][-1][0], 'lista': lambda: [o[0] for o in c['opciones'][:2]],
                     'entero': lambda: c['max']}.get(c['tipo'], lambda: 'Prueba')()
                F._aplicar_fijar(e, s, c['clave'], v)
                _cuadro(e)
                assert ED.valor(db, seccion, ficha, c['clave']) == v, (sec, pid, c['clave'], e.get('edit_msg'))
            if pid == 'estadio':
                assert F._datos_estadio_vivo(e, db, ficha, ED)[1:] == ('Prueba', 5)
            for c in ED.campos(db, seccion, pid, ficha):
                F._aplicar_fijar(e, s, c['clave'], None)
                assert not F.esta_editado(e, db, seccion, ficha, c['clave'], s.get('equipo')), (sec, pid, c['clave'])
    e['edit_liga_sel'] = 'premier'
    assert F.contar_editados_club(db, db['premier'][2], e) == 0


def test_subpaginas_raton_teclado_y_control():
    e = _estado('clubes')
    assert _cuadro(e) is None
    tabs = F.rects_subpaginas(F.paginas_de_ficha(e, E._resolver(e)))
    assert [pid for pid, _r, _rect in tabs] == ['general', 'club', 'estadio', 'marcas', 'rivales', 'escudo']
    # Ratón: clic directo en Estadio
    r_est = next(r for pid, _rot, r in tabs if pid == 'estadio')
    _clic(r_est.center)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'estadio'
    # Teclado / control: AvPág (RT) y RePág (LT), más [ y ]
    _tecla(pygame.K_PAGEDOWN)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'marcas'
    _tecla(pygame.K_LEFTBRACKET)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'estadio'
    _tecla(pygame.K_RIGHTBRACKET)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'marcas'
    _tecla(pygame.K_PAGEUP)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'estadio'

    # En Jugadores: R_PAG coincide con la pestaña 1 (Atributos) y sincroniza edit_pag_jugador
    ej = _estado('jugadores', edit_jugador_idx=0)
    assert _cuadro(ej) is None
    tabs_j = F.rects_subpaginas(F.paginas_de_ficha(ej, E._resolver(ej)))
    assert tabs_j[1][0] == 'atributos' and tabs_j[1][2] == E.R_PAG
    _clic(E.R_PAG.center)
    assert _cuadro(ej) is None and ej['edit_pag_jugador'] == 2
    _tecla(pygame.K_PAGEDOWN)
    assert _cuadro(ej) is None and F.pagina_activa(ej, E._resolver(ej)) == 'puesto'
    _tecla(pygame.K_PAGEDOWN)
    assert _cuadro(ej) is None and F.pagina_activa(ej, E._resolver(ej)) == 'cara'


def test_tipos_de_campo_genericos_y_validacion():
    # Texto + rechazo por validación en Estadio
    e = _estado('clubes')
    _cuadro(e)
    F.cambiar_pagina(e, E._resolver(e), 'estadio')
    _cuadro(e)
    r_nom = e['_edit_gen_rects']['estadio_nombre']
    _clic(r_nom.center); _cuadro(e)
    assert e['edit_input_activo'] == 'ed:estadio_nombre'
    for ch in "Naik Arena":
        _tecla(ord(ch.lower()), unicode=ch); _cuadro(e)
    _tecla(pygame.K_RETURN); _cuadro(e)
    assert 'marca' in e['edit_mensaje'].lower()
    assert DobleEdicion.valor(e['edited_db'], 'clubes', e['edited_db']['premier'][0], 'estadio_nombre') is None

    # Texto válido
    _clic(r_nom.center); _cuadro(e)
    for ch in "El Coloso Real":
        _tecla(ord(ch.lower()), unicode=ch); _cuadro(e)
    _tecla(pygame.K_RETURN); _cuadro(e)
    assert DobleEdicion.valor(e['edited_db'], 'clubes', e['edited_db']['premier'][0], 'estadio_nombre') == "El Coloso Real"

    # Entero (+ y -)
    r_niv = e['_edit_gen_rects']['nivel_estadio']
    _clic((r_niv.right - 10, r_niv.centery)); _cuadro(e)
    assert DobleEdicion.valor(e['edited_db'], 'clubes', e['edited_db']['premier'][0], 'nivel_estadio') == 2
    _clic((r_niv.right - 10, r_niv.centery)); _cuadro(e)
    assert DobleEdicion.valor(e['edited_db'], 'clubes', e['edited_db']['premier'][0], 'nivel_estadio') == 3

    # si_no (copas / formato)
    ec = _estado('ligas', edit_liga_sel='copa:champions')
    _cuadro(ec)
    F.cambiar_pagina(ec, E._resolver(ec), 'formato')
    _cuadro(ec)
    r_iv = ec['_edit_gen_rects']['ida_vuelta']
    _clic(r_iv.center); _cuadro(ec)
    assert DobleEdicion.valor(ec['edited_db'], 'copas', 'champions', 'ida_vuelta') is True

    # opcion + lista (jugadores / puesto)
    ej = _estado('jugadores', edit_jugador_idx=0)
    _cuadro(ej)
    F.cambiar_pagina(ej, E._resolver(ej), 'puesto')
    _cuadro(ej)
    r_puesto = ej['_edit_gen_rects']['puesto']
    _clic((r_puesto.right - 10, r_puesto.centery)); _cuadro(ej)      # botón ▶
    assert DobleEdicion.valor(ej['edited_db'], 'jugadores', ej['edited_db']['premier'][0]['jugadores'][0], 'puesto') is not None
    r_sec = ej['_edit_gen_rects']['puestos_secundarios']
    _clic(r_sec.center); _cuadro(ej)
    assert ej['edit_dropdown_activo'] == 'ed:puestos_secundarios'
    ops = E._opciones_dropdown('ed:puestos_secundarios', ej)
    _clic(ops[1][2].center); _cuadro(ej)
    _clic(ops[2][2].center); _cuadro(ej)
    sel = DobleEdicion.valor(ej['edited_db'], 'jugadores', ej['edited_db']['premier'][0]['jugadores'][0], 'puestos_secundarios')
    assert len(sel) == 2 and ej['edit_dropdown_activo'] == 'ed:puestos_secundarios'


def test_dropdown_largo_dentro_de_limites():
    """El selector de peinado del DT tiene 35 opciones y debe mantenerse dentro de y <= 696 con scroll."""
    e = _estado('entrenadores')
    _cuadro(e)
    F.cambiar_pagina(e, E._resolver(e), 'cara')
    _cuadro(e)
    # Desplaza hasta que `pelo` quede visible en la página
    for paso in range(12):
        e['edit_gen_scroll'] = paso
        _cuadro(e)
        if 'pelo' in e.get('_edit_gen_rects', {}):
            break
    assert 'pelo' in e['_edit_gen_rects']
    r_pelo = e['_edit_gen_rects']['pelo']
    _clic(r_pelo.center); _cuadro(e)
    assert e['edit_dropdown_activo'] == 'ed:pelo'
    ops = E._opciones_dropdown('ed:pelo', e)
    assert len(ops) == F.MAX_VISIBLE_DROP
    assert all(0 <= r.y and r.bottom <= 696 and r.right <= 1280 for _v, _t, r in ops)
    _tecla(pygame.K_DOWN); _cuadro(e)
    assert e['edit_drop_foco'] >= 1
    _tecla(pygame.K_ESCAPE); _cuadro(e)
    assert e['edit_dropdown_activo'] is None


def test_vistas_previas_vivas_cambian_en_pantalla():
    """Al tocar un rasgo del jugador, del DT, del estadio o del escudo, la vista previa cambia de verdad."""
    db = _db_prueba()
    club = db['premier'][0]
    jug = club['jugadores'][0]

    # 1. Cara del jugador
    antes_j = pygame.image.tobytes(F.retrato_jugador(db, jug, club, 180, DobleEdicion), 'RGBA')
    DobleEdicion.fijar(db, 'jugadores', jug, 'pelo', 'afro')
    DobleEdicion.fijar(db, 'jugadores', jug, 'barba', 'larga')
    DobleEdicion.fijar(db, 'jugadores', jug, 'piel', 6)
    despues_j = pygame.image.tobytes(F.retrato_jugador(db, jug, club, 180, DobleEdicion), 'RGBA')
    assert antes_j != despues_j

    # 2. Cara del DT
    antes_dt = pygame.image.tobytes(F.retrato_dt(db, club, False, 180, 200, DobleEdicion), 'RGBA')
    DobleEdicion.fijar(db, 'dts', club, 'pelo', 'calvo')
    DobleEdicion.fijar(db, 'dts', club, 'gafas', True)
    DobleEdicion.fijar(db, 'dts', club, 'barba', 'larga')
    despues_dt = pygame.image.tobytes(F.retrato_dt(db, club, False, 180, 200, DobleEdicion), 'RGBA')
    assert antes_dt != despues_dt

    # 3. Escudo
    antes_e = pygame.image.tobytes(F.escudo_vivo(db, club, 140, DobleEdicion), 'RGBA')
    DobleEdicion.fijar(db, 'clubes', club, 'silueta', 'rombo')
    DobleEdicion.fijar(db, 'clubes', club, 'motivo', 'corona' if 'corona' in escudos.MOTIVOS else 'estrella')
    despues_e = pygame.image.tobytes(F.escudo_vivo(db, club, 140, DobleEdicion), 'RGBA')
    assert antes_e != despues_e

    # 4. Estadio (con animaciones apagadas: estático pero cambia al subir nivel o cambiar nombre)
    est = _estado('clubes')
    est['edited_db'] = db
    r_est = pygame.Rect(0, 0, 500, 180)
    s1, s2 = pygame.Surface(r_est.size), pygame.Surface(r_est.size)
    F.dibujar_preview_estadio(s1, r_est, est, db, club, DobleEdicion)
    DobleEdicion.fijar(db, 'clubes', club, 'nivel_estadio', 5)
    DobleEdicion.fijar(db, 'clubes', club, 'estadio_nombre', 'Fortaleza Dorada')
    F.dibujar_preview_estadio(s2, r_est, est, db, club, DobleEdicion)
    assert pygame.image.tobytes(s1, 'RGB') != pygame.image.tobytes(s2, 'RGB')


def test_reset_campo_y_reset_pagina_con_confirmacion():
    e = _estado('clubes')
    club = e['edited_db']['premier'][0]
    _cuadro(e)
    F.cambiar_pagina(e, E._resolver(e), 'estadio')
    DobleEdicion.fijar(e['edited_db'], 'clubes', club, 'estadio_nombre', 'La Caldera')
    DobleEdicion.fijar(e['edited_db'], 'clubes', club, 'nivel_estadio', 4)
    _cuadro(e)
    assert F.contar_editados_club(e['edited_db'], club, e) >= 2

    # Reinicio de un solo campo con el botón ↺ junto a estadio_nombre
    r_ctrl = e['_edit_gen_rects']['estadio_nombre']
    _clic((r_ctrl.right + 14, r_ctrl.centery)); _cuadro(e)
    assert DobleEdicion.valor(e['edited_db'], 'clubes', club, 'estadio_nombre') is None
    assert DobleEdicion.valor(e['edited_db'], 'clubes', club, 'nivel_estadio') == 4

    # Botón «Volver esta página a lo de fábrica» abre confirmación
    _clic(E.R_RESET_PAG.center); _cuadro(e)
    assert e.get('edit_modal', {}).get('tipo') == 'reset_pagina'
    # Cancelar no borra
    _clic(E.R_M_CANCELAR.center); _cuadro(e)
    assert not e.get('edit_modal') and DobleEdicion.valor(e['edited_db'], 'clubes', club, 'nivel_estadio') == 4
    # Confirmar devuelve la página entera
    _clic(E.R_RESET_PAG.center); _cuadro(e)
    _clic(E.R_M_OK.center); _cuadro(e)
    assert not e.get('edit_modal') and DobleEdicion.valor(e['edited_db'], 'clubes', club, 'nivel_estadio') is None


def test_secciones_nombres_largos_un_solo_rojo_y_ayuda():
    casos = [
        ('clubes', {'edit_equipo_idx': 0}),
        ('jugadores', {'edit_jugador_idx': 0}),
        ('entrenadores', {'edit_equipo_idx': 0}),
        ('ligas', {'edit_liga_sel': 'premier'}),
        ('ligas', {'edit_liga_sel': 'copa:champions'}),
        ('marcas', {'edit_marca_sel': MARCAS[0][0]}),
    ]
    for sec, extra in casos:
        e = _estado(sec, **extra)
        assert _cuadro(e) is None
        paginas = F.paginas_de_ficha(e, E._resolver(e))
        for pid, _rot in paginas:
            F.cambiar_pagina(e, E._resolver(e), pid)
            navegacion._cuadro.rojos.clear()
            assert _cuadro(e) is None
            # Un solo botón rojo (Guardar) en toda la pantalla
            assert len(navegacion._cuadro.rojos) == 1, (sec, pid, navegacion._cuadro.rojos)
            assert navegacion._cuadro.rojos[0][0] == E.R_APLICAR
            # Todos los rectángulos registrados quedan en 1280×696
            for b in navegacion._cuadro.blancos:
                r = b['rect']
                assert 0 <= r.x and r.right <= 1280 and 0 <= r.y and r.bottom <= 696, (sec, pid, b)
        # Ayuda H válida, <= 110 caracteres y sin guiones largos
        its = AY.items('edit_screen', e)
        assert len(its) >= 4
        for r, t, x in its:
            assert 0 <= r.x and r.right <= 1280 and 0 <= r.y and r.bottom <= 720, (sec, t, r)
            assert len(x) <= 110 and '\u2014' not in x and '\u2014' not in t, (sec, t, x)


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fallos = 0
    for fn in TESTS:
        try:
            fn()
            print(f"  {fn.__name__}: OK")
        except Exception as exc:
            fallos += 1
            import traceback
            traceback.print_exc()
            print(f"  {fn.__name__}: FAIL - {exc}")
    print(f"\n{len(TESTS) - fallos}/{len(TESTS)} tests pasaron")
    sys.exit(1 if fallos else 0)
