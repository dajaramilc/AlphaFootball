# -*- coding: utf-8 -*-
"""
Los mensajes personales como chats: un chat por persona, partidas viejas sin los campos nuevos, responder una sola vez, teclado, ratón,
nada cortado y cuadros rápidos. Con CAPTURAS=<carpeta> guarda además las pantallas.
Uso: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tests/test_chats.py
"""
import json
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import pygame                                                                     # noqa: E402

import arranque                                                                   # noqa: E402
import test_negociaciones_mundo as NM                                             # noqa: E402
from test_negociaciones_mundo import carrera, clic, con_ficha, tecla              # noqa: E402
from alpha_football import chats as CH, correo as C, eventos as EV                # noqa: E402
from alpha_football.ui import ayuda, atajos, chat_screen as CS, manga as M, navegacion, notificaciones_screen as NO   # noqa: E402

CAPTURAS = os.environ.get('CAPTURAS')
ESPERA, CS.ESPERA_ABRIR = CS.ESPERA_ABRIR, 0               # aquí se contesta en el acto; test_doble_enter prueba la espera
LARGO = ("Pierre-Emerick", "Fernández-Villaseñor Goicoechea")


def cuadro(e, evs=()):
    """Un cuadro como el de main.py, que al final pasa por correo.retorno."""
    antes = e['current_screen']
    d = C.retorno(e, antes, NM.T.cuadro(e, evs))
    e['current_screen'] = d or antes
    return d


NM.cuadro = cuadro                                            # clic, tecla y limpia pasan por el mismo camino


def limpia(e, que):
    p = e['current_screen']
    for grande in (False, True):
        M.LECTURA['texto_grande'] = grande
        try:
            NM.limpia(e, f"{que}, grande={grande}")
        finally:
            M.LECTURA['texto_grande'] = False
    cuadro(e)
    assert e['current_screen'] == p, f"{que}: la pantalla se cayó"


def captura(e, nombre):
    if CAPTURAS:
        for _ in range(12):                                   # las caras se pintan en otro hilo
            cuadro(e)
            time.sleep(.08)
        atajos.dibujar(NM.T.screen, e['current_screen'], e)
        pygame.image.save(NM.T.screen, os.path.join(CAPTURAS, nombre + '.png'))


def abrir(e, msg=None):
    NM.T.NAV.reiniciar()
    e.pop('ficha_mercado', None)
    e['current_screen'] = 'notificaciones_screen'
    cuadro(e)
    e['current_screen'] = C.retorno(e, 'notificaciones_screen', NO.abrir(e, 'mensaje', msg))
    assert e['current_screen'] == 'chat_screen'
    cuadro(e)
    cuadro(e)


def limpio():
    e = carrera()
    C.bandeja(e).clear()
    return e


def rina(e, j, nuevo=True):
    """La riña de eventos.py con los campos del contrato nuevo (o como en una partida vieja)."""
    ev = EV.POR_ID['rina']
    m = C.enviar(e, 'jugador', f"{EV._nom(j)} armó una riña en el vestuario",
                 f"A ver, míster, este equipo da pena. Hoy casi nos vamos a las manos.\n{EV._nom(j)}")
    m['evento'] = {'id': 'rina', 'protagonistas': [j.id], 'nombres': [EV._nom(j)], 'opciones': [o['texto'] for o in ev['opciones']],
                   'resuelto': None, 'resumen': []}
    if nuevo:
        m['globos'] = ["míster", "hoy casi nos vamos a las manos", "y el botiquín terminó en el techo, no pregunte"]
        m['evento']['digo'] = ["Multa. Y el botiquín lo bajas tú.", "Te quedas fuera dos partidos.", "Tranquilo, crack. Mañana lo hablamos."][:len(ev['opciones'])]
        m['evento']['contesta'] = [["¿multa?", "ni que el techo fuera suyo"], ["¿dos partidos?", "ah, era en serio"], ["ok", "gracias míster"]][:len(ev['opciones'])]
    return m


def lleno(e):
    """Varios chats, con uno por responder, otro con botón, un representante y el presidente."""
    js = sorted(e['mi_equipo'].jugadores, key=lambda j: -j.overall)
    C.enviar(e, 'presidente', "¡Ganamos el clásico!", "Míster, hoy dormí con la camiseta puesta. Mi señora pidió habitación aparte. Siga así.")
    C.enviar(e, 'jugador', f"{js[1].nombre_completo} quiere renovar", "Míster, estoy feliz aquí. ¿Hablamos del contrato?",
             C.accion('plantilla_screen', "VER PLANTILLA"), jugador=js[1])
    m = C.enviar(e, 'jugador', "Foto", "x", jugador=js[2])
    m.update(globos=["mire lo que se metió al entrenamiento", "ya tiene más goles que yo"], foto='perro')
    m = C.enviar(e, 'club', "Mi jugador", "x")
    m.update(canal='mensaje', contacto={'clave': 'rep:Ramiro Comisión', 'nombre': "Ramiro Comisión", 'rol': "Representante"},
             globos=["Profe, le hablo de mi muchacho.", "Gana menos que el que infla los balones."])
    return js, rina(e, js[0])


# ════════════════════════════════════════════════════════════ los datos
def test_un_chat_por_persona():
    e = limpio()
    js = e['mi_equipo'].jugadores
    a, b = js[0], js[1]
    C.enviar(e, 'jugador', "Hola", "Uno.", jugador=a)
    C.enviar(e, 'presidente', "Hola", "Dos.", jugador=a)                          # habla de él, pero escribe el presidente
    C.enviar(e, 'jugador', f"{b.nombre_completo} está molesto", "Tres.")
    C.enviar(e, 'jugador', f"{a.nombre_completo} quiere irse", "Cuatro.")         # solo lo dice el asunto
    C.enviar(e, 'club', "Informe", "Cinco.")
    chats = CH.lista(e)
    assert [c['nombre'] for c in chats] == [a.nombre_completo, b.nombre_completo, "El presidente"]
    assert [m['cuerpo'] for m in chats[0]['mensajes']] == ["Uno.", "Cuatro."] and chats[0]['sin_leer'] == 2
    m = rina(e, b)
    assert CH.lista(e)[0]['nombre'] == b.nombre_completo and CH.lista(e)[0]['espera'], "quien espera respuesta va primero"
    assert CH.contacto_de(e, {'remitente': 'jugador', 'asunto': 'x', 'evento': m['evento']})['clave'] == f"jugador:{b.id}:{b.nombre_completo}"
    json.dumps(e['datos_carrera']['correo'])


def test_el_que_se_va_conserva_su_chat():
    e = limpio()
    j = e['mi_equipo'].jugadores[3]
    C.enviar(e, 'jugador', f"{j.nombre_completo} está molesto", "Me voy.")
    clave = CH.lista(e)[0]['clave']
    e['mi_equipo'].jugadores.remove(j)
    C.enviar(e, 'jugador', f"{j.nombre_completo}: me retiro, gracias por todo", "Adiós.")
    chats = CH.lista(e)
    assert len(chats) == 1 and chats[0]['clave'] == clave and len(chats[0]['mensajes']) == 2
    C.borrar(e, chats[0]['mensajes'][0]['id'])
    assert CH.lista(e)[0]['clave'] == clave, "el contacto queda guardado aunque se pierda su primer mensaje"
    abrir(e)
    tecla(e, pygame.K_v)
    assert e['current_screen'] == 'chat_screen' and not e.get('ficha_mercado')
    limpia(e, "el que ya no está")


def test_partida_vieja():
    e = limpio()
    j = e['mi_equipo'].jugadores[0]
    caja = C.bandeja(e)
    caja += [{'id': 2, 'temporada': 1, 'jornada': 4, 'remitente': 'jugador', 'asunto': "Una carta de otra época", 'leido': False, 'accion': None,
              'cuerpo': "Primera frase. ¿Segunda? Con S. Ramos y $1.5M no se parte.\n\n" + "Una frase larga de relleno que ocupa. " * 8},
             {'id': 1, 'temporada': 1, 'jornada': 3, 'remitente': 'presidente', 'asunto': "Hola", 'cuerpo': "", 'leido': True, 'accion': None}]
    globos = CH.globos_de(caja[0])
    assert globos[0] == "Primera frase. ¿Segunda? Con S. Ramos y $1.5M no se parte." and len(globos) > 2 and max(map(len, globos)) <= CH.LARGO_GLOBO
    assert CH.globos_de(caja[1]) == ["Hola"]
    m = rina(e, j, nuevo=False)
    assert CH.globos_de(m)[-1].endswith("manos."), "la firma no es un globo"
    abrir(e, m)
    limpia(e, "partida vieja")
    tecla(e, pygame.K_RETURN)
    assert m['evento']['resuelto'] == 0 and CH.su_respuesta(m) == [] and not CH.mi_respuesta(m).isupper() and CH.resumen(m)
    limpia(e, "partida vieja, respondida")


def test_cambio_de_temporada():
    e = limpio()
    j = e['mi_equipo'].jugadores[0]
    for i in range(50):
        C.enviar(e, 'jugador', "Hola", f"Mensaje {i}.", jugador=j)
    C.enviar(e, 'presidente', "Hola", "Uno.")
    C.enviar(e, 'directiva', "Carta", "Vieja.")
    pend = rina(e, j)
    e['temporada'] = 2
    C.limpiar_temporadas_anteriores(e)
    chats = {c['clave']: c for c in CH.lista(e)}
    assert pend['evento']['resuelto'] is not None
    assert len(chats['presidente']['mensajes']) == 1 and not C.de_canal(e, 'correo')
    suyos = chats[f"jugador:{j.id}:{j.nombre_completo}"]['mensajes']
    assert len(suyos) == CH.MAX_POR_PERSONA and suyos[-1] is pend, "quedan los más nuevos"


def test_responder_aplica_una_sola_vez():
    e = limpio()
    js, m = lleno(e)
    veces, aplicar = [], EV.aplicar
    EV.aplicar = lambda *a, **k: (veces.append(1), aplicar(*a, **k))[1]
    try:
        abrir(e, m)
        r = CS.rects_respuestas(len(m['evento']['opciones']))[1]
        golpe = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r.center)
        cuadro(e, [golpe, golpe])
        for _ in range(3):
            clic(e, r.center)
    finally:
        EV.aplicar = aplicar
    assert m['evento']['resuelto'] == 1 and len(veces) == 1 and len(EV.noticias(e)) == 1
    assert e['chat_clave'].endswith(js[0].nombre_completo), "sigue en el mismo chat aunque la lista cambie de orden"


def test_doble_enter_al_abrir_no_contesta():
    e = limpio()
    _js, m = lleno(e)
    CS.ESPERA_ABRIR = ESPERA
    try:
        abrir(e, m)
        tecla(e, pygame.K_RETURN)
        clic(e, CS.rects_respuestas(len(m['evento']['opciones']))[0].center)
        assert m['evento']['resuelto'] is None
        time.sleep(ESPERA / 1000 + .05)
        tecla(e, pygame.K_RETURN)
        assert m['evento']['resuelto'] == 0
    finally:
        CS.ESPERA_ABRIR = 0


# ════════════════════════════════════════════════════════════ la pantalla
def test_teclado():
    e = limpio()
    js, m = lleno(e)
    abrir(e)
    assert e['chat_clave'].endswith(js[0].nombre_completo) and navegacion.enfocado()['fila'] == 'chat'
    tecla(e, pygame.K_RIGHT); cuadro(e)                                           # de la lista a las respuestas
    tecla(e, pygame.K_RIGHT); cuadro(e)
    assert e['chat_opc'] == 1
    tecla(e, pygame.K_RETURN); cuadro(e)
    assert m['evento']['resuelto'] == 1
    claves = [c['clave'] for c in CH.lista(e)]
    assert navegacion.enfocado().get('fila') == 'chat' and navegacion.enfocado()['sel']
    i = claves.index(e['chat_clave'])
    tecla(e, pygame.K_DOWN); cuadro(e)
    assert e['chat_clave'] == claves[i + 1]
    tecla(e, pygame.K_UP); cuadro(e)
    tecla(e, pygame.K_v)
    assert e['ficha_mercado'][0] is js[0]
    con_ficha(e, "chat con V")
    assert tecla(e, pygame.K_ESCAPE) == 'notificaciones_screen'


def test_raton_ficha_y_rueda():
    e = limpio()
    js, _m = lleno(e)
    for i in range(30):
        C.enviar(e, 'jugador', "Hola", f"Mensaje número {i}. ¿Me lee, míster?", jugador=js[5])
    abrir(e)
    claves = [c['clave'] for c in CH.lista(e)]
    clic(e, CS.rect_fila(1).center)
    assert e['chat_clave'] == claves[1] and claves[1].endswith(js[5].nombre_completo)
    assert not any(not m['leido'] for m in CH.lista(e)[1]['mensajes'])
    clic(e, CS.R_CARA.center)
    con_ficha(e, "chat con clic")
    cuadro(e)
    assert e['chat_scroll'] is None, "se abre en lo último"
    cuadro(e, [pygame.event.Event(pygame.MOUSEWHEEL, y=2, x=0, pos=CS.R_CONV.center)]); cuadro(e)
    arriba = e['chat_scroll']
    assert arriba is not None
    tecla(e, pygame.K_PAGEUP); cuadro(e)
    assert e['chat_scroll'] == arriba - CS.PASO_PAGINA
    for _ in range(4):
        tecla(e, pygame.K_PAGEDOWN); cuadro(e)
    assert e['chat_scroll'] is None
    assert clic(e, M.R_VOLVER.center) == 'notificaciones_screen'


def test_borrar_pide_confirmacion():
    e = limpio()
    js, m = lleno(e)
    otro = rina(e, js[6])
    abrir(e, m)
    n = len(CH.lista(e))
    tecla(e, pygame.K_DELETE); cuadro(e)
    assert e['chat_borrar'] and len(CH.lista(e)) == n
    limpia(e, "la pregunta de borrar")
    assert len(ayuda.AYUDA['chat_screen'](e)) == 2
    tecla(e, pygame.K_ESCAPE); cuadro(e)
    assert not e.get('chat_borrar') and len(CH.lista(e)) == n and e['current_screen'] == 'chat_screen'
    clic(e, CS.R_BORRAR.center); cuadro(e)
    clic(e, CS.R_SI.center); cuadro(e)
    assert len(CH.lista(e)) == n - 1 and m['evento']['resuelto'] == EV.POR_ID['rina']['defecto'] and m not in C.bandeja(e)
    assert otro['evento']['resuelto'] is None, "lo de los demás no se toca"


def test_se_llega_y_se_vuelve_al_chat():
    e = limpio()
    js, _m = lleno(e)
    renueva = next(m for m in C.bandeja(e) if m.get('accion'))
    abrir(e, renueva)
    assert e['chat_clave'].endswith(js[1].nombre_completo)
    assert clic(e, CS.R_ACCION.center) == 'plantilla_screen'
    C.enviar(e, 'presidente', "Otro", "Llegó algo más.")
    cuadro(e)
    assert C.retorno(e, 'plantilla_screen', 'volver') == 'chat_screen'
    e['current_screen'] = 'chat_screen'
    cuadro(e)
    assert e['chat_clave'].endswith(js[1].nombre_completo)
    # el contrato vuelve a 'correo_screen': también cae en el chat
    renueva['accion'] = {'pantalla': 'negociacion_screen', 'texto': "RENOVAR", 'renovar': js[1].id}
    assert clic(e, CS.R_ACCION.center) == 'negociacion_screen'
    assert C.retorno(e, 'negociacion_screen', 'correo_screen') == 'chat_screen'
    # el correo del club sigue en su carta
    carta = C.enviar(e, 'club', "Informe", "Hola.")
    assert C.retorno(e, 'notificaciones_screen', NO.abrir(e, 'correo', carta)) == 'correo_screen'


def test_su_respuesta_llega_de_a_poco():
    e = limpio()
    _js, m = lleno(e)
    e['animaciones'] = True
    abrir(e, m)
    reloj, pygame.time.get_ticks = pygame.time.get_ticks, lambda: ahora[0]
    ahora = [reloj()]
    try:
        clic(e, CS.rects_respuestas(3)[0].center)
        tipos = []
        for _ in range(3):
            tipos.append([p['tipo'] for p in e['_chat_piezas'][1] if p['msg'] == m['id']])
            ahora[0] += CS.MS_ESCRIBE + 5
            cuadro(e)
        fin = [p['tipo'] for p in e['_chat_piezas'][1] if p['msg'] == m['id']]
    finally:
        pygame.time.get_ticks = reloj
    assert tipos[0][-1] == 'escribe' and tipos[1].count('globo') == tipos[0].count('globo') + 1
    assert fin[-1] == 'resumen' and 'escribe' not in fin and fin.count('globo') == 3 + 1 + 2


def test_dos_pendientes_en_el_mismo_chat():
    e = limpio()
    j = e['mi_equipo'].jugadores[0]
    viejo, nuevo = rina(e, j), rina(e, j)
    for i in range(8):
        C.enviar(e, 'jugador', 'Otro', f'Mensaje {i}', jugador=j)
    abrir(e, viejo)
    assert CS.por_decidir(CS.abierto(e, CH.lista(e)), e) is viejo
    golpe = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=CS.rects_respuestas(3)[0].center)
    cuadro(e, [golpe, golpe])
    assert viejo['evento']['resuelto'] == 0 and nuevo['evento']['resuelto'] is None
    piezas = e['_chat_piezas'][1]
    final = next(p for p in piezas if p['msg'] == viejo['id'] and p['tipo'] == 'resumen')
    assert 0 <= final['y'] - e['chat_scroll'] < CS.R_CONV.height


def test_fotos_y_palabra_larga():
    e = limpio()
    j = e['mi_equipo'].jugadores[0]
    for foto in CH.FOTOS:
        m = C.enviar(e, 'jugador', 'Foto', 'Mire esto.', jugador=j)
        m.update(foto=foto, globos=['larguísima' * 30])
        abrir(e, m)
        limpia(e, foto)
        for p in e['_chat_piezas'][1]:
            if p['tipo'] == 'globo':
                assert p['w'] <= CS.ANCHO_GLOBO + 32
        CS.foto(NM.T.screen, foto, pygame.Rect(0, 0, 216, 156))


def test_control():
    e = limpio()
    _js, m = lleno(e)
    _n, faltan, _foco = NM.T.revisar('chat_screen', e)
    assert not faltan, faltan
    abrir(e, m)
    cuadro(e, [NM.T.tecla(pygame.K_RIGHT, 'DPAD_RIGHT')])
    cuadro(e, [NM.T.tecla(pygame.K_RETURN, 'A')])
    assert m['evento']['resuelto'] == 0
    assert cuadro(e, [NM.T.tecla(pygame.K_ESCAPE, 'B')]) == 'notificaciones_screen'


def test_nada_cortado_y_capturas():
    e = limpio()
    abrir(e)
    limpia(e, "vacía")
    captura(e, '5_vacia')
    assert tecla(e, pygame.K_RETURN) == 'calendario_screen'
    js, m = lleno(e)
    abrir(e)
    limpia(e, "pendiente")
    captura(e, '3_decision_pendiente')
    tecla(e, pygame.K_RETURN); cuadro(e)
    limpia(e, "respondida")
    captura(e, '4_tras_responder')
    clic(e, CS.rect_fila(2).center); cuadro(e)
    captura(e, '1_lista_con_varios')
    e['current_screen'] = 'notificaciones_screen'
    cuadro(e)
    captura(e, '7_notificaciones')
    e['current_screen'] = 'chat_screen'
    # una conversación larga, con todas las fotos
    for i in range(24):
        n = C.enviar(e, 'jugador', "Foto", "x", jugador=js[0])
        n.update(globos=["jefe", "le mando esto " + "y le cuento una historia que no le pidió nadie " * (i % 4)], foto=CH.FOTOS[i % 8] if i % 2 or i < 8 else None,
                 fecha=f"2026-08-{i + 1:02d}", leido=i < 20)
    abrir(e, C.bandeja(e)[0])
    limpia(e, "larga")
    captura(e, '2_conversacion_larga')
    for i in range(3):
        for _ in range(3):
            tecla(e, pygame.K_PAGEUP); cuadro(e)
        limpia(e, f"larga, más arriba {i}")
        if CAPTURAS:
            captura(e, f'2b_larga_arriba_{i}')
    e['chat_borrar'] = e['chat_clave']
    cuadro(e)
    captura(e, '8_borrar')
    e.pop('chat_borrar')
    # nombres eternos
    js[0].nombre, js[0].apellido = LARGO
    C.bandeja(e).clear()
    m = rina(e, js[0])
    m['evento']['digo'] = ["Una respuesta larguísima que explica con calma por qué nadie debería tirar un botiquín al techo del vestuario. " * 2] * 3
    for i in range(12):
        js[i + 1].apellido = f"Fernández-Villaseñor {js[i + 1].apellido}"
        C.enviar(e, 'jugador', "Hola", "Pneumonoultramicroscopicsilicovolcanoconiosis, míster, y eso que apenas empezaba la pretemporada de este año tan largo", jugador=js[i + 1])
    abrir(e, m)
    limpia(e, "nombres largos")
    captura(e, '6_nombres_largos')
    tecla(e, pygame.K_RETURN); cuadro(e)
    limpia(e, "nombres largos, respondida")
    captura(e, '6b_nombres_largos_respondida')


def test_ayuda_y_atajos():
    e = limpio()
    for lleno_ in (False, True):
        if lleno_:
            lleno(e)
        abrir(e)
        assert len(ayuda.items('chat_screen', e)) >= 2
    assert 'chat_screen' in atajos.ATAJOS


def test_cuadros_rapidos():
    e = limpio()
    js, _m = lleno(e)
    for i in range(190):
        C.enviar(e, 'jugador', "Hola", f"Mensaje número {i}. " * 6, jugador=js[i % 14])
    e['animaciones'] = True
    abrir(e)
    for _ in range(20):
        cuadro(e)
        time.sleep(.03)
    for que, tecla_ in (("quieto", None), ("bajando la conversación", pygame.K_PAGEUP)):
        tiempos = []
        for _ in range(40):
            t = time.perf_counter()
            cuadro(e, [NM.T.tecla(tecla_)] if tecla_ else [])
            tiempos.append((time.perf_counter() - t) * 1000)
        media = sorted(tiempos)[len(tiempos) // 2]
        print(f"    {que}: {media:.2f} ms por cuadro")
        assert media < 8, (que, media)


if __name__ == '__main__':
    arranque.correr({n: f for n, f in globals().items() if n.startswith('test_')})
