# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pestaña ENTRENAMIENTO de la plantilla
Solo dibuja y atiende; las reglas viven en alpha_football/entrenamiento.py. A la izquierda la semana: tres
semanas listas, los 7 días (clic o Enter: suave → fuerte → descanso) y lo que se gana y se arriesga con ella.
A la derecha el enfoque de cada línea y los cursos especiales, que se piden en una ventana: quién, qué y confirmar.
`plantilla_screen` llama a `manejar` y `dibujar`.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import desarrollo as DES, entrenamiento as E, posiciones as PS
from alpha_football.cantera_vida import pot_texto
from alpha_football.ui import manga as M, navegacion
from alpha_football.ui.ficha_jugador import EFECTO_RASGO, chip_puesto

logger = logging.getLogger(__name__)

SIGUIENTE = {'suave': 'fuerte', 'fuerte': 'descanso', 'descanso': 'suave'}
NOMBRE_LINEA = {'POR': "Porteros", 'DEF': "Defensas", 'MED': "Medios", 'DEL': "Delanteros"}
FRASE = {'tranquila': "Spa, siesta y jueguito.", 'equilibrada': "Sudan, pero sin drama.",
         'a_muerte': "El médico pidió vacaciones."}
SEMANAS_AL_MES = 4.3
NIVELES = 5                      # cuadritos de cada medidor

R_SEMANA = pygame.Rect(20, 104, 800, 590)
R_ENFOQUE = pygame.Rect(832, 104, 428, 244)
R_CURSOS = pygame.Rect(832, 358, 428, 336)
R_BALANCE = pygame.Rect(R_SEMANA.x + 3, 536, R_SEMANA.width - 6, 155)
R_VENTANA = pygame.Rect(80, 50, 1120, 630)
FILAS_CURSO = 11
AVISO_MS = 3500


def rect_semana(i: int) -> pygame.Rect:
    """Tarjeta i de las tres semanas listas."""
    return pygame.Rect(R_SEMANA.x + 14 + i * 260, 150, 252, 178)


def rect_dia(i: int) -> pygame.Rect:
    """Día i (0 = hoy) de la semana."""
    return pygame.Rect(R_SEMANA.x + 14 + i * 111, 376, 106, 146)


def rects_linea(i: int) -> dict:
    """◀, nombre y ▶ del enfoque de la línea i."""
    y = R_ENFOQUE.y + 52 + i * 36
    return {'menos': pygame.Rect(R_ENFOQUE.x + 122, y, 34, 32), 'caja': pygame.Rect(R_ENFOQUE.x + 156, y, 224, 32),
            'mas': pygame.Rect(R_ENFOQUE.x + 380, y, 34, 32)}


def rects_curso(i: int) -> dict:
    """Cupo i de los cursos especiales y su botón."""
    r = pygame.Rect(R_CURSOS.x + 14, R_CURSOS.y + 50 + i * 93, R_CURSOS.width - 28, 86)
    return {'caja': r, 'boton': pygame.Rect(r.right - 112, r.y + 8, 102, 32),
            'elegir': pygame.Rect(r.right - 172, r.y + 23, 162, 40)}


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
    # el ritmo tiende a la proporción de días fuertes: desde RITMO_FUERTE el motor triplica el riesgo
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
        _cache.update(clave=clave, dias=dias, listas=listas, balance=balance(estado, [d['intensidad'] for d in dias if not d['partido']]))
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
        elif rs['elegir'].collidepoint(click):
            abrir_curso(estado)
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

def _cuadritos(screen, x: int, y: int, lleno: int, malo: bool, sobre_tinta: bool, w: int = 22, alto: int = 12) -> None:
    """Medidor de cinco cuadritos; en rojo si es algo malo y va por las nubes."""
    fuerte = M.PAPEL if sobre_tinta else M.TINTA
    if malo and lleno >= 4:
        fuerte = M.ROJO_CLARO if sobre_tinta else M.ROJO
    for k in range(NIVELES):
        r = pygame.Rect(x + k * (w + 4), y - alto // 2, w, alto)
        if k < lleno:
            pygame.draw.rect(screen, fuerte, r)
        else:
            pygame.draw.rect(screen, M.GRIS_CLARO if sobre_tinta else M.GRIS, r, 1)


def _dibujar_semanas(screen, estado, mouse_pos) -> None:
    listas, actual = _vista(estado)['listas'], E.semana_actual(estado)
    for i, (clave, (nombre, _s)) in enumerate(E.SEMANAS.items()):
        r = rect_semana(i)
        puesta, encima = clave == actual, r.collidepoint(mouse_pos)
        navegacion.registrar(r, f'SEMANA {nombre}', principal=puesta or (not actual and i == 1))
        pygame.draw.rect(screen, M.TINTA if puesta else M.TONO if encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
        color = M.PAPEL if puesta else M.TINTA
        M.texto(screen, nombre, (r.x + 14, r.y + 25), 32, 'titulo', color, 'midleft', 160)
        M.texto(screen, "✓ Puesta" if puesta else f"Tecla {i + 1}", (r.right - 14, r.y + 24), 15,
                'negrita' if puesta else 'texto', color if puesta else M.GRIS, 'midright')
        M.texto(screen, FRASE[clave], (r.x + 14, r.y + 55), 16, 'texto', M.GRIS_CLARO if puesta else M.GRIS, 'midleft', r.width - 28)
        for k, (t, lleno, malo) in enumerate(listas[clave]):
            y = r.y + 88 + k * 31
            M.texto(screen, t, (r.x + 14, y), 18, 'negrita', color, 'midleft')
            _cuadritos(screen, r.x + 106, y, lleno, malo, puesta)


def _dibujar_dias(screen, estado, mouse_pos) -> None:
    for i, d in enumerate(_vista(estado)['dias']):
        r = rect_dia(i)
        intensidad, partido = d['intensidad'], d['partido']
        encima = r.collidepoint(mouse_pos) and not partido
        fuerte = intensidad == 'fuerte' and not partido
        nombre = "Partido" if partido else E.NOMBRE_INTENSIDAD[intensidad]
        if not partido:
            navegacion.registrar(r, f"{d['nombre']} {nombre}")
        pygame.draw.rect(screen, M.TINTA if fuerte else M.TONO if partido else M.PAPEL, r)
        if partido:
            M.trama(screen, r, None, 8, 1.2, (150, 150, 150))
        color = M.PAPEL if fuerte else M.TINTA
        pygame.draw.rect(screen, M.TINTA, r, M.BORDE if encima or fuerte else M.BORDE_FINO)
        if partido:
            pygame.draw.rect(screen, M.TONO, (r.x + 5, r.y + 5, r.width - 10, 42))
        M.texto(screen, "Hoy" if i == 0 else d['nombre'].capitalize(), (r.x + 10, r.y + 24), 28, 'titulo', color, 'midleft')
        M.texto(screen, d['fecha'].day, (r.right - 10, r.y + 24), 18, 'texto', color, 'midright')
        if partido:
            caja = pygame.Rect(r.x, r.bottom - 58, r.width, 30)
            pygame.draw.rect(screen, M.TINTA, caja)
            M.texto(screen, "PARTIDO", caja.center, 18, 'negrita', M.PAPEL, 'center')
            continue
        for k in range(2):                 # dos pesas: ninguna, una o las dos
            b = pygame.Rect(r.x + 14, r.y + 78 - k * 22, r.width - 28, 16)
            if k < E.INTENSIDADES.index(intensidad):
                pygame.draw.rect(screen, color, b)
            else:
                pygame.draw.rect(screen, M.GRIS_CLARO if fuerte else M.GRIS, b, 1)
        M.texto(screen, nombre, (r.centerx, r.bottom - 26), 19, 'negrita', color, 'center')


def _signo(x: float, decimales: int = 1) -> str:
    t = f"{x:+.{decimales}f}"
    return "0" if float(t) == 0 else t


def _dibujar_balance(screen, estado) -> None:
    b = _vista(estado)['balance']
    r = R_BALANCE
    pygame.draw.rect(screen, M.TONO, r)
    pygame.draw.line(screen, M.TINTA, (r.x, r.y), (r.right - 1, r.y), M.BORDE)
    aviso = E.aviso_vispera(estado) or E.aviso_sobrecarga(estado)
    jovenes = b['jovenes'] if b['jovenes'] is not None else b['resto'] or 0.0
    resto = f"; los demás, {_signo(b['resto'])}" if b['jovenes'] is not None and b['resto'] is not None else ""
    quien = f"de media al mes hasta los {E.EDAD_JUVENIL} años" if b['jovenes'] is not None else "de media al mes"
    if b['energia'] > 0:
        cansan = "de energía por semana: llegan frescos"
    elif b['energia'] < 0:
        cansan = "de energía por semana: llegan fundidos"
    else:
        cansan = "de energía por semana: se recuperan como siempre"
    bloques = ((_signo(jovenes), quien + resto, jovenes < 0), (_signo(b['energia'], 0), cansan, b['energia'] <= -12),
               (f"{b['lesion']:.0f} %", "de que alguien se rompa esta semana", b['lesion'] >= 8))
    w = (r.width - 28) // 3
    for i, (numero, t, malo) in enumerate(bloques):
        x = r.x + 14 + i * w
        if i:
            pygame.draw.line(screen, M.TINTA, (x - 10, r.y + 16), (x - 10, r.y + 102))
        M.texto(screen, numero, (x, r.y + 36), 50, 'titulo', M.ROJO if malo else M.TINTA, 'midleft', w - 24)
        for k, ln in enumerate(M.lineas(t, w - 26, 16, maximo=2)):
            M.texto(screen, ln, (x, r.y + 64 + k * 19), 16)
    pie = pygame.Rect(r.x, r.bottom - 38, r.width, 38)
    if aviso:
        pygame.draw.rect(screen, M.ROJO, pie)
        M.texto(screen, aviso, pie.center, 19, 'negrita', M.PAPEL, 'center', pie.width - 40)
    else:
        M.texto(screen, "Nadie sube por encima de su potencial. Los lesionados no entrenan.", (pie.x + 14, pie.centery), 16,
                color=M.GRIS, ancla='midleft', ancho=pie.width - 28)


def _dibujar_enfoque(screen, estado, mouse_pos) -> None:
    r = M.vineta(screen, R_ENFOQUE)
    M.texto(screen, "Enfoque por línea", (r.x + 14, r.y + 27), 30, 'titulo', ancla='midleft')
    lineas = E.datos(estado)['lineas']
    for i, linea in enumerate(E.LINEAS):
        rs = rects_linea(i)
        M.texto(screen, NOMBRE_LINEA[linea], (r.x + 14, rs['caja'].centery), 18, 'negrita', ancla='midleft', ancho=102)
        for clave, t in (('menos', "◀"), ('mas', "▶")):
            M.boton(screen, rs[clave], t, rs[clave].collidepoint(mouse_pos), registrar=False)
            navegacion.registrar(rs[clave], f"{NOMBRE_LINEA[linea]} {t}")
        pygame.draw.rect(screen, M.TINTA if lineas[linea] != 'auto' else M.TONO, rs['caja'])
        pygame.draw.rect(screen, M.TINTA, rs['caja'], M.BORDE_FINO)
        M.texto(screen, E.ENFOQUES[lineas[linea]], rs['caja'].center, 19, 'negrita',
                M.PAPEL if lineas[linea] != 'auto' else M.TINTA, 'center')
    for k, t in enumerate((f"Cada {E.DIAS_ENFOQUE} días, +1 al enfoque y -1 a lo que mejor hagan.",
                           "La media queda igual: es estilo, no magia.")):
        M.texto(screen, t, (r.x + 14, r.bottom - 36 + k * 18), 15, color=M.GRIS, ancla='midleft', ancho=r.width - 28)


def _dibujar_cursos(screen, estado, mouse_pos) -> None:
    r = M.vineta(screen, R_CURSOS)
    cursos = E.especiales(estado)
    M.texto(screen, "Cursos especiales", (r.x + 14, r.y + 27), 30, 'titulo', ancla='midleft')
    M.texto(screen, f"{len(cursos)} de {E.MAX_ESPECIALES}", (r.right - 14, r.y + 27), 18, 'negrita', ancla='midright')
    for i in range(E.MAX_ESPECIALES):
        rs = rects_curso(i)
        c = rs['caja']
        if i >= len(cursos):
            pygame.draw.rect(screen, M.TONO, c)
            M.texto(screen, "Pupitre libre", (c.x + 14, c.centery - 11), 19, 'negrita', ancla='midleft')
            M.texto(screen, f"De {PS.CERCANIA[0][1]} a {PS.CERCANIA[-1][1]} días y sale sabio", (c.x + 14, c.centery + 12), 16, color=M.GRIS, ancla='midleft')
            M.boton(screen, rs['elegir'], "ELEGIR ALUMNO", rs['elegir'].collidepoint(mouse_pos), principal=i == len(cursos), px=18)
            continue
        d = cursos[i]
        j = d['jugador']
        pygame.draw.rect(screen, M.PAPEL, c)
        pygame.draw.rect(screen, M.TINTA, c, M.BORDE_FINO)
        chip_puesto(screen, (c.x + 10, c.y + 11, 46, 24), PS.puesto_de(j))
        M.texto(screen, j.nombre_completo, (c.x + 64, c.y + 23), 19, 'negrita', ancla='midleft', ancho=rs['boton'].x - c.x - 72)
        seguro = estado.get('entreno_quitar') == j.id
        M.boton(screen, rs['boton'], "¿SEGURO?" if seguro else "QUITAR", rs['boton'].collidepoint(mouse_pos), marcado=seguro, px=16)
        M.texto(screen, f"Aprende {d['texto']}", (c.x + 10, c.y + 50), 17, ancla='midleft', ancho=210)
        pausa = j.lesion_dias > 0
        M.texto(screen, "En pausa: está lesionado" if pausa else f"{d['dias']} de {d['total']} días", (c.right - 10, c.y + 50), 16,
                'negrita' if pausa else 'texto', M.ROJO if pausa else M.TINTA, 'midright')
        M.barra(screen, (c.x + 10, c.bottom - 20, c.width - 20, 10), d['avance'], 1, M.TINTA)


def _dibujar_ventana(screen, estado, mouse_pos) -> None:
    v, js, j = estado['entreno_curso'], _candidatos(estado), _elegido(estado)
    M.ventana(screen, R_VENTANA, "Mandar a un curso especial")
    sel = next((i for i, x in enumerate(js) if x is j), -1)
    if v.pop('ver', False) and sel >= 0:
        v['scroll'] = min(max(v['scroll'], sel - FILAS_CURSO + 1), sel)
    v['scroll'] = max(0, min(v['scroll'], len(js) - FILAS_CURSO))
    x = R_VENTANA.x + 18
    M.texto(screen, "1. ¿Quién estudia?", (x, R_VENTANA.y + 76), 28, 'titulo', ancla='midleft')
    M.texto(screen, "media y techo", (rect_fila_curso(0).right - 8, R_VENTANA.y + 80), 15, color=M.GRIS, ancla='midright')
    en_curso = {id(c['jugador']): c for c in E.especiales(estado)}
    for i in range(min(FILAS_CURSO, len(js))):
        k = v['scroll'] + i
        jug, r = js[k], rect_fila_curso(i)
        navegacion.fila(r, 'curso', k, sel, len(js))
        color, segundo = M.fila(screen, r, k == sel, r.collidepoint(mouse_pos))
        chip_puesto(screen, (r.x + 8, r.y + 10, 46, 24), PS.puesto_de(jug))
        c = en_curso.get(id(jug))
        M.texto(screen, jug.nombre_completo, (r.x + 64, r.centery), 18, 'negrita', color, 'midleft', 150 if c else 210)
        if c:
            M.texto(screen, "ya estudia", (r.x + 222, r.centery), 15, color=segundo, ancla='midleft')
        M.texto(screen, f"{jug.edad} años", (r.x + 344, r.centery), 16, color=segundo, ancla='midright')
        M.texto(screen, f"{jug.overall} / {pot_texto(jug)}", (r.right - 8, r.centery), 18, 'negrita', color, 'midright')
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
        M.texto(screen, nota, (d.right + 10, d.centery), 16, color=M.GRIS, ancla='midleft', ancho=R_VENTANA.right - 18 - d.right - 10)
    for (tipo, o), r in rects_objetivos().items():
        activo, elegido = (tipo, o) in puede, v.get('objetivo') == (tipo, o)
        if tipo == 'rasgo':
            t, dato = E.RASGOS[o], ""
        elif tipo == 'puesto':
            t, dato = o, f"{PS.dias_curso(j, o)} d" if activo else ""
        else:
            t, dato = E.ENFOQUES[o], str(getattr(j, o)) if j is not None else ""
        encima = r.collidepoint(mouse_pos)
        M.boton(screen, r, "", encima, activo, marcado=elegido, registrar=False)
        if activo:
            navegacion.registrar(r, t)
        letra = M.APAGADO if not activo else M.PAPEL if elegido or encima else M.TINTA
        if tipo == 'atributo' and dato:
            M.texto(screen, t, (r.centerx, r.y + 17), 17, 'negrita', letra, 'center', r.width - 8)
            M.texto(screen, dato, (r.centerx, r.y + 37), 16, 'texto', letra, 'center')
        elif dato:
            M.texto(screen, t, (r.x + 8, r.centery), 17, 'negrita', letra, 'midleft')
            M.texto(screen, dato, (r.right - 7, r.centery), 14, 'texto', letra, 'midright')
        else:
            M.texto(screen, t, r.center, 17, 'negrita', letra, 'center', r.width - 8)

    y = R_VENTANA.y + 418
    caja = pygame.Rect(_X_OBJ, y, _W_OBJ, R_VENTANA.bottom - 78 - y)
    pygame.draw.rect(screen, M.TONO, caja)
    M.texto(screen, "3. ¿Trato hecho?", (caja.x + 14, caja.y + 24), 28, 'titulo', ancla='midleft')
    motivo = _motivo(estado)
    lineas = [motivo] if motivo else _resumen(j, v['objetivo'], id(j) in en_curso)
    for k, t in enumerate(lineas[:3]):
        M.texto(screen, t, (caja.x + 14, caja.y + 54 + k * 23), 17, 'negrita' if k == 0 else 'texto', ancla='midleft',
                ancho=caja.width - 28)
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
    M.vineta(screen, R_SEMANA)
    M.texto(screen, "¿Cuánto los exprimes?", (R_SEMANA.x + 14, R_SEMANA.y + 25), 30, 'titulo', ancla='midleft')
    if not E.semana_actual(estado):
        M.texto(screen, "Semana hecha a mano", (R_SEMANA.right - 14, R_SEMANA.y + 26), 17, 'negrita', ancla='midright')
    _dibujar_semanas(screen, estado, fuera)
    M.texto(screen, "Día por día", (R_SEMANA.x + 14, 353), 28, 'titulo', ancla='midleft')
    M.texto(screen, "Clic o Enter: suave, fuerte, descanso. Se repite cada semana.", (R_SEMANA.right - 14, 355), 16,
            color=M.GRIS, ancla='midright')
    _dibujar_dias(screen, estado, fuera)
    _dibujar_balance(screen, estado)
    _dibujar_enfoque(screen, estado, fuera)
    _dibujar_cursos(screen, estado, fuera)
    if ventana_abierta(estado):
        _dibujar_ventana(screen, estado, mouse_pos)
    msg = estado.get('entreno_msg')
    if msg and pygame.time.get_ticks() < msg[1]:
        M.aviso(screen, msg[0], (R_SEMANA.centerx, 353), msg[2])
