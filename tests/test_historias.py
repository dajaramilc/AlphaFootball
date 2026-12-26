"""Historias de la carrera: catálogo, textos, disparadores, decisiones, salidas, guardado, dos temporadas y pantallas."""
import sys, os, random, json, string, logging
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, 'tests'))
from test_control_pantallas import carrera, cuadro, tecla, NAV, screen   # noqa: E402  (pantalla dummy y main.py)
logging.disable(logging.WARNING)
import pygame

from alpha_football import historias as H, noticias, correo as C
from alpha_football.data.historias import HISTORIAS
from alpha_football.ui import historia_screen as S, libro_screen as LS, manga as M


def nueva(**extra):
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    e = carrera(dt_nombre="Maximiliano Fernández de la Santísima", **extra)
    inicializar_calendario_liga(e['liga'])
    return e


def caminos(h, cap, visto=()):
    """(capítulos recorridos, final) de todas las ramas."""
    assert cap not in visto, (h['id'], 'ciclo', cap)
    for o in h['capitulos'][cap]['opciones']:
        base = [] if any(c == '' for c, _x in o['ramas']) else [{}]     # con rama por defecto, la base no se usa sola
        for r in base + [x[1] for x in o['ramas']]:
            if r.get('final', o['final']):
                yield len(visto) + 1, r.get('final', o['final'])
            else:
                yield from caminos(h, r.get('sigue', o['sigue']), visto + (cap,))


def test_catalogo():
    assert len(HISTORIAS) == 12 and len({h['id'] for h in HISTORIAS}) == 12
    for h in HISTORIAS:
        todos = list(caminos(h, h['inicio']))
        assert all(3 <= n <= 6 for n, _f in todos), (h['id'], {n for n, _f in todos})
        assert {f for _n, f in todos} == set(h['finales']) and len(h['finales']) >= 2, h['id']
        for k, c in h['capitulos'].items():
            assert 2 <= len(c['opciones']) <= 3 and 2 <= len(c['vinetas']) <= 3, (h['id'], k)
            assert any(not o['si'] for o in c['opciones']), (h['id'], k, 'sin opciones libres')
            roles = set(h['elenco']) | {'yo', 'presi'}
            for v in c['vinetas']:
                assert set(v['quienes']) <= roles, (h['id'], k, v['quienes'])
                assert {ln[0] for ln in v['lineas']} <= roles, (h['id'], k)
    print("  test_catalogo: OK")


def test_textos_y_dibujo():
    """Cada capítulo de cada historia, con nombres largos: sin llaves sueltas, sin texto cortado y con su dibujo."""
    for h in HISTORIAS:
        e = nueva(animaciones=False)
        for j in e['mi_equipo'].jugadores:
            j.nombre, j.apellido = "Bartolomeo", f"Christensen-Villarroel{j.id}"
        inst = H.empezar(e, h['id'], random.Random(5))
        assert inst, h['id']
        for k in h['capitulos']:
            inst.update(cap=k, listo=True, hecho=True, hechos=['gol', 'arriba', 'victoria'],
                        marcas=['deuda', 'grabado', 'firmado', 'trampa', 'amigo', 'guerra', 'visita', 'causa', 'muestra',
                                'rechazo', 'expuesto', 'dijo_no', 'entrena'])
            cap = H.capitulo(e, inst)
            textos = [cap['titulo']] + [v['cartel'] for v in cap['vinetas']]
            textos += [t for v in cap['vinetas'] for _r, t in v['lineas']]
            textos += [o[c] for o in cap['opciones'] for c in ('texto', 'detalle')]
            assert not any('{' in t for t in textos), (h['id'], k, [t for t in textos if '{' in t])
            for v, r in zip(cap['vinetas'], S.paneles(len(cap['vinetas']))):
                g = S.globos(r, v['lineas'], v['quienes'], inst['elenco'])
                assert not any(ln.endswith('…') and not ln.endswith('...…') for x in g for ln in x[2] if '…' not in
                               ''.join(t for _r, t in v['lineas'])), (h['id'], k, g)
                assert not g or min(x[0].top for x in g) > r.top + 70, (h['id'], k, 'los globos tapan la viñeta')
            e['datos_carrera']['historias']['activas'] = [inst]
            e.pop('historia_ui', None)
            e['current_screen'] = 'historia_screen'
            assert cuadro(e) is None and e['historia_ui']['cap'] == k, (h['id'], k)
    print("  test_textos_y_dibujo: OK")


def test_cara_de_cada_historia():
    """Cada una con su color y su emblema, y en el capítulo ni las cartas ni las fichas cortan texto (con nombres largos)."""
    from alpha_football.ui import historia_piezas as Z
    ids = [h['id'] for h in HISTORIAS]
    assert set(Z.COLORES) == set(ids) == set(Z.DIBUJOS) and len(set(Z.COLORES.values())) == 12
    dibujos = {pygame.image.tobytes(Z.emblema(i, 60), 'RGBA') for i in ids}
    assert len(dibujos) == 12
    for h in HISTORIAS:
        assert Z.largo(h['id']) == max(n for n, _f in caminos(h, h['inicio'])), h['id']
    assert [Z.signo_de(t) for t in ("moral +9", "Caja -$2.0M", "Brayan entra a la cantera")] == ['▲', '▼', '']
    dibujados, original = [], M.imagen_texto
    M.imagen_texto = lambda t, *a, **k: (dibujados.append(str(t)), original(t, *a, **k))[1]
    try:
        for h in HISTORIAS:
            e = nueva(animaciones=False)
            for j in e['mi_equipo'].jugadores:
                j.nombre, j.apellido = "Bartolomeo", f"Christensen-Villarroel{j.id}"
            inst = H.empezar(e, h['id'], random.Random(5))
            for k in h['capitulos']:
                inst.update(cap=k, listo=True, hecho=True)
                e.pop('historia_ui', None)
                e['current_screen'] = 'historia_screen'
                dibujados.clear()
                assert cuadro(e) is None
                cortados = [t for t in dibujados if t.endswith('…') and len(t) > 2]
                propios = str([v['lineas'] for v in h['capitulos'][k]['vinetas']]) + str(h['capitulos'][k])
                assert all(t.rstrip('…')[-12:] in propios for t in cortados), (h['id'], k, cortados)
    finally:
        M.imagen_texto = original
    print("  test_cara_de_cada_historia: OK")


def test_decidir_ramas_y_efectos():
    e = nueva()
    inst = H.empezar(e, 'cancha_de_tierra', random.Random(1))
    n = len(e['mi_equipo'].jugadores)
    inst.update(listo=True)
    res = H.decidir(e, 'cancha_de_tierra', 0, random.Random(1))
    assert res['final'] is None and len(e['mi_equipo'].jugadores) == n + 1
    pelado = H.jugador(e, inst, 'j')
    assert pelado is not None and pelado.nombre == "Brayan" and inst['cap'] == 'familia' and 'fichado' in inst['marcas']
    assert H.decidir(e, 'cancha_de_tierra', 0) is None               # ya no está listo
    inst['listo'] = True; H.decidir(e, 'cancha_de_tierra', 0)
    assert len(e['mi_equipo'].jugadores) == n + 1, 'no se ficha dos veces'
    inst['listo'] = True; H.decidir(e, 'cancha_de_tierra', 1)        # aceptar al representante
    inst['listo'] = True
    res = H.decidir(e, 'cancha_de_tierra', 0)
    assert res['final']['final'] == 'se_lo_llevaron', res['final']
    assert H.activa(e, 'cancha_de_tierra') is None and e['datos_carrera']['historias']['terminadas']
    assert any(x.get('historia') == 'cancha_de_tierra' for x in noticias.lista(e))
    print("  test_decidir_ramas_y_efectos: OK")


def test_topo_acierta_y_falla():
    finales = set()
    for s in range(12):
        e = nueva()
        inst = H.empezar(e, 'topo', random.Random(s))
        for eleccion in (0, 0, s % 3, 0):
            inst['listo'] = True
            H.decidir(e, 'topo', eleccion)
        finales.add(e['datos_carrera']['historias']['terminadas'][-1]['final'])
    assert finales == {'perdon', 'perdonado'}, finales
    print("  test_topo_acierta_y_falla: OK")


def test_disparadores_y_plazos():
    e = nueva()
    d = H.datos(e)
    assert not H.por_mostrar(e), 'una carrera sin partidos no interrumpe'
    H.cierre_jornada(e, random.Random(2))
    assert len(d['activas']) == 1 and H.por_mostrar(e) and H.pendiente(e)['id'] == d['activas'][0]['id']
    assert any((m.get('accion') or {}).get('pantalla') == 'historia_screen' for m in C.bandeja(e))
    hid = d['activas'][0]['id']
    for _ in range(H.ESPERA_MAX):
        H.cierre_jornada(e, random.Random(2))
    assert not H.activa(e, hid) or H.activa(e, hid)['log'], 'sin responder se decide solo'
    e = nueva(); inst = H.empezar(e, 'representante', random.Random(1))
    inst.update(cap='prensa', desde=0, log=[{}])
    H.datos(e)['proxima'] = 999
    cap = H.POR_ID['representante']['capitulos']['prensa']
    for r in range(1, cap['plazo'] + 1):
        H.datos(e)['reloj'] = r
        H._preparar(e, inst, cap, {'victoria'} if r < cap['plazo'] else set(), r)
        assert inst['listo'] == (r >= cap['plazo'] or 'jornada' in cap['cuando']), r
        if inst['listo']:
            break
    print("  test_disparadores_y_plazos: OK")


def test_salidas():
    for motivo in ('se_fue', 'lesion', 'despido'):
        e = nueva()
        inst = H.empezar(e, 'ultimo_baile', random.Random(1))
        assert inst, 'hay un veterano'
        j = H.jugador(e, inst, 'j')
        if motivo == 'se_fue':
            e['mi_equipo'].jugadores.remove(j)
        elif motivo == 'lesion':
            j.lesion_dias = 200
        else:
            e['mi_equipo'] = e['liga'].equipos[3]
        H.revisar(e)
        fin = e['datos_carrera']['historias']['terminadas'][-1]
        assert fin['final'] == motivo and not H.datos(e)['activas'] and fin['textos']['titulo'], (motivo, fin)
    print("  test_salidas: OK")


def test_partida_vieja_y_guardado():
    e = nueva(); e['datos_carrera'] = {}
    H.revisar(e)
    assert not H.por_mostrar(e) and H.libro(e)[0]['estado'] == 'oculta'
    for i, hid in enumerate(('topo', 'banderin')):
        H.empezar(e, hid, random.Random(i))
    H.activa(e, 'topo')['listo'] = True
    H.decidir(e, 'topo', 0)
    copia = json.loads(json.dumps(e['datos_carrera']))
    assert copia['historias'] == e['datos_carrera']['historias']
    e['datos_carrera'] = copia
    assert H.activa(e, 'topo')['cap'] == 'objetos' and H.capitulo(e, H.activa(e, 'topo'))['titulo']
    e['datos_carrera']['historias'] = "roto"
    H.cierre_jornada(e)
    print("  test_partida_vieja_y_guardado: OK")


def test_dos_temporadas():
    """Dos temporadas de liga por el mismo camino del juego, decidiendo al azar."""
    from alpha_football.ui.match_screen import finalizar_jornada_liga
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    e = nueva()
    rng = random.Random(7)
    liga, mi = e['liga'], e['mi_equipo']
    saldo_hist, activas_max = 0, 0
    for temporada in (1, 2):
        e['temporada'] = temporada
        if temporada == 2:
            liga.calendario, liga.jornada_actual = [], 1
            for eq in liga.equipos:
                eq.puntos = eq.gf = eq.gc = 0
            inicializar_calendario_liga(liga)
            C.limpiar_temporadas_anteriores(e)
        jugadas = 0
        for _ in range(liga.num_jornadas):
            p = next((p for p in liga.calendario if p.jornada == liga.jornada_actual and not p.jugado
                      and mi.id in (p.local_id, p.visitante_id)), None)
            if p is None:
                break
            finalizar_jornada_liga(e, liga, mi, p, rng.randint(0, 3), rng.randint(0, 3))
            jugadas += 1
            activas_max = max(activas_max, len(H.datos(e)['activas']))
            while (inst := H.pendiente(e)) is not None:
                ops = H.capitulo(e, inst)['opciones']
                assert H.decidir(e, inst['id'], rng.choice(ops)['indice'], rng)
            json.dumps(e['datos_carrera'])
        assert jugadas == liga.num_jornadas, (temporada, jugadas)
        saldo_hist = max(saldo_hist, H.datos(e).get('plata', 0) / H._ingresos(e))
    d = H.datos(e)
    ids = [t['id'] for t in d['terminadas']]
    assert activas_max <= H.MAX_ACTIVAS and saldo_hist <= H.TOPE_PLATA + 1e-6, (activas_max, saldo_hist)
    assert len(ids) >= 6 and len(set(ids[:11])) == len(ids[:11]), ids
    print(f"  test_dos_temporadas: {len(ids)} historias terminadas, {len(set(ids))} distintas, "
          f"caja máxima ganada {saldo_hist:.1%} de los ingresos: OK")


def test_no_repite_hasta_verlas():
    e = nueva(); rng = random.Random(3); vistas = []
    for _ in range(11):
        inst = H.empezar(e, rng=rng)
        if inst is None:
            break
        vistas.append(inst['id'])
        H.datos(e)['activas'] = []
    assert len(vistas) == len(set(vistas)) == 11, vistas
    assert H.empezar(e, rng=rng) is not None          # ya vistas casi todas: la rueda vuelve a empezar
    print("  test_no_repite_hasta_verlas: OK")


def abrir(nombre, e):
    NAV.reiniciar(); e['current_screen'] = nombre
    return cuadro(e)


def test_resultados_y_libro_sin_recortes():
    """Varios recorridos por historia, decidiendo con el teclado: ni el resultado ni el libro cortan texto."""
    dibujados = []
    original = M.imagen_texto

    def anotar(t, *a, **k):
        dibujados.append(str(t))
        return original(t, *a, **k)
    M.imagen_texto = anotar
    try:
        rng, finales = random.Random(11), set()
        for h in HISTORIAS:
            for _ in range(5):
                e = nueva(animaciones=False)
                for j in e['mi_equipo'].jugadores:
                    j.nombre, j.apellido = "Bartolomeo", f"Christensen-Villarroel{j.id}"
                H.datos(e)['proxima'] = 999
                inst = H.empezar(e, h['id'], rng)
                while H.activa(e, h['id']):
                    inst['listo'] = True
                    e.pop('historia_ui', None)
                    assert abrir('historia_screen', e) is None
                    n = len(e['historia_ui']['capitulo']['opciones'])
                    dibujados.clear()
                    cuadro(e, [tecla((pygame.K_1, pygame.K_2, pygame.K_3)[rng.randrange(n)])])
                    res = e['historia_ui']['res']
                    assert res and len(res['efectos']) <= (5 if res['final'] else 9), (h['id'], res)
                    cuadro(e)
                    cortados = [t for t in dibujados if t.endswith('…') and len(t) > 2]
                    assert not cortados, (h['id'], res['eleccion'], cortados)
                finales.add((h['id'], res['final']['final']))
                entrada = next(x for x in H.libro(e) if x['historia']['id'] == h['id'])
                for n, hoja in enumerate(LS.paginas(e, entrada)):
                    e['libro_sel'], e['libro_hoja'] = HISTORIAS.index(h), n
                    assert abrir('libro_screen', e) is None
                    dibujados.clear()
                    cuadro(e)
                    cortados = [t for t in dibujados if t.endswith('…') and len(t) > 2]
                    assert not cortados, (h['id'], n, cortados)
                    cierre = hoja['fin']['titular'] + '».' if 'fin' in hoja else hoja['resultado']
                    assert any(cierre.split()[-1] in t for t in dibujados), (h['id'], n, 'el texto no cupo', cierre)
        print(f"  test_resultados_y_libro_sin_recortes: {len(finales)} finales recorridos: OK")
    finally:
        M.imagen_texto = original


def test_saltar_no_cierra_ni_decide():
    """Con un reloj de mentira, cuadro a cuadro: la vuelta de las cartas pasa por todos los anchos sin fallar, y un jugador que
    machaca Enter o el clic mientras hablan llega a la decisión y ahí se queda."""
    real, t = pygame.time.get_ticks, [100000]
    pygame.time.get_ticks = lambda: t[0]
    clic = lambda: pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(200, 600))      # encima de la primera carta
    import main as juego                                      # la pantalla lee los eventos que main guarda por cuadro
    def toca(ev=None):
        juego._cached_frame_events = [ev] if ev else []
    try:
        for con in (lambda: tecla(pygame.K_RETURN), clic, lambda: tecla(pygame.K_ESCAPE), None):
            e = nueva(animaciones=True)
            H.cierre_jornada(e, random.Random(4)); e['current_screen'] = 'historia_screen'
            assert S.render(screen, e) is None
            ui, saltos = e['historia_ui'], 0
            for n in range(4000):
                t[0] += 7
                toca()
                if con and n in (30, 45, 60):                     # tres toques seguidos en 0,2 s
                    toca(con()); saltos += 1
                assert S.render(screen, e) is None and e.get('historia_ui') is ui and not ui['res'] and ui['foco'] == -1, n
                if ui.get('ms_cartas') and t[0] - ui['ms_cartas'] > 700:
                    break
            assert ui['vistas'] == ui['total'] and (saltos or not con), 'sin tocar nada, los globos salen solos'
            toca(tecla(pygame.K_1)); S.render(screen, e); assert ui['res']
            toca(tecla(pygame.K_RETURN)); assert S.render(screen, e) is None and ui['res'], 'el doble toque no cierra el resultado'
            t[0] += 500; toca(tecla(pygame.K_RETURN)); assert S.render(screen, e) == 'league_screen'
    finally:
        pygame.time.get_ticks = real
        toca()
    print("  test_saltar_no_cierra_ni_decide: OK")


def test_pantallas_con_teclado():
    e = nueva(animaciones=True)
    H.cierre_jornada(e, random.Random(4))
    e['datos_carrera']['aviso_mercado_visto'] = [1, '2026-07-01']
    assert abrir('league_screen', e) == 'historia_screen', 'el capítulo entra solo'
    assert abrir('historia_screen', e) is None
    ui = e['historia_ui']
    assert ui['vistas'] == 1 and ui['total'] >= 2
    assert abrir('league_screen', e) != 'historia_screen', 'solo una vez'
    e['current_screen'] = 'historia_screen'
    cuadro(e, [tecla(pygame.K_RETURN, 'A')]); assert ui['vistas'] == ui['total'], 'Enter va a la decisión'
    assert not ui['res'] and ui['foco'] == -1, 'pero no elige nada'
    ui['sordo'] = 0
    cuadro(e, [tecla(pygame.K_RETURN)]); assert ui['foco'] == 0 and not ui['res'], 'sin nada elegido, Enter no decide'
    cuadro(e, [tecla(pygame.K_RIGHT)]); assert ui['foco'] == 1
    assert cuadro(e, [tecla(pygame.K_ESCAPE)]) == 'league_screen' and H.pendiente(e)     # decidir luego
    assert abrir('historia_screen', e) is None
    cuadro(e, [tecla(pygame.K_ESCAPE)]); e['historia_ui']['sordo'] = 0
    cuadro(e, [tecla(pygame.K_1)])
    assert e['historia_ui']['res'], 'decidido con el número'
    e['historia_ui']['ms'] -= 9999
    assert cuadro(e, [tecla(pygame.K_RETURN)]) == 'league_screen'
    # sin nada pendiente: la pantalla ofrece el libro y Esc vuelve
    assert abrir('historia_screen', e) is None
    assert cuadro(e, [tecla(pygame.K_RETURN)]) == 'libro_screen'
    assert abrir('libro_screen', e) is None
    for k in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_DOWN, pygame.K_UP, pygame.K_LEFT):
        assert cuadro(e, [tecla(k)]) is None
    assert cuadro(e, [tecla(pygame.K_ESCAPE)]) == 'league_screen'
    e['current_screen'] = 'career_screen'
    assert abrir('career_screen', e) is None
    assert cuadro(e, [tecla(pygame.K_b)]) == 'libro_screen' and e['libro_volver'] == 'career_screen'
    from alpha_football.ui import ayuda, atajos, salto_rapido
    for n in ('historia_screen', 'libro_screen'):
        assert ayuda.AYUDA[n](e) and n in atajos.ATAJOS
    assert any(p[2] == 'libro_screen' for p in salto_rapido.PANTALLAS)
    print("  test_pantallas_con_teclado: OK")


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f) and f.__module__ == '__main__':
            f()
    print("test_historias: TODO OK")
