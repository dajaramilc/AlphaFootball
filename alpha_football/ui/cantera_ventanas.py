# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — VENTANAS DE LA CANTERA (Pygame)
El plan de un chico, una decisión, el partido en viñetas y el préstamo. Cada una dibuja y declara con `z.boton` lo que se pulsa;
estado['cantera_ventana'] = {'tipo', ...} dice cuál está abierta.
"""
from __future__ import annotations

from typing import Any

import pygame

from alpha_football import cantera_liga as LJ, cantera_vida as VI, posiciones as PS
from alpha_football.data import cantera_banco as B
from alpha_football.ui import cantera_piezas as P, manga as M
from alpha_football.vestuario import PERSONALIDAD_TXT

R_PLAN = pygame.Rect(70, 34, 1140, 648)
R_DECISION = pygame.Rect(110, 70, 1060, 576)
R_PARTIDO = pygame.Rect(30, 22, 1220, 668)
R_PRESTAMO = pygame.Rect(190, 130, 900, 440)
FILAS_MENTOR, H_MENTOR = 8, 50
MS_VINETA, MS_ENTRA = 1500, 380


def _cerrar(estado: dict) -> None:
    estado.pop('cantera_ventana', None)


# ════════════════════════════════════════════════════════════ plan y mentor
def _plan(screen, estado: dict, z: Any, w: dict) -> None:
    j = VI._buscar(estado, w['id'])[1]
    if j is None:
        return _cerrar(estado)
    f, quieto = VI.ficha(estado, j), z.quieto
    r = M.ventana(screen, R_PLAN, f"El plan de {j.nombre_completo}")
    P.retrato(screen, estado, (r.x, r.y, 92, 92), j, quieto)
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, 92, 92), 3)
    rasgos = "  ".join(f"{B.RASGOS[k][0]}: {B.RASGOS[k][1]}" for k in f['rasgos'])
    M.texto(screen, f"{PS.PUESTOS[PS.puesto_de(j)][0]}, {j.edad} años, media {j.overall}", (r.x + 108, r.y + 14), 20, 'negrita', ancla='midleft')
    M.parrafo(screen, rasgos, (r.x + 108, r.y + 30, r.width - 120, 46), 17, 'texto', M.GRIS)
    M.texto(screen, f"Ánimo {round(f['animo'])}", (r.x + 108, r.y + 82), 16, 'negrita', ancla='midleft')
    M.barra(screen, (r.x + 200, r.y + 76, 180, 12), f['animo'], 100, P.VERDE if f['animo'] >= 50 else P.AMBAR if f['animo'] >= 34 else M.ROJO)
    # el foco
    ancho, y0 = 520, r.y + 108
    y = M.titulo_bloque(screen, (r.x, y0, ancho, 36), "Qué trabaja")
    posibles = VI.puestos_posibles(j)
    for i, (k, (nombre, que, _a)) in enumerate(B.FOCOS.items()):
        fila = pygame.Rect(r.x, y + 6 + i * 50, ancho, 46)
        sirve = k != 'puesto' or bool(posibles)
        elegido = f['foco'] == k
        color, seg = z.fila(fila, elegido, lambda k=k: VI.poner_foco(estado, j.id, k), nombre, sirve, 'principal' if elegido else '')
        gusta = any(B.RASGOS[x][4] == k for x in f['rasgos']) and k != 'descanso'
        M.texto(screen, nombre, (fila.x + 14, fila.centery - 9), 19, 'negrita', color if sirve else M.APAGADO, 'midleft', 200)
        M.texto(screen, que if sirve else "Ya sabe todo lo que le cabe.", (fila.x + 14, fila.centery + 12), 15, 'texto',
                seg if sirve else M.APAGADO, 'midleft', ancho - (150 if gusta else 28), 14)
        if gusta:
            M.etiqueta(screen, "Le rinde más", (fila.right - 10, fila.centery), 14, P.VERDE, 'midright')
    yp = y + 6 + 7 * 50 + 4
    if f['foco'] == 'puesto' and posibles:
        M.texto(screen, f"Aprende: {f['curso']} de {VI.CURSO_FECHAS} fechas", (r.x, yp + 18), 16, 'negrita', ancla='midleft', ancho=210)
        for i, p in enumerate(posibles[:4]):
            z.boton((r.x + 220 + i * 74, yp, 68, 36), p, lambda p=p: VI.poner_foco(estado, j.id, 'puesto', p), marcado=f.get('puesto') == p)
    # el mentor
    xm, am = r.x + ancho + 20, r.width - ancho - 20
    lista, ya = VI.mentores(estado), VI.parejas(estado)
    y = M.titulo_bloque(screen, (xm, y0, am, 36), "Quién lo apadrina", f"{len(ya)} de {VI.MAX_MENTORES} parejas")
    filas = [None] + lista
    sel = next((i for i, m in enumerate(filas) if (m.id if m else 0) == int(f.get('mentor', 0) or 0)), 0)
    ini = max(0, min(int(w.get('ini', 0)), len(filas) - FILAS_MENTOR))
    nombres = {int(k): v for k, v in ((c.id, c.apellido) for c in VI._chicos(estado))}
    for i, m in enumerate(filas[ini:ini + FILAS_MENTOR - 1]):
        fila = pygame.Rect(xm, y + 6 + i * H_MENTOR, am - 14, H_MENTOR - 4)
        color, seg = z.fila(fila, ini + i == sel, lambda m=m: w.__setitem__('msg', VI.poner_mentor(estado, j.id, m.id if m else 0)), "Mentor")
        if m is None:
            M.texto(screen, "Sin mentor", (fila.x + 14, fila.centery - 9), 19, 'negrita', color, 'midleft')
            M.texto(screen, "Que aprenda mirando, como aprendimos todos.", (fila.x + 14, fila.centery + 12), 15, 'texto', seg, 'midleft')
            continue
        P.chip(screen, (fila.x + 10, fila.centery - 13, 46, 26), PS.puesto_de(m), m.posicion)
        ocupado = ya.get(m.id) not in (None, j.id)
        M.texto(screen, m.nombre_completo, (fila.x + 68, fila.centery - 9), 18, 'negrita', color, 'midleft', am - 180)
        M.texto(screen, f"{PERSONALIDAD_TXT.get(m.personalidad, 'normal').capitalize()}, {m.edad} años", (fila.x + 68, fila.centery + 12), 15,
                'texto', seg, 'midleft', am - 180)
        if ocupado:
            M.texto(screen, f"con {nombres.get(ya[m.id], 'otro')}", (fila.right - 10, fila.centery), 15, 'texto', seg, 'midright', 100)
        else:
            M.texto(screen, m.overall, (fila.right - 12, fila.centery + 1), 26, 'titulo', color, 'midright')
    M.deslizador(screen, (xm + am - 9, y + 6, 6, (FILAS_MENTOR - 1) * H_MENTOR), ini, FILAS_MENTOR - 1, len(filas),
                 pygame.Rect(xm, y, am, (FILAS_MENTOR - 1) * H_MENTOR), lambda n: w.__setitem__('ini', n))
    msg = w.get('msg')
    texto = msg[1] if msg else VI.texto_quimica(estado, j, f) + ("" if f.get('mentor') else ". Un buen ejemplo enseña; uno malo, también.")
    M.texto(screen, texto, (xm, R_PLAN.bottom - 38), 17, 'negrita', M.ROJO if msg and not msg[0] else M.TINTA, 'midleft', am - 190, 14)
    z.boton((R_PLAN.right - 188, R_PLAN.bottom - 60, 170, 44), "LISTO", lambda: _cerrar(estado), rojo=True)


# ════════════════════════════════════════════════════════════ una decisión
def _personas(estado: dict, s: dict) -> tuple:
    from alpha_football.ui import figuras_tinta as F, laminas as L
    todos = VI._chicos(estado) + list(estado['mi_equipo'].jugadores)
    j = next((x for x in todos if x.id == s.get('chico')), None)
    a = P.persona(estado, j) if j else F.persona({'id': s.get('chico'), 'nombre': s.get('n', '')}, estado['mi_equipo'])
    if s.get('otro'):
        k = next((x for x in todos if x.id == s['otro']), None)
        return a, P.persona(estado, k) if k else F.comparsa(a, 3)
    if s.get('figura'):
        k = next((x for x in estado['mi_equipo'].jugadores if x.apellido == s['figura']), None)
        return (F.persona(k, estado['mi_equipo']) if k else F.comparsa(a, 3)), a
    L.poner_mi_tecnico(estado)
    return a, L.dt_de(estado)


def _decision(screen, estado: dict, z: Any, w: dict) -> None:
    s, fin = w['s'], w.get('fin')
    d = w.setdefault('d', VI.textos(estado, s))
    r = M.ventana(screen, R_DECISION, d['titulo'])
    foto = pygame.Rect(r.x, r.y, 430, r.height)
    if 'personas' not in w:
        w['personas'] = _personas(estado, s)
    P.escena(screen, foto, d['escena'], *w['personas'], int(s['id']) % 7, z.quieto)
    pygame.draw.rect(screen, M.TINTA, foto, 3)
    x, ancho = foto.right + 24, r.right - foto.right - 24
    if fin:
        ls, px = M.lineas_que_caben(fin['texto'], ancho, 25, 'negrita', 7, 18)
        y = r.y + 22
        for t in ls:
            M.texto(screen, t, (x, y), px, 'negrita')
            y += round(px * 1.35)
        y += 18
        for t in fin['notas'] or ["Todo sigue igual"]:
            malo = '−' in t or '-' in t or t in ("Pierde ritmo", "Deja la cantera")
            M.etiqueta(screen, t, (x, y), 17, M.ROJO if malo else P.VERDE, ancho=ancho)
            y += 38
        z.boton((r.right - 200, r.bottom - 48, 200, 48), "SEGUIR", lambda: _seguir(estado), rojo=True)
        return
    ls, px = M.lineas_que_caben(d['texto'], ancho, 25, 'texto', 7, 17)
    y = r.y + 6
    for t in ls:
        M.texto(screen, t, (x, y), px)
        y += round(px * 1.35)
    y0 = r.bottom - 3 * 82 + 10
    for i, (t, nota) in enumerate(d['opciones']):
        b = pygame.Rect(x, y0 + i * 82, ancho, 72)
        color, seg = z.fila(b, False, lambda i=i: _decidir(estado, w, i),
                            t, True, 'principal' if i == 0 else '')
        pygame.draw.rect(screen, M.TINTA, b, 2)
        n = pygame.Rect(b.x + 12, b.y + 16, 40, 40)
        pygame.draw.rect(screen, M.TINTA, n)
        M.texto(screen, i + 1, (n.centerx, n.centery + 1), 30, 'titulo', M.PAPEL, 'center')
        yc = b.centery - (11 if nota else 0)
        M.texto(screen, t, (b.x + 66, yc), 21, 'negrita', color, 'midleft', ancho - 80, 15)
        if nota:
            M.texto(screen, nota, (b.x + 66, b.centery + 15), 16, 'texto', P.AMBAR if nota.startswith("Puede") and color == M.TINTA else seg, 'midleft')


def _decidir(estado: dict, w: dict, i: int) -> None:
    if any(s['id'] == w['s']['id'] for s in VI.sucesos(estado)) and not VI.se_puede(estado, w['s'], i):
        return                                              # esa tecla no es de este suceso, o no alcanza la plata
    w['fin'] = VI.resolver(estado, w['s']['id'], i) or {'texto': "Eso ya se arregló solo.", 'notas': []}


def _seguir(estado: dict) -> None:
    """La siguiente decisión, si queda alguna."""
    quedan = VI.sucesos(estado)
    if quedan:
        estado['cantera_ventana'] = {'tipo': 'decision', 's': quedan[0]}
    else:
        _cerrar(estado)


# ════════════════════════════════════════════════════════════ el partido en viñetas
REJAS = {3: (3,), 4: (2, 2), 5: (3, 2), 6: (3, 3), 7: (4, 3), 8: (4, 4)}


def _marcos(n: int, r: pygame.Rect) -> list:
    out, reja = [], REJAS.get(n) or (4, max(1, n - 4))
    alto = (r.height - 10 * (len(reja) - 1)) // len(reja)
    for k, cuantas in enumerate(reja):
        ancho = (r.width - 10 * (cuantas - 1)) // cuantas
        out += [pygame.Rect(r.x + i * (ancho + 10), r.y + k * (alto + 10), ancho, alto) for i in range(cuantas)]
    return out[:n]


def _pintar_vineta(estado: dict, t: dict, v: dict, m: pygame.Rect, i: int, quieto: bool) -> tuple:
    """(la viñeta compuesta, si su dibujo ya llegó)."""
    s = pygame.Surface(m.size)
    s.fill(M.PAPEL)
    quien = {'chico': v['quien']}
    a, _b = _personas(estado, quien) if v['quien'] else _personas(estado, {'chico': next((x.id for x in VI._chicos(estado)), 0)})
    from alpha_football.ui import figuras_tinta as F
    rival = F.persona(None, t['guion_rival'])
    alto = 58
    foto = pygame.Rect(0, 0, m.width, m.height - alto)
    listo = P.escena(s, foto, v['tipo'], a, rival, i, True, i)
    pygame.draw.line(s, M.TINTA, (0, foto.bottom), (m.width, foto.bottom), 3)
    ls, px = M.lineas_que_caben(v['texto'], m.width - 24, 18, 'negrita', 2, 14)
    for k, linea in enumerate(ls):
        M.texto(s, linea, (12, foto.bottom + alto // 2 + (k - (len(ls) - 1) / 2) * 21), px, 'negrita', ancla='midleft')
    M.etiqueta(s, f"{v['min']}'  {v['marcador'][0]}-{v['marcador'][1]}" if v['min'] else "0-0", (8, 8), 17, M.TINTA)
    pygame.draw.rect(s, M.TINTA, s.get_rect(), 3)
    return s, listo


def _partido(screen, estado: dict, z: Any, w: dict) -> None:
    t = (VI.vida(estado) or {}).get('torneo') or {}
    guion = t.get('guion') or []
    if not guion:
        return _cerrar(estado)
    t['visto'] = True
    r = M.ventana(screen, R_PARTIDO, f"{LJ.FASES[t['guion_fase']]} contra {t['guion_rival']}")
    marcos, ahora = _marcos(len(guion), pygame.Rect(r.x, r.y - 4, r.width, r.height - 46)), pygame.time.get_ticks()
    hechas = w.setdefault('hechas', {})
    if z.quieto:
        w['todo'] = True
    for i, (v, m) in enumerate(zip(guion, marcos)):
        entra = w.setdefault('entra', {})
        if i not in hechas or not hechas[i][1]:
            hechas[i] = _pintar_vineta(estado, t, v, m, i, z.quieto)
        s, listo = hechas[i]
        previa = entra.get(i - 1, ahora - MS_VINETA)
        if i not in entra:
            if not listo or not (w.get('todo') or ahora - previa >= MS_VINETA):
                break
            entra[i] = ahora
        k = 1.0 if z.quieto else P.frena((ahora - entra[i]) / MS_ENTRA)
        s.set_alpha(None if k >= 1 else round(255 * k))
        screen.blit(s, (m.x + round((1 - k) * 46), m.y))
    todas = len(w.get('entra', {})) == len(guion)
    z.boton((r.right - 190, r.bottom - 38, 190, 46), "CERRAR" if todas else "VER TODO",
            (lambda: _cerrar(estado)) if todas else (lambda: w.__setitem__('todo', True)), rojo=True)
    mejores = sorted((x for x in LJ.goleadores(VI.vida(estado)['liga'], 40) if x[1] == 0), key=lambda x: -x[2])[:1] if todas else []
    if mejores:
        M.texto(screen, f"Goleador de la casa esta temporada: {mejores[0][0]} ({mejores[0][2]} en liga)", (r.x, r.bottom - 14), 17, 'texto', M.GRIS,
                'midleft', r.width - 220)


# ════════════════════════════════════════════════════════════ préstamo
def _prestamo(screen, estado: dict, z: Any, w: dict) -> None:
    j = VI._buscar(estado, w['id'])[1]
    if j is None:
        return _cerrar(estado)
    clubes = w.setdefault('clubes', VI.destinos_prestamo(estado, j))
    r = M.ventana(screen, R_PRESTAMO, f"Prestar a {j.nombre_completo}")
    M.parrafo(screen, "Firma contrato con los grandes y se va a jugar a otra parte. Donde hay minutos se crece; donde hay banca se aprende a hacer crucigramas.",
              (r.x, r.y, r.width, 50), 18, 'texto', M.GRIS)
    if not clubes:
        M.vacio(screen, (r.x, r.y + 60, r.width, 230), 'dormido', "Nadie levantó la mano.", "Vuelve a preguntar en unas semanas.")
    ancho = (r.width - 28) // 3
    for i, (eq, nivel, rol) in enumerate(clubes):
        c = pygame.Rect(r.x + i * (ancho + 14), r.y + 64, ancho, 208)
        pygame.draw.rect(screen, M.TONO, c)
        pygame.draw.rect(screen, M.TINTA, c, 3)
        M.insignia(screen, eq, (c.centerx, c.y + 44), 64)
        M.texto(screen, eq.nombre, (c.centerx, c.y + 92), 21, 'negrita', M.TINTA, 'center', ancho - 20, 15)
        M.texto(screen, f"Media del once: {nivel}", (c.centerx, c.y + 116), 16, 'texto', M.GRIS, 'center')
        M.etiqueta(screen, {'Titular': "Sería titular", 'Rota': "Entraría seguido", 'Banca': "Mucha banca"}[rol], (c.centerx, c.y + 141), 15,
                   {'Titular': P.VERDE, 'Rota': P.AMBAR, 'Banca': M.ROJO}[rol], 'center')
        z.boton((c.x + 12, c.bottom - 44, ancho - 24, 34), "CEDER AQUÍ", lambda eq=eq: _ceder(estado, w, eq), rojo=i == 0)
    M.texto(screen, "Por cuánto tiempo", (r.x, r.bottom - 22), 17, 'negrita', ancla='midleft')
    for i, m in enumerate((6, 12)):
        z.boton((r.x + 170 + i * 120, r.bottom - 42, 112, 40), f"{m} meses", lambda m=m: w.__setitem__('meses', m), marcado=w.get('meses', 12) == m)
    z.boton((r.right - 160, r.bottom - 42, 160, 40), "CANCELAR", lambda: _cerrar(estado))


def _ceder(estado: dict, w: dict, eq: Any) -> None:
    ok, estado['cantera_msg'] = VI.prestar(estado, w['id'], eq, w.get('meses', 12))
    estado['cantera_malo'] = not ok
    _cerrar(estado)


VENTANAS = {'plan': _plan, 'decision': _decision, 'partido': _partido, 'prestamo': _prestamo}


def dibujar(screen, estado: dict, z: Any) -> None:
    w = estado.get('cantera_ventana')
    if w:
        VENTANAS[w['tipo']](screen, estado, z, w)


def tecla(estado: dict, k: int) -> None:
    """Las teclas propias de la ventana abierta."""
    w = estado['cantera_ventana']
    if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
        _seguir(estado) if w.get('fin') else _cerrar(estado)
    elif w['tipo'] == 'decision' and not w.get('fin') and k in (pygame.K_1, pygame.K_2, pygame.K_3):
        _decidir(estado, w, k - pygame.K_1)
