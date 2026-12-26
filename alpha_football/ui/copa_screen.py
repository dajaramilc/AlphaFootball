# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de las copas internacionales (Pygame).

v3.8.0: la lógica vive en `alpha_football/competiciones.py` (Champions con fase de liga de 36 y
Libertadores con 8 grupos de 4). Este módulo es:
  1. la FACHADA que usan hub, prepartido, match, resumen de temporada, menú y directiva
     (mismos nombres de funciones que antes, ahora sobre el motor), y
  2. la VISTA: pestañas FASE DE LIGA / GRUPOS, LLAVES, PARTIDOS y ESTADÍSTICAS, con selector
     CHAMPIONS / LIBERTADORES. Las funciones de dibujo se reutilizan en el hub y en OTRAS LIGAS.
"""

from alpha_football.ui import rueda
from alpha_football.paises import titulo_copa, nombre_copa
from alpha_football.ui import manga as M, navegacion, torneo as T, trofeos
import sys
import random
import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import pygame
except ImportError as error_pygame:
    print(f"Error crítico al importar pygame en copa_screen: {error_pygame}.", file=sys.stderr)
    raise error_pygame

# Importación resiliente del tema visual
try:
    from alpha_football.ui.theme import (SCREEN_W, SCREEN_H, COLORS, get_font, draw_gradient_bg,
                                         draw_panel, draw_button, draw_text)
except Exception as error_import_theme:
    print(f"Advertencia: No se pudo importar alpha_football.ui.theme ({error_import_theme}). "
          f"Usando fallback local.", file=sys.stderr)
    SCREEN_W, SCREEN_H = 1280, 720
    COLORS = {'bg': (10, 14, 26), 'verde': (0, 255, 136), 'dorado': (255, 215, 0), 'rojo': (255, 68, 68),
              'azul': (0, 191, 255), 'blanco': (255, 255, 255), 'panel': (20, 26, 46)}

    def get_font(size):
        try:
            return pygame.font.SysFont("arial", {'sm': 18, 'md': 24, 'lg': 32, 'xl': 48}.get(size, 24))
        except Exception:
            return pygame.font.Font(None, 24)

    def draw_gradient_bg(screen):
        screen.fill((10, 14, 26))

    def draw_panel(screen, rect):
        pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
        pygame.draw.rect(screen, (0, 191, 255), rect, width=1, border_radius=8)

    def draw_button(screen, rect, text, hover):
        pygame.draw.rect(screen, (0, 191, 255) if hover else (20, 26, 46), rect, border_radius=5)
        pygame.draw.rect(screen, (255, 255, 255), rect, width=1, border_radius=5)
        s = get_font('md').render(text, True, (10, 14, 26) if hover else (255, 255, 255))
        screen.blit(s, s.get_rect(center=rect.center))
        return rect

    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True):
        s = get_font(size).render(str(text), True, COLORS.get(color, (255, 255, 255)))
        screen.blit(s, pos)

from alpha_football import competiciones as CP  # noqa: E402
from alpha_football.paises import EUROPA as _EUROPA, SUDAMERICA as _SUDAMERICA, es_europa, copa_de_liga, calendario_de  # noqa: E402

# v3.8.0: cupos por liga de 1ª = los del motor (1 más que en v3.7: premier/laliga/seriea 5,
# brasil 7, argentina 6, betplay/uruguay/ecuador 5).
CUPOS_COPA = {**CP.CUPOS['champions'], **CP.CUPOS['libertadores']}
LIGAS_COPA = {'Champions': _EUROPA, 'Libertadores': _SUDAMERICA}

# Identidad del club real detrás de cada parodia (tests de clasificados sin parodias repetidas).
_IDENTIDAD_CLUB = {
    'real_madrid': ('real vardrid', 'real madrid'),
    'barcelona': ('farcelona',),
    'atletico': ('patetico',),
    'boca': ('boca',),
    'river': ('river',),
    'palmeiras': ('palmeir', 'palmerinha', 'palmeras de sao'),
    'flamengo': ('flamengu',),
    'man_city': ('manchester billete', 'manchester city'),
    'man_utd': ('city rojo', 'manchester desunido', 'manchester united'),
    'liverpool': ('pool de higado', 'liverpool'),
    'arsenal': ('arsenal',),
    'chelsea': ('chelsea',),
    'tottenham': ('spurs',),
    'psg': ('paris saint',),
    'bayern': ('bayern',),
    'dortmund': ('dormund', 'dortmund'),
    'juventus': ('piamonte', 'juventus'),
    'inter': ('inter de milan',),
    'milan': ('milan abuelo', 'ac milan'),
    'benfica': ('benfica',),
    'porto': ('puerto fc',),
}

# v3.8.0: claves del estado de la copa vieja (v0.x–v3.7). Se borran al sincronizar; si había una
# copa vieja a mitad de temporada, el motor la regenera y juega las fechas ya pasadas.
CLAVES_VIEJAS = ('copa_tipo', 'copa_fase_actual', 'copa_grupo_standing', 'copa_bracket',
                 'copa_grupo_partidos', 'copa_jornada_grupo', 'copa_tab', 'copa_grupos',
                 'copa_grupos_standings', 'copa_bracket_otros', 'copa_stats', 'copa_stats_abierto',
                 'copa_equipos_obj', 'copa_campeon_toast_until', '_spectator_dismissed',
                 'partido_copa_bracket_fase')
_CLAVES_COPA_EN_CURSO = ('copa_bracket', 'copa_grupo_partidos', 'copa_fase_actual', 'copa_grupos')

# v3.8.0: premios en dinero por fase alcanzada (acumulativos). Libertadores: la mitad.
PREMIO_FASE_CHAMPIONS = {'Fase de liga': 2_000_000, 'Playoff': 1_000_000, 'Octavos': 3_000_000,
                         'Cuartos': 5_000_000, 'Semifinal': 8_000_000, 'Finalista': 12_000_000,
                         'Campeón': 20_000_000}
PREMIO_FASE_LIBERTADORES = {'Fase de grupos': 1_000_000, 'Octavos': 1_500_000, 'Cuartos': 2_500_000,
                            'Semifinal': 4_000_000, 'Finalista': 6_000_000, 'Campeón': 10_000_000}


def premio_total(tipo: str) -> int:
    """v4.3.0: suma de los premios de todas las fases (lo que cobra el campeón)."""
    return int(sum((PREMIO_FASE_CHAMPIONS if tipo == 'champions' else PREMIO_FASE_LIBERTADORES).values()))


def texto_premio(tipo: str, fase: str, acumulado: int) -> str:
    """v4.3.0: cuerpo del correo de premio: monto de la fase, su % del total y el % acumulado."""
    total = max(1, premio_total(tipo))
    monto = premio_fase(tipo, fase)
    return (f"Le informamos que el club ha cobrado ${monto:,} por alcanzar {fase} "
            f"({round(monto * 100 / total)}% del premio total; acumulado {round(acumulado * 100 / total)}%).")


def premio_fase(tipo: str, fase: str) -> int:
    tabla = PREMIO_FASE_CHAMPIONS if tipo == 'champions' else PREMIO_FASE_LIBERTADORES
    return int(tabla.get(fase, 0))


def cupos_copa(tipo_liga: str) -> int:
    """Cuántos equipos de esa liga (1ª) clasifican a la copa internacional."""
    from alpha_football.paises import economia_editada
    return int(economia_editada(tipo_liga, 'cupos', CUPOS_COPA.get(tipo_liga, 3 if copa_de_liga(tipo_liga) else 0), 1, 7))


def identidad_club(nombre: str) -> str:
    """Clave del club real que parodia `nombre` ('' si no se reconoce)."""
    n = str(nombre or '').lower()
    for clave, alias in _IDENTIDAD_CLUB.items():
        if any(a in n for a in alias):
            return clave
    return ''


def guardar_ranking_copas(estado: dict, paises=None) -> None:
    """v2.3.6: guarda la tabla final de cada 1ª división (define los clasificados de la
    próxima copa). Se llama al cerrar la temporada, antes del ascenso/descenso.
    v0.4.16.0: con `paises` solo se actualizan esos países (los demás conservan su tabla guardada)."""
    filtro = set(paises) if paises is not None else None
    previo = (estado.get('datos_carrera') or {}).get('copa_ranking')
    ranking = dict(previo) if filtro is not None and isinstance(previo, dict) else {}
    for tipo, liga_x in (estado.get('primera_division') or {}).items():
        if liga_x is None or (filtro is not None and tipo not in filtro):
            continue
        ordenados = sorted(
            liga_x.equipos,
            key=lambda e: (getattr(e, 'puntos', 0), getattr(e, 'gf', 0) - getattr(e, 'gc', 0), getattr(e, 'gf', 0)),
            reverse=True)
        ranking[tipo] = [e.nombre for e in ordenados]
    estado.setdefault('datos_carrera', {})['copa_ranking'] = ranking


# ════════════════════════════════════════════════════════════════════════════
# v3.8.0: fachada sobre el motor
# ════════════════════════════════════════════════════════════════════════════

def _mi_nombre(estado: dict) -> str:
    return str(getattr(estado.get('mi_equipo'), 'nombre', '') or '')


def copa_de_region(estado: dict) -> str:
    """La copa del user (si clasificó) o la de su continente."""
    t = CP.tipo_copa_user(estado)
    if t:
        return t
    return 'champions' if calendario_de(getattr(estado.get('liga'), 'tipo', '')) == 'europa' else 'libertadores'


def actualizar_claves(estado: dict) -> None:
    """
    v3.8.0: claves derivadas del motor que siguen leyendo otras pantallas (compatibilidad):
    copa_user_en_copa / copa_clasificado / copa_clasificado_motivo / copa_mejor_fase_temp / copa_campeon.
    """
    try:
        t = CP.tipo_copa_user(estado)
        estado['copa_user_en_copa'] = estado['copa_clasificado'] = bool(t)
        estado['copa_mejor_fase_temp'] = CP.fase_user(estado) if t else None
        estado['copa_campeon'] = CP.campeon(estado, t) if t else None
        if t:
            estado['copa_clasificado_motivo'] = f"Clasificado a la {CP.NOMBRE_COPA[t]}"
        elif not estado.get('copa_clasificado_motivo') or str(estado.get('copa_clasificado_motivo')).startswith("Clasificado"):
            estado['copa_clasificado_motivo'] = ("En este país no hay torneo internacional (todavía)."
                                                 if not copa_de_liga(getattr(estado.get('liga'), 'tipo', '')) else
                                                 "En 2ª división no se clasifica a copa."
                                                 if getattr(estado.get('liga'), 'division', 1) == 2
                                                 else "Tu club no está entre los clasificados de esta temporada.")
    except Exception as e:
        logger.error(f"Error al actualizar las claves de copa: {e}")


def cobrar_premios_copa(estado: dict) -> int:
    """
    v3.8.0: acredita al club del user los premios de cada fase alcanzada que aún no cobró esta
    temporada (se registran en finanzas como 'premios'). Devuelve lo cobrado en esta llamada.
    """
    try:
        t = CP.tipo_copa_user(estado)
        mi = estado.get('mi_equipo')
        if not t or mi is None:
            return 0
        temporada = int(estado.get('temporada', 1) or 1)
        dc = estado.setdefault('datos_carrera', {})
        reg = dc.get('premios_copa')
        if (not isinstance(reg, dict) or reg.get('temporada') != temporada or reg.get('tipo') != t
                or reg.get('club') != mi.nombre):
            # lo cobrado con cada club se guarda: volver a uno en la misma temporada no lo vuelve a pagar
            otros = dc.setdefault('premios_copa_otros', {})
            if isinstance(reg, dict) and reg.get('club'):
                otros[reg['club']] = reg
            reg = otros.pop(mi.nombre, None)
            if not reg or reg.get('temporada') != temporada or reg.get('tipo') != t:
                reg = {'temporada': temporada, 'tipo': t, 'club': mi.nombre, 'fases': [], 'total': 0}
            dc['premios_copa'] = reg
        fases = CP.FASES[t]
        alcanzada = CP.fase_user(estado)
        idx = fases.index(alcanzada) if alcanzada in fases else 0
        cobrado = 0
        avanzo = []                     # v0.4.26.0: fases nuevas alcanzadas (moral)
        for f in fases[:idx + 1]:
            if f in reg['fases']:
                continue
            if f != fases[0]:
                avanzo.append(f)
            monto = premio_fase(t, f)
            reg['fases'].append(f)
            reg['total'] = int(reg.get('total', 0)) + monto
            cobrado += monto
            try:   # v4.3.0: un correo por fase cobrada, con el % del premio total
                from alpha_football import correo as _C
                _C.enviar(estado, 'directiva', f"Premio de {CP.NOMBRE_COPA[t]}: {f}",
                          texto_premio(t, f, reg['total']), _C.accion('finanzas_screen', "VER FINANZAS"))
            except Exception as e_mail:
                logger.error(f"No se pudo enviar el correo del premio de copa: {e_mail}")
        if cobrado:
            mi.balance = int(getattr(mi, 'balance', 0) or 0) + cobrado
            try:
                from alpha_football.finanzas import registrar
                registrar(estado, 'premios', cobrado,       # v0.4.27.0: concepto del historial de transacciones
                          concepto=f"Premio de {CP.NOMBRE_COPA[t]}: {alcanzada}")
            except Exception as e_fin:
                logger.error(f"No se pudo registrar el premio de copa en finanzas: {e_fin}")
            logger.info(f"Premio de {CP.NOMBRE_COPA[t]} ({alcanzada}): ${cobrado:,}")
        if avanzo:
            try:   # v0.4.26.0: pasar de fase sube la moral (+8); ganar la copa, mucho más (+25)
                from alpha_football.vestuario import impulso_moral
                if 'Campeón' in avanzo:
                    impulso_moral(estado, mi, 25, 'titulo')
                else:
                    impulso_moral(estado, mi, 8, 'fase_copa')
            except Exception as e_mor:
                logger.error(f"No se pudo subir la moral por la copa: {e_mor}")
        try:   # v4.3.0: aviso de objetivo de copa cumplido en el momento
            from alpha_football.directiva import revisar_objetivo_copa_cumplido
            revisar_objetivo_copa_cumplido(estado)
            if alcanzada == 'Campeón':        # campeón de copa: si te negaron renovar, se disculpan
                from alpha_football.carrera_dt import revisar_renovacion_por_hito
                revisar_renovacion_por_hito(estado)
        except Exception as e_obj:
            logger.error(f"No se pudo revisar el objetivo de copa: {e_obj}")
        return cobrado
    except Exception as e:
        logger.error(f"Error al cobrar los premios de copa: {e}")
        return 0


def _migrar_claves_viejas(estado: dict) -> bool:
    """Borra el estado de la copa vieja. True si había una copa vieja en curso."""
    habia = any(estado.get(k) for k in _CLAVES_COPA_EN_CURSO)
    for k in CLAVES_VIEJAS:
        estado.pop(k, None)
    return habia


def sincronizar_copa_user(estado: dict) -> None:
    """
    v3.8.0: al entrar al hub (y cuando cambia la jornada): crea las copas de la temporada si
    faltan, juega las fechas vencidas de ambas (salvo el partido del user, que queda para JUGAR),
    actualiza las claves derivadas y cobra premios. Un save viejo con la copa vieja a mitad de
    temporada se regenera: las fechas ya pasadas se simulan, incluidas las del user.
    """
    try:
        if not estado.get('liga') or not estado.get('mi_equipo'):
            return
        temporada = int(estado.get('temporada', 1) or 1)
        existia = all((CP.copa(estado, t) or {}).get('temporada') == temporada for t in CP.N_FECHAS)
        vieja = _migrar_claves_viejas(estado)
        CP.avanzar(estado)
        if vieja and not existia:
            jornada = int(getattr(estado['liga'], 'jornada_actual', 1) or 1)
            rng = random.Random()
            for t in CP.N_FECHAS:
                try:
                    CP._avanzar_copa(estado, CP.copa(estado, t), rng, jornada, jugar_user=True)
                except Exception as e_mig:
                    logger.error(f"Error regenerando la {t} de un save viejo: {e_mig}")
            logger.info("Copa vieja migrada al motor v3.8.0 (fechas pasadas simuladas).")
        actualizar_claves(estado)
        cobrar_premios_copa(estado)
    except Exception as e:
        logger.error(f"Error en sincronizar_copa_user: {e}")


def simular_copa_fondo(estado: dict) -> None:
    """v3.8.0: hook de finalizar_jornada_liga: juega las fechas vencidas de las dos copas."""
    try:
        CP.avanzar(estado)
        actualizar_claves(estado)
        cobrar_premios_copa(estado)
    except Exception as e:
        logger.error(f"Error al simular las copas de fondo: {e}")


def avanzar_fase_bracket(estado: dict) -> None:
    """Compatibilidad (v0.8.x): el motor arma solo la fase siguiente; equivale a sincronizar."""
    simular_copa_fondo(estado)


def simular_copa_entera(estado: dict, tipos=None) -> None:
    """v3.8.0: termina las dos copas (fin de temporada o "simular resto" con el user fuera).
    v0.4.16.0: con `tipos`, solo esas."""
    try:
        CP.simular_todo(estado, tipos=tipos)
        actualizar_claves(estado)
        cobrar_premios_copa(estado)
    except Exception as e:
        logger.error(f"Error al simular las copas enteras: {e}")


def iniciar_copas_temporada(estado: dict, forzar: bool = False, tipos=None) -> None:
    """v3.8.0: sortea las dos copas de la temporada actual (alta de carrera / temporada nueva).
    v0.4.16.0: con `tipos`, solo esas."""
    try:
        for k in ('_copas_pool', '_copas_generados', '_hub_copa_sync', '_copa_premio_aviso'):
            estado.pop(k, None)
        CP.iniciar_temporada(estado, forzar=forzar, tipos=tipos)
        actualizar_claves(estado)
    except Exception as e:
        logger.error(f"Error al iniciar las copas de la temporada: {e}")


def etiqueta_partido(p: dict) -> str:
    """"Champions · Fase de liga F3" / "Libertadores · Octavos (vuelta)" / "Champions · Final"."""
    try:
        if p.get('tipo') == 'intercontinental':          # v0.4.26.0
            return f"{nombre_copa('intercontinental')} · Final"
        if p.get('tipo') == 'nacional':
            return f"{nombre_copa('nac_' + p.get('pais', ''))} · {p.get('fase', '')}"
        nombre = CP.NOMBRE_COPA.get(p.get('tipo'), 'Copa')
        fase = p.get('fase', '')
        if fase in ('Fase de liga', 'Fase de grupos'):
            return f"{nombre} · {fase} F{int(p.get('fecha', 0)) + 1}"
        if fase == 'Final':
            return f"{nombre} · Final"
        return f"{nombre} · {fase} ({'vuelta' if p.get('ida_de') else 'ida'})"
    except Exception:
        return "Copa"


def _pendiente(estado: dict) -> Optional[dict]:
    """v0.4.26.0: tu partido de copa que toca ahora: primero la final Intercontinental (si es hoy), si no
    el de tu copa continental."""
    try:
        from alpha_football import intercontinental as INT
        pend = INT.pendiente_user(estado)
        if pend:
            return pend
    except Exception as e:
        logger.error(f"Error leyendo la Intercontinental pendiente: {e}")
    return CP.partido_pendiente_user(estado)


def rival_copa_pendiente(estado: dict) -> tuple:
    """v3.8.0: (etiqueta de la fecha, rival) del partido de copa que toca ahora, o (None, None)."""
    try:
        pend = _pendiente(estado)
        if not pend:
            return None, None
        mi = _mi_nombre(estado)
        rival = pend['visitante'] if pend['local'] == mi else pend['local']
        return etiqueta_partido(pend), rival
    except Exception as e:
        logger.error(f"Error en rival_copa_pendiente: {e}")
        return None, None


def preparar_partido_copa(estado: dict) -> bool:
    """
    v3.8.0: deja `estado` listo para prepartido_screen con el partido de copa pendiente
    (partido_copa_dict = copia del partido del motor, con 'id' y 'tipo'). False si no hay.
    """
    try:
        pend = _pendiente(estado)
        if not pend:
            return False
        local = CP.equipo_por_nombre(estado, pend['local'])
        visitante = CP.equipo_por_nombre(estado, pend['visitante'])
        if local is None or visitante is None:
            logger.error(f"preparar_partido_copa: no se encontró un equipo ({pend['local']} vs {pend['visitante']}).")
            return False
        estado['match_mode'] = 'copa'
        estado['partido_actual'] = None
        estado['partido_local_obj'] = local
        estado['partido_visitante_obj'] = visitante
        estado.pop('sim_resultado', None)
        estado['partido_copa_dict'] = pend
        estado.pop('partido_copa_bracket_fase', None)
        return True
    except Exception as e:
        logger.error(f"Error en preparar_partido_copa: {e}")
        return False


def _ida_de(estado: dict, p: dict) -> Optional[dict]:
    c = CP.copa(estado, p.get('tipo')) if p.get('tipo') else None
    if not c or not p.get('ida_de'):
        return None
    return next((x for x in c['partidos'] if x.get('id') == p['ida_de']), None)


def necesita_penales(estado: dict, gl: int, gv: int) -> bool:
    """
    v3.8.0: ¿el partido de copa en juego (partido_copa_dict) se define por penales con este
    marcador? Final única empatada, o vuelta con el global empatado (sin gol de visitante).
    """
    try:
        p = estado.get('partido_copa_dict') or {}
        if p.get('fase') == 'Final' or p.get('unico'):       # partido único (copa nacional)
            return int(gl) == int(gv)
        ida = _ida_de(estado, p)
        if ida and ida.get('jugado'):
            a_es_local_ahora = p.get('local') == ida.get('local')
            goles_a = int(ida.get('gl', 0) or 0) + int(gl if a_es_local_ahora else gv)
            goles_b = int(ida.get('gv', 0) or 0) + int(gv if a_es_local_ahora else gl)
            return goles_a == goles_b
        return False
    except Exception as e:
        logger.error(f"Error en necesita_penales: {e}")
        return False


def _marcador_a_tupla(marcador) -> Optional[tuple]:
    """'5-4' / (5, 4) → (5, 4)."""
    try:
        if isinstance(marcador, (list, tuple)) and len(marcador) == 2:
            return int(marcador[0]), int(marcador[1])
        a, b = str(marcador).replace(' ', '').split('-')[:2]
        return int(a), int(b)
    except Exception:
        return None


def registrar_resultado_copa(estado: dict, gl: int, gv: int, penales_user=None) -> None:
    """
    v3.8.0: guarda en el motor el resultado del partido de copa del user (partido_copa_dict).
    `penales_user`: (goles del user, goles del rival) o "X-Y" desde el punto de vista del user.
    """
    try:
        p = estado.get('partido_copa_dict')
        if not p or not p.get('id'):
            logger.error("registrar_resultado_copa: no hay partido de copa en juego")
            return
        pen = None
        tupla = _marcador_a_tupla(penales_user) if penales_user is not None else None
        if tupla is not None:
            pu, pr = tupla
            pen = {'a': pu, 'b': pr} if p.get('local') == _mi_nombre(estado) else {'a': pr, 'b': pu}
        if p.get('tipo') == 'intercontinental':          # v0.4.26.0: la final de diciembre va por su módulo
            from alpha_football import intercontinental as INT
            INT.registrar_resultado(estado, int(gl), int(gv), pen)
            return
        CP.registrar_resultado_user(estado, p['id'], int(gl), int(gv), pen)
        actualizar_claves(estado)
        cobrar_premios_copa(estado)
    except Exception as e:
        logger.error(f"Error al registrar el resultado de copa: {e}")


def registrar_stats_copa(estado: dict, equipo_nombre: str, goles_contra: int, reporte: list) -> None:
    """v3.8.0: goles/asistencias/vallas del partido de copa del user → copa['stats'] del motor."""
    try:
        if not reporte or not isinstance(reporte, (list, tuple)):
            return
        t = (estado.get('partido_copa_dict') or {}).get('tipo') or CP.tipo_copa_user(estado)
        if t:
            CP.registrar_stats(estado, t, equipo_nombre, list(reporte), goles_contra)
    except Exception as e:
        logger.error(f"Error en registrar_stats_copa: {e}")


def desarrollo_copa(equipo, gf: int, gc: int, jugaron: Optional[list] = None,
                    stats_partido: Optional[dict] = None) -> list:
    """
    v3.8.0: desarrollo post-partido de un partido de copa sin tocar las estadísticas de LIGA
    (goles, asistencias, PJ y nota de copa van a copa['stats']; el Balón de Oro las suma aparte).
    """
    try:
        from alpha_football.desarrollo import desarrollar_plantilla_post_partido
        campos = CP._CAMPOS_LIGA
        previo = {id(j): tuple(getattr(j, k, 0) for k in campos) for j in getattr(equipo, 'jugadores', []) or []}
        from alpha_football import album
        with album.en_copa():
            reporte = desarrollar_plantilla_post_partido(equipo, gf, gc, jugaron, stats_partido=stats_partido)
        for j in getattr(equipo, 'jugadores', []) or []:
            if id(j) in previo:
                for k, v in zip(campos, previo[id(j)]):
                    setattr(j, k, v)
        return reporte or []
    except Exception as e:
        logger.error(f"Error en el desarrollo de copa de {getattr(equipo, 'nombre', '?')}: {e}")
        return []


def linea_copa_user(estado: dict) -> Optional[str]:
    """
    v3.8.0: texto corto del estado de la copa del user para Inicio (None si no la juega):
    "Copa · Champions · Octavos (ida) vs X (tras J12)" / "Copa: eliminado en Cuartos (Champions)" /
    "Copa: ¡CAMPEONES de la Champions!".
    """
    try:
        t = CP.tipo_copa_user(estado)
        if not t:
            return None
        nombre = CP.NOMBRE_COPA[t]
        linea = CP.linea_estado_user(estado)
        if linea.endswith("¡campeón!"):
            return f"Copa: ¡CAMPEONES de la {nombre}!"
        if " · subcampeón" in linea:
            return f"Copa: subcampeón de la {nombre}"
        if " · eliminado en " in linea:
            return f"Copa: eliminado en {linea.split(' · eliminado en ', 1)[1]} ({nombre})"
        c, mi = CP.copa(estado, t), _mi_nombre(estado)
        prox = next((p for p in sorted(c['partidos'], key=lambda x: x['fecha'])
                     if not p['jugado'] and mi in (p['local'], p['visitante'])), None)
        sufijo = ""
        if prox is not None and prox['fecha'] < len(c.get('fechas_jornada') or []):
            sufijo = f" (tras J{c['fechas_jornada'][prox['fecha']]})"
        return f"Copa · {linea}{sufijo}"
    except Exception as e:
        logger.error(f"Error en linea_copa_user: {e}")
        return None


# ════════════════════════════════════════════════════════════════════════════
# v3.8.0: dibujo (reutilizado por Inicio y por OTRAS LIGAS); las piezas están en torneo.py y cuadro_copa.py
# ════════════════════════════════════════════════════════════════════════════

def _partidos_etapa(c: dict, etiqueta: str) -> list:
    return [p for p in c.get('partidos', []) if p.get('fase') == etiqueta]


def tabla_fase_liga(c: dict) -> list:
    """Tabla de la fase de liga (Champions) con los partidos jugados hasta ahora."""
    return CP.tabla([x['nombre'] for x in c.get('clubes', [])], _partidos_etapa(c, 'Fase de liga'))


def tablas_grupos(c: dict) -> list:
    """Tablas de los 8 grupos (Libertadores)."""
    etapa = _partidos_etapa(c, 'Fase de grupos')
    return [CP.tabla(g, [p for p in etapa if p.get('grupo') == gi]) for gi, g in enumerate(c.get('grupos') or [])]


def grupo_de(c: dict, nombre: str) -> Optional[int]:
    for gi, g in enumerate(c.get('grupos') or []):
        if nombre in g:
            return gi
    return None


LEYENDA_CHAMPIONS = [('alta', "1º a 8º: directo a octavos"), ('media', "9º a 24º: al playoff"), ('', "25º en adelante: a casa")]
LEYENDA_GRUPOS = [('alta', "1º y 2º: a octavos"), ('', "3º y 4º: a casa")]
VISIBLES_COPA = 12                   # filas de la fase de liga en Inicio (la rueda muestra las demás)


def dibujar_tabla_liga(screen, rect, c: dict, user: str, compacto: bool = False, estado: Optional[dict] = None) -> None:
    """FASE DE LIGA: los 36 en dos columnas, con la banda de su zona al lado (directo a octavos, playoff o fuera).
    `compacto` (Inicio): 12 filas grandes alrededor de tu club, y el resto con la rueda."""
    try:
        r = pygame.Rect(rect)
        filas = T.filas_copa(estado, c, tabla_fase_liga(c), user, T.zona_champions)
        if compacto:
            ini = _primera_visible(estado, filas, user)
            alto = (r.height - 24 - 22) // VISIBLES_COPA
            y = T.tabla(screen, (r.x, r.y, r.width - 16, 0), filas[ini:ini + VISIBLES_COPA], T.COLS_COPA, alto, 24, True, (8, 24), 17)
            T.leyenda(screen, r.x + 2, (y + r.bottom) // 2 + 1, [('alta', "Directo a octavos"), ('media', "Playoff"), ('', "A casa")], r.width - 20)
            return
        col_w, banda = (r.width - 14) // 2, 24
        alto = (r.height - 24 - 26) // 18
        for k, tramos in enumerate(([("DIRECTO A OCTAVOS", 'alta', 8), ("AL PLAYOFF", 'media', 10)],
                                    [("AL PLAYOFF", 'media', 6), ("A CASA", 'fuera', 12)])):
            x = r.x + k * (col_w + 14)
            T.tabla(screen, (x + banda, r.y, col_w - banda, 0), filas[k * 18:(k + 1) * 18], T.COLS_COPA, alto, 24, True, (8, 24), 17)
            pygame.draw.rect(screen, M.TINTA, (x, r.y, banda, 24))
            y = r.y + 24
            for texto, zona, n in tramos:
                T.banda_vertical(screen, (x, y, banda, n * alto), texto, zona)
                y += n * alto
        T.leyenda(screen, r.x, r.bottom - 11, LEYENDA_CHAMPIONS, r.width)
    except Exception as e:
        logger.error(f"Error al dibujar la tabla de la fase de liga: {e}")


def _primera_visible(estado: Optional[dict], filas: list, user: str) -> int:
    """Primera fila del panel de Inicio: tu club en el medio hasta que la rueda la mueva."""
    maximo = max(0, len(filas) - VISIBLES_COPA)
    ini = (estado or {}).get('hub_copa_scroll')
    if not isinstance(ini, int):
        ini = next((f['n'] for f in filas if f['mio']), 1) - 1 - VISIBLES_COPA // 2
    return max(0, min(maximo, ini))


def dibujar_grupos(screen, rect, c: dict, user: str, compacto: bool = False, solo: Optional[int] = None,
                   estado: Optional[dict] = None) -> None:
    """GRUPOS: ocho tarjetas con su letra (o solo el grupo `solo`, en grande); pasan el 1º y el 2º."""
    try:
        r = pygame.Rect(rect)
        tablas = tablas_grupos(c)
        if solo is not None and 0 <= solo < len(tablas):
            _grupo_grande(screen, r, c, user, solo, tablas[solo], estado)
            return
        pie = 26
        w, h = (r.width - 3 * 12) // 4, (r.height - pie - 10) // 2
        for gi, tb in enumerate(tablas):
            caja = pygame.Rect(r.x + gi % 4 * (w + 12), r.y + gi // 4 * (h + 10), w, h)
            _tarjeta_grupo(screen, caja, c, user, gi, tb, estado)
        T.leyenda(screen, r.x, r.bottom - 11, LEYENDA_GRUPOS, r.width)
    except Exception as e:
        logger.error(f"Error al dibujar los grupos: {e}")


def _tarjeta_grupo(screen, caja, c, user, gi: int, tb: list, estado) -> None:
    filas = T.filas_copa(estado, c, tb, user, T.zona_grupo)
    pygame.draw.rect(screen, M.PAPEL, caja)
    cab = pygame.Rect(caja.x, caja.y, caja.width, 38)
    pygame.draw.rect(screen, M.TINTA, cab)
    M.tira(screen, (cab.x + 4, cab.y + 3, 52, 32), M.PAPEL, 10)
    T.t(screen, chr(65 + gi), (cab.x + 30, cab.centery + 2), 34, 'titulo', M.TINTA, 'center')
    T.t(screen, "Grupo", (cab.x + 66, cab.centery), 17, 'negrita', M.PAPEL, 'midleft')
    x_pj, x_dg, x_pts = caja.right - 92, caja.right - 58, caja.right - 22
    for titulo, x in (("PJ", x_pj), ("DG", x_dg), ("PTS", x_pts)):
        T.t(screen, titulo, (x, cab.centery), 15, 'negrita', M.PAPEL, 'center')
    alto = (caja.bottom - cab.bottom - 3) // 4
    for i, f in enumerate(filas):
        q = pygame.Rect(caja.x + 2, cab.bottom + i * alto, caja.width - 4, alto)
        mio = f['mio']
        if mio:
            pygame.draw.rect(screen, M.TINTA, q)
        color = M.PAPEL if mio else M.GRIS if i > 1 else M.TINTA
        T.puesto(screen, (q.x + 5, q.centery - 14, 28, 28), f['n'], f['zona'], mio)
        T.escudo(screen, f['equipo'], (q.x + 54, q.centery), 34)
        T.nombre_en_lineas(screen, f['nombre'], q.x + 77, q.centery, x_pj - 14 - q.x - 77, 17, color)
        T.t(screen, f['pj'], (x_pj, q.centery), 16, 'texto', color, 'center')
        T.t(screen, f"+{f['dif']}" if f['dif'] > 0 else f['dif'], (x_dg, q.centery), 16, 'texto', color, 'center')
        T.t(screen, f['pts'], (x_pts, q.centery + 1), 28, 'titulo', color, 'center')
        pygame.draw.line(screen, M.TINTA if i == 1 else M.PISTA, (q.x, q.bottom - 1), (q.right, q.bottom - 1), 3 if i == 1 else 1)
    pygame.draw.rect(screen, M.ROJO if any(f['mio'] for f in filas) else M.TINTA, caja, 3 if any(f['mio'] for f in filas) else 2)


def _grupo_grande(screen, r, c, user, gi: int, tb: list, estado) -> None:
    """Tu grupo en Inicio: la tabla grande y debajo sus próximos partidos (o los últimos)."""
    filas = T.filas_copa(estado, c, tb, user, T.zona_grupo)
    alto = min(46, (r.height - 24 - 122) // 4)
    y = T.tabla(screen, (r.x, r.y, r.width, 0), filas, T.COLS_COPA, alto, 24, True, (2,), 19)
    T.leyenda(screen, r.x + 2, y + 13, LEYENDA_GRUPOS, r.width - 8)
    ps = sorted((p for p in c['partidos'] if p.get('grupo') == gi), key=lambda p: p['fecha'])
    fechas = sorted({p['fecha'] for p in ps})
    prox = next((f for f in fechas if any(p['fecha'] == f and not p['jugado'] for p in ps)), fechas[-1] if fechas else 0)
    y += 28
    T.t(screen, f"Grupo {chr(65 + gi)}, fecha {prox + 1} de {len(fechas)}", (r.x + 2, y + 8), 17, 'negrita', M.TINTA, 'midleft')
    y += 20
    h = (r.bottom - y) // 2
    for i, p in enumerate(sorted((p for p in ps if p['fecha'] == prox), key=lambda p: user not in (p['local'], p['visitante']))):
        _marcador(screen, pygame.Rect(r.x, y + i * h, r.width, h - 3), c, p, user, estado, i)


def global_llave(c: dict, ll: dict) -> tuple:
    """
    (goles de A, goles de B, penales (A, B) o None, jugado algo) de una llave. A = ll['a'] (el mejor
    clasificado, que cierra de local). Los penales del motor van como {'a': local, 'b': visitante}
    del partido decisivo; acá se devuelven desde A y B.
    """
    por_id = {p['id']: p for p in c.get('partidos', [])}
    ga = gb = 0
    jugado = False
    pen = None
    for pid in (ll.get('ida'), ll.get('vuelta')):
        p = por_id.get(pid) if pid else None
        if not p or not p.get('jugado'):
            continue
        jugado = True
        if p['local'] == ll['a']:
            ga += int(p.get('gl', 0) or 0); gb += int(p.get('gv', 0) or 0)
        else:
            ga += int(p.get('gv', 0) or 0); gb += int(p.get('gl', 0) or 0)
        pp = p.get('penales')
        if isinstance(pp, dict):
            pen = (pp.get('a', 0), pp.get('b', 0)) if p['local'] == ll['a'] else (pp.get('b', 0), pp.get('a', 0))
    return ga, gb, pen, jugado


def dibujar_llaves(screen, rect, c: dict, user: str, compacto: bool = False, estado: Optional[dict] = None) -> None:
    """LLAVES: el cuadro de dos lados hacia la final, con el trofeo en el centro (ver cuadro_copa)."""
    try:
        from alpha_football.ui import cuadro_copa
        cuadro_copa.cuadro(screen, rect, c, user, estado, compacto)
    except Exception as e:
        logger.error(f"Error al dibujar las llaves: {e}", exc_info=True)


def etiqueta_fecha(c: dict, i: int) -> str:
    """"Fase de liga · fecha 3/8" / "Octavos · ida" / "Final"."""
    for etapa, fechas in CP.ETAPAS[c['tipo']]:
        if i in fechas:
            if etapa in ('Fase de liga', 'Fase de grupos'):
                return f"{etapa} · fecha {fechas.index(i) + 1}/{len(fechas)}"
            if etapa == 'Final':
                return "Final"
            return f"{etapa} · {'ida' if fechas.index(i) == 0 else 'vuelta'}"
    return f"Fecha {i + 1}"


def fecha_por_defecto(c: dict) -> int:
    """La primera fecha con partidos sin jugar (o la última armada)."""
    pend = [p['fecha'] for p in c.get('partidos', []) if not p.get('jugado')]
    if pend:
        return min(pend)
    jug = [p['fecha'] for p in c.get('partidos', [])]
    return max(jug) if jug else 0


def _marcador(screen, fila, c: dict, p: dict, user: str, estado, i: int = 0) -> None:
    """Un partido de copa como marcador; en la vuelta, con el global debajo."""
    jugado = bool(p.get('jugado'))
    pen = p.get('penales') if jugado and isinstance(p.get('penales'), dict) else None
    pen = (pen.get('a', 0), pen.get('b', 0)) if pen else None
    g = _global(c, p) if fila.height >= 60 else None              # desde el local de la vuelta
    nota = (f"{'global' if jugado else 'ida'} {g[0]}-{g[1]}" + (f", pen. {pen[0]}-{pen[1]}" if pen else "")) if g else ''
    T.marcador(screen, fila, (p['local'], T.club(estado, p['local'])), (p['visitante'], T.club(estado, p['visitante'])),
               (int(p.get('gl', 0) or 0), int(p.get('gv', 0) or 0)) if jugado else None, pen,
               bool(user) and user in (p['local'], p['visitante']), chr(65 + int(p['grupo'])) if p.get('grupo') is not None else '',
               nota, i)


def dibujar_partidos(screen, rect, c: dict, user: str, fecha: int, estado: Optional[dict] = None) -> None:
    """PARTIDOS de una fecha: marcadores con escudos, el tuyo primero. La final, a página completa."""
    try:
        r = pygame.Rect(rect)
        ps = [p for p in c.get('partidos', []) if p.get('fecha') == fecha]
        if not ps:
            M.vacio(screen, r, 'calendario', "Todavía no se sabe quién juega aquí.",
                    "Los cruces se arman cuando termina la fase anterior.")
            return
        if len(ps) == 1 and ps[0].get('fase') == 'Final' and estado:
            _cartel_final(screen, r, c, ps[0], estado)
            return
        ps.sort(key=lambda p: (user not in (p['local'], p['visitante']), p.get('grupo', 0) or 0, p['id']))
        if len(ps) == 2 and estado:                              # las semifinales: dos carteles
            for i, p in enumerate(ps):
                _cartel_semi(screen, pygame.Rect(r.x + i * (r.width + 14) // 2, r.y, (r.width - 14) // 2, r.height), c, p, estado)
            return
        cols = 1 if len(ps) <= 2 else 2
        por_col = -(-len(ps) // cols)
        w, h = (r.width - 14 * (cols - 1)) // cols, min(230, r.height // por_col)
        y0 = r.y + (r.height - h * por_col) // 2
        for i, p in enumerate(ps):
            _marcador(screen, pygame.Rect(r.x + i // por_col * (w + 14), y0 + i % por_col * h, w, h - 5), c, p, user, estado, i % por_col)
    except Exception as e:
        logger.error(f"Error al dibujar los partidos de la copa: {e}")


def _global(c: dict, p: dict) -> Optional[tuple]:
    """El global de la vuelta `p` visto desde su local (o el de la ida, si la vuelta no se jugó)."""
    ida = next((x for x in c['partidos'] if x['id'] == p['ida_de']), None) if p.get('ida_de') else None
    if not ida or not ida.get('jugado'):
        return None
    suma = p.get('jugado')
    return (int(ida.get('gv', 0) or 0) + (int(p.get('gl', 0) or 0) if suma else 0),
            int(ida.get('gl', 0) or 0) + (int(p.get('gv', 0) or 0) if suma else 0))


def _cartel_semi(screen, r, c: dict, p: dict, estado: dict) -> None:
    from alpha_football.ui import cuadro_copa
    jugado, pen, g = bool(p.get('jugado')), p.get('penales'), _global(c, p)
    ll = next((x for x in c['llaves'] if p['id'] in (x.get('ida'), x.get('vuelta'))), {})
    pie = (f"{'Global' if jugado else 'La ida quedó'} {g[0]}-{g[1]}" if g else "Falta la vuelta" if jugado else "Ida y vuelta: aquí empieza")
    cuadro_copa.cartel(screen, r, estado, c['tipo'], p['local'], p['visitante'], ("De local", "De visitante"),
                       (int(p.get('gl', 0) or 0), int(p.get('gv', 0) or 0)) if jugado else None,
                       (pen.get('a', 0), pen.get('b', 0)) if jugado and isinstance(pen, dict) else None,
                       ll.get('ganador') if p.get('ida_de') else None, '', pie, "", ("★ A la final", "Hasta aquí llegó"))


def _cartel_final(screen, r, c: dict, p: dict, estado: dict) -> None:
    """La final de esta copa como cartel: a quién dejó cada uno en el camino y lo que paga."""
    from alpha_football.ui import cuadro_copa

    def camino(n):
        ll = next((x for x in c['llaves'] if x['fase'] == 'Semifinal' and x.get('ganador') == n), None)
        return f"Dejó fuera a {ll['b'] if ll['a'] == n else ll['a']}" if ll else "Finalista"
    jugado, pen, tipo = bool(p.get('jugado')), p.get('penales'), c['tipo']
    cuadro_copa.cartel(screen, r, estado, tipo, p['local'], p['visitante'], (camino(p['local']), camino(p['visitante'])),
                       (int(p.get('gl', 0) or 0), int(p.get('gv', 0) or 0)) if jugado else None,
                       (pen.get('a', 0), pen.get('b', 0)) if jugado and isinstance(pen, dict) else None, c.get('campeon'),
                       "Partido único" if not jugado else "Se acabó", f"El campeón se lleva ${premio_fase(tipo, 'Campeón') // 1_000_000} M. "
                       "Si empatan, penales y a sufrir.", f"La final de la {nombre_copa(tipo)}")


def dibujar_estadisticas(screen, rect, c: dict, user: str, estado: Optional[dict] = None) -> None:
    """ESTADÍSTICAS: el podio de goleadores con su figura y el top 10 de goles, asistencias y vallas invictas."""
    try:
        r = pygame.Rect(rect)
        stats = list((c.get('stats') or {}).values())

        def top(clave):
            return sorted((s for s in stats if int(s.get(clave, 0) or 0) > 0 and (clave != 'vallas' or s.get('pos') == 'POR')),
                          key=lambda s: (-int(s.get(clave, 0) or 0), s.get('nombre', '')))[:10]
        gol = pygame.Rect(r.x, r.y, 596, r.height)
        w = (r.width - gol.width - 2 * 14) // 2
        _podio(screen, gol, top('goles'), user, estado)
        for k, (titulo, clave) in enumerate((("Asistencias", 'asist'), ("Vallas invictas", 'vallas'))):
            _lista_stats(screen, pygame.Rect(gol.right + 14 + k * (w + 14), r.y, w, r.height), titulo, top(clave), clave, user, estado)
    except Exception as e:
        logger.error(f"Error al dibujar las estadísticas de la copa: {e}")


def _fila_stat(screen, q, i: int, s: dict, clave: str, user: str, estado) -> None:
    mio = bool(user) and s.get('club') == user
    color, tenue = (M.PAPEL, M.GRIS_CLARO) if mio else (M.TINTA, M.GRIS)
    pygame.draw.rect(screen, M.TINTA if mio else (244, 244, 244) if i % 2 else M.PAPEL, q)
    T.t(screen, i + 1, (q.x + 17, q.centery + 1), 24, 'titulo', color, 'center')
    lado = min(q.height - 6, 34)
    T.escudo(screen, T.club(estado, s.get('club', '')), (q.x + 36 + lado // 2, q.centery), lado)
    x, ancho = q.x + 44 + lado, q.width - 44 - lado - 44
    if q.width > 500:                                    # fila ancha: el club al lado
        T.t(screen, s.get('nombre', '?'), (x, q.centery), 18, 'negrita', color, 'midleft', 250)
        T.t(screen, s.get('club', ''), (x + 262, q.centery), 16, 'texto', tenue, 'midleft', ancho - 262)
    else:
        T.t(screen, s.get('nombre', '?'), (x, q.centery - 9), 17, 'negrita', color, 'midleft', ancho)
        T.t(screen, s.get('club', ''), (x, q.centery + 10), 14, 'texto', tenue, 'midleft', ancho)
    T.t(screen, int(s.get(clave, 0) or 0), (q.right - 22, q.centery + 1), 30, 'titulo', color, 'center')


def _lista_stats(screen, r, titulo: str, top: list, clave: str, user: str, estado) -> None:
    y = M.titulo_bloque(screen, r, titulo, "", 38)
    if not top:
        M.vacio(screen, (r.x, y, r.width, r.bottom - y), 'balon', "Sin datos aún", "Se llena cuando ruede la pelota.")
    h = (r.bottom - y) // 10
    for i, s in enumerate(top):
        _fila_stat(screen, pygame.Rect(r.x, y + i * h, r.width, h), i, s, clave, user, estado)
    pygame.draw.rect(screen, M.TINTA, r, 2)


def _podio(screen, r, top: list, user: str, estado) -> None:
    y = M.titulo_bloque(screen, r, "Goleadores", "", 38)
    if not top:
        M.vacio(screen, (r.x, y, r.width, r.bottom - y), 'balon', "Nadie la ha metido todavía", "Se llena cuando ruede la pelota.")
        pygame.draw.rect(screen, M.TINTA, r, 2)
        return
    escena = pygame.Rect(r.x + 2, y, r.width - 4, 256)
    M.trama(screen, escena, None, 9, 1.4, (190, 190, 190))
    w = escena.width // 3
    for i, col, alto, base in ((1, 0, 140, 74), (2, 2, 132, 62), (0, 1, 156, 94)):          # 2º, 3º y, delante, el 1º
        if i >= len(top):
            continue
        s = top[i]
        eq = T.club(estado, s.get('club', ''))
        x = escena.x + col * w
        cx = x + w // 2
        cajon = pygame.Rect(x, escena.bottom - base, w, base)
        antes = screen.get_clip()
        screen.set_clip(escena)
        if not T.busto(screen, estado, T.buscar_jugador(eq, s.get('nombre', '')), eq, alto, (cx, cajon.y + 2)):
            T.escudo(screen, eq, (cx, cajon.y - alto // 2), alto // 2)
        screen.set_clip(antes)
        pygame.draw.rect(screen, M.TINTA if i == 0 else M.PAPEL, cajon)
        pygame.draw.rect(screen, M.TINTA, cajon, 2)
        color = M.PAPEL if i == 0 else M.TINTA
        goles = T.t(screen, int(s['goles']), (cajon.right - 10, cajon.y + 26), 46, 'titulo', color, 'midright')
        ancho = goles.x - cajon.x - 14
        T.nombre_en_lineas(screen, s.get('nombre', '?'), cajon.x + 10, cajon.y + 22, ancho, 19, color)
        T.t(screen, s.get('club', ''), (cajon.x + 10, cajon.y + 49), 14, 'texto', M.GRIS_CLARO if i == 0 else M.GRIS, 'midleft',
            w - 20)
        T.escudo(screen, eq, (x + 24, escena.y + 26), 38)
    y = escena.bottom
    h = (r.bottom - y) // 7
    for i, s in enumerate(top[3:], 3):
        _fila_stat(screen, pygame.Rect(r.x + 2, y + (i - 3) * h, r.width - 4, h), i, s, 'goles', user, estado)
    pygame.draw.rect(screen, M.TINTA, r, 2)


def dibujar_resumen_copa(screen, rect, c: dict, user: str, compacto: bool = True, estado: Optional[dict] = None) -> None:
    """Vista de una copa en OTRAS LIGAS: llaves si ya empezaron, si no tabla o grupos."""
    if c.get('llaves'):
        dibujar_llaves(screen, rect, c, user, compacto, estado)
    elif c.get('tipo') == 'champions':
        dibujar_tabla_liga(screen, rect, c, user, compacto, estado)
    else:
        dibujar_grupos(screen, rect, c, user, compacto, None, estado)


# ════════════════════════════════════════════════════════════════════════════
# v3.8.0: pantalla de copa
# ════════════════════════════════════════════════════════════════════════════

PESTANAS = ['liga_grupos', 'llaves', 'partidos', 'estadisticas']
R_SELECTOR_COPA = pygame.Rect(776, 14, 320, 36)      # clic = alterna CHAMPIONS / LIBERTADORES
R_BANDA = pygame.Rect(24, 60, 1232, 66)              # el trofeo, cómo va la copa y las pestañas
R_CONTENIDO = pygame.Rect(24, 134, 1232, 556)
R_VOLVER = pygame.Rect(M.R_VOLVER)
R_FECHA_ANT = pygame.Rect(24, 134, 48, 34)
R_FECHA_SIG = pygame.Rect(1208, 134, 48, 34)


def rect_pestana(clave: str) -> pygame.Rect:
    i = PESTANAS.index(clave) if clave in PESTANAS else 0
    return pygame.Rect(R_BANDA.right - 10 - (len(PESTANAS) - i) * 152, R_BANDA.y + 14, 146, 38)


def _titulo_pestana(clave: str, tipo: str) -> str:
    return {'liga_grupos': "FASE DE LIGA" if tipo == 'champions' else "GRUPOS", 'llaves': "LLAVES",
            'partidos': "PARTIDOS", 'estadisticas': "ESTADÍSTICAS"}.get(clave, clave.upper())


def _user_vivo(estado: dict) -> bool:
    """¿El user todavía tiene partidos por jugar en su copa?"""
    t = CP.tipo_copa_user(estado)
    if not t:
        return False
    linea = CP.linea_estado_user(estado)
    return not (linea.endswith("¡campeón!") or " · subcampeón" in linea or " · eliminado en " in linea)


def _dibujar_banda(screen, estado: dict, tipo: str, c: Optional[dict], user: str) -> None:
    """La banda de la copa: su trofeo, en qué va y cómo va tu club."""
    T.fondo_torneo(screen, R_BANDA, tipo)
    trofeos.trofeo(screen, tipo, (R_BANDA.x + 38, R_BANDA.centery), 60, 1)
    x, ancho = R_BANDA.x + 78, rect_pestana(PESTANAS[0]).x - R_BANDA.x - 96
    if not c:
        T.halo_texto(screen, "Sin sorteo", (x, R_BANDA.centery), 30, 'titulo', 'midleft', ancho)
        return
    T.halo_texto(screen, f"Campeón: {c['campeon']}" if c.get('campeon') else f"En juego: {c.get('fase_actual', '')}",
                 (x, R_BANDA.y + 22), 30, 'titulo', 'midleft', ancho)
    if CP.tipo_copa_user(estado) == tipo:
        T.halo_texto(screen, f"Tu club: {CP.linea_estado_user(estado).split(' · ', 1)[-1]}", (x, R_BANDA.y + 48), 17, 'negrita', 'midleft', ancho)
    elif user:
        T.halo_texto(screen, "Tu club no juega esta copa", (x, R_BANDA.y + 48), 17, 'negrita', 'midleft', ancho)


def render(screen, estado: dict) -> Optional[str]:
    """
    v3.8.0: pantalla de copa (solo consulta; el partido del user se juega desde JUGAR en Inicio).
    Retorna "volver" / "quit" o None.
    """
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        user = _mi_nombre(estado)
        clave_sync = (estado.get('temporada'), getattr(estado.get('liga'), 'jornada_actual', 1))
        if estado.get('_copa_sync_clave') != clave_sync:        # una vez por jornada, no por frame
            sincronizar_copa_user(estado)
            estado['_copa_sync_clave'] = clave_sync
        tipo = estado.get('copa_vista')
        if tipo not in CP.N_FECHAS:
            tipo = estado['copa_vista'] = copa_de_region(estado)
        pestana = estado.get('copa_pestana') if estado.get('copa_pestana') in PESTANAS else 'liga_grupos'
        c = CP.copa(estado, tipo)
        fechas_sel = estado.setdefault('copa_fecha_sel', {})
        n_fechas = CP.N_FECHAS[tipo]
        fecha = fechas_sel.get(tipo)
        if not isinstance(fecha, int) or not 0 <= fecha < n_fechas:
            fecha = fecha_por_defecto(c) if c else 0
        # --- Eventos ---
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    estado['hub_tab'] = 'oficina'   # v2.4.0: la copa se consulta desde OFICINA
                    return "volver"
                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    pestana = PESTANAS[event.key - pygame.K_1]
                elif event.key == pygame.K_TAB:
                    pestana = PESTANAS[(PESTANAS.index(pestana) + 1) % len(PESTANAS)]
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    if pestana == 'partidos':
                        fecha = max(0, min(n_fechas - 1, fecha + (-1 if event.key == pygame.K_LEFT else 1)))
                    else:
                        paso = -1 if event.key == pygame.K_LEFT else 1
                        pestana = PESTANAS[(PESTANAS.index(pestana) + paso) % len(PESTANAS)]
                elif event.key == pygame.K_c:
                    tipo = 'libertadores' if tipo == 'champions' else 'champions'
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos

        if click_pos:
            if R_VOLVER.collidepoint(click_pos):
                estado['hub_tab'] = 'oficina'
                return "volver"
            if R_SELECTOR_COPA.collidepoint(click_pos):
                tipo = 'libertadores' if tipo == 'champions' else 'champions'
            for clave in PESTANAS:
                if rect_pestana(clave).collidepoint(click_pos):
                    pestana = clave
            if pestana == 'partidos':
                if R_FECHA_ANT.collidepoint(click_pos):
                    fecha = max(0, fecha - 1)
                elif R_FECHA_SIG.collidepoint(click_pos):
                    fecha = min(n_fechas - 1, fecha + 1)
        if tipo != estado.get('copa_vista'):
            estado['copa_vista'] = tipo
            c = CP.copa(estado, tipo)
            n_fechas = CP.N_FECHAS[tipo]
            fecha = fechas_sel.get(tipo) if isinstance(fechas_sel.get(tipo), int) else (fecha_por_defecto(c) if c else 0)
        else:
            fechas_sel[tipo] = fecha
        estado['copa_pestana'] = pestana

        # --- Dibujo ---
        draw_gradient_bg(screen)
        nombre_largo = titulo_copa(tipo, "Champions League" if tipo == 'champions' else "Copa Libertadores")
        nombre_largo = M.caber(nombre_largo, 630, 34, 'titulo', 34)[0]      # los nombres se editan: que no tape el selector
        M.cabecera(screen, nombre_largo, mouse_pos, f"Temporada {estado.get('temporada', 1)}", estado.get('mi_equipo'),
                   R_VOLVER, R_SELECTOR_COPA.x - 12)
        _dibujar_banda(screen, estado, tipo, c, user)

        if c and pestana == 'partidos':      # la rueda pasa de fecha
            rueda.zona(pygame.Rect(0, R_FECHA_ANT.y, 1280, 696 - R_FECHA_ANT.y), fecha, 1, n_fechas,
                       lambda n, t=tipo: fechas_sel.__setitem__(t, n), paso=1)

        # selector CHAMPIONS / LIBERTADORES
        mitad = R_SELECTOR_COPA.width // 2
        for k, (t, etiqueta) in enumerate(((t, titulo_copa(t, t.upper())) for t in ('champions', 'libertadores'))):
            r = pygame.Rect(R_SELECTOR_COPA.x + k * mitad, R_SELECTOR_COPA.y, mitad, R_SELECTOR_COPA.height)
            encima = r.collidepoint(mouse_pos) and t != tipo
            M.boton(screen, r, "", encima, registrar=False)
            if t == tipo:
                pygame.draw.rect(screen, M.PAPEL, r)
                pygame.draw.rect(screen, M.ROJO, (r.x, r.bottom - 6, r.width, 6))
            M.texto(screen, etiqueta, r.center, 19, 'negrita', M.PAPEL if encima else M.TINTA, 'center', r.width - 10, 14)

        # pestañas
        for clave in PESTANAS:
            r = rect_pestana(clave)
            M.boton(screen, r, "", r.collidepoint(mouse_pos), registrar=False)
            encima = r.collidepoint(mouse_pos)
            if clave == pestana:                     # la elegida: papel con la raya roja, como el selector de copa
                pygame.draw.rect(screen, M.PAPEL, r)
                pygame.draw.rect(screen, M.ROJO, (r.x, r.bottom - 6, r.width, 6))
            elif not encima:
                pygame.draw.rect(screen, M.TINTA, r)
                pygame.draw.rect(screen, M.GRIS_CLARO, r, 2)
            M.texto(screen, f"{PESTANAS.index(clave) + 1} {_titulo_pestana(clave, tipo)}", (r.centerx, r.centery - (clave == pestana) * 2), 18,
                    'negrita', M.TINTA if clave == pestana else M.PAPEL, 'center', r.width - 12, 14)

        if not c:
            M.vacio(screen, R_CONTENIDO, 'copa', "Las bolillas siguen en la urna.", "La copa de esta temporada todavía no se sorteó.")
            return None
        cuerpo = R_CONTENIDO
        if pestana == 'partidos':
            fj = c.get('fechas_jornada') or []
            jornada = fj[fecha] if fecha < len(fj) else '?'
            for r, flecha, activo in ((R_FECHA_ANT, "◀", fecha > 0), (R_FECHA_SIG, "▶", fecha < n_fechas - 1)):
                M.boton(screen, r, flecha, activo and r.collidepoint(mouse_pos), activo, registrar=False)
            M.texto(screen, etiqueta_fecha(c, fecha), (640, R_FECHA_ANT.centery + 1), 30, 'titulo', ancla='center', ancho=560)
            M.texto(screen, f"Fecha {fecha + 1} de {n_fechas}", (R_FECHA_ANT.right + 14, R_FECHA_ANT.centery), 17, 'negrita', ancla='midleft')
            tuyo = any(p['fecha'] == fecha and not p.get('jugado') and user in (p['local'], p['visitante']) for p in c['partidos'])
            nota = "El tuyo se juega desde JUGAR" if tuyo else f"Tras la jornada {jornada} de liga"
            M.texto(screen, nota, (R_FECHA_SIG.x - 14, R_FECHA_SIG.centery), 17, 'texto', M.GRIS, 'midright', 300)
            cuerpo = pygame.Rect(cuerpo.x, R_FECHA_ANT.bottom + 8, cuerpo.width, cuerpo.bottom - R_FECHA_ANT.bottom - 8)
        dibujar = {'liga_grupos': dibujar_tabla_liga if tipo == 'champions' else dibujar_grupos, 'llaves': dibujar_llaves,
                   'estadisticas': dibujar_estadisticas}.get(pestana)
        T.lienzo(screen, ('copa', pestana, fecha if pestana == 'partidos' else 0, user, T.version_copa(c)), cuerpo,
                 lambda s, r: dibujar(s, r, c, user, estado=estado) if dibujar else dibujar_partidos(s, r, c, user, fecha, estado))
        return None
    except Exception as general_error:
        logger.error(f"Error general en copa_screen: {general_error}", exc_info=True)
        try:
            screen.fill(COLORS['caja'])
            emerg_rect = pygame.Rect(490, 330, 300, 60)
            pygame.draw.rect(screen, COLORS['rojo'], emerg_rect)
            txt = pygame.font.Font(None, 24).render("ERROR EN COPA. CLIC PARA VOLVER", True, (0, 0, 0))
            screen.blit(txt, txt.get_rect(center=emerg_rect.center))
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and emerg_rect.collidepoint(event.pos):
                    return "volver"
        except Exception:
            return "volver"
    return None
