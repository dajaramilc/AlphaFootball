# -*- coding: utf-8 -*-
"""Montos que se escriben. `editar_valor` (v3.5.0): un dígito al final. `CampoMonto`: campo de texto con cursor;
el primer dígito reemplaza la cifra, 15.5 son millones, 12.000.000 es lo que parece, M y K multiplican y Esc
devuelve lo que había."""
from decimal import Decimal, InvalidOperation

import pygame

MAX_MONTO = 10 ** 12 - 1


def editar_valor(v: int, ev) -> int:
    v = int(v or 0)
    if getattr(ev, 'type', None) != pygame.KEYDOWN:
        return v
    if ev.key == pygame.K_BACKSPACE:
        return v // 10
    u = getattr(ev, 'unicode', '') or ''
    if len(u) == 1 and u.isdigit():
        nuevo = v * 10 + int(u)
        return nuevo if nuevo <= MAX_MONTO else v
    return v


class CampoMonto:
    """Un monto que se edita como texto. `t` guarda dígitos y, si acaso, un punto: con uno o dos decimales son
    millones; al tercer dígito era un separador de miles y se quita."""

    def __init__(self):
        self.activo, self.t, self.cur, self.sel, self.antes = False, '', 0, False, 0

    def abrir(self, v: int, sel: bool = True) -> None:
        v = max(0, int(v or 0))
        self.activo, self.t, self.sel, self.antes = True, str(v) if v else '', sel, v
        self.cur = len(self.t)

    def cerrar(self) -> None:
        self.activo = self.sel = False

    def _millones(self) -> bool:
        return '.' in self.t and len(self.t.partition('.')[0]) <= 3

    def valor(self) -> int:
        try:
            v = Decimal(self.t) * 1_000_000 if self._millones() else int(self.t.replace('.', '') or 0)
            return min(MAX_MONTO, int(v))
        except (InvalidOperation, ValueError):
            return 0

    def _poner(self, letra: str) -> None:
        if self.sel:
            self.t, self.cur, self.sel = '', 0, False
        nuevo = self.t[:self.cur] + letra + self.t[self.cur:]
        entero, _p, decimal = nuevo.partition('.')
        if len(entero) + len(decimal) > 12:
            return
        self.t, self.cur = nuevo, self.cur + len(letra)
        if len(decimal) == 3:                      # 850.000: eran miles
            self.t, self.cur = self.t.replace('.', ''), self.cur - 1

    def tecla(self, ev) -> None:
        k, u = ev.key, getattr(ev, 'unicode', '') or ''
        if k == pygame.K_a and getattr(ev, 'mod', 0) & pygame.KMOD_CTRL:
            self.sel, self.cur = bool(self.t), len(self.t)
        elif k in (pygame.K_BACKSPACE, pygame.K_DELETE):
            if self.sel:
                self.t, self.cur, self.sel = '', 0, False
            elif k == pygame.K_DELETE:
                self.t = self.t[:self.cur] + self.t[self.cur + 1:]
            elif self.cur:
                self.t, self.cur = self.t[:self.cur - 1] + self.t[self.cur:], self.cur - 1
        elif k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME, pygame.K_END):
            fin = len(self.t)
            self.cur = {pygame.K_HOME: 0, pygame.K_END: fin,
                        pygame.K_LEFT: 0 if self.sel else max(0, self.cur - 1),
                        pygame.K_RIGHT: fin if self.sel else min(fin, self.cur + 1)}[k]
            self.sel = False
        elif len(u) == 1 and u in '0123456789':
            self._poner(u)
        elif u in ('.', ',') and (self.sel or '.' not in self.t):
            self._poner('0.' if self.sel or not self.t else '.')
        elif u.lower() in ('m', 'k') and u and self.t:
            v = self.valor() if self._millones() else int(self.t.replace('.', '')) * (1_000_000 if u.lower() == 'm' else 1_000)
            self.t, self.sel = str(min(MAX_MONTO, v)), False
            self.cur = len(self.t)

    def atender(self, eventos: list, rect, v: int) -> tuple:
        """(eventos que no usó, valor). Mientras se escribe, el teclado es del campo."""
        resto, v = [], int(v or 0)
        for ev in eventos:
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if pygame.Rect(rect).collidepoint(ev.pos):
                    self.pulsar(v)
                    continue
                self.cerrar()
            elif ev.type == pygame.KEYDOWN and self.activo:
                if ev.key == pygame.K_ESCAPE:
                    v = self.antes
                    self.cerrar()
                    continue
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.cerrar()
                    continue
                if ev.key not in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
                    self.tecla(ev)
                    v = self.valor()
                    continue
                self.cerrar()                      # Tab y las flechas verticales siguen a los botones
            elif ev.type == pygame.KEYDOWN and ((getattr(ev, 'unicode', '') or ' ') in '0123456789' or ev.key == pygame.K_BACKSPACE):
                self.abrir(v, sel=ev.key != pygame.K_BACKSPACE)
                self.tecla(ev)
                v = self.valor()
                continue
            resto.append(ev)
        return resto, v

    def pulsar(self, v: int) -> None:
        """Clic o Enter sobre el campo: lo abre con todo elegido; otra vez, pone el cursor al final."""
        if self.activo:
            self.sel, self.cur = False, len(self.t)
        else:
            self.abrir(v)

    def _partes(self) -> tuple:
        """(texto que se ve, cuántas letras quedan a la izquierda del cursor)."""
        if '.' in self.t:
            return f"${self.t}" + (" M" if self._millones() else ""), 1 + self.cur
        visto = f"${int(self.t):,}" if self.t else "$"
        n = i = 0
        for i, c in enumerate(visto):
            if n == self.cur:
                break
            n += c.isdigit()
        else:
            i = len(visto)
        return visto, max(1, i)

    def dibujar(self, screen, rect, v: int, encima: bool = False, px: int = 34) -> None:
        from alpha_football.ui import manga as M
        r = pygame.Rect(rect)
        pygame.draw.rect(screen, M.PAPEL, r)
        pygame.draw.rect(screen, M.ROJO if self.activo or encima else M.TINTA, r, 4 if self.activo else 3)
        visto, i = self._partes() if self.activo else (f"${int(v or 0):,}", 0)
        while px > 16 and M.fuente(px, 'titulo').size(visto)[0] > r.width - 28:
            px -= 1
        f = M.fuente(px, 'titulo')
        ancho = f.size(visto)[0]
        x = r.centerx - ancho // 2
        if self.activo and self.sel and self.t:
            pygame.draw.rect(screen, M.TINTA, (x - 6, r.y + 8, ancho + 12, r.height - 16))
            M.texto(screen, visto, r.center, px, 'titulo', M.PAPEL, 'center')
            return
        M.texto(screen, visto, r.center, px, 'titulo', M.TINTA, 'center')
        if self.activo and (pygame.time.get_ticks() // 500) % 2 == 0:
            pygame.draw.rect(screen, M.ROJO, (x + f.size(visto[:i])[0], r.y + 9, 3, r.height - 18))
