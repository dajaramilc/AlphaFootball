# -*- coding: utf-8 -*-
"""Arranque para las pruebas escritas al estilo pytest: `correr(globals())` las ejecuta como guion suelto,
con un `monkeypatch` y un `caplog` mínimos."""
import inspect
import logging
import os
import traceback


def mis_partes(cosas) -> list:
    """Las que le tocan a este proceso cuando tests/correr.py reparte la prueba (PARTE=1/4); a mano, todas."""
    k, n = (int(x) for x in os.environ.get('PARTE', '0/1').split('/'))
    return list(cosas)[k::n]


class _Parche:
    def __init__(self):
        self._antes = []

    def setattr(self, objeto, nombre, valor):
        self._antes.append((objeto, nombre, getattr(objeto, nombre)))
        setattr(objeto, nombre, valor)

    def deshacer(self):
        for objeto, nombre, valor in reversed(self._antes):
            setattr(objeto, nombre, valor)


class _Registro(logging.Handler):
    def __init__(self):
        super().__init__(level=0)
        self.records = []
        logging.getLogger().addHandler(self)

    def emit(self, record):
        self.records.append(record)

    @property
    def text(self):
        return "\n".join(r.getMessage() for r in self.records)

    def at_level(self, _nivel, logger=None):
        import contextlib
        return contextlib.nullcontext(self)

    def set_level(self, *_a, **_k):
        pass

    def clear(self):
        self.records.clear()

    def deshacer(self):
        logging.getLogger().removeHandler(self)


ACCESORIOS = {'monkeypatch': _Parche, 'caplog': _Registro}


def correr(espacio: dict) -> None:
    pruebas = [(n, f) for n, f in list(espacio.items()) if n.startswith('test_') and callable(f)]
    fallas = 0
    for n, f in pruebas:
        puestos = {}
        try:
            puestos = {p: ACCESORIOS[p]() for p in inspect.signature(f).parameters}
            f(**puestos)
            print(f"  {n}: OK")
        except Exception:
            fallas += 1
            print(f"  {n}: FALLA")
            traceback.print_exc()
        finally:
            for a in puestos.values():
                a.deshacer()
    print(f"{len(pruebas) - fallas}/{len(pruebas)} pruebas pasaron")
    raise SystemExit(1 if fallas else 0)
