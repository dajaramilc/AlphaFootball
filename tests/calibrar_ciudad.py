"""Calibración de la ciudad deportiva (manual): dos temporadas con un club grande y uno chico, gastando todo en la
ciudad y sin gastar nada. Mira caja, valor de lo construido, puntos y ventaja en la cancha.
Uso: python tests/calibrar_ciudad.py [repeticiones]"""
import sys, os, random, logging, copy
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(_AQUI), _AQUI]
os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'
logging.disable(logging.CRITICAL)

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None
from alpha_football import ambiente, calendario as CAL, ciudad as C, ciudad_sucesos as CS, engine, finanzas as F
from alpha_football.ui.league_screen import _simular_jornada_liga_fondo
from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada
from test_calendario import _e

_simular = engine.simular_partido


def _hoy(e):
    """El próximo partido de LIGA: aquí nadie juega las copas y una llave pendiente congelaría la fecha."""
    evs = [x for x in CAL.eventos_user(e) if x['tipo'] == 'liga']
    return next((x['fecha'] for x in evs if not x['jugado']), evs[-1]['fecha'])


C.hoy = _hoy


def gastar(e, cuenta):
    while True:
        libres = sorted((C.costo(e, k), k) for k in C.ORDEN if C.puede_construir(e, k)[0])
        if not libres:
            break
        cuenta['obras'] += libres[0][0]
        C.construir(e, libres[0][1])
    for k in C.ORDEN:
        while C.corte_libre(e, k):
            C.elegir_rama(e, k, C.corte_libre(e, k), 'a')
        if not C.encargado(e, k):
            C.contratar(e, k, C.candidatos(e, k)[0])


def correr(base, gasta, semilla):
    random.seed(semilla)
    e, cuenta, out = copy.deepcopy(base), {'obras': 0}, []
    C.asegurar(e)
    F.asegurar_contratos(e)
    for _t in range(2):
        mi, liga = e['mi_equipo'], e['liga']
        ini, marca = mi.balance, []

        def juega(a, b, **kw):
            mio = mi in (a, b)
            r = _simular(a, b, **({**kw, 'ambiente': ambiente.para_partido(e, a, b)} if mio else kw))
            if mio:
                marca.append((a is mi, *((r.goles_local, r.goles_visitante) if a is mi else (r.goles_visitante, r.goles_local))))
            return r
        engine.simular_partido = juega
        while True:
            if gasta:
                gastar(e, cuenta)
            marca.clear()
            if not _simular_jornada_liga_fondo(liga):
                break
            pend = [p.jornada for p in liga.calendario if not p.jugado]
            liga.jornada_actual = min(pend) if pend else liga.num_jornadas
            C.marcar(e)
            for m in marca:
                F.procesar_jornada(e, *m)
            if CS.activo(e):
                CS.resolver(e, 0)
        tabla = sorted(liga.equipos, key=lambda x: (x.puntos, x.gf - x.gc), reverse=True)
        out.append((ini, mi.balance, mi.puntos, tabla.index(mi) + 1, C.mantenimiento_anual(e), C.nivel_medio(e),
                    C.factor(e, 'empuje') - 1, C.factor(e, 'rinde') - 1))
        engine.simular_partido = _simular
        if _t == 0:
            avanzar_nueva_temporada(e)
    return out, cuenta['obras']


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for tipo, idx in (('premier', 0), ('betplay', 9)):
        base = _e(tipo, idx)
        print(f"{base['mi_equipo'].nombre} (ingresos típicos {C._base(base) / 1e6:.1f}M)")
        for gasta in (False, True):
            corridas = [correr(base, gasta, s) for s in range(n)]
            for t in range(2):
                f = [r[0][t] for r in corridas]
                m = [sum(x[i] for x in f) / n for i in range(8)]
                print(f"  {'gasta todo' if gasta else 'no gasta  '} T{t + 1}: caja {m[0] / 1e6:6.1f}M -> {m[1] / 1e6:6.1f}M · {m[2]:.0f} puntos, puesto {m[3]:.1f}"
                      f" · gastos {m[4] / 1e6:.1f}M/año · nivel medio {m[5]:.1f} · en casa +{m[6] * 100:.1f}%, fuera +{m[7] * 100:.1f}%")
            print(f"  {'':10} en obras: {sum(r[1] for r in corridas) / n / 1e6:.1f}M")
