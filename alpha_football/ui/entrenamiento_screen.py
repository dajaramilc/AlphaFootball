# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pestaña ENTRENAMIENTO de la plantilla
Mundo de Dirección (cancha verde): a la izquierda manda qué se entrena hoy, las tres semanas listas,
los 7 días en barras de carga (suave → fuerte → descanso), qué le hace al plantel y quién mejora o
está fundido (con caras que abren su ficha). A la derecha, enfoque por línea y cursos especiales.
`plantilla_screen` llama a `manejar` y `dibujar`.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import desarrollo as DES, entrenamiento as E, posiciones as PS
from alpha_football.cantera_vida import pot_texto
from alpha_football.energia import UMBRAL_AMARILLO, UMBRAL_ROJO, texto_lesion
from alpha_football.ui import direccion_comun as DC, manga as M, mercado_comun as MC, navegacion
from alpha_football.ui.ficha_jugador import EFECTO_RASGO, chip_puesto

logger = logging.getLogger(__name__)

SIGUIENTE = {'suave': 'fuerte', 'fuerte': 'descanso', 'descanso': 'suave'}
NOMBRE_LINEA = {'POR': "Porteros", 'DEF': "Defensas", 'MED': "Medios", 'DEL': "Delanteros"}
FRASE = {'tranquila': "Spa, siesta y jueguito.", 'equilibrada': "Sudan, pero sin drama.",
         'a_muerte': "El médico pidió vacaciones."}
SEMANAS_AL_MES = 4.3
NIVELES = 5

R_SEMANA = pygame.Rect(20, 104, 800, 590)
R_ENFOQUE = pygame.Rect(832, 104, 428, 240)
R_CURSOS = pygame.Rect(832, 356, 428, 338)
R_BALANCE = pygame.Rect(R_SEMANA.x, 486, R_SEMANA.width, 208)
R_VENTANA = pygame.Rect(80, 50, 1120, 630)
FILAS_CURSO = 11
AVISO_MS = 3500


def rect_semana(i: int) -> pygame.Rect:
    """Tarjeta i de las tres semanas listas."""
    return pygame.Rect(R_SEMANA.x + 14 + i * 260, 174, 252, 140)


def rect_dia(i: int) -> pygame.Rect:
    """Día i (0 = hoy) de la semana."""
    return pygame.Rect(R_SEMANA.x + 14 + i * 111, 344, 106, 132)


def rects_linea(i: int) -> dict:
    """◀, nombre y ▶ del enfoque de la línea i."""
    y = R_ENFOQUE.y + 52 + i * 36
    return {'menos': pygame.Rect(R_ENFOQUE.x + 122, y, 34, 32), 'caja': pygame.Rect(R_ENFOQUE.x + 156, y, 224, 32),
            'mas': pygame.Rect(R_ENFOQUE.x + 380, y, 34, 32)}


def rects_curso(i: int) -> dict:
    """Cupo i de los cursos especiales y su botón."""
    r = pygame.Rect(R_CURSOS.x + 14, R_CURSOS.y + 52 + i * 93, R_CURSOS.width - 28, 86)
    return {'caja': r, 'boton': pygame.Rect(r.right - 108, r.y + 8, 98, 30),
            'elegir': pygame.Rect(r.right - 168, r.y + 23, 158, 40)}


# ════════════════════════════════════════════════════════════ lo que se gana y se arriesga
def balance(estado: dict, plan: list) -> dict:
    """Lo que hace una semana con esos días (los de partido ya quitados), con los números del motor:
    {'jovenes', 'resto': media al mes (None si no hay), 'energia': por semana, 'lesion': % de que alguien caiga}."""
    from alpha_football.energia import factor_lesion
    js = E._jugadores(estado)
    fuertes, n = plan.count('fuerte'), len(plan)
    crece = {'jovenes': [], 'resto': []}
    for j in js:
        joven = j.edad <= E.EDAD_JUVENIL
        x = sum(E.PROGRESO_DIA[d] for d in plan) * DES._factor_progreso_edad(j.edad)
        if joven:
            x += E.PLUS_JUVENIL * sum(d != 'descanso' for d in plan)
        crece['jovenes' if joven else 'resto'].append(x * SEMANAS_AL_MES)
    mult = E.MULT_SOBRECARGA if n and fuertes / n >= E.FO.RITMO_FUERTE else 1.0
    sanos = 1.0
    for j in js:
        sanos *= (1 - min(1.0, E.PROB_LESION_FUERTE * mult * factor_lesion(j.energia))) ** fuertes
    media = {k: sum(v) / len(v) if v else None for k, v in crece.items()}
    return {**media, 'energia': sum(E.ENERGIA_DIA[d] for d in plan), 'lesion': (1 - sanos) * 100}


def medidores(plan: list, b: dict) -> list:
    """[(nombre, cuadritos 0..5, ¿es malo?)] de una semana."""
    def tope(x):
        return max(0, min(NIVELES, x))
    crece = tope(round(2 + sum(E.PROGRESO_DIA[d] for d in plan) / 0.024))
    lesion = 0 if b['lesion'] <= 0 else tope(1 + int(b['lesion'] // 4))
    return [("Crecen", max(1, crece), False), ("Se cansan", tope(round(2 - b['energia'] / 8)), True),
            ("Se rompen", lesion, True)]


def _quien_mejora_y_fundidos(estado: dict) -> tuple:
    """Devuelve ([top 2 que más aprovechan entrenar], [top 2 más fundidos o lesionados])."""
    js = E._jugadores(estado)
    if not js:
        return [], []
    # Mejoran más: sanos con margen de potencial y buena edad/forma
    activos = [j for j in js if getattr(j, 'lesion_dias', 0) <= 0]
    mejoran = sorted(activos,
                     key=lambda j: (-max(0, (getattr(j, 'potencial', 0) or j.overall) - j.overall),
                                    j.edad, -j.overall, j.id))[:2]
    # Fundidos: lesionados primero, luego los de menor energía (por debajo de 82)
    cansados = sorted([j for j in js if getattr(j, 'lesion_dias', 0) > 0 or float(getattr(j, 'energia', 100) or 100) < 82],
                      key=lambda j: (0 if getattr(j, 'lesion_dias', 0) > 0 else 1,
                                     float(getattr(j, 'energia', 100) or 100), -j.overall, j.id))[:2]
    return mejoran, cansados


_cache: dict = {}


def _vista(estado: dict) -> dict:
    """Lo que cuesta calcular (calendario y balances), guardado mientras no cambie la semana ni el plantel."""
    plan = tuple(E.datos(estado)['semana'])
    js = E._jugadores(estado)
    clave = (id(estado), E._hoy(estado), plan, tuple(E.datos(estado)['cuida']), len(js), sum(int(j.energia) for j in js),
             getattr(estado.get('liga'), 'jornada_actual', 0), pygame.time.get_ticks() // 2000)
    if _cache.get('clave') != clave:
        dias = E.semana(estado)
        libres = [d['dia'] for d in dias if not d['partido']]
        listas = {}
        for k, (_n, s) in E.SEMANAS.items():
            efectivo = [s[d] for d in libres]
            listas[k] = medidores(efectivo, balance(estado, efectivo))
        mejoran, fundidos = _quien_mejora_y_fundidos(estado)
        _cache.update(clave=clave, dias=dias, listas=listas,
                      balance=balance(estado, [d['intensidad'] for d in dias if not d['partido']]),
                      mejoran=mejoran, fundidos=fundidos)
    return _cache


# ════════════════════════════════════════════════════════════ eventos
def _avisar(estado: dict, texto: str, malo: bool = False) -> None:
    estado['entreno_msg'] = (texto, pygame.time.get_ticks() + AVISO_MS, malo)


def ventana_abierta(estado: dict) -> bool:
    return isinstance(estado.get('entreno_curso'), dict)


def abrir_curso(estado: dict, j=None) -> None:
    """Abre la ventana del curso especial, con `j` ya elegido si se da."""
    estado['entreno_curso'] = {'jugador': j, 'objetivo': None, 'scroll': 0, 'ver': True}


def manejar(estado: dict, teclas: list, click, rueda: int = 0) -> Optional[str]:
    """Atiende la pestaña. Devuelve 'salir' con Esc."""
    if ventana_abierta(estado):
        _manejar_ventana(estado, teclas, click, rueda)
        return None
    claves = list(E.SEMANAS)
    for k in teclas:
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return 'salir'
        if k in (pygame.K_1, pygame.K_2, pygame.K_3):
            _poner_semana(estado, claves[k - pygame.K_1])
        elif k == pygame.K_s:
            actual = E.semana_actual(estado)
            _poner_semana(estado, claves[(claves.index(actual) + 1) % 3 if actual else 1])
        elif k == pygame.K_c:
            abrir_curso(estado)
    if not click:
        return None
    for i, clave in enumerate(claves):
        if rect_semana(i).collidepoint(click):
            _poner_semana(estado, clave)
            return None
    for i, d in enumerate(E.semana(estado)):
        if rect_dia(i).collidepoint(click):
            if not E.cambiar_dia(estado, d['dia'], SIGUIENTE[d['intensidad']]):
                _avisar(estado, "Ese día hay partido: ya van a correr bastante.", True)
            return None
    for i, linea in enumerate(E.LINEAS):
        rs = rects_linea(i)
        paso = -1 if rs['menos'].collidepoint(click) else 1 if rs['mas'].collidepoint(click) or rs['caja'].collidepoint(click) else 0
        if paso:
            enfoques = list(E.ENFOQUES)
            actual = E.datos(estado)['lineas'][linea]
            E.fijar_linea(estado, linea, enfoques[(enfoques.index(actual) + paso) % len(enfoques)])
            return None
    # Clic en una ficha de "En subida" o "Fundidos" abre su ficha completa
    for r_jug, jug, det in estado.get('_entreno_clics_jug') or []:
        if r_jug.collidepoint(click) and jug is not None:
            estado['plantilla_ficha_ext'] = (jug, estado.get('mi_equipo'), det)
            return None
    cursos = E.especiales(estado)
    seguro = estado.pop('entreno_quitar', None)
    for i in range(E.MAX_ESPECIALES):
        rs = rects_curso(i)
        if i < len(cursos):
            j = cursos[i]['jugador']
            if rs['boton'].collidepoint(click):
                if seguro == j.id:
                    E.quitar_especial(estado, j)
                    _avisar(estado, f"{j.nombre_completo} dejó los estudios.")
                else:
                    estado['entreno_quitar'] = j.id
                return None
            if rs['caja'].collidepoint(click):
                estado['plantilla_ficha_ext'] = (j, estado.get('mi_equipo'), f"Curso: aprende {cursos[i]['texto']}")
                return None
        elif rs['elegir'].collidepoint(click):
            abrir_curso(estado)
            return None
    return None


def _poner_semana(estado: dict, clave: str) -> None:
    E.aplicar_semana(estado, clave)


def _candidatos(estado: dict) -> list:
    """Los jugadores para elegir: primero los jóvenes con más techo por delante."""
    return sorted(E._jugadores(estado), key=lambda j: (-max(0, (getattr(j, 'potencial', 0) or 0) - j.overall), j.edad, j.id))


# ventana del curso
_X_OBJ = R_VENTANA.x + 482
_W_OBJ = R_VENTANA.right - 18 - _X_OBJ


def rect_fila_curso(i: int) -> pygame.Rect:
    return pygame.Rect(R_VENTANA.x + 18, R_VENTANA.y + 108, 430, 44).move(0, i * 44)


def rects_objetivos() -> dict:
    """{(tipo, objetivo): rect} de todo lo que se puede enseñar."""
    out = {}
    w = (_W_OBJ - 4 * 8) // 5
    for i, a in enumerate(DES.ATRIBUTOS_BASE):
        out[('atributo', a)] = pygame.Rect(_X_OBJ + i * (w + 8), R_VENTANA.y + 136, w, 52)
    w = (_W_OBJ - 6 * 8) // 7
    for i, p in enumerate(p for p in PS.PUESTOS if p != 'POR'):
        out[('puesto', p)] = pygame.Rect(_X_OBJ + i % 7 * (w + 8), R_VENTANA.y + 230 + i // 7 * 48, w, 40)
    w = (_W_OBJ - 3 * 8) // 4
    for i, r in enumerate(E.RASGOS):
        out[('rasgo', r)] = pygame.Rect(_X_OBJ + i * (w + 8), R_VENTANA.y + 360, w, 40)
    return out


def rects_ventana() -> dict:
    y = R_VENTANA.bottom - 66
    return {'confirmar': pygame.Rect(_X_OBJ, y, 370, 48), 'cancelar': pygame.Rect(_X_OBJ + 382, y, _W_OBJ - 382, 48)}


def _elegido(estado: dict):
    """El jugador elegido en la ventana, si sigue en la plantilla."""
    j = estado['entreno_curso'].get('jugador')
    return j if any(x is j for x in E._jugadores(estado)) else None


def _manejar_ventana(estado: dict, teclas: list, click, rueda: int) -> None:
    v = estado['entreno_curso']
    js = _candidatos(estado)
    j = _elegido(estado)
    sel = next((i for i, x in enumerate(js) if x is j), -1)
    v['scroll'] += rueda
    for k in teclas:
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            estado.pop('entreno_curso')
            return
        if k in (pygame.K_UP, pygame.K_DOWN) and js:
            sel = max(0, min(len(js) - 1, sel + (1 if k == pygame.K_DOWN else -1)))
            _elegir(v, js[sel])
    if click:
        rs = rects_ventana()
        if rs['cancelar'].collidepoint(click) or not R_VENTANA.collidepoint(click):
            estado.pop('entreno_curso')
            return
        if rs['confirmar'].collidepoint(click):
            _confirmar(estado)
            return
        for i in range(FILAS_CURSO):
            if v['scroll'] + i < len(js) and rect_fila_curso(i).collidepoint(click):
                _elegir(v, js[v['scroll'] + i])
                break
        else:
            j = _elegido(estado)
            objetivo = next((o for o, r in rects_objetivos().items() if r.collidepoint(click)), None)
            if j is not None and objetivo in E.opciones_especial(j):
                v['objetivo'] = objetivo


def _elegir(v: dict, j) -> None:
    if v.get('jugador') is not j:
        v.update(jugador=j, objetivo=None)
    v['ver'] = True


def _motivo(estado: dict) -> str:
    """Lo que falta para confirmar ('' si ya se puede)."""
    j = _elegido(estado)
    if j is None:
        return "Primero elige al alumno."
    if not estado['entreno_curso'].get('objetivo'):
        return "Ahora elige qué le enseñamos."
    cursos = E.especiales(estado)
    if len(cursos) >= E.MAX_ESPECIALES and not any(c['jugador'] is j for c in cursos):
        return f"Solo hay profes para {E.MAX_ESPECIALES} a la vez: quita un curso antes."
    return ""


def _confirmar(estado: dict) -> None:
    if _motivo(estado):
        return
    v = estado['entreno_curso']
    ok, texto = E.pedir_especial(estado, _elegido(estado), *v['objetivo'])
    _avisar(estado, texto, not ok)
    if ok:
        estado.pop('entreno_curso')


# ════════════════════════════════════════════════════════════ dibujo
def _cuadritos(screen, x: int, y: int, lleno: int, malo: bool, sobre_tinta: bool, w: int = 21, alto: int = 11) -> None:
    """Medidor de cinco cuadritos: verde para crecer, ámbar/rojo cuando aprieta demasiado."""
    if not malo:
        fuerte = DC.ACENTO if sobre_tinta else DC.CESPED
    elif lleno >= 4:
        fuerte = M.ROJO_CLARO if sobre_tinta else M.ROJO
    else:
        fuerte = DC.NOTA if sobre_tinta else DC.AMBAR
    for k in range(NIVELES):
        r = pygame.Rect(x + k * (w + 4), y - alto // 2, w, alto)
        if k < lleno:
            pygame.draw.rect(screen, fuerte, r)
        else:
            pygame.draw.rect(screen, (72, 92, 80) if sobre_tinta else DC.LINEA_SUAVE, r, 1)


def _dibujar_cabecera_hoy(screen, estado, vista: dict) -> None:
    """Banda superior negra dentro de la hoja de Entrenamiento: qué se entrena hoy y la semana en barras."""
    cab = pygame.Rect(R_SEMANA.x, R_SEMANA.y, R_SEMANA.width, 60)
    pygame.draw.rect(screen, M.TINTA, cab)
    pygame.draw.rect(screen, DC.ACENTO, (cab.x, cab.bottom - 3, cab.width, 3))
    hoy = vista['dias'][0] if vista['dias'] else {'partido': False, 'intensidad': 'suave'}
    if hoy['partido']:
        que_hoy, col_hoy = "HOY: DÍA DE PARTIDO", M.ROJO
    else:
        int_h = hoy['intensidad']
        que_hoy = f"HOY: {E.NOMBRE_INTENSIDAD[int_h].upper()}"
        col_hoy = DC.ACENTO if int_h == 'fuerte' else (DC.CESPED if int_h == 'suave' else (88, 98, 92))
    r_hoy = pygame.Rect(cab.x + 14, cab.y + 12, 232, 34)
    pygame.draw.rect(screen, col_hoy, r_hoy)
    M.texto(screen, que_hoy, (r_hoy.centerx, r_hoy.centery + 1), 22, 'titulo',
            M.TINTA if col_hoy == DC.ACENTO else M.PAPEL, 'center', r_hoy.width - 12, 16)

    actual = E.semana_actual(estado)
    plan_txt = f"Plan: {E.SEMANAS[actual][0]}" if actual else "Semana hecha a mano"
    M.texto(screen, plan_txt, (r_hoy.right + 16, cab.y + 21), 20, 'titulo', M.PAPEL, 'midleft', 260)
    M.texto(screen, "1, 2 o 3 cambian el ritmo · clic en un día lo ajusta",
            (r_hoy.right + 16, cab.y + 42), 14, 'texto', DC.TIZA, 'midleft', 360, DC.minimo(14))

    # Mini gráfica de las 7 barras semanales (eco directo de la tarjeta de la portada de Dirección)
    base_x, base_y = cab.right - 160, cab.bottom - 10
    for i, dia in enumerate(E.datos(estado)['semana']):
        alto = {'fuerte': 38, 'suave': 22}.get(dia, 6)
        col_b = {'fuerte': DC.ACENTO, 'suave': DC.CESPED}.get(dia, (76, 86, 80))
        pygame.draw.rect(screen, col_b, (base_x + i * 21, base_y - alto, 15, alto))


def _dibujar_semanas(screen, estado, mouse_pos) -> None:
    listas, actual = _vista(estado)['listas'], E.semana_actual(estado)
    for i, (clave, (nombre, _s)) in enumerate(E.SEMANAS.items()):
        r = rect_semana(i)
        puesta, encima = clave == actual, r.collidepoint(mouse_pos)
        navegacion.registrar(r, f'SEMANA {nombre}', principal=puesta or (not actual and i == 1))
        pygame.draw.rect(screen, M.TINTA if puesta else DC.HOJA_SUAVE if encima else M.PAPEL, r)
        pygame.draw.rect(screen, DC.ACENTO if puesta else M.TINTA, r, 3 if puesta else 2)
        if puesta:
            pygame.draw.rect(screen, DC.ACENTO, (r.x, r.y, r.width, 4))
        color = M.PAPEL if puesta else M.TINTA
        M.texto(screen, nombre, (r.x + 12, r.y + 22), 26, 'titulo', color, 'midleft', 152)
        M.texto(screen, "✓ Puesta" if puesta else f"Tecla {i + 1}", (r.right - 12, r.y + 21), 14,
                'negrita', DC.ACENTO if puesta else DC.VERDE_TINTA, 'midright')
        M.texto(screen, FRASE[clave], (r.x + 12, r.y + 46), 14, 'texto', DC.TIZA if puesta else DC.VERDE_TINTA,
                'midleft', r.width - 24, DC.minimo(14))
        for k, (t, lleno, malo) in enumerate(listas[clave]):
            y = r.y + 72 + k * 25
            M.texto(screen, t, (r.x + 12, y), 15, 'negrita', color, 'midleft', 92, DC.minimo(14))
            _cuadritos(screen, r.x + 106, y, lleno, malo, puesta)


def _dibujar_dias(screen, estado, mouse_pos) -> None:
    for i, d in enumerate(_vista(estado)['dias']):
        r = rect_dia(i)
        intensidad, partido = d['intensidad'], d['partido']
        encima = r.collidepoint(mouse_pos) and not partido
        fuerte = intensidad == 'fuerte' and not partido
        suave = intensidad == 'suave' and not partido
        nombre = "Partido" if partido else E.NOMBRE_INTENSIDAD[intensidad]
        if not partido:
            navegacion.registrar(r, f"{d['nombre']} {nombre}")
        fondo_d = M.TINTA if fuerte else (DC.HOJA_SUAVE if (encima or suave) else M.PAPEL)
        pygame.draw.rect(screen, fondo_d, r)
        if partido:
            pygame.draw.rect(screen, DC.VERDE_OSC, r)
        color = M.PAPEL if (fuerte or partido) else M.TINTA
        pygame.draw.rect(screen, DC.ACENTO if (i == 0 or encima) else M.TINTA, r, 3 if (i == 0 or encima or fuerte) else 1)

        M.texto(screen, "Hoy" if i == 0 else d['nombre'].capitalize(), (r.x + 8, r.y + 18), 22, 'titulo',
                DC.ACENTO if (i == 0 and (fuerte or partido)) else color, 'midleft', 62)
        M.texto(screen, d['fecha'].day, (r.right - 8, r.y + 18), 16, 'negrita', DC.TIZA if (fuerte or partido) else DC.VERDE_TINTA, 'midright')

        if partido:
            caja = pygame.Rect(r.x + 8, r.centery - 6, r.width - 16, 30)
            pygame.draw.rect(screen, M.ROJO, caja)
            M.texto(screen, "PARTIDO", caja.center, 16, 'titulo', M.PAPEL, 'center')
            M.texto(screen, "Sin sesión", (r.centerx, r.bottom - 18), 14, 'texto', DC.TIZA, 'center')
            continue

        # Barra vertical de carga del día (igual que la portada de Dirección)
        pista = pygame.Rect(r.x + 20, r.y + 38, r.width - 40, 58)
        pygame.draw.rect(screen, (36, 48, 42) if fuerte else (222, 234, 226), pista)
        alto_b = 54 if fuerte else (32 if suave else 10)
        col_b = DC.ACENTO if fuerte else (DC.CESPED if suave else M.GRIS)
        pygame.draw.rect(screen, col_b, (pista.x + 4, pista.bottom - alto_b, pista.width - 8, alto_b))
        M.texto(screen, nombre, (r.centerx, r.bottom - 18), 16, 'negrita', color, 'center', r.width - 8, DC.minimo(14))


def _signo(x: float, decimales: int = 1) -> str:
    t = f"{x:+.{decimales}f}"
    return "0" if float(t) == 0 else t


def _dibujar_mini_jugador(screen, estado: dict, rect: pygame.Rect, j, sub_txt: str,
                          val_txt: str, col_val: tuple, mouse_pos) -> None:
    """Tarjeta compacta con cara clicable en el bloque de quién mejora / quién está fundido."""
    mi = estado.get('mi_equipo')
    encima = rect.collidepoint(mouse_pos)
    pygame.draw.rect(screen, M.PAPEL if not encima else (226, 244, 232), rect)
    pygame.draw.rect(screen, DC.CESPED if encima else DC.LINEA_SUAVE, rect, 2 if encima else 1)
    r_cara = pygame.Rect(rect.x + 4, rect.y + 4, 38, rect.height - 8)
    MC.cara(screen, r_cara, estado, j, mi, zoom=1.24)
    pygame.draw.rect(screen, M.TINTA, r_cara, 1)
    x = r_cara.right + 7
    MC.nombre(screen, j.nombre_corto, (x, rect.y + 15), 15, 'negrita', M.TINTA, 'midleft', rect.right - x - 56, DC.minimo(14))
    M.texto(screen, sub_txt, (x, rect.y + 34), 14, 'texto', DC.VERDE_TINTA, 'midleft', rect.right - x - 56, DC.minimo(14))
    M.texto(screen, val_txt, (rect.right - 7, rect.centery + 1), 22, 'titulo', col_val, 'midright', 52, 15)


def _dibujar_balance(screen, estado, mouse_pos) -> None:
    vista = _vista(estado)
    b = vista['balance']
    r = R_BALANCE
    pygame.draw.rect(screen, DC.HOJA_SUAVE, r)
    pygame.draw.line(screen, M.TINTA, (r.x, r.y), (r.right - 1, r.y), 2)
    aviso = E.aviso_vispera(estado) or E.aviso_sobrecarga(estado)

    # ── Franja superior: 3 cifras grandes de impacto semanal ──
    jovenes = b['jovenes'] if b['jovenes'] is not None else b['resto'] or 0.0
    quien = f"media/mes (≤{E.EDAD_JUVENIL}a)" if b['jovenes'] is not None else "media al mes"
    cansan = "energía/sem: frescos" if b['energia'] > 0 else ("energía/sem: fundidos" if b['energia'] < 0 else "energía/sem: neutra")
    bloques = (
        (_signo(jovenes), quien, jovenes < 0, DC.CESPED),
        (_signo(b['energia'], 0), cansan, b['energia'] <= -12, DC.CESPED if b['energia'] >= 0 else DC.AMBAR),
        (f"{b['lesion']:.0f} %", "riesgo de lesión/sem", b['lesion'] >= 8, DC.VERDE_TINTA),
    )
    w = (r.width - 28) // 3
    for i, (numero, t, malo, col_ok) in enumerate(bloques):
        x = r.x + 14 + i * w
        if i:
            pygame.draw.line(screen, DC.LINEA_SUAVE, (x - 8, r.y + 10), (x - 8, r.y + 66), 1)
        d_n = M.texto(screen, numero, (x, r.y + 36), 44, 'titulo', M.ROJO if malo else col_ok, 'midleft', 108, 26)
        ls, px_l = M.lineas_que_caben(t, w - (d_n.right - x) - 18, 15, 'negrita', 2, DC.minimo(14))
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (d_n.right + 10, r.y + 26 + k * 19), px_l, 'negrita', M.TINTA, 'midleft')

    # ── Franja media: Quién mejora y quién está fundido (con caras clicables) ──
    y_g = r.y + 74
    pygame.draw.line(screen, DC.LINEA_SUAVE, (r.x + 14, y_g - 4), (r.right - 14, y_g - 4), 1)
    mitad = (r.width - 36) // 2
    x_izq, x_der = r.x + 14, r.x + 22 + mitad
    clics_jug = []

    M.texto(screen, "APROVECHAN MÁS EL ENTRENO", (x_izq, y_g + 10), 14, 'negrita', DC.VERDE_TINTA, 'midleft')
    M.texto(screen, "FUNDIDOS / CUIDAR", (x_der, y_g + 10), 14, 'negrita', M.ROJO if vista['fundidos'] else DC.VERDE_TINTA, 'midleft')

    mejoran, fundidos = vista['mejoran'], vista['fundidos']
    w_card = (mitad - 6) // 2
    for i, j in enumerate(mejoran):
        rc = pygame.Rect(x_izq + i * (w_card + 6), y_g + 24, w_card, 50)
        sub = f"{PS.puesto_de(j)} · {j.edad}a · {pot_texto(j)}"
        _dibujar_mini_jugador(screen, estado, rc, j, sub, f"{j.overall}↑", DC.CESPED, mouse_pos)
        clics_jug.append((rc, j, f"Margen hasta techo {pot_texto(j)}"))
    if not mejoran:
        M.texto(screen, "Todo el plantel está en su techo o lesionado.", (x_izq, y_g + 48), 14, 'texto', M.GRIS, 'midleft', mitad)

    for i, j in enumerate(fundidos):
        rc = pygame.Rect(x_der + i * (w_card + 6), y_g + 24, w_card, 50)
        if getattr(j, 'lesion_dias', 0) > 0:
            sub = f"Lesión {texto_lesion(j.lesion_dias, corto=True)}"
            val_t, col_v = "BAJA", M.ROJO
        else:
            en = int(getattr(j, 'energia', 100) or 0)
            sub = f"{PS.puesto_de(j)} · {j.edad} años"
            val_t = f"{en}%"
            col_v = M.ROJO if en < UMBRAL_ROJO else (DC.AMBAR if en < UMBRAL_AMARILLO else DC.VERDE_TINTA)
        _dibujar_mini_jugador(screen, estado, rc, j, sub, val_t, col_v, mouse_pos)
        clics_jug.append((rc, j, sub))
    if not fundidos:
        caja_ok = pygame.Rect(x_der, y_g + 24, mitad, 50)
        pygame.draw.rect(screen, M.PAPEL, caja_ok)
        pygame.draw.rect(screen, DC.CESPED, (caja_ok.x, caja_ok.y, 5, caja_ok.height))
        M.texto(screen, "Plantel fresco: nadie fundido ni lesionado.", (caja_ok.x + 14, caja_ok.centery),
                15, 'negrita', DC.VERDE_TINTA, 'midleft', caja_ok.width - 22, DC.minimo(14))
    estado['_entreno_clics_jug'] = clics_jug

    # ── Pie de estado ──
    pie = pygame.Rect(r.x, r.bottom - 36, r.width, 36)
    if aviso:
        pygame.draw.rect(screen, M.ROJO, pie)
        M.texto(screen, aviso, pie.center, 17, 'negrita', M.PAPEL, 'center', pie.width - 32, DC.minimo(14))
    else:
        pygame.draw.rect(screen, M.TINTA, pie)
        M.texto(screen, "Nadie sube por encima de su potencial · Clic en un jugador abre su ficha.",
                (pie.x + 14, pie.centery), 14, 'negrita', DC.TIZA, 'midleft', pie.width - 28, DC.minimo(14))


def _dibujar_enfoque(screen, estado, mouse_pos) -> None:
    r = DC.hoja(screen, R_ENFOQUE, M.PAPEL, banda_top=DC.ACENTO)
    M.texto(screen, "Enfoque por línea", (r.x + 14, r.y + 28), 28, 'titulo', M.TINTA, 'midleft')
    lineas = E.datos(estado)['lineas']
    for i, linea in enumerate(E.LINEAS):
        rs = rects_linea(i)
        M.texto(screen, NOMBRE_LINEA[linea], (r.x + 14, rs['caja'].centery), 17, 'negrita', M.TINTA, 'midleft', 102, DC.minimo(14))
        for clave, t in (('menos', "◀"), ('mas', "▶")):
            M.boton(screen, rs[clave], t, rs[clave].collidepoint(mouse_pos), registrar=False)
            navegacion.registrar(rs[clave], f"{NOMBRE_LINEA[linea]} {t}")
        activo = lineas[linea] != 'auto'
        pygame.draw.rect(screen, M.TINTA if activo else DC.HOJA_SUAVE, rs['caja'])
        pygame.draw.rect(screen, DC.ACENTO if activo else DC.LINEA_SUAVE, rs['caja'], 2 if activo else 1)
        M.texto(screen, E.ENFOQUES[lineas[linea]], rs['caja'].center, 18, 'negrita',
                M.PAPEL if activo else DC.VERDE_TINTA, 'center', rs['caja'].width - 10, DC.minimo(14))
    for k, t in enumerate((f"Cada {E.DIAS_ENFOQUE} días: +1 al enfoque y -1 a su fuerte.",
                           "La media queda igual: es estilo, no magia.")):
        M.texto(screen, t, (r.x + 14, r.bottom - 34 + k * 17), 14, 'texto', DC.VERDE_TINTA, 'midleft', r.width - 28, DC.minimo(14))


def _dibujar_cursos(screen, estado, mouse_pos) -> None:
    r = DC.hoja(screen, R_CURSOS, M.PAPEL, banda_top=M.TINTA)
    mi = estado.get('mi_equipo')
    cursos = E.especiales(estado)
    M.texto(screen, "Cursos especiales", (r.x + 14, r.y + 28), 28, 'titulo', M.TINTA, 'midleft', 260)
    M.etiqueta(screen, f"{len(cursos)} de {E.MAX_ESPECIALES}", (r.right - 14, r.y + 28), 15,
               DC.CESPED if cursos else M.TINTA, 'midright')
    for i in range(E.MAX_ESPECIALES):
        rs = rects_curso(i)
        c = rs['caja']
        if i >= len(cursos):
            pygame.draw.rect(screen, DC.HOJA_SUAVE, c)
            pygame.draw.rect(screen, DC.LINEA_SUAVE, c, 1)
            M.texto(screen, "Pupitre libre", (c.x + 14, c.centery - 12), 18, 'negrita', M.TINTA, 'midleft')
            M.texto(screen, f"{PS.CERCANIA[0][1]}-{PS.CERCANIA[-1][1]} días y sale sabio",
                    (c.x + 14, c.centery + 12), 14, 'texto', DC.VERDE_TINTA, 'midleft', rs['elegir'].x - c.x - 20, DC.minimo(14))
            M.boton(screen, rs['elegir'], "ELEGIR ALUMNO", rs['elegir'].collidepoint(mouse_pos), principal=i == len(cursos), px=16)
            continue
        d = cursos[i]
        j = d['jugador']
        encima_c = c.collidepoint(mouse_pos)
        pygame.draw.rect(screen, M.PAPEL if not encima_c else DC.HOJA_SUAVE, c)
        pygame.draw.rect(screen, M.TINTA, c, M.BORDE_FINO)
        # Cara del alumno (clic en el bloque abre su ficha)
        r_ca = pygame.Rect(c.x + 6, c.y + 6, 42, 48)
        MC.cara(screen, r_ca, estado, j, mi, zoom=1.22)
        pygame.draw.rect(screen, M.TINTA, r_ca, 1)
        x_t = r_ca.right + 8
        chip_puesto(screen, (x_t, c.y + 8, 42, 22), PS.puesto_de(j))
        MC.nombre(screen, j.nombre_completo, (x_t + 48, c.y + 19), 17, 'negrita', M.TINTA, 'midleft', rs['boton'].x - x_t - 54, DC.minimo(14))
        seguro = estado.get('entreno_quitar') == j.id
        M.boton(screen, rs['boton'], "¿SEGURO?" if seguro else "QUITAR", rs['boton'].collidepoint(mouse_pos), marcado=seguro, px=15)
        M.texto(screen, f"Aprende {d['texto']}", (x_t, c.y + 44), 15, 'negrita', DC.VERDE_TINTA, 'midleft', 175, DC.minimo(14))
        pausa = j.lesion_dias > 0
        M.texto(screen, "En pausa: lesión" if pausa else f"{d['dias']}/{d['total']} días",
                (c.right - 10, c.y + 44), 14, 'negrita', M.ROJO if pausa else M.TINTA, 'midright', 120, DC.minimo(14))
        DC.barra_metrica(screen, c.x + 8, c.bottom - 18, c.width - 16, 10, d['avance'], 1.0,
                         M.ROJO if pausa else DC.CESPED, DC.HOJA_SUAVE)
        pygame.draw.rect(screen, M.TINTA, (c.x + 8, c.bottom - 18, c.width - 16, 10), 1)


def _dibujar_ventana(screen, estado, mouse_pos) -> None:
    v, js, j = estado['entreno_curso'], _candidatos(estado), _elegido(estado)
    mi = estado.get('mi_equipo')
    M.ventana(screen, R_VENTANA, "Mandar a un curso especial")
    sel = next((i for i, x in enumerate(js) if x is j), -1)
    if v.pop('ver', False) and sel >= 0:
        v['scroll'] = min(max(v['scroll'], sel - FILAS_CURSO + 1), sel)
    v['scroll'] = max(0, min(v['scroll'], len(js) - FILAS_CURSO))
    x = R_VENTANA.x + 18
    M.texto(screen, "1. ¿Quién estudia?", (x, R_VENTANA.y + 76), 28, 'titulo', ancla='midleft')
    M.texto(screen, "media / techo", (rect_fila_curso(0).right - 8, R_VENTANA.y + 80), 14, 'negrita', DC.VERDE_TINTA, 'midright')
    en_curso = {id(c['jugador']): c for c in E.especiales(estado)}
    for i in range(min(FILAS_CURSO, len(js))):
        k = v['scroll'] + i
        jug, r = js[k], rect_fila_curso(i)
        navegacion.fila(r, 'curso', k, sel, len(js))
        color, segundo = M.fila(screen, r, k == sel, r.collidepoint(mouse_pos))
        r_cf = pygame.Rect(r.x + 6, r.y + 4, 32, r.height - 8)
        MC.cara(screen, r_cf, estado, jug, mi, zoom=1.25)
        chip_puesto(screen, (r_cf.right + 6, r.y + 10, 44, 24), PS.puesto_de(jug))
        c = en_curso.get(id(jug))
        x_n = r_cf.right + 56
        MC.nombre(screen, jug.nombre_completo, (x_n, r.centery), 16, 'negrita', color, 'midleft', 148 if c else 190, DC.minimo(14))
        if c:
            M.texto(screen, "ya estudia", (x_n + 152, r.centery), 14, 'texto', segundo, 'midleft')
        M.texto(screen, f"{jug.edad}a", (r.right - 72, r.centery), 15, 'texto', segundo, 'midright')
        M.texto(screen, f"{jug.overall}/{pot_texto(jug)}", (r.right - 8, r.centery), 17, 'negrita', color, 'midright')
    f0 = rect_fila_curso(0)
    M.deslizador(screen, (f0.right + 6, f0.y, 8, 44 * FILAS_CURSO), v['scroll'], FILAS_CURSO, len(js),
                 pygame.Rect(f0.x, f0.y, f0.width, 44 * FILAS_CURSO), lambda n: v.__setitem__('scroll', n))
    pygame.draw.line(screen, M.TINTA, (_X_OBJ - 16, R_VENTANA.y + 62), (_X_OBJ - 16, R_VENTANA.bottom - 18), 2)

    M.texto(screen, "2. ¿Qué aprende?", (_X_OBJ, R_VENTANA.y + 76), 28, 'titulo', ancla='midleft')
    puede = E.opciones_especial(j) if j is not None else []
    sin_puesto = ("" if j is None or any(t == 'puesto' for t, _o in puede)
                  else "un arquero no cambia de oficio" if PS.puesto_de(j) == 'POR' else "ya no le cabe ni uno más")
    titulos = ((118, "Un atributo", f"+{E.PUNTOS_ATRIBUTO} puntos"),
               (212, "Un puesto nuevo", sin_puesto or "días de curso: cuanto más lejos del suyo, más"),
               (342, "Un rasgo", f"ya es {E.RASGOS.get(j.rasgo, j.rasgo).lower()}" if j is not None and j.rasgo else "para siempre"))
    for dy, t, nota in titulos:
        d = M.texto(screen, t, (_X_OBJ, R_VENTANA.y + dy), 18, 'negrita', ancla='midleft')
        M.texto(screen, nota, (d.right + 10, d.centery), 15, 'texto', DC.VERDE_TINTA, 'midleft', R_VENTANA.right - 18 - d.right - 10, DC.minimo(14))
    for (tipo, o), r in rects_objetivos().items():
        activo, elegido = (tipo, o) in puede, v.get('objetivo') == (tipo, o)
        if tipo == 'rasgo':
            t, dato = E.RASGOS[o], ""
        elif tipo == 'puesto':
            t, dato = o, f"{PS.dias_curso(j, o)}d" if activo else ""
        else:
            t, dato = E.ENFOQUES[o], str(getattr(j, o)) if j is not None else ""
        encima = r.collidepoint(mouse_pos)
        M.boton(screen, r, "", encima, activo, marcado=elegido, registrar=False)
        if activo:
            navegacion.registrar(r, t)
        letra = M.APAGADO if not activo else M.PAPEL if elegido or encima else M.TINTA
        if tipo == 'atributo' and dato:
            M.texto(screen, t, (r.centerx, r.y + 17), 16, 'negrita', letra, 'center', r.width - 8, DC.minimo(14))
            M.texto(screen, dato, (r.centerx, r.y + 37), 15, 'texto', letra, 'center')
        elif dato:
            M.texto(screen, t, (r.x + 7, r.centery), 16, 'negrita', letra, 'midleft')
            M.texto(screen, dato, (r.right - 6, r.centery), 14, 'texto', letra, 'midright')
        else:
            M.texto(screen, t, r.center, 16, 'negrita', letra, 'center', r.width - 8, DC.minimo(14))

    y = R_VENTANA.y + 418
    caja = pygame.Rect(_X_OBJ, y, _W_OBJ, R_VENTANA.bottom - 78 - y)
    pygame.draw.rect(screen, DC.HOJA_SUAVE, caja)
    pygame.draw.rect(screen, DC.LINEA_SUAVE, caja, 1)
    M.texto(screen, "3. ¿Trato hecho?", (caja.x + 14, caja.y + 24), 26, 'titulo', ancla='midleft')
    motivo = _motivo(estado)
    lineas = [motivo] if motivo else _resumen(j, v['objetivo'], id(j) in en_curso)
    for k, t in enumerate(lineas[:3]):
        M.texto(screen, t, (caja.x + 14, caja.y + 54 + k * 23), 16, 'negrita' if k == 0 else 'texto', ancla='midleft',
                ancho=caja.width - 28, minimo=DC.minimo(14))
    rs = rects_ventana()
    M.boton(screen, rs['confirmar'], "CONFIRMAR", rs['confirmar'].collidepoint(mouse_pos), not motivo, principal=True)
    M.boton(screen, rs['cancelar'], "CANCELAR", rs['cancelar'].collidepoint(mouse_pos))


def _resumen(j, objetivo: tuple, repite: bool) -> list:
    """Qué gana y qué arriesga, en dos o tres renglones."""
    tipo, o = objetivo
    if tipo == 'atributo':
        v = getattr(j, o)
        out = [f"{j.apellido}: {E.ENFOQUES[o].lower()} de {v} a {min(99, v + E.PUNTOS_ATRIBUTO)} en {E.DIAS_APRENDER} días."]
        out.append("Ya tocó techo: por cada punto pierde otro donde le sobra." if j.overall >= (getattr(j, 'potencial', 0) or 99)
                   else f"Gana un punto cada {E.DIAS_APRENDER // E.PUNTOS_ATRIBUTO} días.")
    elif tipo == 'puesto':
        out = [f"{j.apellido}, {PS.PUESTOS[o][0].lower()} en {PS.dias_curso(j, o)} días.",
               f"Hoy rinde al {PS.rendimiento(j, o) * 100:.0f} % ahí; con diploma, al 97 %."]
    else:
        out = [f"{j.apellido}, {E.RASGOS[o].lower()} en {E.DIAS_APRENDER} días.", f"Gana {EFECTO_RASGO[o]}."]
    out.append("Ojo: deja el curso que tenía y empieza de cero." if repite else "Si se lesiona, el curso queda en pausa.")
    return out


def dibujar(screen, estado: dict, mouse_pos) -> None:
    fuera = (-1, -1) if ventana_abierta(estado) else mouse_pos
    vista = _vista(estado)
    DC.hoja(screen, R_SEMANA, M.PAPEL, banda_top=None)
    _dibujar_cabecera_hoy(screen, estado, vista)
    _dibujar_semanas(screen, estado, fuera)
    M.texto(screen, "Día por día", (R_SEMANA.x + 14, 329), 24, 'titulo', M.TINTA, 'midleft')
    M.texto(screen, "Clic o Enter: suave, fuerte o descanso.", (R_SEMANA.right - 14, 330), 15,
            'negrita', DC.VERDE_TINTA, 'midright')
    _dibujar_dias(screen, estado, fuera)
    _dibujar_balance(screen, estado, fuera)
    _dibujar_enfoque(screen, estado, fuera)
    _dibujar_cursos(screen, estado, fuera)
    if ventana_abierta(estado):
        _dibujar_ventana(screen, estado, mouse_pos)
    msg = estado.get('entreno_msg')
    if msg and pygame.time.get_ticks() < msg[1]:
        M.aviso(screen, msg[0], (R_SEMANA.centerx, 330), msg[2])
