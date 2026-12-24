"""Para las pruebas que juegan solo la liga: tu copa nacional, al día (si no, el calendario se detiene en ella)."""
from alpha_football import copas_nacionales as NAC


def al_dia(e) -> None:
    NAC.avanzar(e)
    while True:
        p = NAC.pendiente_user(e)
        if not p:
            return
        NAC.registrar_resultado(e, p['id'], 1, 0)
        NAC.avanzar(e)
