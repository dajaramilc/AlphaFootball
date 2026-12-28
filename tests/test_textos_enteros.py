"""En el previo y en la ficha del jugador ningún texto se corta con «…»."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_noticias_gen import _estado   # noqa: E402 (arma pygame)
import pygame
from alpha_football import ambiente as A
from alpha_football.ui import ficha_jugador as FJ, manga as M, prepartido_screen as PP


def _cortados(dibujar) -> list:
    """Los textos que `dibujar` no pudo mostrar enteros."""
    original, cortes = M.recortar, []

    def espia(t, f, ancho):
        r = original(t, f, ancho)
        if r != M.PAD.traducir(str(t)):
            cortes.append(str(t))
        return r
    M._CABE.clear()
    M._PARRAFOS.clear()
    M.recortar = espia
    try:
        dibujar()
    finally:
        M.recortar = original
        M._CABE.clear()
    return cortes


def test_el_medidor_ve_los_cortes():
    s = pygame.Surface((1280, 720))
    assert _cortados(lambda: M.texto(s, "esto no cabe de ninguna manera", (0, 0), ancho=40))


def test_ficha_entera():
    e, s = _estado(), pygame.Surface((1280, 720))
    for q in e['liga'].equipos:
        for i, j in enumerate(q.jugadores):
            j.lesion_dias = 95 if i % 3 == 0 else 0
            malos = _cortados(lambda: FJ.dibujar_ventana(s, j, [('cerrar', "CERRAR (Esc)", None)], (0, 0), "Titular, en lista de transferibles", [], q))
            assert not malos, malos


def test_previo_entero_y_completo():
    e, s = _estado(), pygame.Surface((1280, 720))
    mi, puestos, original = e['mi_equipo'], [], PP._parrafos

    def espia(textos, *a, **k):
        r = original(textos, *a, **k)
        puestos.append((len(textos), len(r[0])))
        return r
    PP._parrafos = espia
    try:
        for q in [x for x in e['liga'].equipos if x is not mi]:
            for arb, tipo in A.ARBITROS:
                notas = [("ENEMIGO: más tarjetas y la moral va al doble.", True), (f"Pita {arb}: {A.FRASE_ARBITRO[tipo]}", False),
                         (f"Altura: {A.FRASE_CLIMA['altura']}", False), (PP.texto_lado_flojo(q) or "Su lado flojo: la derecha (Palestrina, 78)", False),
                         ("Su estilo podría complicarte la vida.", True), ("Piernas pesadas: entrenaron fuerte antes del partido.", True),
                         ("Cansados: Buscapleitos, Rodríguez-Fernández y 4 más.", True)]
                d = dict(notas=notas, forma=("PPPPP", "GGGGG"), dt=(("Carlo Anchelotti", "Italia", "Ancelotismo"), ("Tú", "", "Contragolpe")),
                         historial="1 victoria tuya, 0 empates y 3 derrotas", estadio="Fly Emirados El Emirato Frío",
                         tactica=PP.previa_tactica(e, mi, q, 'l', 'liga'))
                malos = _cortados(lambda: PP._dibujar_previa(s, d))
                assert not malos, malos
    finally:
        PP._parrafos = original
    assert all(a == b for a, b in puestos), "hay avisos que se quedan fuera"


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
