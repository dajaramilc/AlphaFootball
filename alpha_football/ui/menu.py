# -*- coding: utf-8 -*-
"""
Módulo del Menú Principal Rediseñado para Alpha Football.
Permite iniciar una nueva partida, seleccionar liga y equipo, y cargar partidas guardadas.
Implementa una interfaz alineada a la izquierda, efectos de fútbol alegre en el fondo,
sistema de partículas animadas y soporte para el nuevo logotipo.
"""

from alpha_football.ui import crear_club_screen, inicio, manga, menu_pasos, navegacion
from alpha_football.ui.menu_pasos import (   # los rects viven con su dibujo; la ayuda y las pruebas los leen aquí
    R_ACCION, R_AMIS_OTRO_PAIS, R_AMIS_VOLVER, R_CARGA_VOLVER, R_DT_CONFIRMAR, R_DT_NAC_LIBRE, R_DT_NOMBRE,
    R_DT_VOLVER, R_EQUIPO_VOLVER, R_INFO_CLUB, R_INFO_PAIS, R_VOLVER_ABAJO, rects_division, rects_equipos,
    rects_nacionalidades, rects_paises, rects_slots_carga)
import pygame
import sys
import logging
import os
from typing import Dict, List, Any

from alpha_football.ui.theme import SCREEN_W, draw_gradient_bg

# Configuración del logging para el seguimiento de la interfaz
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
logger = logging.getLogger(__name__)

# v3.7.0: países y ligas salen del registro central (alpha_football/paises.py).
from alpha_football import club_propio, paises as _paises, posiciones as PST

R_BORRAR_VENTANA = pygame.Rect(380, 250, 520, 220)
R_BORRAR_SI = pygame.Rect(410, 390, 220, 52)
R_BORRAR_NO = pygame.Rect(650, 390, 220, 52)

# Definición de las ligas oficiales del juego
LIGAS_DISPONIBLES = [{'id': p['liga_id'], 'name': f"{p['liga']} ({p['nombre']})"} for p in _paises.PAISES]

# v2.3 (Fase 9): selector por PAÍS (no por liga). Cada país tiene 2 divisiones.
# El flow es: País → División (1ª / 2ª) → Equipo.
# v3.7.0: alias construido desde paises.PAISES (8 países).
PAISES_DISPONIBLES = [{k: p[k] for k in ('codigo', 'nombre', 'liga_id', 'emoji')} for p in _paises.PAISES]

# Mapeo de países a nombres de liga (usado por las pantallas de selección de país
# y división para mostrar el subtítulo de cada país).
# v3.7.0: alias; 'num_jornadas' ya no se usa para cargar (se deriva del nº de equipos).
CONFIGURACION_LIGAS = {
    p['liga_id']: {'nombre': p['liga'], 'num_jornadas': _paises.num_jornadas(_paises.EQUIPOS_POR_LIGA)}
    for p in _paises.PAISES
}

# v0.7: nacionalidades sugeridas para el alta del DT (además del campo de texto libre).
NACIONALIDADES = [
    "Colombia", "Argentina", "España", "Brasil", "Inglaterra",
    "Italia", "Francia", "Alemania", "Uruguay", "México",
]

def _leer_db_editada() -> dict:
    """v3.7.0: base editada (alpha_football_edited_db.json) o {} si no hay / no se puede leer."""
    import json
    ruta = "alpha_football_edited_db.json"
    if not os.path.exists(ruta):
        return {}
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            db = json.load(f)
        return db if isinstance(db, dict) else {}
    except Exception as e_db:
        logger.error(f"Error al leer la base editada '{ruta}': {e_db}")
        return {}


def _completar_con_datos(equipos: list, tipo: str, division: int, excluir=()) -> list:
    """
    v3.7.0: clubes de data/<tipo>.py (o segunda_<tipo>.py) cuyo nombre no esté en `equipos`
    ni en `excluir`, los necesarios para llegar a 12. Devuelve solo los agregados (crudos).
    Posicional: el editor guarda la liga en el orden de los datos y no agrega ni quita clubes,
    así que los n editados son los n primeros de los datos (aunque se hayan renombrado:
    'Gordona' editado = 'Girona Sorpresa' de los datos). Se agregan desde el índice n.
    """
    faltan = _paises.EQUIPOS_POR_LIGA - len(equipos)
    if faltan <= 0:
        return []
    try:
        datos = _paises.cargar_datos_liga(tipo, division)
        if datos is None:
            return []
        usados = {getattr(eq, 'nombre', '') for eq in equipos} | set(excluir)
        n = len(equipos)
        orden = list(datos.equipos[n:]) + list(datos.equipos[:n])   # los primeros n, solo de respaldo
        agregados = [eq for eq in orden if eq.nombre not in usados][:faltan]
        return agregados
    except Exception as e_merge:
        logger.error(f"No se pudo completar '{tipo}' ({division}ª) con los datos: {e_merge}")
        return []


def _sueldos_editados(tipo: str, equipos: list) -> None:
    """Los sueldos que ya vienen escritos en la base siguen el multiplicador que se le puso a la liga."""
    de_fabrica = _paises.SUELDO_LIGA.get(tipo, 1.0)
    factor = _paises.factor_sueldo(tipo) / de_fabrica
    if factor != 1.0:
        for eq in equipos:
            for j in eq.jugadores:
                j.salario = int(j.salario * factor)


def load_league_teams(league_id: str):
    """
    Importa dinámicamente el módulo correspondiente a la liga y obtiene el objeto Liga.
    Intenta primero cargar desde la base de datos editada por el usuario en formato JSON.
    Implementa un mecanismo de resiliencia con fallback a datos por defecto si falla.
    """
    # Intentamos primero cargar los datos editados por el usuario si existen localmente
    import os
    import json
    ruta_db_editada = "alpha_football_edited_db.json"
    if os.path.exists(ruta_db_editada):
        try:
            with open(ruta_db_editada, "r", encoding="utf-8") as archivo_json:
                db_datos = json.load(archivo_json)
            if league_id in db_datos:
                from alpha_football.models import Liga, Equipo
                lista_equipos_datos = db_datos[league_id]
                lista_equipos_construidos = []
                for datos_equipo in lista_equipos_datos:
                    try:
                        equipo_instancia = Equipo.from_dict(datos_equipo)
                        lista_equipos_construidos.append(equipo_instancia)
                    except Exception as error_equipo:
                        logger.warning(f"No se pudo reconstruir un equipo individual desde JSON: {error_equipo}. Omitiendo equipo.")
                
                # v3.7.0: la base editada es la principal, pero se completa hasta 12 con los
                # clubes de los datos cuyo nombre no esté (bases editadas con ligas de 6/8).
                equipos_agregados = _completar_con_datos(lista_equipos_construidos, league_id, 1)

                liga_cargada = Liga(
                    nombre=_paises.nombre_liga(league_id, 1),   # v3.7.0: registro (con override)
                    tipo=league_id,
                    equipos=lista_equipos_construidos + equipos_agregados,
                    num_jornadas=_paises.num_jornadas(len(lista_equipos_construidos) + len(equipos_agregados))
                )
                if equipos_agregados:   # v3.7.0: solo los de los datos se escalan (la editada ya viene escalada)
                    try:
                        from alpha_football.market import escalar_presupuestos
                        escalar_presupuestos(Liga(nombre='', tipo=league_id, equipos=equipos_agregados, num_jornadas=2))
                    except Exception as e_bud_m:
                        logger.error(f"No se pudieron escalar los clubes agregados a '{league_id}': {e_bud_m}")
                # v0.8.9: la base editada es la PRINCIPAL del juego, así que la rama editada
                # debe quedar igual de completa que la fresca: plantillas mínimas y, sobre todo,
                # valor + potencial poblados (la editada se guarda con valor/potencial en 0 →
                # sin esto reaparecía el bug "Valor $0" y el potencial salía igual al OVR).
                # NO se re-escalan presupuestos: la editada ya los trae escalados.
                try:
                    from alpha_football.plantilla import expandir_liga, aplicar_techo_region
                    aplicar_techo_region(league_id, liga_cargada.equipos)  # v2.3.6: Sudamérica máx. 81
                    expandir_liga(liga_cargada, 25, 40)
                    _sueldos_editados(league_id, liga_cargada.equipos)
                except Exception as e_exp_ed:
                    logger.warning(f"No se pudo expandir la liga editada '{league_id}': {e_exp_ed}")
                try:
                    from alpha_football.market import asignar_valores_iniciales
                    asignar_valores_iniciales(liga_cargada)
                except Exception as e_asg_ed:
                    logger.warning(f"No se pudieron asignar valores/potenciales a la liga editada '{league_id}': {e_asg_ed}")
                logger.info(f"Liga '{league_id}' cargada exitosamente desde la base de datos editada por el usuario.")
                return liga_cargada
        except Exception as error_carga_json:
            # En caso de error al parsear o abrir el JSON, registramos el detalle y continuamos con la carga por defecto
            logger.error(f"Error al leer base de datos editada '{ruta_db_editada}' para liga '{league_id}': {error_carga_json}. Procediendo con la importación dinámica estándar.")

    try:
        # v3.7.0: importación dinámica desde el registro de países (data/<tipo>.py).
        if league_id not in _paises.TIPOS_LIGA:
            raise ValueError(f"Liga no soportada por el sistema: {league_id}")
        liga_obj = _paises.cargar_datos_liga(league_id, 1)
        if liga_obj is None:
            logger.info(f"Liga '{league_id}' sin datos todavía: no se carga.")
            return None   # v3.7.0: país sin datos → None (no un mock de BetPlay)
        if liga_obj is not None:
            # +5 suplentes por equipo (aplica a liga, carrera y amistoso, que pasan por aquí).
            try:
                from alpha_football.plantilla import expandir_liga, aplicar_techo_region
                aplicar_techo_region(league_id, liga_obj.equipos)  # v2.3.6: Sudamérica máx. 81
                expandir_liga(liga_obj, 25, 40)  # v2.3: 25 jugadores por equipo (cap 40)
            except Exception as e_suplentes:
                logger.warning(f"No se pudieron agregar suplentes a la liga '{league_id}': {e_suplentes}")
            # v0.7.1: escalar presupuestos para que el mercado sea jugable con valores realistas.
            try:
                from alpha_football.market import escalar_presupuestos
                escalar_presupuestos(liga_obj)
            except Exception as e_bud:
                logger.warning(f"No se pudieron escalar presupuestos de '{league_id}': {e_bud}")
            # v0.8.x: poblar `valor` y `potencial` de todos los jugadores antes de devolver,
            # para que ningún jugador quede en "Valor $0" en la UI (mercado, ofertas, etc).
            try:
                from alpha_football.market import asignar_valores_iniciales
                asignar_valores_iniciales(liga_obj)
            except Exception as e_asg:
                logger.warning(f"No se pudieron asignar valores/potenciales iniciales de '{league_id}': {e_asg}")
            return liga_obj
        else:
            raise ValueError("El cargador de liga retornó un objeto nulo.")
        
    except Exception as e:
        logger.error(f"Error al cargar liga '{league_id}': {e}. Usando datos de simulación fallback.")
        
        # Intentamos importar las clases de models.py para el fallback
        try:
            from alpha_football.models import Liga, Equipo, Jugador
        except Exception as e_models:
            logger.warning(f"No se pudo importar models.py: {e_models}. Creando clases mock.")
            # Definimos clases locales en caso de fallo absoluto de dependencias
            from dataclasses import dataclass
            @dataclass
            class Jugador:
                nombre: str
                apellido: str
                posicion: str
                ataque: int
                defensa: int
                fisico: int
                tecnica: int
                mental: int
                moral: int = 70
                lesion_dias: int = 0
                @property
                def overall(self): return (self.ataque + self.defensa + self.fisico + self.tecnica + self.mental) // 5
                @property
                def nombre_completo(self): return f"{self.nombre} {self.apellido}"
            @dataclass
            class Equipo:
                nombre: str
                ciudad: str
                estrellas: float
                estilo_dt: str
                balance: int
                jugadores: list
            @dataclass
            class Liga:
                nombre: str
                tipo: str
                equipos: list
                num_jornadas: int

        # Generamos equipos y liga de fallback de manera segura
        try:
            mock_equipos = [
                Equipo(nombre="Millonarios F.C.", ciudad="Bogotá", estrellas=3.5, estilo_dt="Posesión", balance=12000000, jugadores=[]),
                Equipo(nombre="Atlético Nacional", ciudad="Medellín", estrellas=4.0, estilo_dt="Ofensivo", balance=15000000, jugadores=[]),
                Equipo(nombre="Junior de Barranquilla", ciudad="Barranquilla", estrellas=3.5, estilo_dt="Contraataque", balance=18000000, jugadores=[]),
                Equipo(nombre="América de Cali", ciudad="Cali", estrellas=3.5, estilo_dt="Presión Alta", balance=10000000, jugadores=[])
            ]
            return Liga(nombre=f"Liga Ficticia {league_id.upper()}", tipo=league_id, equipos=mock_equipos, num_jornadas=6)
        except Exception as e_build:
            logger.critical(f"Fallo crítico al construir liga fallback: {e_build}")
            return None


def load_division_teams(country_id: str, division: int):
    """
    v2.3 (Fase 9): carga la liga del país seleccionado, sea 1ª o 2ª división.
    - division=1: usa load_league_teams (flujo actual, sin cambios).
    - division=2: importa el módulo data/segunda_<country_id>.py y aplica
      las mismas pós-procesados que load_league_teams.
    Retorna el objeto Liga o None si falla.
    """
    # v2.3.1 (FIX CRÍTICO): traducir código de país a ID de liga.
    # PAISES_DISPONIBLES usa 'colombia'/'espana'/'inglaterra' pero los
    # módulos se llaman data/{betplay,laliga,premier,brasil,argentina}.py.
    pais = next((p for p in PAISES_DISPONIBLES if p['codigo'] == country_id), None)
    liga_id = pais['liga_id'] if pais else country_id
    if division == 1:
        return load_league_teams(liga_id)
    if division == 2:
        try:
            # v3.7.0: registro de países; None si el país aún no tiene datos de 2ª.
            liga_obj = _paises.cargar_datos_liga(liga_id, 2)
            if liga_obj is None:
                logger.info(f"2ª división de '{liga_id}' sin datos todavía: no se carga.")
                return None
            # v3.7.0: la 2ª editada en el editor (clave 'segunda_<tipo>') es la principal y se
            # completa hasta 12 con los datos; sus presupuestos no se re-escalan.
            nuevos = liga_obj.equipos
            editados_2a = _leer_db_editada().get(_paises.clave_db(liga_id, 2))
            if isinstance(editados_2a, list) and editados_2a:
                from alpha_football.models import Equipo
                equipos_ed = []
                for d_eq in editados_2a:
                    try:
                        equipos_ed.append(Equipo.from_dict(d_eq))
                    except Exception as e_eq2:
                        logger.warning(f"Equipo de 2ª editado inválido en '{liga_id}': {e_eq2}")
                if equipos_ed:
                    nuevos = _completar_con_datos(equipos_ed, liga_id, 2)
                    liga_obj.equipos = equipos_ed + nuevos
                    liga_obj.num_jornadas = _paises.num_jornadas(len(liga_obj.equipos))
                    for eq in liga_obj.equipos:
                        eq.division = 2
            liga_obj.nombre = _paises.nombre_liga(liga_id, 2)
            # Mismas pós-procesados que load_league_teams
            try:
                from alpha_football.plantilla import expandir_liga, aplicar_techo_region, acercar_segunda
                aplicar_techo_region(liga_id, liga_obj.equipos)  # v2.3.6: Sudamérica máx. 81
                # v3.0.0: brecha 1ª-2ª de ~12; las ligas con medias reales se dejan como están
                liga_1a = None if (_paises.pais_de(liga_id) or {}).get('datos_reales') else load_league_teams(liga_id)
                if liga_1a and liga_1a.equipos:
                    acercar_segunda(liga_obj.equipos, liga_1a.equipos)
                expandir_liga(liga_obj, 25, 40)
            except Exception as e_exp:
                logger.warning(f"No se pudo expandir plantilla 2ª {liga_id}: {e_exp}")
            try:
                from alpha_football.market import escalar_presupuestos, asignar_valores_iniciales
                from alpha_football.models import Liga
                escalar_presupuestos(Liga(nombre='', tipo=liga_id, equipos=list(nuevos), num_jornadas=2))
                asignar_valores_iniciales(liga_obj)
            except Exception as e_mkt:
                logger.warning(f"No se pudo escalar/asignar valores 2ª {liga_id}: {e_mkt}")
            logger.info(f"2ª división de {liga_id} cargada: {len(liga_obj.equipos)} equipos")
            return liga_obj
        except Exception as e:
            logger.error(f"Error al cargar 2ª división de {liga_id}: {e}")
            return None
    return None


TIPOS_LIGA = _paises.TIPOS_LIGA   # v3.7.0: alias del registro (8 países)


from alpha_football.ui.foco import teclado_a_clic   # noqa: E402  v4.2.0: foco de teclado compartido


def botones_main() -> list:
    """Botones del menú inicial como (texto, rect, acción), en orden de foco de teclado."""
    return inicio.botones()


def _paso_pais(idx: int, key) -> int:
    """Navegación por teclado en la grilla de países (←→ uno, ↑↓ una fila)."""
    n, cols = len(PAISES_DISPONIBLES) or 1, menu_pasos.columnas_paises()
    idx = int(idx) % n
    if key in (pygame.K_LEFT, pygame.K_RIGHT):
        return (idx + (1 if key == pygame.K_RIGHT else -1)) % n
    columna = list(range(idx % cols, n, cols))           # ↑↓ dan la vuelta dentro de la columna
    return columna[(columna.index(idx) + (1 if key == pygame.K_DOWN else -1)) % len(columna)]


def _liga_elegida(estado: dict, clave: str) -> str:
    """liga_id del país elegido (estado[clave] es su código)."""
    return (_paises.pais_de(estado.get(clave)) or {}).get('liga_id', '')


def texto_division(tipo: str, division: int) -> str:
    """v3.7.0: "12 equipos · 22 jornadas" (calculado; todas las ligas son de 12)."""
    n = _paises.EQUIPOS_POR_LIGA
    return f"{n} equipos · {_paises.num_jornadas(n)} jornadas"


def sincronizar_nombres_ligas(primeras: dict, segunda: dict) -> None:
    """v3.7.0: liga.nombre = el del registro / editor (lo muestran hub, resumen, finanzas...)."""
    for div, mapa in ((1, primeras or {}), (2, segunda or {})):
        for tipo, liga in mapa.items():
            try:
                if liga is not None:
                    liga.nombre = _paises.nombre_liga(tipo, div)
            except Exception as e_nom:
                logger.error(f"No se pudo actualizar el nombre de la liga {tipo}: {e_nom}")


def _ligas_por_division(liga_user, primeras: dict, segunda: dict):
    """
    v2.3.5: completa los mapas {tipo: Liga} de 1ª y 2ª división de los 5 países.
    - La liga del usuario ocupa su lugar (mismo objeto, nunca una copia aparte).
    - Las que falten (carrera nueva o save viejo) se cargan desde los datos.
    - Saves viejos: se quitan de la otra división del país los equipos que ya están en la del user.
    """
    div_user = getattr(liga_user, 'division', 1) if liga_user else 1
    tipo_user = getattr(liga_user, 'tipo', None)
    for tipo in TIPOS_LIGA:
        if liga_user is not None and tipo == tipo_user:
            (primeras if div_user == 1 else segunda)[tipo] = liga_user
        if tipo not in primeras:
            liga_1a = load_league_teams(tipo)
            if liga_1a:
                liga_1a.division = 1
                primeras[tipo] = liga_1a
        if tipo not in segunda:
            liga_2a = load_division_teams(tipo, 2)
            if liga_2a:
                segunda[tipo] = liga_2a
        if liga_user is not None and tipo == tipo_user:
            otra = (segunda if div_user == 1 else primeras).get(tipo)
            if otra is not None:
                ids_user = {e.id for e in liga_user.equipos}
                otra.equipos = [e for e in otra.equipos if e.id not in ids_user]
    sincronizar_nombres_ligas(primeras, segunda)   # v3.7.0: nombres del editor también en saves
    try:  # v3.1.0: clásicos (saves viejos y carreras nuevas; no pisa los editados)
        from alpha_football.data.clasicos import asignar_rivales
        todos = [e for l in list(primeras.values()) + list(segunda.values()) if l is not None for e in l.equipos]
        # un rival elegido en el editor sigue siéndolo aunque después lo hayan renombrado
        nuevos = {e.nombre_original: e.nombre for e in todos if e.nombre_original and e.nombre_original != e.nombre}
        for e in todos:
            e.rival = nuevos.get(e.rival, e.rival)
            e.rivales_extra = [nuevos.get(r, r) for r in e.rivales_extra]
        asignar_rivales(todos)
    except Exception as e_cl:
        logger.error(f"No se pudieron asignar los clásicos: {e_cl}")
    return primeras, segunda


# lo que es del jugador y no de la partida: sobrevive al cargar o empezar otra
AJUSTES_SESION = ('animaciones', 'pantalla_completa', 'explicaciones')


def _aplicar_estado_cargado(estado: dict, loaded) -> bool:
    """Vuelca un EstadoJuego cargado en el estado runtime del juego. True si OK."""
    if not loaded:
        return False
    try:
        liga = loaded.ligas[0] if loaded.ligas else None
        datos_cargados = dict(getattr(loaded, 'datos_carrera', None) or {})
        mi_equipo = None
        if liga and loaded.equipo_usuario_id:
            for eq in liga.equipos:
                if eq.id == loaded.equipo_usuario_id:
                    mi_equipo = eq
                    break
        
        # --- EXPANSIÓN RESILIENTE DE PLANTILLA AL CARGAR ---
        # Si la liga viene de un save con plantillas viejas (menos jugadores),
        # las expandimos con suplentes generados para garantizar que el usuario
        # siempre tenga fondo de banco completo.
        try:
            from alpha_football.plantilla import expandir_liga
            if liga and not datos_cargados.get('plantillas_v250'):
                expandir_liga(liga, 25, 40)  # v2.3: 25 jugadores base, tope 40 (una vez, solo saves viejos)
                datos_cargados['plantillas_v250'] = True
        except Exception as error_expansion_carga:
            logger.warning(f"No se pudo expandir plantillas al cargar save: {error_expansion_carga}")

        # v0.8.x: rellenar `valor` y `potencial` al cargar save. Los saves viejos o los
        # jugadores que no han jugado nunca tenían `valor=0`, mostrando "Valor $0" en
        # la UI. Se recalcula con la fórmula real al cargar.
        try:
            if liga:
                from alpha_football.market import asignar_valores_iniciales
                asignar_valores_iniciales(liga)
        except Exception as e_asg_save:
            logger.warning(f"No se pudieron asignar valores/potenciales al cargar save: {e_asg_save}")

        slot = estado.get('slot_activo')  # preservar si ya venía marcado
        ajustes = {k: estado[k] for k in AJUSTES_SESION if k in estado}
        estado.clear()
        estado.update(ajustes)
        estado['liga'] = liga
        estado['mi_equipo'] = mi_equipo
        estado['equipos'] = liga.equipos if liga else []
        estado['temporada'] = loaded.temporada
        estado['jornada'] = liga.jornada_actual if liga else 1
        estado['copas'] = loaded.copas
        estado['transfer_log'] = list(loaded.transfer_log)
        estado['historial'] = list(loaded.historial)
        estado['dt_nombre'] = getattr(loaded, 'dt_nombre', "")
        estado['dt_nacionalidad'] = getattr(loaded, 'dt_nacionalidad', "")
        
        # v3.8.0: las copas viven en datos_carrera['copas'] (motor de competiciones). Un save viejo
        # con la copa vieja a mitad de temporada deja sus claves para que el hub la regenere
        # (copa_screen.sincronizar_copa_user). Las claves derivadas las recalcula el hub.
        if getattr(loaded, 'copa_tipo', None) is not None and not (getattr(loaded, 'datos_carrera', None) or {}).get('copas'):
            estado['copa_fase_actual'] = loaded.copa_fase_actual or 'grupos'
            estado['copa_bracket'] = dict(loaded.copa_bracket or {})
        _motivo_cargado = getattr(loaded, 'copa_clasificado_motivo', '') or ''
        if _motivo_cargado:
            estado['copa_clasificado_motivo'] = _motivo_cargado

        # v2.3 (Fase 8): restaurar división del usuario (1 o 2) para saber en qué
        # división quedó el user tras el último swap de promoción/relegación.
        # v2.3.5: la división del usuario sale de su propia liga (siempre se guarda);
        # los saves viejos sin el campo ya no quedan en 1ª por error.
        estado['liga_usuario_division'] = int(getattr(liga, 'division', 0) or getattr(loaded, 'liga_usuario_division', 1) or 1)

        # v2.3.5: las 10 ligas (1ª y 2ª de los 5 países) vienen del save; la del user
        # ES su liga (mismo objeto). Los saves viejos regeneran las que falten.
        try:
            primeras, segunda = _ligas_por_division(
                liga,
                dict(getattr(loaded, 'primera_division', None) or {}),
                dict(getattr(loaded, 'segunda_division', None) or {}),
            )
            estado['primera_division'] = primeras
            estado['segunda_division'] = segunda
            from alpha_football.nombres import desduplicar   # v4.4.0: sin nombres repetidos
            desduplicar(estado)
        except Exception as e_divs:
            logger.error(f"Error preparando 1ª/2ª divisiones: {e_divs}")
            estado['primera_division'] = {}
            estado['segunda_division'] = {}

        # v2.3.6: clasificación real a copas + historial del Balón de Oro
        estado.pop('club_otros', None)          # el de la partida anterior: se rearma desde datos_carrera
        estado['datos_carrera'] = datos_cargados
        try:    # v0.4.21.0: la bolsa real de agentes libres se guarda con la partida
            from alpha_football.negociacion import cargar_libres
            cargar_libres(estado)
        except Exception as e_lib:
            logger.error(f"No se pudo cargar la bolsa de agentes libres: {e_lib}")
        try:    # v0.5.0: las ofertas recibidas viajan con la partida
            from alpha_football.negociacion import cargar_ofertas
            cargar_ofertas(estado)
        except Exception as e_of:
            logger.error(f"No se pudieron cargar las ofertas recibidas: {e_of}")
        try:    # v0.5.0: veredicto y ascensos/descensos pendientes sobreviven a la carga
            from alpha_football.ui.resumen_temporada_screen import restaurar_cierre
            restaurar_cierre(estado)
        except Exception as e_rc:
            logger.error(f"No se pudo restaurar el cierre de temporada: {e_rc}")
        # v2.3.7: valores según la región de cada liga (antes los de las ligas de fondo
        # sudamericanas salían a precio europeo) y, en saves viejos, presupuestos
        # realistas para los clubes de la IA (el del user no se toca).
        try:
            from alpha_football.market import registrar_regiones, calcular_valor
            from alpha_football.mercado_ia import ligas_de_la_partida, asignar_presupuestos_realistas
            registrar_regiones(estado)
            for liga_x, _t, _d in ligas_de_la_partida(estado):
                for eq in liga_x.equipos:
                    for j in eq.jugadores:
                        j.valor = calcular_valor(j)
            if not estado['datos_carrera'].get('presupuestos_v237'):
                asignar_presupuestos_realistas(estado, incluir_usuario=False)
                estado['datos_carrera']['presupuestos_v237'] = True
            if not estado['datos_carrera'].get('saldos_v0420'):
                # v0.4.20.0: una vez por save: los rojos que el bug del saldo multiplicó en cada carga
                from alpha_football.mercado_ia import reparar_saldos
                reparar_saldos(estado)
                estado['datos_carrera']['saldos_v0420'] = True
            # v2.3.8: nacionalidades (para los regens) y más techo para los jóvenes
            from alpha_football.retiros import asignar_nacionalidades
            asignar_nacionalidades(estado)
            if not estado['datos_carrera'].get('potencial_v238'):
                from alpha_football.desarrollo import migrar_potencial_jovenes
                migrar_potencial_jovenes([e for l, _t, _d in ligas_de_la_partida(estado) for e in l.equipos])
                estado['datos_carrera']['potencial_v238'] = True
            if not estado['datos_carrera'].get('techo_neymar'):
                from alpha_football.desarrollo import migrar_techo_neymar
                migrar_techo_neymar([e for l, _t, _d in ligas_de_la_partida(estado) for e in l.equipos] + [estado.get('free_agents_list') or []])
                estado['datos_carrera']['techo_neymar'] = True
        except Exception as e_eco:
            logger.error(f"No se pudo preparar la economía de la partida: {e_eco}")

        if slot:
            estado['slot_activo'] = slot
        if loaded.alineacion_activa:
            estado['alineacion_activa'] = loaded.alineacion_activa
            if mi_equipo:
                mi_equipo.alineacion_activa = loaded.alineacion_activa
        elif mi_equipo:
            from alpha_football.models import alineacion_por_defecto
            da = alineacion_por_defecto(mi_equipo)
            estado['alineacion_activa'] = da
            mi_equipo.alineacion_activa = da
        estado['current_screen'] = 'league_screen'
        return True
    except Exception as e:
        logger.error(f"Error al aplicar estado cargado: {e}")
        return False


def _cargar_slot(estado: dict, slot: int, nombre: str) -> bool:
    """Carga la partida de un slot con su pantalla de carga. False si no se pudo (deja el aviso en menu_error)."""
    from alpha_football import save
    from alpha_football.ui import pantalla_carga
    try:
        pantalla_carga.mostrar("CARGANDO PARTIDA", f"Slot {slot}: {nombre}")
        loaded = save.cargar_slot(slot)
        estado['slot_activo'] = slot
        if _aplicar_estado_cargado(estado, loaded):
            estado.pop('resumen_ventana', None)
            estado.pop('_resumen_foto', None)
            estado['resumen_al_cargar'] = True       # el hub abre «Dónde ibas»
            return True
    except Exception as e_ld:
        logger.error(f"Error al cargar slot {slot}: {e_ld}")
    finally:
        pantalla_carga.cerrar()
    estado['menu_error'] = "No se pudo cargar esa partida."
    estado['menu_error_ticks'] = pygame.time.get_ticks()
    return False


# ════════════════════════════════════════════════════════════ los pasos (dibujo en menu_pasos.py)
PASOS_ALTA = ('select_country', 'select_division', 'select_team', 'dt_setup')
PASOS_AMISTOSO = ('amistoso_country', 'amistoso_division', 'amistoso_teams')


def _migas(estado: dict, actual: int, amistoso: bool) -> list:
    """El camino País › División › Equipo › DT: [(rótulo, lo elegido, 'hecho' | 'aqui' | 'falta')]."""
    codigo = estado.get('amistoso_country_id' if amistoso else 'selected_country_id')
    pais = next((p['nombre'] for p in PAISES_DISPONIBLES if p['codigo'] == codigo), '')
    division = estado.get('amistoso_division' if amistoso else 'selected_division')
    equipo = estado.get('pending_equipo')
    propio = not amistoso and crear_club_screen.fundado(estado)     # el tuyo: con el corto cabe siempre
    valores = [pais, f"{division}ª División" if division else '',
               getattr(equipo, 'nombre_corto' if propio else 'nombre', ''), '']
    rotulos = ("País", "División", "Equipo", "DT")[:3 if amistoso else 4]
    return [(t, v if i < actual else '', 'hecho' if i < actual else 'aqui' if i == actual else 'falta')
            for i, (t, v) in enumerate(zip(rotulos, valores))]


def _miga_pulsada(estado: dict, actual: int, click_pos) -> bool:
    """Clic en un paso ya hecho del camino: vuelve a él."""
    amistoso = estado.get('menu_step') in PASOS_AMISTOSO
    pasos = PASOS_AMISTOSO if amistoso else PASOS_ALTA
    for i, r in enumerate(menu_pasos.rects_migas(len(pasos))[:actual]):
        if r.collidepoint(click_pos):
            estado['menu_step'] = pasos[i]
            return True
    return False


def _aviso_error(screen, estado: dict) -> None:
    if 'menu_error' not in estado:
        return
    if pygame.time.get_ticks() - estado.get('menu_error_ticks', 0) > 3000:
        estado.pop('menu_error', None)
        estado.pop('menu_error_ticks', None)
    else:
        manga.aviso(screen, estado['menu_error'], (SCREEN_W // 2, 620), malo=True)


def _raton_movido(estado: dict, rects: list, mouse_pos):
    """El índice del rect al que acaba de llegar el ratón (None si no se movió)."""
    if estado.get('_menu_mouse_paso') == mouse_pos:
        return None
    estado['_menu_mouse_paso'] = mouse_pos
    return next((i for i, r in enumerate(rects) if r.collidepoint(mouse_pos)), None)


def _titulo_amistoso(estado: dict) -> str:
    return "AMISTOSO · " + ("LOCAL" if estado.get('amis_phase', 'local') == 'local' else "VISITANTE")


def _pista_local(estado: dict) -> str:
    local = estado.get('amis_local')
    if estado.get('amis_phase') == 'visitante' and local:
        return f"Local: {local.nombre} · falta la víctima"
    return "Flechas mueven · Enter elige · Esc vuelve"


def _paso_elegir_pais(screen, estado, key_events, mouse_pos, click_pos, amistoso: bool) -> None:
    clave = 'amistoso_pais_kb_idx' if amistoso else 'pais_keyboard_idx'
    n = len(PAISES_DISPONIBLES)
    idx = int(estado.get(clave, 0) or 0) % n
    rects = rects_paises()
    encima = _raton_movido(estado, rects, mouse_pos)
    if encima is not None:
        idx = encima
    elegido = None
    for ev in key_events:
        if ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            idx = _paso_pais(idx, ev.key)
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            elegido = idx
        elif ev.key == pygame.K_ESCAPE:
            estado['menu_step'] = 'main'
    if click_pos:
        pulsado = next((i for i, r in enumerate(rects) if r.collidepoint(click_pos)), None)
        if pulsado is not None:
            idx = elegido = pulsado
        elif menu_pasos.R_ACCION.collidepoint(click_pos):
            elegido = idx
        elif R_VOLVER_ABAJO.collidepoint(click_pos):
            estado['menu_step'] = 'main'
    estado[clave] = idx

    menu_pasos.cabecera(screen, _titulo_amistoso(estado) if amistoso else "NUEVA PARTIDA",
                        _migas(estado, 0, amistoso), mouse_pos)
    menu_pasos.pintar_paises(screen, idx, mouse_pos)
    menu_pasos.pie(screen, mouse_pos, R_VOLVER_ABAJO, f"ELEGIR {PAISES_DISPONIBLES[idx]['nombre'].upper()}",
                   pista=_pista_local(estado) if amistoso else "Flechas mueven · Enter elige · Esc vuelve")
    _aviso_error(screen, estado)
    if elegido is not None:
        pais = PAISES_DISPONIBLES[elegido]
        if amistoso:
            estado['amistoso_country_id'] = pais['codigo']
            estado['menu_step'] = 'amistoso_division'
        else:
            estado['selected_country_id'] = pais['codigo']
            estado['selected_league_id'] = pais['liga_id']
            estado['menu_step'] = 'select_division'


def _paso_elegir_division(screen, estado, key_events, mouse_pos, click_pos, amistoso: bool) -> None:
    clave = 'amistoso_div_kb_idx' if amistoso else 'division_keyboard_idx'
    codigo = estado.get('amistoso_country_id' if amistoso else 'selected_country_id')
    pais = next((p for p in PAISES_DISPONIBLES if p['codigo'] == codigo), None)
    atras = 'amistoso_country' if amistoso else 'select_country'
    n_div = 2 if _paises.tiene_2a(pais['liga_id'] if pais else '') else 1     # Arabia y EE. UU. solo tienen 1ª
    n = n_div if amistoso else n_div + 1            # en Nueva partida, además, «crea tu propio club»
    idx = int(estado.get(clave, 0) or 0) % n
    rects = list(rects_division(amistoso, n_div)) + ([] if amistoso else [menu_pasos.R_CREAR_DIVISION])
    encima = _raton_movido(estado, rects, mouse_pos)
    if encima is not None:
        idx = encima
    elegido = None
    for ev in key_events:
        if ev.key in (pygame.K_LEFT, pygame.K_RIGHT) or (amistoso and ev.key in (pygame.K_UP, pygame.K_DOWN)):
            idx = (idx + 1) % n_div if idx < n_div else idx
        elif ev.key == pygame.K_DOWN:
            idx = n_div
        elif ev.key == pygame.K_UP:
            idx = 0 if idx == n_div else idx
        elif ev.key == pygame.K_c and not amistoso:
            idx = elegido = n_div
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            elegido = idx
        elif ev.key == pygame.K_ESCAPE:
            estado['menu_step'] = atras
    if click_pos:
        pulsado = next((i for i, r in enumerate(rects) if r.collidepoint(click_pos)), None)
        if pulsado is not None:
            idx = elegido = pulsado
        elif menu_pasos.R_ACCION.collidepoint(click_pos):
            elegido = idx
        elif R_VOLVER_ABAJO.collidepoint(click_pos):
            estado['menu_step'] = atras
        else:
            _miga_pulsada(estado, 1, click_pos)
    estado[clave] = idx

    menu_pasos.cabecera(screen, _titulo_amistoso(estado) if amistoso else "NUEVA PARTIDA",
                        _migas(estado, 1, amistoso), mouse_pos)
    menu_pasos.pintar_division(screen, pais['liga_id'] if pais else '', idx, crear=not amistoso)
    menu_pasos.pie(screen, mouse_pos, R_VOLVER_ABAJO,
                   f"IR A {idx + 1}ª DIVISIÓN" if idx < n_div else "CREAR MI CLUB",
                   pista=_pista_local(estado) if amistoso else "Flechas cambian · Enter elige · Esc vuelve")
    if elegido == n_div and not amistoso and estado.get('menu_step') != atras:
        crear_club_screen.entrar(estado)
    elif elegido is not None and estado.get('menu_step') != atras:
        liga_obj = load_division_teams(codigo, elegido + 1)
        if liga_obj:
            estado['amistoso_division' if amistoso else 'selected_division'] = elegido + 1
            estado['amistoso_liga' if amistoso else 'selected_liga_obj'] = liga_obj
            estado['menu_step'] = 'amistoso_teams' if amistoso else 'select_team'
        else:
            estado['menu_error'] = f"No se pudo cargar la {elegido + 1}ª división."
            estado['menu_error_ticks'] = pygame.time.get_ticks()
    _aviso_error(screen, estado)


def _paso_elegir_equipo(screen, estado, key_events, mouse_pos, click_pos) -> None:
    liga = estado.get('selected_liga_obj')
    equipos = liga.equipos if liga else []
    rects = rects_equipos(len(equipos))
    encima = _raton_movido(estado, rects, mouse_pos)
    if encima is not None:
        estado['menu_foco_equipo'] = encima
    n = len(rects)
    foco, clic_tec = teclado_a_clic(estado, 'menu_foco_equipo', rects + [menu_pasos.R_EQUIPO_CREAR], key_events,
                                    columnas=2, esc_rect=R_EQUIPO_VOLVER)
    click_pos = clic_tec or click_pos
    if any(ev.key == pygame.K_c for ev in key_events):
        click_pos = menu_pasos.R_EQUIPO_CREAR.center
    visto = foco if foco < n else int(estado.get('menu_equipo_visto', 0) or 0)     # el club que se enseña
    estado['menu_equipo_visto'] = visto
    elegido = None
    if click_pos:
        elegido = next((i for i, r in enumerate(rects) if r.collidepoint(click_pos)), None)
        if elegido is not None:
            foco = estado['menu_foco_equipo'] = elegido
        elif menu_pasos.R_ACCION.collidepoint(click_pos) and equipos:
            elegido = visto
        elif menu_pasos.R_EQUIPO_CREAR.collidepoint(click_pos):
            crear_club_screen.entrar(estado, estado.get('selected_division'))
            return
        elif R_EQUIPO_VOLVER.collidepoint(click_pos):
            estado['menu_step'] = 'select_division'
        else:
            _miga_pulsada(estado, 2, click_pos)

    menu_pasos.cabecera(screen, "ELIGE TU CLUB", _migas(estado, 2, False), mouse_pos)
    menu_pasos.pintar_equipos(screen, estado, liga, visto if foco >= n else foco)
    menu_pasos.pie(screen, mouse_pos, R_EQUIPO_VOLVER, "DIRIGIR ESTE CLUB" if equipos else '',
                   pista="Enter elige · C crea tu club · Esc vuelve", hasta=menu_pasos.R_EQUIPO_CREAR.right + 16)
    r = menu_pasos.R_EQUIPO_CREAR
    manga.boton(screen, r, "CREAR MI CLUB", r.collidepoint(mouse_pos) or foco == n)
    _aviso_error(screen, estado)

    if elegido is not None:
        # v0.7: antes de empezar, el usuario crea su DT (nombre + nacionalidad).
        estado['pending_equipo'] = equipos[elegido]
        estado['menu_step'] = 'dt_setup'
        estado.setdefault('dt_nombre', "")
        estado.setdefault('dt_nac_sel', "")
        estado['dt_name_focus'] = True


def _paso_amistoso(screen, estado, key_events, mouse_pos, click_pos):
    fase = estado.get('amis_phase', 'local')
    local = estado.get('amis_local') if fase == 'visitante' else None
    liga = estado.get('amistoso_liga')
    equipos = liga.equipos if liga else []
    rects = rects_equipos(len(equipos), amistoso=True)
    encima = _raton_movido(estado, rects, mouse_pos)
    if encima is not None:
        estado['menu_foco_amis'] = encima
    # v4.2.0: flechas + Enter; ESC vuelve
    foco, clic_tec = teclado_a_clic(estado, 'menu_foco_amis', rects + [R_AMIS_OTRO_PAIS], key_events, columnas=2,
                                    esc_rect=R_AMIS_VOLVER)
    click_pos = clic_tec or click_pos
    elegido = None
    if click_pos:
        elegido = next((i for i, r in enumerate(rects) if r.collidepoint(click_pos)), None)
        if elegido is not None:
            foco = estado['menu_foco_amis'] = elegido
        elif menu_pasos.R_ACCION.collidepoint(click_pos) and foco < len(equipos):
            elegido = foco
        elif R_AMIS_OTRO_PAIS.collidepoint(click_pos):
            estado['menu_step'] = 'amistoso_country'      # sin perder el equipo ya elegido
        elif R_AMIS_VOLVER.collidepoint(click_pos):
            estado['menu_step'] = 'amistoso_division'
        else:
            _miga_pulsada(estado, 2, click_pos)

    menu_pasos.cabecera(screen, _titulo_amistoso(estado), _migas(estado, 2, True), mouse_pos)
    menu_pasos.pintar_equipos(screen, estado, liga, min(foco, max(0, len(equipos) - 1)), local)
    manga.boton(screen, R_AMIS_OTRO_PAIS, "OTRO PAÍS",
                R_AMIS_OTRO_PAIS.collidepoint(mouse_pos) or foco == len(equipos))
    menu_pasos.pie(screen, mouse_pos, R_AMIS_VOLVER, "JUGAR EL AMISTOSO" if local else "PONERLO DE LOCAL",
                   pista=_pista_local(estado), hasta=R_AMIS_OTRO_PAIS.right + 16)
    _aviso_error(screen, estado)

    if elegido is None:
        return None
    equipo = equipos[elegido]
    if fase == 'local':
        # Elegido el local: ahora el PAÍS del visitante (puede ser otro).
        estado['amis_local'] = equipo
        estado['amis_phase'] = 'visitante'
        estado['menu_step'] = 'amistoso_country'
    elif local is not None and equipo.id != local.id:
        estado['amis_visitante'] = equipo
        estado['match_mode'] = 'amistoso'
        estado['partido_actual'] = None
        estado.pop('sim_resultado', None)
        estado['menu_step'] = 'main'
        return 'prepartido_screen'
    return None


def _cabeceras_slots(estado: dict) -> list:
    """Las cabeceras de los 5 slots; se releen solo si algún archivo cambió."""
    from alpha_football import save

    def _fecha(n):
        try:
            return os.path.getmtime(save.ruta_slot(n))
        except OSError:
            return None
    clave = tuple(_fecha(n) for n in range(1, 6))
    cache = estado.get('_menu_slots')
    if not cache or cache[0] != clave:
        try:
            cache = estado['_menu_slots'] = (clave, save.listar_slots())
        except Exception as e_ls:
            logger.error(f"No se pudieron listar los slots: {e_ls}")
            return [None] * 5
    return cache[1]


def _copias_de(estado: dict, casilla: int) -> list:
    """save.copias() sin releer los archivos en cada cuadro."""
    from alpha_football import save

    def _fecha(ruta):
        try:
            return os.path.getmtime(ruta)
        except OSError:
            return None
    ruta = save.ruta_slot(casilla)
    clave = tuple(_fecha(save._ruta_copia(ruta, n)) for n in range(1, save.TOTAL_COPIAS + 1))
    cache = estado.setdefault('_menu_copias', {})
    if casilla not in cache or cache[casilla][0] != clave:
        try:
            cache[casilla] = (clave, save.copias(casilla))
        except Exception as e:
            logger.error(f"No se pudieron listar las copias del slot {casilla}: {e}")
            return []
    return cache[casilla][1]


def _ventana_copias(screen, estado: dict, casilla: int, key_events, mouse_pos, click_pos) -> None:
    """Las copias de la casilla con su fecha; elegir una pide confirmación antes de volver a ella."""
    from alpha_football import save
    copias = _copias_de(estado, casilla)
    elegida = estado.get('copia_elegida')
    foco = min(int(estado.get('copia_foco', 0) or 0), max(0, len(copias) - 1))
    teclas = [ev.key for ev in key_events]
    enter = pygame.K_RETURN in teclas or pygame.K_KP_ENTER in teclas
    R = menu_pasos
    libre = manga.ventana(screen, R.R_COPIAS_VENTANA, f"Copias del slot {casilla}")

    def cerrar():
        for k in ('copias_slot', 'copia_elegida', 'copia_foco'):
            estado.pop(k, None)

    if elegida is None:
        manga.texto(screen, "Lo guardado antes de cada avance de día. La 1 es la más nueva.", libre.topleft, 19,
                    ancho=libre.width)
        for i, c in enumerate(copias):
            r = R.rect_copia(i)
            color, sec = manga.franja(screen, r, i, i == foco and not navegacion.activa(estado),
                                      r.collidepoint(mouse_pos))
            pygame.draw.rect(screen, manga.TINTA, r, 2)
            if c['sana']:
                navegacion.registrar(r, principal=i == foco)
            t = f"{c['n']}. {c.get('nombre_partida', 'Partida')}"
            manga.texto(screen, t, (r.x + 18, r.centery), 22, 'negrita', color, 'midleft', 370)
            manga.texto(screen, R.texto_fecha_copia(c) if c['sana'] else "Dañada: no se puede usar",
                        (r.right - 18, r.centery), 18, 'texto', sec, 'midright', 270)
        manga.boton(screen, R.R_COPIAS_CERRAR, "CERRAR", R.R_COPIAS_CERRAR.collidepoint(mouse_pos))
        if pygame.K_UP in teclas or pygame.K_DOWN in teclas:
            foco = (foco + teclas.count(pygame.K_DOWN) - teclas.count(pygame.K_UP)) % max(1, len(copias))
        estado['copia_foco'] = foco
        if enter and foco < len(copias):
            click_pos = R.rect_copia(foco).center
        if pygame.K_ESCAPE in teclas or (click_pos and R.R_COPIAS_CERRAR.collidepoint(click_pos)):
            cerrar()
        elif click_pos:
            c = next((c for i, c in enumerate(copias) if R.rect_copia(i).collidepoint(click_pos)), None)
            if c and c['sana']:
                estado['copia_elegida'] = c['n']
        return

    c = next((c for c in copias if c['n'] == elegida), {})
    manga.parrafo(screen, f"¿Volver a la copia del {R.texto_fecha_copia(c)}? La partida de ahora queda guardada "
                          f"como respaldo y las copias no se tocan.", (libre.x, libre.y + 20, libre.width, 120), 24)
    manga.boton(screen, R.R_COPIA_SI, "SÍ, VOLVER", R.R_COPIA_SI.collidepoint(mouse_pos), principal=True)
    manga.boton(screen, R.R_COPIA_NO, "CANCELAR", R.R_COPIA_NO.collidepoint(mouse_pos))
    if enter:
        click_pos = R.R_COPIA_SI.center
    elif pygame.K_ESCAPE in teclas:
        click_pos = R.R_COPIA_NO.center
    if click_pos and R.R_COPIA_SI.collidepoint(click_pos):
        if not save.restaurar(casilla, elegida):
            estado['menu_error'] = "Esa copia no se pudo recuperar."
            estado['menu_error_ticks'] = pygame.time.get_ticks()
        estado.pop('_menu_slots', None)
        cerrar()
    elif click_pos and R.R_COPIA_NO.collidepoint(click_pos):
        estado.pop('copia_elegida', None)


def _paso_cargar(screen, estado, key_events, mouse_pos, click_pos):
    cabeceras = _cabeceras_slots(estado)
    slots = rects_slots_carga()
    hay = [bool(cabeceras[i]) if i < len(cabeceras) else False for i in range(5)]
    confirmando = estado.get('confirmar_borrar_slot')
    con_copias = [bool(_copias_de(estado, n)) for n in range(1, 6)]
    en_copias = estado.get('copias_slot')
    foco = int(estado.get('menu_foco_slot', 0) or 0) % 6
    elegido = None
    # v4.2.0: ↑ ↓ slot, Enter carga, Supr borra, Esc vuelve (con el modal abierto: Enter sí, Esc no)
    if not confirmando and not en_copias:
        rects = [r for r, _b in slots]
        encima = _raton_movido(estado, rects, mouse_pos)
        if encima is not None:
            estado['menu_foco_slot'] = encima
        foco, clic_tec = teclado_a_clic(estado, 'menu_foco_slot', rects + [R_CARGA_VOLVER], key_events,
                                        esc_rect=R_CARGA_VOLVER)
        click_pos = clic_tec or click_pos
        if any(ev.key == pygame.K_DELETE for ev in key_events) and foco < 5 and hay[foco]:
            click_pos = slots[foco][1].center
        if any(ev.key == pygame.K_c for ev in key_events) and foco < 5 and con_copias[foco]:
            click_pos = menu_pasos.rects_copias()[foco].center
        abrir = next((i for i, r in enumerate(menu_pasos.rects_copias())
                      if click_pos and con_copias[i] and r.collidepoint(click_pos)), None)
        if abrir is not None:
            en_copias = estado['copias_slot'] = abrir + 1
            estado['copia_foco'] = 0
            click_pos = None
            key_events = []
        if click_pos:
            for i, (r, r_borrar) in enumerate(slots):
                if hay[i] and r_borrar.collidepoint(click_pos):
                    confirmando = estado['confirmar_borrar_slot'] = i + 1
                    click_pos = None          # el clic que abre la ventana no la cierra
                    break
                if hay[i] and r.collidepoint(click_pos):
                    elegido = i
                    break
            else:
                if menu_pasos.R_ACCION.collidepoint(click_pos) and foco < 5 and hay[foco]:
                    elegido = foco
                elif R_CARGA_VOLVER.collidepoint(click_pos):
                    estado['menu_step'] = 'main'

    menu_pasos.cabecera(screen, "CARGAR PARTIDA", [], mouse_pos)
    menu_pasos.pintar_slots(screen, cabeceras, foco, mouse_pos)
    for i, r in enumerate(menu_pasos.rects_copias()):
        if con_copias[i]:
            manga.boton(screen, r, "COPIAS", r.collidepoint(mouse_pos))
    menu_pasos.pie(screen, mouse_pos, R_CARGA_VOLVER, "CARGAR PARTIDA", foco < 5 and hay[foco],
                   "Flechas mueven · Enter carga · C copias · Supr borra · Esc vuelve" if any(hay)
                   else "Ni una partida guardada. Tu leyenda todavía no existe.", foco_volver=foco == 5)
    _aviso_error(screen, estado)

    if en_copias:
        _ventana_copias(screen, estado, en_copias, key_events, mouse_pos, click_pos)
    elif confirmando:
        libre = manga.ventana(screen, R_BORRAR_VENTANA, "¿Borrar la partida?")
        manga.texto(screen, f"El slot {confirmando} se va para siempre. Sin repetición.", libre.topleft, 19,
                    ancho=libre.width)
        manga.boton(screen, R_BORRAR_SI, "SÍ, BORRAR", R_BORRAR_SI.collidepoint(mouse_pos), principal=True)
        manga.boton(screen, R_BORRAR_NO, "CANCELAR", R_BORRAR_NO.collidepoint(mouse_pos))
        for ev in key_events:   # v4.2.0
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                click_pos = R_BORRAR_SI.center
            elif ev.key == pygame.K_ESCAPE:
                click_pos = R_BORRAR_NO.center
        if click_pos:
            if R_BORRAR_SI.collidepoint(click_pos):
                try:
                    from alpha_football import save
                    save.eliminar_slot(confirmando)
                    logger.info(f"Slot {confirmando} borrado con éxito.")
                except Exception as e_del:
                    logger.error(f"Error borrando slot {confirmando}: {e_del}")
                estado.pop('confirmar_borrar_slot', None)
                estado.pop('_menu_slots', None)
            elif R_BORRAR_NO.collidepoint(click_pos) or not R_BORRAR_VENTANA.collidepoint(click_pos):
                estado.pop('confirmar_borrar_slot', None)
    elif elegido is not None:
        if _cargar_slot(estado, elegido + 1, cabeceras[elegido].get('nombre_partida', '')):
            return 'league_screen'
    return None


def render(screen: pygame.Surface, estado: dict) -> str | None:
    """
    Dibuja la pantalla del menú y gestiona los clics e interacciones del usuario.
    Retorna la acción elegida (por ejemplo, 'league_screen') o None si permanece en el menú.
    """
    if estado.get('menu_step', 'main') != 'dt_setup' and not str(estado.get('menu_step', '')).startswith('club_'):
        navegacion.propio()  # el menú y sus grillas mueven su propio foco
    # 1. Inicialización y validación del paso actual del menú
    if 'menu_step' not in estado:
        estado['menu_step'] = 'main'
    # v3.9.0: con el foco en el nombre / nacionalidad del DT, H se escribe (no abre la ayuda)
    estado['texto_activo'] = (estado.get('menu_step') == 'dt_setup'
                              and estado.get('dt_focus', 'name') in ('name', 'nac'))
        
    # Inicialización del audio si no se ha iniciado
    if not estado.get('music_started', False):
        try:
            from alpha_football import audio
            try:
                audio.init_audio()
            except Exception as e_init:
                logger.warning(f"No se pudo inicializar sistema de audio: {e_init}")
            try:
                audio.start_music()
                estado['music_started'] = True
            except Exception as e_start:
                logger.warning(f"No se pudo reproducir música de fondo: {e_start}")
        except Exception as e_import:
            logger.debug(f"Módulo de audio no disponible para el menú: {e_import}")

    # 2. Captura segura de posición de ratón y clics del frame actual
    mouse_pos = pygame.mouse.get_pos()
    click_pos = None
    key_events = []  # v0.7: teclas para el alta del DT (nombre / nacionalidad libre)

    try:
        # Extraemos eventos del cache (manejado por el orquestador principal main.py)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # Re-postear para que main.py actúe ante el quit
                pygame.event.post(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Clic izquierdo
                    click_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                key_events.append(event)
    except Exception as e_events:
        logger.error(f"Error al procesar eventos en render de menú: {e_events}")

    if estado.get('torneo_libre') or estado.get('reto_partido'):   # salida por un camino de error: vuelve la carrera
        from alpha_football.ui import partido_aparte
        partido_aparte.salir(estado)
    paso = estado['menu_step']
    # 3. Fondo (la pantalla principal trae el suyo)
    if paso != 'main':
        draw_gradient_bg(screen)

    # --- PANTALLA PRINCIPAL DEL MENÚ ---
    if estado['menu_step'] == 'main':
        accion = inicio.mostrar(screen, estado, key_events, mouse_pos, click_pos)
        if accion == 'continuar':
            from alpha_football import save
            partidas = save.partidas_recientes()
            if partidas and _cargar_slot(estado, partidas[0]['slot'], partidas[0].get('nombre_partida', '')):
                return 'league_screen'
        if accion == 'nueva':
            estado['menu_step'] = 'select_country'
        elif accion == 'cargar':
            estado['menu_step'] = 'load_slots'   # Fase 2: selector de slots
        elif accion == 'amistoso':
            # v2.3 (Fase 9): País → División → Equipo. Igual que nueva partida pero
            # con flag de amistoso.
            estado['amis_local'] = None
            estado['amis_visitante'] = None
            estado['amis_phase'] = 'local'
            estado['menu_step'] = 'amistoso_country'
        elif accion == 'torneo':
            estado.pop('tl', None)
            estado['current_screen'] = 'torneo_libre_screen'
            return 'torneo_libre_screen'
        elif accion == 'retos':
            estado.pop('retos', None)
            estado['current_screen'] = 'retos_screen'
            return 'retos_screen'
        elif accion == 'editor':
            estado['current_screen'] = 'edit_screen'
            return 'edit_screen'
        elif accion == 'opciones':
            estado['options_return'] = 'menu'
            estado['current_screen'] = 'options_screen'
            return 'options_screen'
        elif accion == 'salir':
            pygame.event.post(pygame.event.Event(pygame.QUIT))

        # El aviso de error lo dibuja la propia pantalla
        if 'menu_error' in estado and pygame.time.get_ticks() - estado.get('menu_error_ticks', 0) > 3000:
            estado.pop('menu_error', None)
            estado.pop('menu_error_ticks', None)

    elif paso in ('select_country', 'amistoso_country'):
        _paso_elegir_pais(screen, estado, key_events, mouse_pos, click_pos, paso == 'amistoso_country')
    elif paso.startswith('club_'):       # crear tu propio club (ui/crear_club_screen.py)
        crear_club_screen.render(screen, estado, key_events, mouse_pos, click_pos)
    elif paso in ('select_division', 'amistoso_division'):
        _paso_elegir_division(screen, estado, key_events, mouse_pos, click_pos, paso == 'amistoso_division')
    elif paso == 'select_team':
        _paso_elegir_equipo(screen, estado, key_events, mouse_pos, click_pos)
    elif paso == 'amistoso_teams':
        return _paso_amistoso(screen, estado, key_events, mouse_pos, click_pos)
    elif paso == 'load_slots':
        return _paso_cargar(screen, estado, key_events, mouse_pos, click_pos)

    # --- ALTA DEL DT: NOMBRE + NACIONALIDAD (v0.7) ---
    elif paso == 'dt_setup':
        estado.setdefault('dt_nac_custom', "")
        estado.setdefault('dt_focus', 'name')
        equipo = estado.get('pending_equipo')
        liga = estado.get('selected_liga_obj')
        nac_rects = list(zip(rects_nacionalidades(), NACIONALIDADES))

        # v4.2.0: Tab recorre nombre → lista de nacionalidades → otra; en la lista, flechas eligen
        teclas_texto = []
        for ev in key_events:
            if ev.key == pygame.K_TAB:
                estado['dt_focus'] = {'name': 'lista', 'lista': 'nac'}.get(estado['dt_focus'], 'name')
            elif estado['dt_focus'] == 'lista' and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                i = NACIONALIDADES.index(estado['dt_nac_sel']) if estado.get('dt_nac_sel') in NACIONALIDADES else -1
                salto = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -2, pygame.K_DOWN: 2}[ev.key]
                estado['dt_nac_sel'] = NACIONALIDADES[max(0, min(len(NACIONALIDADES) - 1, i + salto if i >= 0 else 0))]
                estado['dt_nac_custom'] = ""
            elif ev.key not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                teclas_texto.append(ev)

        # Procesar teclado en el campo enfocado
        for ev in teclas_texto:
            campo = 'dt_nombre' if estado['dt_focus'] == 'name' else ('dt_nac_custom' if estado['dt_focus'] == 'nac' else None)
            if not campo:
                continue
            if ev.key == pygame.K_BACKSPACE:
                estado[campo] = estado.get(campo, '')[:-1]
            elif getattr(ev, 'unicode', '') and ev.unicode.isprintable() and len(estado.get(campo, '')) < 24:
                estado[campo] = estado.get(campo, '') + ev.unicode

        nac_final = (estado.get('dt_nac_custom', '').strip() or estado.get('dt_nac_sel', '')).strip()
        listo = bool(estado.get('dt_nombre', '').strip()) and bool(nac_final)
        for ev in key_events:   # v4.2.0: Enter = EMPEZAR (si está listo), ESC = VOLVER
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and listo:
                click_pos = R_DT_CONFIRMAR.center
            elif ev.key == pygame.K_ESCAPE:
                click_pos = R_DT_VOLVER.center
        empezar = bool(estado.pop('dt_empezar', False)) and listo      # ya eligió la cara de su técnico
        if empezar:
            click_pos = R_DT_CONFIRMAR.center

        nuevo = crear_club_screen.fundado(estado)       # ¿es el club que acabas de crear?
        menu_pasos.cabecera(screen, "CREA TU DIRECTOR TÉCNICO", _migas(estado, 3, False), mouse_pos)
        menu_pasos.pintar_dt(screen, estado, liga, equipo, NACIONALIDADES, mouse_pos)
        menu_pasos.pie(screen, mouse_pos, R_DT_VOLVER, "SIGUIENTE: SU CARA" if listo else "FALTAN DATOS", listo,
                       "Tab cambia de campo · Enter sigue · Esc vuelve", R_DT_CONFIRMAR)
        _aviso_error(screen, estado)

        if click_pos:
            if R_DT_NOMBRE.collidepoint(click_pos):
                estado['dt_focus'] = 'name'
            elif R_DT_NAC_LIBRE.collidepoint(click_pos):
                estado['dt_focus'] = 'nac'
            elif R_DT_VOLVER.collidepoint(click_pos):
                estado['menu_step'] = 'select_team'
                if nuevo:
                    crear_club_screen.deshacer(estado)
                    estado['menu_step'] = 'club_resumen'
            elif _miga_pulsada(estado, 3, click_pos):
                if nuevo:
                    crear_club_screen.deshacer(estado)
                    if estado['menu_step'] == 'select_team':
                        estado['menu_step'] = 'club_resumen'
            elif R_DT_CONFIRMAR.collidepoint(click_pos) and listo and not empezar:
                estado['tecnico_retorno'] = 'menu'
                return 'tecnico_screen'
            elif R_DT_CONFIRMAR.collidepoint(click_pos) and listo:
                try:
                    equipo = estado.get('pending_equipo')
                    liga_obj = estado.get('selected_liga_obj')
                    dt_nombre_final = estado.get('dt_nombre', '').strip() or "DT Parodia"
                    if not equipo or not liga_obj:
                        logger.error("Falta pending_equipo o selected_liga_obj al confirmar DT")
                        return "menu"
                    # v2.3.2 (FIX): capturar pais/division ANTES del clear() para que
                    # no queden vacios despues.
                    _pais_sel = estado.get('selected_country_id', '')
                    _div_sel = int(estado.get('selected_division', 1) or 1)
                    # v0.8.3: LIMPIEZA TOTAL del estado antes de empezar una carrera nueva.
                    # Sin esto, ofertas/mercado/copa/audio/etc. de la partida anterior
                    # se filtraban a la nueva (ej. ofertas de un BetPlay aparecian en
                    # un Real Madrid). Ahora se garantiza aislamiento por partida.
                    ajustes = {k: estado[k] for k in AJUSTES_SESION if k in estado}
                    cara_dt = estado.get('tecnico_borrador')
                    nuevo = crear_club_screen.fundado(estado)
                    estado.clear()
                    estado.update(ajustes)
                    # Re-inicializar claves esenciales (defaults vacíos para evitar KeyError)
                    estado['liga'] = liga_obj
                    estado['mi_equipo'] = equipo
                    estado['equipos'] = liga_obj.equipos
                    estado['temporada'] = 1
                    estado['jornada'] = 1
                    estado['historial'] = []
                    estado['transfer_log'] = []
                    estado['fichajes_realizados'] = 0
                    estado['dt_nombre'] = dt_nombre_final
                    estado['dt_nacionalidad'] = nac_final
                    estado['datos_carrera'] = {'puestos_reales': PST.VERSION_REALES}  # v2.3.6: ranking de copas + Balón de Oro
                    if cara_dt:
                        from alpha_football import tecnico
                        tecnico.guardar(estado, cara_dt)
                    # v2.3 (Fase 9): persistir país + división elegidos
                    estado['selected_country_id'] = _pais_sel
                    estado['selected_division'] = _div_sel
                    estado['liga_usuario_division'] = _div_sel
                    # v2.3: cargar las 5 ligas de 2ª división on-demand (necesarias para el swap
                    # de promoción/relegación y para que la pantalla de liga las pueda mostrar).
                    # v2.3.5: las 10 ligas de la carrera; la del user ES su liga.
                    from alpha_football.ui import pantalla_carga
                    pantalla_carga.mostrar("INICIANDO CARRERA", "Cargando las 22 ligas", 0.1)
                    estado['primera_division'], estado['segunda_division'] = _ligas_por_division(liga_obj, {}, {})
                    if nuevo:       # tu club: reparte la plantilla del que sale y deja su historia en la carrera
                        club_propio.fundar(estado, nuevo['borrador'], nuevo['viejo'])
                    from alpha_football.nombres import desduplicar, quitar_copias   # v4.4.0: sin nombres repetidos
                    quitar_copias(estado)
                    desduplicar(estado)
                    # v2.3.7: presupuestos realistas (liga, división y prestigio) para todos
                    pantalla_carga.mostrar("INICIANDO CARRERA", "Presupuestos y nacionalidades", 0.45)
                    try:
                        from alpha_football.mercado_ia import asignar_presupuestos_realistas
                        asignar_presupuestos_realistas(estado, incluir_usuario=True)
                        estado['datos_carrera']['presupuestos_v237'] = True
                        estado['datos_carrera']['potencial_v238'] = True  # ya nace con la tabla nueva
                        estado['datos_carrera']['techo_neymar'] = True    # vale lo que diga la base
                        estado['datos_carrera']['plantillas_v250'] = True  # ya nace con la plantilla completa
                        from alpha_football.retiros import asignar_nacionalidades
                        asignar_nacionalidades(estado)
                    except Exception as e_eco:
                        logger.error(f"No se pudieron asignar presupuestos realistas: {e_eco}")
                    if nuevo:
                        club_propio.fijar_dinero(estado)        # tu caja es la que elegiste
                    # El equipo del user está en la división que eligió
                    equipo.division = _div_sel
                    estado['current_screen'] = "league_screen"
                    # Defaults vacíos para evitar herencia de keys obsoletas
                    for _k in ('ofertas_recibidas', 'mercado', 'mercado_ofertas',
                               '_pool_internacional', 'free_agents_list', 'free_agents_clave',
                               'recent_offers_player_ids', 'mercado_ofertas_temp',
                               'ultima_ventana_mercado_id',
                               'sim_comentarios', 'sim_eventos', 'sim_minuto_por_jugador',
                               'sim_nota_por_jugador', 'sim_asist_por_jugador',
                               'now_playing_text', 'oferta_toast_text', 'oferta_toast_until',
                               '_ofertas_prev_count', 'prepartido_resultado'):
                        estado[_k] = []
                    # v3.8.0: fuera el estado de la copa vieja y las caches del motor de la carrera anterior
                    for _k in ('copa_fase_actual', 'copa_tab', 'copa_jornada_grupo', 'copa_grupos',
                               'copa_grupos_standings', 'copa_grupo_standing', 'copa_grupo_partidos',
                               'copa_bracket', 'copa_bracket_otros', 'copa_tipo', '_copas_pool',
                               '_copas_ligas_cache', '_copas_generados', '_hub_copa_sync',
                               'copa_vista', 'copa_pestana', 'copa_fecha_sel', '_copa_sync_clave'):
                        estado.pop(_k, None)
                    for _k in ('copa_mejor_fase_temp', 'match_mode',
                               'partido_actual', 'partido_local_obj', 'partido_visitante_obj',
                               'partido_copa_dict', 'partido_copa_bracket_fase',
                               'sim_resultado', 'sim_estado', 'sim_velocidad_factor',
                               'sim_minuto', 'sim_goles_l', 'sim_goles_v',
                               'sim_desarrollo', 'sim_desarrollo_done',
                               'sim_eventos_procesados', 'sim_flash_goles',
                               'sim_goleador_flash', 'sim_confeti', 'sim_tactico_abierto',
                               'sim_sub_out', 'sim_subs_realizadas', 'sim_salieron',
                               'sim_alin_partido', 'sim_dir_snapshot',
                               'sim_penales_resuelto', 'sim_penales_marcador',
                               'sim_penales_gana_user', 'sim_penales_sel',
                               'sim_last_tick', 'sim_ctx'):
                        estado[_k] = None
                    # Táctica por defecto al iniciar carrera: equilibrada (cambiable luego).
                    if not equipo.extras.get('estilo'):
                        equipo.estilo_dt = "anchelottismo"
                    if not getattr(equipo, 'tactica_familiaridad', None):
                        equipo.tactica_familiaridad = {}
                    # v3.8.0: las copas de la T1 se sortean con el motor (cupos por media de cada
                    # 1ª); en 2ª división no se clasifica. Las claves copa_* se derivan de ahí.
                    estado['copa_clasificado_motivo'] = ("En 2ª división no se clasifica a copa."
                                                         if _div_sel == 2 else "")
                    pantalla_carga.mostrar("INICIANDO CARRERA", "Sorteando las copas", 0.75)
                    try:
                        from alpha_football.ui.copa_screen import iniciar_copas_temporada
                        iniciar_copas_temporada(estado, forzar=True)
                    except Exception as e_clasif:
                        logger.error(f"Error al sortear las copas de la T1: {e_clasif}")
                        estado['copa_clasificado'] = False
                        estado['copa_user_en_copa'] = False
                        estado['copa_clasificado_motivo'] = "Default (cálculo falló)"
                    # v0.4.16.0: cada continente con su temporada: el otro arranca a mitad de la suya
                    pantalla_carga.mostrar("INICIANDO CARRERA", "El otro continente, a mitad de temporada", 0.88)
                    try:
                        from alpha_football import temporadas as _temporadas
                        _temporadas.arrancar_desfase(estado)
                    except Exception as e_desfase:
                        logger.error(f"No se pudo desfasar los continentes al crear la carrera: {e_desfase}")
                    from alpha_football.models import alineacion_por_defecto
                    def_alin = alineacion_por_defecto(equipo)
                    estado['alineacion_activa'] = def_alin
                    equipo.alineacion_activa = def_alin
                    for k in ('menu_step', 'selected_league_id', 'selected_liga_obj', 'pending_equipo',
                              'dt_focus', 'dt_nac_sel', 'dt_nac_custom', 'dt_name_focus',
                              'amistoso_phase', 'amistoso_country_id', 'amistoso_division'):
                        estado.pop(k, None)
                    # NOTA: 'selected_country_id' y 'selected_division' NO se popean aqui;
                    # los seteamos antes del clear() y los conservamos para el save.
                    logger.info(f"Nueva carrera iniciada: liga={estado['liga'].tipo} equipo={equipo.nombre}")
                    if nuevo:
                        club_propio.anunciar(estado)            # la fundación, el rival y el correo del presidente
                    estado['contrato_modo'] = 'alta'      # v3.2.0: firma estilo FIFA antes del hub
                    pantalla_carga.mostrar("INICIANDO CARRERA", "Listo", 1.0)
                    from alpha_football import momentos
                    momentos.inicio(estado)             # la llegada del técnico o la fundación del club, antes del primer día
                    return "contrato_dt_screen"
                except Exception as e_dt:
                    logger.error(f"Error al finalizar alta del DT: {e_dt}")
                finally:
                    from alpha_football.ui import pantalla_carga as _pc
                    _pc.cerrar()
            else:
                for r, pais in nac_rects:
                    if r.collidepoint(click_pos):
                        estado['dt_nac_sel'] = pais
                        estado['dt_nac_custom'] = ""
                        estado['dt_focus'] = None

    return None
