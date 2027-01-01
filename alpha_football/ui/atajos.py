# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — BARRA DE ATAJOS (footer global)
v0.6.0.4: teclas dibujadas (ui/teclas.py), pocas por pantalla, y Espacio para el botón rojo; la lista entera sale en la ayuda.
v3.6.0: registro central de los atajos de teclado de cada pantalla. main.py dibuja la barra
al pie (franja de 22 px en y = 698) después del render de cada pantalla, salvo en las que
tienen su propia ayuda (SIN_BARRA). Toda entrada incluye "H Ayuda" (overlay: sub-proyecto 8).
"""
from __future__ import annotations

import logging
import pygame

from alpha_football.ui import botones_mando as PAD

logger = logging.getLogger(__name__)

R_BARRA = pygame.Rect(0, 698, 1280, 22)
SIN_BARRA = {'menu', 'match_screen'}
POR_DEFECTO = "H Ayuda · ESC Volver"

# v3.6.0: atajos reales de cada pantalla (leídos de sus KEYDOWN). Formato "Tecla Acción · ... · H Ayuda".
ATAJOS = {
    'league_screen': "1-5 Sección · E Equipo · P Plantilla · D +1 Día · K Ir a · N Noticias · M Correo · S Guardar · R Resultados · C Cerrar · O Opciones · J Jugar · H Ayuda · ESC Salir",
    'copa_screen': "1-4 Pestañas · ← → Fecha/Pestaña · C Copa · H Ayuda · ESC Volver",   # v3.8.0; v0.4.26.0: sin "R Simular resto"
    'copa_nacional_screen': "← → País · P Mi país · H Ayuda · ESC Volver",
    'momento_screen': "Enter Siguiente · ESC Saltar · H Ayuda",
    'momentos_screen': "Flechas Elegir · Enter Volver a ver · V Ficha · RePág AvPág Página · H Ayuda · ESC Volver",
    'rivales_screen': "↑ ↓ RePág AvPág Rival · V Ficha · H Ayuda · ESC Volver",
    'career_screen': "↑ ↓ Desplazar · V Ficha · L Logros · R Rivales · B Libro · H Ayuda · ESC Volver",
    'team_screen': "Enter Elegir · T Tácticas · P Órdenes · C Capitán · A Auto · V Ficha · X Comparar · R Reservas · [ ] Dibujo · - = Estilo · , . Mentalidad · H Ayuda · ESC Atrás",
    'options_screen': "Enter Elegir · + − Música · M Silenciar · Ctrl+S Otra canción · H Ayuda · ESC Volver",
    'prepartido_screen': "1-4 Opción · 5-7 Táctica · ↑ ↓ Mover · Enter Elegir · V Estadio · H Ayuda · ESC Volver",
    'ofertas_screen': "Tab Sección · ↑ ↓ ← → Mover · A Aceptar · R Rechazar · C Contraofertar · V Ficha · Enter Elegir · H Ayuda · ESC Volver",
    'stats_screen': "↑ ↓ RePág AvPág Jugador · Enter Ficha · Tab Tabla · L Liga · T Mi equipo · H Ayuda · ESC Volver",
    'save_slots_screen': "↑ ↓ Slot · Enter Guardar/Cargar · Supr Borrar · H Ayuda · ESC Volver",
    'resumen_temporada_screen': "Enter Empezar temporada · H Ayuda",
    'edit_screen': "Tab Pestaña · ↑ ↓ Lista · → Plantilla · ← Clubes · Ctrl+S Guardar · Ctrl+Z Deshacer · Enter Confirmar texto · H Ayuda · ESC Menú",
    'promo_releg_screen': "Enter Continuar · H Ayuda · ESC Continuar",
    'otras_ligas_screen': "↑ ↓ País · ← → División · C Copas · H Ayuda · ESC Volver",   # v3.8.0
    'plantilla_screen': "Enter Ficha · X Comparar · Tab Pestaña · F Línea · C Curso · B Capitán · N Dorsal · T Vender · R Renovar · P Prestar · L Liberar · V Ficha · S Orden · H Ayuda · ESC Atrás",
    'cantera_screen': "Tab Pestaña · Flechas Mover · S Subir · P Plan · T Prestar · C Contrato · D Decidir · L Liberar · H Ayuda · ESC Volver",
    'estadio_screen': "← → Girar · ↑ ↓ Elegir · Enter Aceptar · R Renombrar · 1-5 Niveles · H Ayuda · ESC Volver",
    'ciudad_screen': "← ↑ ↓ → Edificio y ficha · Enter Bajar/Construir · C Construir · N Nivel siguiente · X Especialidad · E Encargado · S Suceso · V Ver estadio · H Ayuda · ESC Volver",
    'crecimiento_screen': "Tab Vista · Flechas Elegir · Enter Ir a mejorarlo · H Ayuda · ESC Volver",
    'calendario_screen': "← → Mes · Clic en un día Simular hasta ahí · O Opciones · H Ayuda · ESC Volver",   # v0.4.14.1
    'buscador_screen': "↑ ↓ Jugador · V o Enter Ficha · Tab Sección · Clic en una nota Quitarla · H Ayuda · ESC Volver",
    'mira_screen': "Tab Sección · 1-6 Lista · ↑ ↓ Trato · Enter Seguir · A Aceptar · C Pedir más · R Rechazar / Retirarme · V Ficha · H Ayuda · ESC Volver",
    'favoritos_screen': "Tab Sección · 1-6 Lista · Flechas Jugador · V Ficha · Enter Negociar · Supr Quitar · H Ayuda · ESC Volver",
    'historial_pases_screen': "Tab Sección · ← → General/Propio · ↑ ↓ RePág AvPág Pase · V o Enter Ficha · H Ayuda · ESC Volver",
    'ojeador_screen': "Tab Sección · ← → Informe · Enter Fichar · V Ficha · F Favorito · H Ayuda · ESC Volver",
    'objetivos_screen': "Tab Pestaña · I Reglas · H Ayuda · ESC Volver",
    'correo_screen': "↑ ↓ Mensaje · Enter Ir / Decidir · → Responder · V Ficha · RePág AvPág Texto · O Opciones · H Ayuda · ESC Volver",   # v0.4.27.0
    'chat_screen': "↑ ↓ Persona · Enter Responder / Ir · ← → Respuesta · V Ficha · Supr Borrar chat · RePág AvPág Conversación · O Opciones · H Ayuda · ESC Volver",
    'notificaciones_screen': "Flechas Elegir · Enter Abrir · V Ficha · O Opciones · H Ayuda · ESC Volver",   # v0.4.10.0
    'noticias_screen': "↑ ↓ Noticia · RePág AvPág Saltar · Enter Ver ficha / Ir al botón · F Favorito (en la ficha) · O Opciones · H Ayuda · ESC Volver",   # v0.4.27.0
    'despido_screen': "← → Club · Enter Aceptar · H Ayuda",
    'finanzas_screen': "Tab Pestaña · T Movimientos · Z Camisetas · P Pagar rescate · Enter Elegir · H Ayuda · ESC Volver",   # v0.4.27.0
    'patrocinios_screen': "Tab Pestaña · ← → Espacio · ↑ ↓ Oferta · F Firmar · P Prima · 1 2 Negociar · R Rechazar · X Rescindir · H Ayuda · ESC Volver",
    'negociacion_screen': "← → Tab Botón · Enter Pulsar · 0-9 Monto · V Ficha · F Favorito · H Ayuda · ESC Cancelar",
    'contrato_dt_screen': "↑ ↓ Oferta · Enter Aceptar · R Rechazar renovación · H Ayuda · ESC Volver",
    'veredicto_screen': "Enter Continuar · H Ayuda",
    'gala_balon_screen': "Enter Continuar · H Ayuda",   # v0.4.17.0
    'economia_screen': "1 2 3 Elegir · Flechas Mover · Enter Aceptar · H Ayuda · ESC Decidir luego",
    'tecnico_screen': "Flechas Mover · Enter Elegir · A Al azar · G Guardar · H Ayuda · ESC Volver",
    'ofertas_dt_screen': "↑ ↓ Oferta · ← → Botón · Enter Pulsar · V Ficha · H Ayuda · ESC Volver",
    'torneo_libre_screen': "Flechas Mover · Enter Elegir · H Ayuda · ESC Volver",
    'crear_club': "Flechas Mover · Enter Elegir · Tab Campo · S Sorpréndeme · F Fundar ya · H Ayuda · ESC Volver",
    'historia_screen': "Enter Ir a la decisión · ← → Elegir · 1 2 3 Decidir · H Ayuda · ESC Volver",
    'libro_screen': "↑ ↓ Historia · ← → Capítulo · H Ayuda · ESC Volver",
    'retos_screen': "Flechas Mover · Enter Elegir · H Ayuda · ESC Volver",
    'album_screen': "1 2 3 Pestaña · ↑ ↓ RePág AvPág Jugador · Enter Ficha · V Ficha de hoy · F Filtro · C Club · S Orden · ← → Cambiar · H Ayuda · ESC Volver",
}

# Pantallas sin barra al pie: sus teclas están dibujadas en los botones, pero el control y la ayuda también las necesitan
SIN_LETRERO = {
    'match_screen': "V Velocidad · T Táctica · R Rival · P Pausa · 1-5 Mentalidad · 6-8 Consejos del segundo · Enter Seguir · H Ayuda",
    'menu': "Flechas Mover · Enter Elegir · H Ayuda · ESC Volver",
}
MENU = {'load_slots': "↑ ↓ Partida · Enter Cargar · C Copias · Supr Borrar · H Ayuda · ESC Volver",
        'select_team': "Flechas Mover · Enter Elegir · C Crear mi club · H Ayuda · ESC Volver"}
# M y O aquí no abren el correo ni las opciones
SIN_ATAJOS_GLOBALES = {'menu', 'match_screen', 'prepartido_screen', 'options_screen', 'edit_screen',
                       'buscador_screen', 'despido_screen', 'veredicto_screen', 'contrato_dt_screen',
                       'resumen_temporada_screen', 'promo_releg_screen', 'save_slots_screen',
                       'negociacion_screen', 'gala_balon_screen', 'tecnico_screen', 'economia_screen', 'torneo_libre_screen', 'retos_screen'}
# Teclas que con el control sobran: el foco ya está en su botón
SIN_BOTON = {'ofertas_screen': ('A',), 'league_screen': ('J',)}

# La plantilla cambia de atajos con su pestaña (y con la ficha o la ventana del curso abiertas)
PLANTILLA = {
    'ficha': "X Comparar · R Renovar · T Vender · P Préstamo · C Curso · L Liberar · H Ayuda · ESC Cerrar",
    'curso': "↑ ↓ Alumno · Flechas Mover · Enter Elegir · H Ayuda · ESC Cancelar",
    'entrenamiento': "1 2 3 Semana · Flechas Mover · Enter Cambiar · C Curso · Tab Pestaña · H Ayuda · ESC Volver",
    'contratos': "↑ ↓ Jugador · Enter Ficha · X Comparar · R Renovar · T Transferible · P Préstamo · L Liberar · Tab Pestaña · H Ayuda · ESC Volver",
    'dorsal': "Flechas Mover · 0-9 Teclear el número · Enter Elegir · H Ayuda · ESC Cancelar",
    'prestamos': "↑ ↓ Desplazar · Enter Elegir · Tab Pestaña · H Ayuda · ESC Volver",
}


def _parte_plantilla(estado: dict) -> str:
    return ('dorsal' if estado.get('plantilla_dorsal') is not None else 'ficha' if estado.get('plantilla_ficha') else 'curso' if estado.get('entreno_curso')
            else estado.get('plantilla_tab') or 'jugadores')


# Al empezar la carrera solo se firma: ni se rechaza una renovación ni hay a dónde volver.
CONTRATO_DT = {'alta': "← → Contrato · Enter Firmar · H Ayuda",
               'renovacion': "← → Oferta · Enter Aceptar · R Rechazar renovación · H Ayuda · ESC Volver",
               'ver': "H Ayuda · ESC Volver"}


def _modo_contrato(estado: dict) -> str:
    from alpha_football.ui.contrato_dt_screen import modo
    return modo(estado)


DE_NEGOCIACIONES = ('buscador_screen', 'mira_screen', 'favoritos_screen', 'ofertas_screen', 'historial_pases_screen', 'ojeador_screen', 'negociacion_screen')


def base(nombre_pantalla: str, estado: dict) -> str:
    """Los atajos de la pantalla cuando no tiene nada abierto encima."""
    if nombre_pantalla == 'league_screen' and estado.get('hub_tab', 'inicio') != 'inicio':
        return ATAJOS['league_screen'].replace("ESC Salir", "ESC Inicio")
    return ATAJOS.get(nombre_pantalla) or SIN_LETRERO.get(nombre_pantalla) or POR_DEFECTO


def texto(nombre_pantalla: str, estado: dict, completo: bool = False) -> str:
    """Los atajos de la pantalla en lo que se está usando: teclado o control. `completo`: todos, para la ayuda."""
    if (estado or {}).get('dispositivo') in NOMBRES_MANDO:
        return texto_mando(nombre_pantalla, estado, completo)
    return texto_teclado(nombre_pantalla, estado)


def texto_teclado(nombre_pantalla: str, estado: dict) -> str:
    """v3.6.0: texto de la barra para la pantalla (por defecto "H Ayuda · ESC Volver")."""
    try:
        estado = estado or {}
        if estado.get('salto'):
            return "↑ ↓ Elegir · Enter Abrir · ESC Cerrar"
        if estado.get('comparar'):
            return "Clic Elegir · Tab Plantilla o favoritos · RePág AvPág Página · ESC Cerrar"
        if estado.get('estatus'):
            return "Tab Su club o el mundo · RePág AvPág Otro club · ESC Cerrar"
        if nombre_pantalla == 'menu':
            paso = str(estado.get('menu_step') or '')
            return ATAJOS['crear_club'] if paso.startswith('club_') else MENU.get(paso) or SIN_LETRERO['menu']
        if nombre_pantalla == 'career_screen' and estado.get('career_logros'):
            return "← → Sección · ↑ ↓ RePág AvPág Bajar · ESC Cerrar"
        if estado.get('capitan_ventana') is not None and nombre_pantalla in ('team_screen', 'plantilla_screen'):
            return "Flechas y Enter Elegir · H Ayuda · ESC Cerrar"
        if estado.get('team_ordenes') is not None and nombre_pantalla == 'team_screen':
            return "1-5 Pestaña · Flechas Mover · Enter Elegir · H Ayuda · ESC Listo"
        if estado.get('team_ficha') is not None and nombre_pantalla == 'team_screen':
            return "X Comparar · H Ayuda · ESC Cerrar"
        if estado.get('team_tacticas') is not None and nombre_pantalla == 'team_screen':
            return "1 2 3 Aplicar · Clic en el nombre Renombrar · H Ayuda · ESC Cerrar"
        if nombre_pantalla == 'prepartido_screen' and estado.get('prepartido_resultado'):   # v4.1.0
            return "↑ ↓ Desplazar · ← → Pestaña · Enter Continuar · H Ayuda"
        if nombre_pantalla == 'retos_screen':
            vista = (estado.get('retos') or {}).get('vista')
            if vista == 'tanda':
                return "← → Lado · ↑ ↓ Pateador · Enter Tirar · A Resolver sola · H Ayuda · ESC Salir"
            if vista == 'final':
                return "Enter Saltar o elegir · H Ayuda · ESC Volver"
            return ATAJOS['retos_screen']
        if nombre_pantalla == 'torneo_libre_screen' and (estado.get('tl') or {}).get('vista') == 'celebra':
            return "Enter Saltar o continuar · H Ayuda · ESC Volver"
        if nombre_pantalla == 'contrato_dt_screen':
            return CONTRATO_DT[_modo_contrato(estado)]
        if nombre_pantalla == 'plantilla_screen':
            return PLANTILLA.get(_parte_plantilla(estado), ATAJOS['plantilla_screen'])
        if (nombre_pantalla in DE_NEGOCIACIONES or nombre_pantalla == 'chat_screen') and estado.get('ficha_mercado'):
            return "F Favorito · Flechas Mover · Enter Elegir · H Ayuda · ESC Cerrar"
        if nombre_pantalla == 'chat_screen' and estado.get('chat_borrar'):
            return "← → Elegir · Enter Aceptar · H Ayuda · ESC Cancelar"
        if nombre_pantalla == 'buscador_screen' and estado.get('filtros_abierto'):
            return "Clic Campo · 0-9 Escribir · Tab Siguiente · Enter Aplicar · H Ayuda · ESC Cerrar"
        if nombre_pantalla == 'otras_ligas_screen' and estado.get('otras_ligas_copas'):
            return "← → Copa · C Ligas · H Ayuda · ESC Volver"
        if nombre_pantalla == 'crecimiento_screen' and estado.get('crece_vista') in ('historia', 'liga'):
            return f"Tab Vista · {'← → Temporada' if estado['crece_vista'] == 'historia' else '↑ ↓ Club'} · H Ayuda · ESC Volver"
        return base(nombre_pantalla, estado)
    except Exception as e:
        logger.error(f"No se pudo armar la barra de atajos de {nombre_pantalla}: {e}")
        return POR_DEFECTO


NOMBRES_MANDO = PAD.NOMBRES


def monto_abierto(nombre_pantalla: str, estado: dict) -> bool:
    """¿Hay una cifra que se puede teclear? Con el control se abre el teclado de pantalla."""
    return bool((nombre_pantalla == 'negociacion_screen' and (estado.get('neg') or {}).get('etapa') == 'club')
                or (nombre_pantalla == 'ofertas_screen' and estado.get('contra_abierta')))


def parte_partido(estado: dict) -> str:
    """Qué se está haciendo en el partido: 'juego', 'direccion', 'descanso', 'cobradores', 'tanda' o '' (una ventana sin atajos)."""
    if estado.get('sim_cambio_forzado') is not None or estado.get('sim_rival_abierto'):
        return ''
    if estado.get('sim_tactico_abierto'):
        return 'direccion'
    if estado.get('sim_tanda'):
        return 'tanda'
    fase = estado.get('sim_estado')
    if fase == 'medio_tiempo' and (pygame.time.get_ticks() < (estado.get('sim_pausa_hasta') or 0) or estado.get('sim_flash_goles')):
        return 'juego'                      # el último aviso del primer tiempo sigue en pantalla
    if fase == 'medio_tiempo':
        return '' if estado.get('sim_charla') else 'direccion' if estado.get('sim_descanso_equipo') else 'descanso'
    if fase in ('jugando', 'segundo_tiempo'):
        return 'juego'
    return 'cobradores' if estado.get('sim_penales_sel') is not None else ''


PARTIDO = {
    'juego': {'X': ('V', "Velocidad"), 'Y': ('T', "Táctica"), 'RT': ('R', "Rival"), 'START': ('P', "Pausa"),
              'LT+X': ('6', "Primer consejo"), 'LT+Y': ('7', "Segundo consejo"), 'LT+A': ('8', "Hacer el cambio")},
    'descanso': {'X': ('T', "Ajustar mi equipo"), 'Y': ('R', "Ver al rival")},
    'cobradores': {'X': ('A', "Los cinco mejores")},
    'tanda': {'X': ('A', "Resolver sola")},
}


def mando_partido(estado: dict) -> dict:
    parte = parte_partido(estado)
    if parte == 'direccion':
        return {b: x for b, x in PAD.asignacion('team_screen', estado).items() if x[0] not in ('A', 'R')}
    return PARTIDO.get(parte, {})


def texto_mando(nombre_pantalla: str, estado: dict, completo: bool = False) -> str:
    """Los botones del control (Xbox o PlayStation) de la pantalla. Los atajos con LT salen al mantenerlo, o todos si `completo`."""
    from alpha_football.ui import navegacion, rueda, teclas
    n = NOMBRES_MANDO[estado.get('dispositivo')]
    llano = texto_teclado(nombre_pantalla, estado)
    dichos = {k: d for ks, d in (teclas.partir(p) for p in llano.split(" · ")) for k in ks}
    mapa = PAD.asignacion(nombre_pantalla, estado)
    decir = lambda b: f"{'+'.join(n[x] for x in b.split('+'))} {mapa[b][1]}"
    capa = [decir(b) for b in mapa if '+' in b]
    if capa and estado.get('mando_capa') and not completo:
        return " · ".join(capa)
    sale = dichos.get('ESC')
    partes = [f"{n['A']} {'Elegir' if sale else dichos.get('Enter', 'Elegir')}"]
    if sale:
        partes.append(f"{n['B']} {sale}")
    partes += [decir(b) for b in mapa if '+' not in b]
    tab = "Mentalidad" if nombre_pantalla == 'match_screen' and parte_partido(estado) == 'juego' else dichos.get('Tab') or dichos.get('1-5') \
        or dichos.get('1-4') or ("Pestaña" if navegacion.hay_pestanas() else '')
    if tab and nombre_pantalla != 'prepartido_screen':
        partes.append(f"{n['LB']} {n['RB']} {tab}")
    partes += capa if completo else [f"{n['LT']} Más atajos"] if capa else []
    if 'RePág' in dichos or rueda.hay():
        partes.append(f"{n['PALANCA']} Desplazar")
    if estado.get('mi_equipo') and nombre_pantalla not in SIN_ATAJOS_GLOBALES:
        partes += [f"{n['START']} Opciones", f"{n['SELECT']} Correo"]
        if completo:
            partes.append(f"{n['R3']} Ir a cualquier parte")
    partes.append(f"{n['L3']} Ayuda")
    return " · ".join(partes)


MAX_BARRA = 5          # lo más útil de cada pantalla; el resto está en la última página de la ayuda (H)


def partes(nombre_pantalla: str, estado: dict, completo: bool = True) -> list:
    """[(teclas, qué hacen)] de la pantalla, en orden de utilidad."""
    from alpha_football.ui import teclas
    return [teclas.partir(p) for p in texto(nombre_pantalla, estado, completo).split(" · ")]


def _corto(t: str) -> str:
    """El letrero del botón rojo, para la barra: «A LA CANCHA» -> «A la cancha»."""
    from alpha_football.ui import teclas
    t = teclas.separar(t)[0]
    return (t[:1].upper() + t[1:].lower() if t.isupper() else t)[:26]


def dibujar(screen, nombre_pantalla: str, estado: dict) -> None:
    """La franja de tinta del pie: Espacio con lo que hace el botón rojo, lo más útil de la pantalla, y a la derecha H y Esc."""
    try:
        from alpha_football.ui import manga as M, navegacion, teclas
        estado = estado or {}
        if nombre_pantalla == 'menu' and str(estado.get('menu_step', '')).startswith('club_'):
            nombre_pantalla = 'crear_club'       # los pasos de «crear mi club» sí llevan barra
        if nombre_pantalla in SIN_BARRA:
            return
        pygame.draw.rect(screen, (0, 0, 0), R_BARRA)
        mando = estado.get('dispositivo') in NOMBRES_MANDO
        todas = [p for p in partes(nombre_pantalla, estado, False) if p[0]]
        if nombre_pantalla == 'league_screen' and navegacion.con_ventana() and not mando:      # un aviso encima: lo de abajo no responde
            todas = [(['←', '→'], "Elegir"), (['Enter'], "Aceptar"), (['ESC'], "Cerrar")]
        fijas = [p for p in todas if p[1].startswith("Ayuda") or p[0] == ['ESC']]
        libres = [p for p in todas if p not in fijas]
        rojo = None if mando or estado.get('ayuda_abierta') else navegacion.boton_rojo(estado, nombre_pantalla)
        rojo = (['Espacio'], _corto(rojo[1])) if rojo and rojo[1] else None
        if rojo:
            libres = [p for p in libres if p[1].lower() != rojo[1].lower()]
        px, hueco = 15, 20
        ancho = lambda ps: sum(teclas.medir(k, t, 18, px, mando) + 3 + hueco for k, t in ps) - hueco if ps else 0
        x_fijas = R_BARRA.right - 14 - ancho(fijas)
        libres = libres[:MAX_BARRA if not mando else 9]
        while libres and 14 + ancho(([rojo] if rojo else []) + libres) > x_fijas - 30:
            libres.pop()
        x, yc = 14, R_BARRA.centery
        for k, t in ([rojo] if rojo else []) + libres:
            x = teclas.pista(screen, k, t, x, yc, 18, px, M.PAPEL, rojo is not None and k == rojo[0], mando) + hueco
        x = x_fijas
        for k, t in fijas:
            x = teclas.pista(screen, k, t, x, yc, 18, px, M.GRIS_CLARO, False, mando) + hueco
    except Exception as e:
        logger.error(f"No se pudo dibujar la barra de atajos: {e}")
