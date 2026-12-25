# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Veredicto de fin de temporada (Pygame)
v3.2.0: paso 1 = el correo de rendimiento abierto; Enter → paso 2 = veredicto a pantalla completa
(felicitación / cumplida / regaño / despido / fin de contrato); Enter → despido, ascensos o hub.
"""
from __future__ import annotations

from alpha_football.ui import navegacion
import logging
from typing import Optional
import pygame

from alpha_football.ciudad import talla_estadio
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui.paginas_temporada import persona_de

from alpha_football import correo as C

logger = logging.getLogger(__name__)

# tipo -> (título, frase, escena)
VEREDICTOS = {'felicitacion': ("¡Felicitaciones!", "La directiva quiere una foto contigo. Y tu firma.", L.apreton),
              'neutro': ("Temporada cumplida", "Ni estatua ni silbidos: el puesto sigue siendo tuyo.", L.apreton),
              'regano': ("La directiva no está conforme", "Te llaman a la oficina. No es para el café.", L.regano),
              'despido': ("¡Despedido!", "Tus cosas ya están en una caja. Muy eficientes.", L.se_va_con_caja),
              'fin_contrato': ("Fin de contrato", "Se acabó el papel. Quedan los recuerdos.", L.despedida)}

R_ESCENA = pygame.Rect(20, 16, 500, 670)               # expuestos (ayuda H)
R_CORREO = pygame.Rect(536, 16, 724, 580)
R_VEREDICTO = pygame.Rect(536, 16, 724, 580)
R_CONTINUAR = pygame.Rect(886, 610, 374, 76)


def _siguiente(estado: dict) -> str:
    estado.pop('veredicto_pendiente', None)
    (estado.get('datos_carrera') or {}).pop('veredicto_pendiente', None)
    estado.pop('veredicto_paso', None)
    if estado.get('despido_pendiente'):
        return 'despido_screen'
    if estado.get('promo_releg_data'):
        return 'promo_releg_screen'
    return 'league_screen'


def lineas_veredicto(vp: dict) -> list:
    """v0.4.17.0: [(texto, tono)] de la parte de abajo: por qué no está conforme la directiva (regaño o
    despido), la sanción de la liga si la hay y las cifras de siempre."""
    info = vp.get('info') or {}
    lineas = []
    if vp.get('tipo') in ('regano', 'despido'):
        motivos = info.get('motivos')
        if motivos is None:                      # saves viejos: el veredicto no los traía
            from alpha_football.directiva import motivos_fallo
            motivos = motivos_fallo(info)
        lineas += [(f"Motivo: {t}", 'rojo') for t in list(motivos)[:3]]
    s = info.get('sancion')
    if s:
        txt = f"Sanción de la liga: sin fichajes, libres ni préstamos en la temporada {s.get('temporada', '?')}"
        if s.get('salud_mala'):
            txt += f" y multa de ${int(s.get('multa', 0) or 0) / 1_000_000:.1f}M"
        lineas.append((txt, 'dorado'))
    m = int(info.get('monto', 0) or 0)
    # con la liga fallada (regaño o despido), la posición y la meta ya salieron arriba, en el motivo
    if not (vp.get('tipo') in ('regano', 'despido') and info.get('resultado') == 'fallado'):
        lineas.append((f"Terminaste {info.get('posicion', '?')}º  ·  meta: {info.get('texto', '')}", 'blanco'))
    if info.get('copa'):
        lineas.append((f"Copa: {info['copa']['alcanzada']}  ·  meta: {info['copa']['texto']}", 'blanco'))
    lineas.append((f"{'Premio' if m >= 0 else 'Multa'}: ${abs(m) / 1_000_000:.1f}M", 'blanco'))
    lineas.append((f"Calificación de DT: {info.get('calif', '?')}  ·  confianza: {info.get('confianza', '?')}",
                   'blanco'))
    return lineas


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        vp = estado.get('veredicto_pendiente')
        if not vp:
            return _siguiente(estado)
        paso = int(estado.get('veredicto_paso', 0) or 0)
        msg = next((m for m in C.bandeja(estado) if m.get('id') == vp.get('correo_id')), None)
        avanzar = False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                avanzar = True
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                avanzar = True
        if avanzar:
            if paso == 0:
                if msg:
                    C.marcar_leido(estado, msg['id'])
                estado['veredicto_paso'] = 1
                return None
            return _siguiente(estado)

        M.papel(screen)
        titulo, frase, escena = VEREDICTOS.get(vp.get('tipo'), ("Temporada terminada", "Y ya está.", L.apreton))
        mi = getattr(estado.get('mi_equipo'), 'nombre', '')
        if paso == 0:
            escena = L.telefono_mudo
        L.en_pantalla(screen, R_ESCENA, ('veredicto', escena.__name__, mi, L.dt_de(estado).clave),
                      lambda c: escena(c, L.dt_de(estado), L.presidente(estado), 3), estadio=talla_estadio(estado, estado.get('mi_equipo')))
        if paso == 0:
            _dibujar_correo(screen, msg or {}, mi)
        else:
            _dibujar_veredicto(screen, estado, vp, titulo, frase)
        M.boton(screen, R_CONTINUAR, "Continuar", R_CONTINUAR.collidepoint(pygame.mouse.get_pos()), principal=True, px=38, estilo='titulo')
        return None
    except Exception as e:
        logger.error(f"Error en veredicto_screen: {e}", exc_info=True)
        return _siguiente(estado)


def _dibujar_correo(screen, msg: dict, club: str) -> None:
    """Paso 1: la carta de la directiva."""
    r = M.vineta(screen, R_CORREO)
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 44))
    M.texto(screen, "Correo nuevo", (r.x + 18, r.y + 23), 30, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, f"De: la directiva de {club}" if club else "De: la directiva", (r.right - 18, r.y + 22), 18, 'negrita', M.PAPEL,
            'midright', 420)
    ls, px = M.lineas_que_caben(msg.get('asunto', "Evaluación de la temporada"), r.width - 48, 42, 'titulo', 2, 26)
    y = r.y + 62
    for ln in ls:
        M.texto(screen, ln, (r.x + 24, y), px, 'titulo')
        y += px
    y += 14
    libre = r.bottom - 16 - y
    from alpha_football.noticias import sin_marcas
    cuerpo = sin_marcas(msg.get('cuerpo', ''))
    px = next((p for p in (22, 20, 18, 17, 16, 15) if len(M.lineas(cuerpo, r.width - 48, p)) * M.fuente(p).get_linesize() * 1.15 <= libre), 14)
    M.parrafo(screen, cuerpo, (r.x + 24, y, r.width - 48, libre), px, salto=1.15)


def _dibujar_veredicto(screen, estado: dict, vp: dict, titulo: str, frase: str) -> None:
    """Paso 2: el veredicto en grande, cuatro cifras y los motivos."""
    r = M.vineta(screen, R_VEREDICTO)
    info = vp.get('info') or {}
    malo = vp.get('tipo') in ('regano', 'despido')
    ls, px = M.lineas_que_caben(titulo, r.width - 48, 76, 'titulo', 2, 44)
    y = r.y + 20
    for ln in ls:
        M.texto(screen, ln, (r.x + 24, y), px, 'titulo')
        y += round(px * .92)
    M.texto(screen, frase, (r.x + 24, y + 16), 21, 'texto', M.GRIS, ancho=r.width - 48)
    y += 56
    monto = int(info.get('monto', 0) or 0)
    cifras = [(f"{info.get('posicion', '?')}º", "puesto final"), (f"${abs(monto) / 1_000_000:.1f}M", "de premio" if monto >= 0 else "de multa"),
              (info.get('calif', '?'), "calificación de DT"), (info.get('confianza', '?'), "confianza")]
    w = (r.width - 48 - 3 * 10) // 4
    for i, (valor, t) in enumerate(cifras):
        c = pygame.Rect(r.x + 24 + i * (w + 10), y, w, 98)
        pygame.draw.rect(screen, M.TINTA if i == 0 else M.PAPEL, c)
        pygame.draw.rect(screen, M.TINTA, c, M.BORDE_FINO)
        color = M.PAPEL if i == 0 else M.TINTA
        M.texto(screen, valor, (c.x + 12, c.y + 38), 50, 'titulo', color, 'midleft', w - 20)
        M.texto(screen, t, (c.x + 12, c.bottom - 17), 16, 'negrita', color, 'midleft', w - 20)
    y += 118
    textos = [t for t, _c in lineas_veredicto(vp) if not t.startswith(("Premio:", "Multa:", "Calificación de DT"))]
    partidos = [M.lineas_que_caben(t, r.width - 80, 20, 'negrita' if t.startswith(("Motivo", "Sanción")) else 'texto', 2, 15) for t in textos]
    libre = r.bottom - 14 - y - 24 * sum(len(p) for p, _px in partidos)
    aire = max(2, min(14, libre // max(1, len(textos))))
    for t, (partes, px) in zip(textos, partidos):
        pygame.draw.rect(screen, M.TINTA if malo and t.startswith("Motivo") else M.PISTA, (r.x + 24, y + 4, 8, 24 * len(partes) - 4))
        for i, ln in enumerate(partes):
            M.texto(screen, ln, (r.x + 44, y + 2 + i * 24), px, 'negrita' if t.startswith(("Motivo", "Sanción")) else 'texto',
                    ancho=r.width - 70)
        y += 24 * len(partes) + aire
    foto = pygame.Rect(r.x, y + 10, r.width, r.bottom - y - 10)
    club = estado.get('mi_equipo')
    if foto.height >= 130 and club is not None:                 # pocos motivos: la tribuna opina con una imagen
        p = persona_de(estado, club)
        nombre = {'felicitacion': 'abrazo', 'fin_contrato': 'hinchada'}.get(vp.get('tipo'), 'estadio_lleno')
        if nombre not in L.ESCENAS:
            nombre = 'estadio_lleno'
        L.en_pantalla(screen, foto, ('veredicto_pie', nombre, p.clave), lambda c: L.ESCENAS[nombre](c, p, p, 4, {}), estadio=talla_estadio(estado, club))
