# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Lo que comparten Resumen, Objetivos, Contratos, Patrocinios y Movimientos
Las cinco pestañas, las cifras cortas, «cuánto puedo gastar», el veredicto («¿me van a echar?») y qué hacer ahora.
Aquí no cambia ninguna regla: solo se leen las de directiva.py y finanzas.py.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import directiva as D
from alpha_football import finanzas as F
from alpha_football.ui import manga as M, mundo, navegacion

logger = logging.getLogger(__name__)

SECCION = 'finanzas'
CREMA = (255, 238, 226)         # hoja principal de diario económico (como la portada de Finanzas)
SALMON_SUAVE = (244, 196, 170)  # filas alternas y cajas de apoyo sobre papel salmón
SALMON_MEDIO = (232, 168, 138)  # relleno de la gráfica de caja y acentos suaves
SEPIA = (92, 58, 42)            # texto secundario con alto contraste sobre salmón y crema
LINEA = (188, 140, 114)         # filetes finos entre columnas del periódico
TINTA_SUAVE = (44, 34, 28)      # rótulos secundarios oscuros sobre papel blanco

PESTANAS = (('resumen', "RESUMEN"), ('objetivos', "OBJETIVOS"), ('contratos', "CONTRATOS"),
            ('patrocinios', "PATROCINIOS"), ('movimientos', "MOVIMIENTOS"))


def dinero(v) -> str:
    """La cifra corta de todas las pantallas de plata: $12.4M, $850K, $0, −$3.0M."""
    v = int(v or 0)
    signo, v = "−" if v < 0 else "", abs(v)
    if v >= 999_500:
        return f"{signo}${v / 1_000_000:.1f}M"
    return f"{signo}${v / 1000:.0f}K" if v else "$0"


def minimo(px: int = 14) -> int:
    """La letra mínima aceptable: con texto grande un número menor ocupa lo mismo."""
    return max(12, px - 2) if M.LECTURA['texto_grande'] else px


def quieto(estado: dict) -> bool:
    """True si el jugador pidió quitar animaciones o activar modo quieto."""
    return bool(M.LECTURA['quieto'] or not estado.get('animaciones', True))


def entrada(estado: dict, que: str, valor, ms: int = 220) -> float:
    """Progreso 0..1 con frenado suave cada vez que cambia `valor`. Quieto, siempre 1."""
    if quieto(estado):
        return 1.0
    ahora, marcas = pygame.time.get_ticks(), estado.setdefault('_fin_mov', {})
    marca = marcas.get(que)
    if marca is None or marca[0] != valor:
        marca = marcas[que] = (valor, ahora)
    k = min(1.0, max(0.0, (ahora - marca[1]) / max(1, ms)))
    return 1.0 - (1.0 - k) ** 3


def contar(estado: dict, que: str, valor: int, ms: int = 420) -> int:
    """Anima una cifra cuando cambia de valor; la primera vez aparece puesta sin salto."""
    valor = int(valor or 0)
    if quieto(estado):
        return valor
    ahora, marcas = pygame.time.get_ticks(), estado.setdefault('_fin_cifras', {})
    marca = marcas.get(que)
    if marca is None or marca[1] != valor:
        marca = marcas[que] = (marca[1] if marca else valor, valor, ahora)
    k = min(1.0, max(0.0, (ahora - marca[2]) / max(1, ms)))
    return round(marca[0] + (valor - marca[0]) * (1.0 - (1.0 - k) ** 3))


def rects_pestanas() -> dict:
    return {c: pygame.Rect(24 + i * 154, 60, 148, 36) for i, (c, _t) in enumerate(PESTANAS)}


def dibujar_pestanas(screen, actual: str, mouse_pos) -> None:
    """Pestañas clásicas (usadas por Objetivos fuera del mundo salmón)."""
    rs = rects_pestanas()
    M.pestanas(screen, [(c, t, rs[c]) for c, t in PESTANAS], actual, mouse_pos, px=17, grupo='finanzas')


def cabecera(screen, estado: dict, actual: str, mouse_pos, titulo: str,
             r_volver=M.R_VOLVER, detalle: str = '', extra_btn: Optional[tuple] = None,
             edicion: str = '') -> None:
    """Cabecera de prensa económica salmón compartida por Resumen, Contratos, Patrocinios y Movimientos.
    Incluye escudo, título de edición, detalle en vivo, botón opcional (p. ej. Comparar), VOLVER y pestañas."""
    mundo.fondo(screen, SECCION)
    mi = estado.get('mi_equipo')
    letra_fondo = mundo.letra(SECCION)

    # Escudo y nombre de la sección como cabecera de diario
    M.insignia(screen, mi, (46, 29), 44)
    d_tit = M.texto(screen, titulo, (76, 31), 40, 'titulo', letra_fondo, 'midleft', 440, 26)

    # Botón VOLVER y, si aplica, un botón secundario a su izquierda (p. ej. COMPARAR)
    rv = pygame.Rect(r_volver)
    M.boton(screen, rv, "VOLVER", rv.collidepoint(mouse_pos))
    fin_der = rv.x - 14
    if extra_btn is not None:
        r_ext, txt_ext = extra_btn
        re = pygame.Rect(r_ext)
        M.boton(screen, re, txt_ext, re.collidepoint(mouse_pos), px=17)
        fin_der = min(fin_der, re.x - 14)

    # Detalle de la edición (liga, temporada o cifras clave) a la derecha del título
    if detalle and fin_der > d_tit.right + 30:
        pygame.draw.line(screen, LINEA, (d_tit.right + 14, 14), (d_tit.right + 14, 44), 2)
        M.texto(screen, detalle, (d_tit.right + 26, 30), 18, 'negrita', SEPIA, 'midleft',
                fin_der - d_tit.right - 34, minimo(14))

    # Doble filete editorial separando cabecera y pestañas
    pygame.draw.line(screen, M.TINTA, (24, 53), (1256, 53), 2)
    pygame.draw.line(screen, LINEA, (24, 56), (1256, 56), 1)

    # Pestañas de sección de periódico sobre una regla gruesa continua
    rs = rects_pestanas()
    for clave, t in PESTANAS:
        r, aqui = rs[clave], clave == actual
        navegacion.registrar(r, t, pestana='finanzas', activa=aqui)
        encima = r.collidepoint(mouse_pos)
        if aqui:
            pygame.draw.rect(screen, M.TINTA, r)
            pygame.draw.rect(screen, mundo.acento(SECCION), (r.x, r.y, r.width, 4))
            M.texto(screen, t, (r.centerx, r.centery + 2), 24, 'titulo', M.PAPEL, 'center', r.width - 12, 18)
        else:
            r_in = pygame.Rect(r.x, r.y + 4, r.width, r.height - 4)
            pygame.draw.rect(screen, M.PAPEL if encima else CREMA, r_in)
            pygame.draw.rect(screen, M.TINTA if encima else LINEA, r_in, 1)
            M.texto(screen, t, (r_in.centerx, r_in.centery + 1), 21, 'titulo',
                    M.TINTA if encima else SEPIA, 'center', r.width - 12, 16)
    pygame.draw.rect(screen, M.TINTA, (24, 95, 1232, 3))

    if edicion:
        M.texto(screen, edicion, (1256, 78), 16, 'negrita', SEPIA, 'midright', 450, minimo(14))


def hoja_prensa(screen, rect, color: tuple = M.PAPEL, elegida: bool = False,
                barra_top: bool = True) -> pygame.Rect:
    """Hoja del periódico con sombra dura salmón y filete superior negro opcional."""
    r = mundo.hoja(screen, SECCION, rect, color, elegida)
    if barra_top and not elegida:
        pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 4))
    return r


def ritmo_caja(estado: dict, c: dict) -> dict:
    """Calcula el ritmo neto por fecha y cuántas fechas aguanta el club antes del mínimo o de quedar en rojo."""
    restantes = int(c.get('restantes', 0) or 0)
    saldo = int(c.get('saldo', 0) or 0)
    proy = int(c.get('proyeccion', saldo) or 0)
    deuda = int(c.get('deuda', 0) or 0)
    minimo_req = int(c.get('minimo', 0) or 0)

    # Flujo operativo esperado por fecha (sin contar la devolución puntual del espaldarazo al cierre)
    if restantes > 0:
        flujo = round((proy + deuda - saldo) / restantes)
    else:
        flujo = 0

    aguante_min = None
    aguante_cero = None
    if flujo < 0:
        gasto_j = abs(flujo)
        aguante_min = max(0, (saldo - minimo_req) // gasto_j) if saldo >= minimo_req else 0
        aguante_cero = max(0, saldo // gasto_j) if saldo >= 0 else 0

    ult = (c.get('rescate') or {}).get('ultimatum')
    if ult:
        q = int(ult.get('restantes', 0) or 0)
        resumen = f"Ultimátum financiero: queda{'n' if q != 1 else ''} {q} fecha{'s' if q != 1 else ''} para salir del rojo."
        urgente = True
    elif saldo < 0:
        quedan_res = max(0, F.JORNADAS_ROJO_VENTA - int(c.get('en_rojo', 0) or 0))
        resumen = f"En rojo: queda{'n' if quedan_res != 1 else ''} {quedan_res} fecha{'s' if quedan_res != 1 else ''} antes del rescate."
        urgente = True
    elif restantes == 0:
        resumen = "Temporada cerrada: no quedan jornadas de liga."
        urgente = proy < minimo_req
    elif flujo >= 0:
        if proy >= minimo_req:
            resumen = f"A este ritmo sumas +{dinero(flujo)} por fecha: aguantas de sobra."
            urgente = False
        else:
            resumen = f"Sumas +{dinero(flujo)}/fecha, pero la deuda te deja corto al cierre."
            urgente = True
    else:
        if aguante_cero is not None and aguante_cero < restantes:
            resumen = f"Pierdes {dinero(abs(flujo))}/fecha: entras en rojo en {aguante_cero + 1} fecha{'s' if aguante_cero else ''}."
            urgente = True
        elif aguante_min is not None and aguante_min < restantes:
            resumen = f"Pierdes {dinero(abs(flujo))}/fecha: aguantas {aguante_min} fechas sobre el mínimo."
            urgente = True
        elif proy < minimo_req:
            resumen = f"Pierdes {dinero(abs(flujo))}/fecha y la deuda te deja corto al cierre."
            urgente = True
        else:
            resumen = f"Pierdes {dinero(abs(flujo))}/fecha, pero te alcanza hasta el cierre."
            urgente = False

    return {'flujo': flujo, 'aguante_min': aguante_min, 'aguante_cero': aguante_cero,
            'resumen': resumen, 'urgente': urgente}


def grafica_caja(screen, r: pygame.Rect, estado: dict, c: dict, avance: float = 1.0) -> None:
    """Curva de la caja durante la temporada (en tinta) y línea punteada hasta el cierre, como en la portada."""
    try:
        from alpha_football.ui.hub_secciones import serie_caja
        serie = serie_caja(estado)
    except Exception as e:
        logger.error(f"No se pudo reconstruir la serie de caja: {e}")
        serie = [int(c.get('saldo', 0) or 0)]
    if not serie:
        serie = [int(c.get('saldo', 0) or 0)]
    if len(serie) == 1:
        serie = serie * 2

    etq_w = 78
    total_j = max(1, int(c.get('jugados', 0) or 0) + int(c.get('restantes', 0) or 0))
    frac_hoy = max(0.16, min(1.0, int(c.get('jugados', 0) or 0) / total_j))
    hoy_x = r.x + round((r.width - etq_w) * frac_hoy)
    fin_x = r.right - etq_w

    proy = int(c.get('proyeccion', serie[-1]) or 0)
    min_req = int(c.get('minimo', 0) or 0)
    alto = max(*serie, proy, min_req, 0)
    bajo = min(*serie, proy, min_req, 0)
    margen = (alto - bajo or 1) * 0.14
    alto += margen
    bajo -= margen * 0.35

    def y_de(v: float) -> int:
        return round(r.bottom - (v - bajo) / (alto - bajo or 1) * r.height)

    pts = [(r.x + (hoy_x - r.x) * i / (len(serie) - 1), y_de(v)) for i, v in enumerate(serie)]
    cero_y = max(r.y + 4, min(r.bottom - 2, y_de(0)))

    # Área sombreada bajo la curva real y eje de cero
    M.poligono(screen, [(r.x, cero_y), *pts, (hoy_x, cero_y)], SALMON_MEDIO)
    pygame.draw.line(screen, M.TINTA, (r.x, cero_y), (fin_x + 4, cero_y), 2)

    # Línea punteada del mínimo exigido por la directiva
    y_min = y_de(min_req)
    if min_req > 0:
        for x in range(r.x, fin_x, 12):
            pygame.draw.line(screen, M.ROJO, (x, y_min), (min(fin_x, x + 6), y_min), 2)
        M.texto(screen, "mínimo", (fin_x + 8, max(r.y + 10, min(r.bottom - 10, y_min))),
                15, 'negrita', M.ROJO, 'midleft', etq_w - 8, minimo(14))

    # Proyección punteada hasta el cierre (animada suavemente con `avance`)
    malo = proy < min_req or proy < 0
    color_proy = M.ROJO if malo else M.TINTA
    fin_anim = hoy_x + (fin_x - hoy_x) * max(0.05, min(1.0, avance))
    y_cierre = y_de(proy)
    if fin_anim - hoy_x > 6:
        pasos = 18
        for i in range(0, pasos, 2):
            a, b = i / pasos, min(1.0, (i + 1) / pasos)
            xa = hoy_x + (fin_anim - hoy_x) * a
            xb = hoy_x + (fin_anim - hoy_x) * b
            ya = y_de(serie[-1] + (proy - serie[-1]) * a * avance)
            yb = y_de(serie[-1] + (proy - serie[-1]) * b * avance)
            pygame.draw.line(screen, color_proy, (xa, ya), (xb, yb), 3)

    # Trazo real de la temporada y marcadores
    for p0, p1 in zip(pts, pts[1:]):
        pygame.draw.line(screen, M.TINTA, p0, p1, 5)
    pygame.draw.circle(screen, M.TINTA, (round(pts[-1][0]), round(pts[-1][1])), 8)
    pygame.draw.circle(screen, M.PAPEL, (round(pts[-1][0]), round(pts[-1][1])), 4)

    y_hoy_txt = round(pts[-1][1]) + (18 if proy >= serie[-1] else -18)
    y_hoy_txt = max(r.y + 10, min(r.bottom - 10, y_hoy_txt))
    M.texto(screen, "hoy", (round(pts[-1][0]) + 10, y_hoy_txt), 15, 'negrita', M.TINTA, 'midleft', 48, minimo(14))

    if avance >= 0.95:
        pygame.draw.circle(screen, color_proy, (fin_x, y_cierre), 6)
        yc_txt = max(r.y + 10, min(r.bottom - 10, y_cierre))
        if min_req > 0 and abs(yc_txt - y_min) < 18:
            yc_txt = max(r.y + 10, y_min - 18) if y_cierre <= y_min else min(r.bottom - 10, y_min + 18)
        M.texto(screen, "al cierre", (fin_x + 12, yc_txt), 15, 'negrita', color_proy, 'midleft', etq_w - 12, minimo(14))


def club_en_texto(estado: dict, texto: str):
    """Encuentra el club mencionado dentro de un concepto de transacción (para dibujar su escudo)."""
    if not texto:
        return None
    cache = estado.get('_fin_clubes_idx')
    liga = estado.get('liga')
    firma = (id(liga), id(estado.get('mi_equipo')))
    if not cache or cache[0] != firma:
        lista = []
        vistos = set()
        for clave in ('primera_division', 'segunda_division'):
            for lg in (estado.get(clave) or {}).values():
                for eq in getattr(lg, 'equipos', []) or []:
                    if eq.nombre and eq.nombre not in vistos:
                        vistos.add(eq.nombre)
                        lista.append((eq.nombre, eq))
        mi = estado.get('mi_equipo')
        if mi and getattr(mi, 'nombre', None) and mi.nombre not in vistos:
            lista.append((mi.nombre, mi))
        # Ordena por longitud descendente para evitar falsos positivos parciales
        lista.sort(key=lambda x: -len(x[0]))
        cache = estado['_fin_clubes_idx'] = (firma, lista)
    for nombre, eq in cache[1]:
        if nombre in texto:
            return eq
    return None


def abrir(estado: dict, clave: str) -> str:
    """La pantalla de una pestaña (o de un botón «arréglalo»), con lo que esa pantalla espera."""
    for k in ('historial_trans_abierto', 'historial_trans_scroll', 'espaldarazo_abierto', 'espaldarazo_sel',
              'espaldarazo_msg', 'patro_msg', 'patro_confirma', 'objetivos_reglas_abierto'):
        estado.pop(k, None)
    if clave == 'movimientos':
        estado['historial_trans_abierto'], estado['historial_trans_scroll'] = True, 0
        return 'finanzas_screen'
    if clave in ('contratos', 'plantilla'):
        if clave == 'contratos':
            if 'contratos_scroll' not in estado:     # la primera vez: el que antes se queda sin contrato
                estado['plantilla_sel'] = None
            estado['contratos_finanzas'] = True
        else:
            estado.pop('contratos_finanzas', None)
        estado['plantilla_tab'] = 'contratos' if clave == 'contratos' else 'jugadores'
        return 'plantilla_screen'
    if clave == 'equipo':
        estado['team_contexto'] = 'carrera'
        return 'team_screen'
    return {'resumen': 'finanzas_screen', 'objetivos': 'objetivos_screen', 'patrocinios': 'patrocinios_screen',
            'buscador': 'buscador_screen', 'cantera': 'cantera_screen', 'copa': 'copa_screen',
            'copa_nac': 'copa_nacional_screen'}[clave]


def evento_pestana(ev, actual: str) -> Optional[str]:
    """La pestaña que pide este evento (clic, Tab o Mayús+Tab); None si no pide otra. LB/RB llegan como clic."""
    claves = [c for c, _t in PESTANAS]
    if ev.type == pygame.KEYDOWN and ev.key == pygame.K_TAB:
        paso = -1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1
        return claves[(claves.index(actual) + paso) % len(claves)]
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        return next((c for c, r in rects_pestanas().items() if c != actual and r.collidepoint(ev.pos)), None)
    return None


def puesto(liga, mi) -> int:
    orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
    return next((i + 1 for i, e in enumerate(orden) if e is mi or e.id == mi.id), len(orden))


def cuentas(estado: dict) -> dict:
    """Las cifras de hoy. `gastable` es lo que se puede gastar sin romper el saldo mínimo (ni hoy ni al cierre),
    y 0 si ya no hay hueco de sueldos, la caja está en rojo o la liga sancionó al club."""
    mi, liga = estado['mi_equipo'], estado['liga']
    obj = D.definir_objetivo(estado) or {}
    saldo, masa = int(mi.balance), F.masa_salarial(mi, estado)
    tope, minimo = int(obj.get('tope_salarial', 0) or 0), int(obj.get('saldo_minimo', 0) or 0)
    from alpha_football import economia as ECO
    es_est = ECO.estricta(estado)
    deuda = ECO.deuda_estimada(estado) if es_est else D.deuda_espaldarazo(estado)
    n = max(1, int(getattr(liga, 'num_jornadas', 10) or 10))
    mios = [p for p in getattr(liga, 'calendario', []) or [] if mi.id in (p.local_id, p.visitante_id)]
    jugados = sum(1 for p in mios if p.jugado)
    restantes = max(0, n - jugados)
    locales = sum(1 for p in mios if not p.jugado and p.local_id == mi.id) if mios else restantes // 2
    base = F.base_ingresos(mi, getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1)
    try:
        from alpha_football import patrocinios as P
        patro = P.cobro_jornada(estado)
        libres = sum(1 for esp, _w in P.ESPACIOS if not P.datos(estado)['contratos'].get(esp))
    except Exception as e:
        logger.error(f"No se pudieron leer los patrocinios: {e}")
        patro, libres = int(base * F.PATROCINIO_FRAC / n), 0
    # las mismas cuentas que finanzas.procesar_jornada, suponiendo empates en casa
    taquilla = int(base * F.TAQUILLA_FRAC / max(1, n / 2)) * locales
    camisetas = F.ingreso_anual_camisetas(estado) // n
    mantenimiento = 0
    try:
        from alpha_football import ciudad
        taquilla = int(taquilla * ciudad.factor(estado, 'taquilla'))
        patro = int(patro * ciudad.factor(estado, 'patrocinio'))
        mantenimiento = ciudad.mantenimiento_anual(estado)
    except Exception as e:
        logger.error(f"No se pudo contar la ciudad deportiva: {e}")
    proyeccion = saldo + (patro + camisetas - masa // n - mantenimiento // n) * restantes + taquilla - deuda
    if ECO.realista(estado):
        proyeccion += ECO.ajuste_proyeccion(estado, saldo, restantes, n)
    sancion = None
    try:
        from alpha_football import sancion_liga as SL
        sancion = SL.activa(estado)
    except Exception as e:
        logger.error(f"No se pudo leer la sanción de la liga: {e}")
    rescate_info = {'activo': False, 'deuda': 0, 'cuota': 0, 'cuotas_restantes': 0,
                    'bolsa_ventas': 0, 'pago_hoy': 0, 'sin_recargo': False, 'bloqueo_sueldo': False, 'ultimatum': None}
    try:
        from alpha_football import rescate as RES
        rescate_info = RES.info(estado)
    except Exception as e:
        logger.error(f"No se pudo leer el estado de rescate: {e}")
    libre = tope - masa if tope else 0
    en_rojo = int((estado.get('datos_carrera') or {}).get('jornadas_en_rojo', 0) or 0)
    gastable = max(0, min(saldo - minimo, proyeccion - minimo))
    if rescate_info.get('activo'):
        gastable = min(gastable, int(rescate_info.get('bolsa_ventas', 0) or 0))
    ce = ECO.cuentas_estrictas(estado) if es_est else {}
    if es_est:
        margen_70 = int(ce.get('margen_fichar', 0) or 0)
        if sancion:
            motivo = "La liga te prohíbe fichar esta temporada."
            gastable = 0
        elif saldo < 0:
            motivo = "Estás en rojo: primero vende."
            gastable = 0
        elif margen_70 <= 0:
            motivo = f"Límite del {int(round(ECO.TOPE_COSTO_PLANTILLA * 100))} % alcanzado ({ce.get('porcentaje', 0):.0f} %): primero vende."
            gastable = 0
        else:
            max_caja = int(gastable / (1.0 + ECO.COMISION_COMPRA))
            max_70 = int(margen_70 / (1.0 / ECO.AMORT_MAX_ANIOS + ECO.COMISION_COMPRA))
            gastable = max(0, min(max_caja, max_70))
            if rescate_info.get('activo'):
                motivo = f"Rescate ({dinero(rescate_info['deuda'])}): solo ventas ({dinero(rescate_info['bolsa_ventas'])})."
            elif not gastable:
                motivo = "Te dejaría bajo el mínimo o sobre el 70 %."
            else:
                motivo = "Incluye 10 % de comisión y respeta el límite del 70 %."
    else:
        if sancion:
            motivo = "La liga te prohíbe fichar esta temporada."
        elif saldo < 0:
            motivo = "Estás en rojo: primero vende."
        elif tope and libre <= 0:
            motivo = "No te cabe ni un sueldo más."
        elif rescate_info.get('activo'):
            motivo = f"Rescate ({dinero(rescate_info['deuda'])}): solo ventas ({dinero(rescate_info['bolsa_ventas'])})."
        elif not gastable:
            motivo = "Gastar ahora te deja bajo el saldo mínimo."
        else:
            motivo = "Sin bajar del saldo mínimo."
        if sancion or saldo < 0 or (tope and libre <= 0):
            gastable = 0
    jugadores = getattr(mi, 'jugadores', []) or []
    return {'obj': obj, 'saldo': saldo, 'masa': masa, 'tope': tope, 'libre': libre, 'minimo': minimo, 'deuda': deuda,
            'jugados': jugados, 'restantes': restantes, 'puesto': puesto(liga, mi), 'meta': int(obj.get('pos_max', 99)),
            'proyeccion': proyeccion, 'gastable': gastable, 'motivo': motivo, 'sancion': sancion,
            'rescate': rescate_info, 'estricta': ce,
            'vencen': sum(1 for j in jugadores if int(getattr(j, 'contrato_anios', 2) or 0) <= 1
                          and not getattr(j, 'prestamo', None)),
            'patro_libres': libres, 'mantenimiento': mantenimiento, 'en_rojo': en_rojo}


def veredicto(estado: dict, c: dict) -> tuple:
    """(nivel 'bien'|'ojo'|'peligro', titular, por qué): qué pasaría si la temporada cerrara hoy."""
    ult_fin = (c.get('rescate') or {}).get('ultimatum')
    if ult_fin:
        q = int(ult_fin.get('restantes', 0) or 0)
        return ('peligro', "Peligro: ultimátum financiero.",
                f"No hay más rescates. Te queda{'n' if q != 1 else ''} {q} jornada{'s' if q != 1 else ''} para salir del rojo o te echan.")
    ped = D.pedido_activo(estado)
    if ped and ped.get('tipo') == 'ultimatum':
        quedan = max(0, int(ped.get('hasta', 0)) - c['jugados'])
        sumados = int(estado['mi_equipo'].puntos) - int(ped.get('puntos_ini', 0))
        return ('peligro', "Peligro: tienes un ultimátum.",
                f"Llevas {sumados} de {ped.get('puntos')} puntos y quedan {quedan} partidos. Si no llegas, te echan.")
    jugado = c['jugados'] > 0
    causas = []
    if jugado and c['puesto'] > c['meta']:
        causas.append(f"vas {c['puesto']}º y piden {c['meta']}º")
    if c['tope'] and c['masa'] > c['tope']:
        causas.append(f"te pasas del tope en {dinero(c['masa'] - c['tope'])}")
    if c['saldo'] - c['deuda'] < c['minimo']:
        causas.append(f"te faltan {dinero(c['minimo'] - c['saldo'] + c['deuda'])} para el saldo mínimo")
    if not causas:
        if not jugado:
            return 'bien', "Aún no rueda el balón: nada que temer.", "Las finanzas están en regla. La liga, por ver."
        return 'bien', "Vas cumpliendo: hoy tu puesto está a salvo.", "Liga y finanzas, como las pide la directiva."
    dc = estado.get('datos_carrera') or {}
    previo = bool(dc.get('advertencia_dt'))
    # el mismo criterio que directiva.evaluar_temporada
    echan = previo or (jugado and D.es_catastrofico(estado, c['puesto'], c['meta']))
    if echan and not (jugado and D._desciende(estado, c['puesto'])):
        credito = dc.get('credito_titulo') == int(estado.get('temporada', 1) or 1)
        if credito or (not previo and D.confianza(estado) >= D.CONFIANZA_PERDON):
            echan = False
    porque = D._lista(causas)
    porque = porque[:1].upper() + porque[1:] + "."
    if echan:
        return 'peligro', "Peligro: si cierra hoy, te echan.", porque
    return 'ojo', "Cuidado: hoy te ganarías una advertencia.", porque


def alertas(estado: dict, c: dict) -> list:
    """[(qué pasa, texto del botón, adónde)] de lo más urgente a lo menos. Siempre hay al menos una línea."""
    out = []
    res = c.get('rescate') or {}
    if res.get('ultimatum'):
        q = int(res['ultimatum'].get('restantes', 0) or 0)
        out.append((f"Ultimátum financiero: {q} jornada{'s' if q != 1 else ''} para salir del rojo o despido.",
                    "VENDER", 'contratos'))
    elif c['saldo'] < 0:
        out.append((f"En rojo: {c['en_rojo']} de {F.JORNADAS_ROJO_VENTA} jornadas. A la cuarta entra el rescate del presidente.",
                    "VENDER", 'contratos'))
    if res.get('activo'):
        out.append((f"Rescate pendiente: debes {dinero(res['deuda'])} ({res['cuotas_restantes']} cuotas). Solo fichas con ventas.",
                    "", ''))
    if c['sancion']:
        out.append(("La liga te sancionó: nada de fichajes, libres ni préstamos.", "", ''))
    if c['tope'] and c['masa'] > c['tope']:
        out.append((f"Te pasas del tope salarial en {dinero(c['masa'] - c['tope'])}.", "VER CONTRATOS", 'contratos'))
    if c['saldo'] >= 0 and c['proyeccion'] < c['minimo']:
        out.append((f"Cerrarías {dinero(c['minimo'] - c['proyeccion'])} por debajo del saldo mínimo.", "VENDER",
                    'contratos'))
    if c['vencen']:
        n = c['vencen']
        out.append((f"{n} {'jugador se va' if n == 1 else 'jugadores se van'} gratis al acabar la temporada.",
                    "RENOVAR", 'contratos'))
    if c['patro_libres']:
        n = c['patro_libres']
        out.append((f"{n} {'espacio' if n == 1 else 'espacios'} sin patrocinador: plata que no entra.",
                    "PATROCINIOS", 'patrocinios'))
    if not out:
        out.append(("Nada urgente. Disfruta, que dura poco.", "FICHAR" if c['gastable'] else "",
                    'buscador' if c['gastable'] else ''))
    return out
