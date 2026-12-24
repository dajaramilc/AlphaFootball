"""Quince posiciones: derivación, partidas viejas, formaciones, colores, bono por estilo y goles."""
import sys, os, random, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

from alpha_football import posiciones as P, formaciones as F, engine as E
from alpha_football.models import Jugador, Equipo, Alineacion


def _jug(i, linea, ovr=70, puesto=""):
    return Jugador(nombre=f"N{i}", apellido=f"A{i}", posicion=linea, ataque=ovr, defensa=ovr, fisico=ovr,
                   tecnica=ovr, mental=ovr, id=i, puesto=puesto)


def _plantel(base=0, ovr=70, azar=False):
    r = random.Random(base)
    js = []
    for linea, n in (("POR", 3), ("DEF", 8), ("MED", 8), ("DEL", 5)):
        for _ in range(n):
            j = _jug(base + len(js) + 1, linea, ovr)
            if azar:
                for a in ("ataque", "defensa", "fisico", "tecnica", "mental"):
                    setattr(j, a, r.randint(60, 80))
            js.append(j)
    return js


def _equipo(nombre, jugadores, formacion="4-3-3", estilo="anchelottismo"):
    eq = Equipo(nombre=nombre, ciudad="x", estrellas=3.0, estilo_dt=estilo, balance=0, jugadores=jugadores)
    eq.alineacion_activa = Alineacion(titulares=F.mejor_once(jugadores, formacion), formacion=formacion)
    return eq


def test_derivacion_estable_y_repartida():
    estado_azar = random.getstate()
    a, b = _plantel(), _plantel()
    _equipo("a", a); _equipo("b", list(reversed(b)))
    assert [(j.puesto, j.puestos_sec) for j in a] == [(j.puesto, j.puestos_sec) for j in b]
    assert {"DFC", "LD", "LI", "MC", "MCD", "DC", "ED", "EI", "POR"} <= {j.puesto for j in a}
    assert all(P.PUESTOS[j.puesto][1] == j.posicion for j in a)
    assert random.getstate() == estado_azar
    muchos = [j for k in range(60) for j in _plantel(k * 100)]
    P.asignar_puestos(muchos)
    campo = [j for j in muchos if j.posicion != "POR"]
    uno_dos = sum(len(j.puestos_sec) in (1, 2) for j in campo) / len(campo)
    assert 0.30 < uno_dos < 0.50, uno_dos
    assert sum(len(j.puestos_sec) > 2 for j in campo) / len(campo) < 0.07
    assert all(s in P.VECINOS[j.puesto] for j in campo for s in j.puestos_sec)


def test_partidas_viejas_y_guardado():
    js = _plantel(azar=True)
    eq = _equipo("viejo", js)
    d = eq.to_dict()
    assert d["jugadores"][5]["puesto"]
    nuevo = Equipo.from_dict(copy.deepcopy(d))
    assert [(j.puesto, j.puestos_sec) for j in nuevo.jugadores] == [(j.puesto, j.puestos_sec) for j in js]
    for dj in d["jugadores"]:
        del dj["puesto"], dj["puestos_sec"]
    v1, v2 = Equipo.from_dict(copy.deepcopy(d)), Equipo.from_dict(copy.deepcopy(d))
    assert all(j.puesto for j in v1.jugadores)
    assert [(j.puesto, j.puestos_sec) for j in v1.jugadores] == [(j.puesto, j.puestos_sec) for j in v2.jugadores]
    # el editor cambia la línea: el puesto se vuelve a derivar
    j = v1.jugadores[5]
    j.posicion = "DEL"
    assert P.PUESTOS[P.puesto_de(j)][1] == "DEL"
    # partida vieja completa: el once guardado (desordenado) se acomoda a los puestos
    from alpha_football.models import EstadoJuego, Liga
    once = F.mejor_once(Equipo.from_dict(copy.deepcopy(d)).jugadores, "4-3-3")
    revuelto = [once[0]] + once[1:5][::-1] + once[5:]
    est = EstadoJuego(ligas=[Liga(nombre="l", tipo="betplay", equipos=[v2], num_jornadas=2)])
    est.equipo_usuario_id = v2.id
    est.alineacion_activa = Alineacion(titulares=revuelto, formacion="4-3-3")
    sd = est.to_dict()
    for l in sd["ligas"]:
        for e in l["equipos"]:
            for dj in e["jugadores"]:
                del dj["puesto"], dj["puestos_sec"]
    car = EstadoJuego.from_dict(sd)
    jc = car.ligas[0].equipos[0].jugadores
    det = F.puestos_detalle("4-3-3")
    total = lambda o: sum(jc[i].overall * P.rendimiento(jc[i], det[k]) for k, i in enumerate(o))   # noqa: E731
    assert total(car.alineacion_activa.titulares) >= total(revuelto) - 1e-9
    assert total(car.alineacion_activa.titulares) >= total(once) - 1e-9


def test_todas_las_formaciones():
    js = _plantel(azar=True)
    P.asignar_puestos(js)
    for f in F.lista_formaciones():
        det, lineas, xy = F.puestos_detalle(f), F.puestos(f), F.posiciones(f)
        assert len(det) == 11 and [P.PUESTOS[p][1] for p in det] == lineas, f
        for k, p in enumerate(det):      # izquierda = x baja
            if p in ("LI", "CAI", "MI", "EI"):
                assert xy[k][0] < 0.5, (f, p)
            if p in ("LD", "CAD", "MD", "ED"):
                assert xy[k][0] > 0.5, (f, p)
        if F.cuotas(f)["DEF"] == 5:
            assert "CAD" in det and "CAI" in det and "LD" not in det
        once = F.mejor_once(js, f)
        assert len(set(once)) == 11 and [js[i].posicion for i in once] == lineas, f
        acomodado = F.acomodar_en_puestos(sorted(once, reverse=True), js, f)
        assert sorted(acomodado) == sorted(once) and [js[i].posicion for i in acomodado] == lineas, f


def test_ubica_y_cubre_por_puesto():
    js = [_jug(1, "POR", puesto="POR")] + [_jug(i + 2, "DEF", puesto=p) for i, p in enumerate(("LD", "DFC", "LI", "DFC"))]
    js += [_jug(10 + i, "MED", puesto="MC") for i in range(3)]
    js += [_jug(20 + i, "DEL", puesto=p) for i, p in enumerate(("ED", "DC", "EI"))]
    js += [_jug(30, "DEF", 72, "DFC"), _jug(31, "DEF", 70, "LI")]
    for j in js:
        j.puestos_sec = []
    once = F.mejor_once(js[:11], "4-3-3")
    assert [js[i].puesto for i in once][1:5] == ["LI", "DFC", "DFC", "LD"]
    alin = Alineacion(titulares=list(once), formacion="4-3-3", convocados=[11, 12])
    js[once[1]].lesion_dias = 10
    F.retirar_no_disponibles(alin, js)
    assert js[alin.titulares[1]].puesto == "LI"


def test_rendimiento_y_colores():
    j = _jug(1, "DEF", puesto="LD")
    j.puestos_sec = []
    r = lambda p: P.rendimiento(j, p)   # noqa: E731
    assert r("LD") == 1.0 and r("CAD") == 0.95 and r("DFC") == 0.88 and r("MC") == 0.75
    assert r("DC") == 0.65 and r("POR") == 0.40
    assert [P.color(x) for x in (1.0, 0.97, 0.95, 0.88, 0.75)] == [None, None, "amarillo", "naranja", "rojo"]
    assert all(P._TABLA[(a, b)] == P._TABLA[(b, a)] for a in P.PUESTOS for b in P.PUESTOS)
    assert P.aprender(j, "MC") and not P.aprender(j, "MC") and not P.aprender(j, "LD")
    assert r("MC") == 0.97 and r("MCO") == 0.95      # el mejor de sus puestos
    for p in ("DFC", "MD", "LI"):
        assert P.aprender(j, p)
    assert not P.aprender(j, "CAD") and len(j.puestos_sec) == 4
    assert P.desde_codigo("lwb") == "CAI" and P.desde_codigo("ST") == "DC" and P.desde_codigo("x") == ""


def test_bono_por_estilo():
    from alpha_football.estilos import ESTILOS_DT
    assert set(P.PUESTOS_CLAVE) == set(ESTILOS_DT)
    det = F.puestos_detalle("4-3-3")
    once = [_jug(i + 1, P.PUESTOS[p][1], puesto=p) for i, p in enumerate(det)]
    for j in once:
        j.puestos_sec = []
    assert P.bono_clave("fullbackismo", once, det) == 0.0
    for k in (1, 4):
        for a in ("ataque", "defensa", "fisico", "tecnica", "mental"):
            setattr(once[k], a, 85)
    assert 0.0 < P.bono_clave("fullbackismo", once, det) <= 0.04
    mal = list(once)
    mal[1], mal[10] = mal[10], mal[1]
    mal[4], mal[8] = mal[8], mal[4]
    assert abs(P.bono_clave("fullbackismo", mal, det) + 0.04) < 1e-9
    bien = _equipo("b", list(once), estilo="fullbackismo")
    flojo = _equipo("m", list(once), estilo="fullbackismo")
    flojo.alineacion_activa.titulares = [bien.alineacion_activa.titulares[i] for i in (0, 10, 2, 3, 8, 5, 6, 7, 4, 9, 1)]
    assert E.synergy_equipo(bien) > E.synergy_equipo(flojo)


def test_cambio_hereda_puesto():
    from alpha_football import partido_ctx as PC
    a, b = _equipo("a", _plantel(0)), _equipo("b", _plantel(100))
    ctx = PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b))
    sale = ctx.en_cancha['l'][4]
    entra = a.jugadores[-1]
    PC.aplicar_evento(ctx, {"tipo": "cambio", "lado": "l", "minuto": 60, "sale": sale, "entra": entra})
    assert ctx.puestos[PC.clave(entra)] == F.puestos_detalle("4-3-3")[4]


def _goles(parejas, n=300):
    random.seed(7)
    total = 0
    for i in range(n):
        a, b = parejas[i % len(parejas)]
        res = E.simular_partido(a, b, aplicar_fisico=False)
        total += res.goles_local + res.goles_visitante
    return total / n


def test_goles_bien_ubicados():
    parejas = [(_equipo(f"l{k}", _plantel(k * 100, azar=True)), _equipo(f"v{k}", _plantel(k * 100 + 50, azar=True)))
               for k in range(5)]
    ahora = _goles(parejas)
    rend, bono = P.rendimiento, P.bono_clave
    P.rendimiento, P.bono_clave = lambda j, p: 1.0, lambda *a: 0.0
    try:
        antes = _goles(parejas)
    finally:
        P.rendimiento, P.bono_clave = rend, bono
    print(f"    goles por partido: antes {antes:.3f}, ahora {ahora:.3f}")
    assert abs(ahora - antes) <= 0.05 * antes


if __name__ == "__main__":
    fallos = 0
    for nombre, fn in list(globals().items()):
        if nombre.startswith("test_"):
            try:
                fn(); print(f"OK  {nombre}")
            except Exception as e:
                fallos += 1; print(f"FALLO {nombre}: {type(e).__name__}: {e}")
    sys.exit(1 if fallos else 0)
