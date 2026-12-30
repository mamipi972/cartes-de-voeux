# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
"""
Les styles de dessin du greffon « Cartes de vœux ».

Indépendant de GIMP : bibliothèque standard et pycairo seulement.

Une histoire est dessinée une seule fois, avec les ordres habituels de cairo (remplir, tracer).
Chaque style est un contexte cairo qui exécute ces ordres à sa façon : contour d'encre, ombre de
papier, hachures, craie, tube lumineux, gros pixels. Toutes les histoires existent donc dans tous
les styles, sans être redessinées.

« Unité » : celle des histoires (voir Plateau dans cartes_de_voeux_scenes.py).
"""
import colorsys
import math
import random

import cairo

VERSION = "1.3"

STYLES = [("aplat", "Couleurs unies"), ("bd", "Bande dessinée"), ("papier", "Papier découpé"),
          ("crayon", "Crayons de couleur"), ("craie", "Craie sur ardoise"), ("neon", "Néon"),
          ("pixel", "Jeu vidéo rétro")]

PETIT = 3.2                 # unités : en dessous, une forme est un détail, dessiné tel quel
IMMENSE = 150.0             # unités : au-delà, c'est un décor (sol, colline), pas un objet
TRAIT_EPAIS = 3.4           # unités : un trait plus large est un membre (bras, jambe), pas une ligne
ENCRE = (0.07, 0.06, 0.13)
PAPIER = (0.992, 0.973, 0.925)
PIXELS_PETIT_COTE = 180     # style « jeu vidéo » : nombre de gros pixels sur le petit côté

_r = random.Random(2027)
_ALEA = [max(-1.0, min(1.0, _r.gauss(0, 0.5))) for _i in range(2053)]


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _hexa(s):
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def _en_hexa(c):
    return "#%02x%02x%02x" % tuple(int(round(255 * min(1.0, max(0.0, v)))) for v in c)


def lumiere(c):
    return 0.30 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def pastel(c):
    """Couleur de craie : claire, un peu passée ; un noir devient un gris clair."""
    c = _mix(c, (1, 1, 1), 0.38)
    while lumiere(c) < 0.60:
        c = _mix(c, (1, 1, 1), 0.2)
    return c


def lumineux(c):
    """Couleur de tube au néon : vive ; un noir ou un gris devient un blanc bleuté."""
    h, s, v = colorsys.rgb_to_hsv(*c)
    if s < 0.16 or v < 0.12:
        return (0.80, 0.86, 1.0)
    return colorsys.hsv_to_rgb(h, min(1.0, s * 1.1), max(0.92, v))


def palette_style(pal, style):
    """Certains styles imposent leur fond ; les couleurs vives restent celles de la palette."""
    pal = dict(pal)
    accents = ("accent", "accent2", "accent3")
    if style == "craie":
        pal.update(haut="#1f2e2a", bas="#2c4039", sol="#34493f", texte="#f6f3e8", sombre=True)
        pal.update({k: _en_hexa(pastel(_hexa(pal[k]))) for k in accents})
    elif style == "neon":
        pal.update(haut="#05050f", bas="#0e0a26", sol="#0b0a1c", texte="#f3f0ff", sombre=True)
        pal.update({k: _en_hexa(lumineux(_hexa(pal[k]))) for k in accents})
    elif style == "crayon":
        teinte = _hexa(pal["accent3"])                  # un ciel de couleur vive, à peine posée
        pal.update(haut=_en_hexa(PAPIER), bas=_en_hexa(_mix(PAPIER, teinte, 0.22)),
                   sol=_en_hexa(_mix((0.98, 0.97, 0.93), _mix(teinte, (0.35, 0.62, 0.40), 0.55), 0.60)), texte="#3a3340", sombre=False)
        titre = _hexa(pal["accent"])
        if lumiere(titre) > 0.60:                       # jaune : prendre la deuxième couleur vive
            titre = _hexa(pal["accent2"])
        while lumiere(titre) > 0.42:                    # un titre jaune ne se lirait pas sur du papier
            titre = _mix(titre, (0.25, 0.05, 0.05), 0.12)
        pal["titre"] = _en_hexa(titre)
    return pal


class Style(cairo.Context):
    """Contexte « couleurs unies » : cairo tel quel, plus de quoi mesurer en unités."""

    def regler(self, unite, t, pal):
        self.unite = max(1e-6, unite)                    # pixels par unité
        self.t = t
        self.pal = pal
        self.rang = 0
        return self

    def fond(self, x, y, w, h):
        """Appelée quand le ciel vient d'être peint (coordonnées en unités)."""

    def _echelle(self):
        m = self.get_matrix()
        return math.sqrt(abs(m.xx * m.yy - m.xy * m.yx)) or 1e-6

    def _large(self, unites, mini_px=0.8):
        """Épaisseur de trait donnée en unités, jamais plus fine que `mini_px` pixels."""
        return max(mini_px, unites * self.unite) / self._echelle()

    def _taille(self):
        x0, y0, x1, y1 = self.path_extents()
        return max(x1 - x0, y1 - y0) * self._echelle() / self.unite

    def _couleur(self):
        """(couleur, opacité), ou None si la source est un dégradé ou une image."""
        s = self.get_source()
        if not isinstance(s, cairo.SolidPattern):
            return None
        r, g, b, a = s.get_rgba()
        return (r, g, b), a

    # ---- les deux ordres que les styles réinterprètent
    def fill(self):
        self._forme()
        self.new_path()

    def fill_preserve(self):
        self._forme()

    def stroke(self):
        self._trait()
        self.new_path()

    def _forme(self):
        cairo.Context.fill_preserve(self)

    def _trait(self):
        cairo.Context.stroke_preserve(self)

    # ---- outils communs
    def _encrer(self, couleur, large, alpha=1.0, mini_px=0.8):
        """Trace le chemin courant sans rien changer d'autre."""
        self.save()
        self.set_source_rgba(*(tuple(couleur) + (alpha,)))
        self.set_line_width(self._large(large, mini_px))
        self.set_line_join(cairo.LINE_JOIN_ROUND)
        cairo.Context.stroke_preserve(self)
        self.restore()

    def _elargir(self, couleur, en_plus, alpha=1.0):
        """Retrace un membre en plus large (ou plus fin) : c'est ainsi qu'il reçoit un contour."""
        self.save()
        self.set_source_rgba(*(tuple(couleur) + (alpha,)))
        self.set_line_width(max(0.01, self.get_line_width() + en_plus * self.unite / self._echelle()))
        cairo.Context.stroke_preserve(self)
        self.restore()

    def _remplir(self, couleur, alpha=1.0):
        self.save()
        self.set_source_rgba(*(tuple(couleur) + (alpha,)))
        cairo.Context.fill_preserve(self)
        self.restore()

    def _main_levee(self, couleur, large, tremble, alpha=1.0, graine=0):
        """Trace le chemin courant d'une main qui tremble un peu (de façon reproductible)."""
        chemin = self.copy_path()
        plat = self.copy_path_flat()
        u = self.unite / self._echelle()                 # une unité, dans le repère courant
        pas, d = 5.0 * u, tremble * u
        n = (self.rang * 97 + graine * 389 + int(self.t * 5) * 31) % len(_ALEA)

        def bruit():
            nonlocal n
            n = (n + 1) % len(_ALEA)
            return _ALEA[n] * d
        self.save()
        self.new_path()
        x0 = y0 = xd = yd = 0.0

        def aller(x, y):
            nonlocal x0, y0
            k = min(40, int(math.hypot(x - x0, y - y0) / pas))
            for i in range(1, k + 1):
                q = i / float(k + 1)
                self.line_to(x0 + (x - x0) * q + bruit(), y0 + (y - y0) * q + bruit())
            self.line_to(x + bruit(), y + bruit())
            x0, y0 = x, y
        for genre, pts in plat:
            if genre == cairo.PATH_MOVE_TO:
                x0, y0 = xd, yd = pts
                self.move_to(x0 + bruit(), y0 + bruit())
            elif genre == cairo.PATH_LINE_TO:
                aller(*pts)
            elif genre == cairo.PATH_CLOSE_PATH:
                aller(xd, yd)
        self.set_source_rgba(*(tuple(couleur) + (alpha,)))
        self.set_line_width(self._large(large))
        self.set_line_join(cairo.LINE_JOIN_ROUND)
        self.set_line_cap(cairo.LINE_CAP_ROUND)
        cairo.Context.stroke(self)
        self.restore()
        self.new_path()
        self.append_path(chemin)

    def _objet(self, seuil=0.9):
        """(couleur, taille) si le chemin est un vrai objet opaque ; None pour un détail ou un voile."""
        s = self._couleur()
        if s is None or s[1] < seuil:
            return None
        t = self._taille()
        return (s[0], t) if t >= PETIT else None

    def _membre(self):
        """Couleur si le trait est assez épais pour être un bras ou une jambe."""
        s = self._couleur()
        if s and s[1] > 0.9 and self.get_line_width() * self._echelle() / self.unite >= TRAIT_EPAIS:
            return s[0]
        return None


class BandeDessinee(Style):
    """Contours d'encre et trame de points dans le ciel."""

    def fond(self, x, y, w, h):
        self.save()
        clair = self.pal["sombre"]
        pas = 6.5
        self.set_source_rgba(*(((1, 1, 1) if clair else _hexa(self.pal["accent2"])) + (0.09 if clair else 0.16,)))
        for j in range(int(h / pas * 2) + 2):
            yy = y + j * pas / 2
            q = 1.9 * (1 - j * pas / 2 / h)
            if q <= 0.15:
                break
            for i in range(int(w / pas) + 2):
                xx = x + (i + 0.5 * (j % 2)) * pas
                self.new_sub_path()
                self.arc(xx, yy, q, 0, 2 * math.pi)
        cairo.Context.fill(self)
        self.restore()

    def _forme(self):
        cairo.Context.fill_preserve(self)
        o = self._objet()
        if o:
            self._encrer(ENCRE, 0.85 if o[1] > 9 else 0.55)

    def _trait(self):
        if self._membre():
            self._elargir(ENCRE, 1.6)
        cairo.Context.stroke_preserve(self)


class Papier(Style):
    """Feuilles découpées et superposées : chacune porte une ombre et un bord clair."""

    def fond(self, x, y, w, h):
        """Le ciel : cinq feuilles ondulées, de plus en plus claires vers le bas."""
        haut, bas = _hexa(self.pal["haut"]), _hexa(self.pal["bas"])
        for i in range(1, 6):
            k = i / 5.0
            yy = y + h * (0.05 + 0.155 * i)
            self.save()
            self.new_path()
            self.move_to(x, y + h)
            n = 40
            for j in range(n + 1):
                xx = x + w * j / float(n)
                self.line_to(xx, yy + h * 0.022 * math.sin(xx / 13.0 + i * 1.9) + h * 0.010 * math.sin(xx / 5.5 + i))
            self.line_to(x + w, y + h)
            self.close_path()
            self.set_source_rgb(*_mix(_mix(haut, bas, k), (1, 1, 1), 0.05 * k))
            self._forme()
            self.restore()
        self.new_path()

    def _decale(self, dx, dy, alpha, trait):
        chemin = self.copy_path()
        self.save()
        m = self.get_matrix()
        self.set_matrix(cairo.Matrix(m.xx, m.yx, m.xy, m.yy, m.x0 + dx * self.unite, m.y0 + dy * self.unite))
        self.new_path()
        self.append_path(chemin)
        self.set_source_rgba(0, 0, 0.05, alpha)
        if trait:
            cairo.Context.stroke(self)
        else:
            cairo.Context.fill(self)
        self.restore()
        self.new_path()
        self.append_path(chemin)

    def _forme(self):
        o = self._objet()
        if o:
            for q, a in ((1.0, 0.15), (0.62, 0.15), (0.3, 0.14)):
                self._decale(1.1 * q, 1.9 * q if o[1] < IMMENSE else -2.0 * q, a, False)
        cairo.Context.fill_preserve(self)
        if o:
            self._encrer(_mix(o[0], (1, 1, 1), 0.55), 0.42, 0.8, 0.7)

    def _trait(self):
        if self._membre():
            for q, a in ((1.0, 0.15), (0.62, 0.15), (0.3, 0.14)):
                self._decale(1.1 * q, 1.9 * q, a, True)
        cairo.Context.stroke_preserve(self)


class Crayon(Style):
    """Papier crème, hachures et contours à main levée."""

    def _hachures(self, couleur, alpha):
        n = max(3, int(round(1.7 * self.unite)))
        tuile = cairo.ImageSurface(cairo.FORMAT_A8, n, n)
        c = cairo.Context(tuile)
        c.set_line_width(max(0.7, 0.34 * n))
        for d in (-n, 0, n):
            c.move_to(d - n, n * 2)
            c.line_to(d + n * 2, -n)
        c.stroke()
        motif = cairo.SurfacePattern(tuile)
        motif.set_extend(cairo.EXTEND_REPEAT)
        self.save()
        self.clip_preserve()
        self.set_source_rgba(*(tuple(couleur) + (alpha,)))
        self.identity_matrix()
        self.mask(motif)
        self.restore()

    def fond(self, x, y, w, h):
        self.save()
        self.rectangle(x, y, w, h)
        self._hachures(_mix(PAPIER, _hexa(self.pal["bas"]), 0.9), 0.5)
        self.restore()
        self.new_path()

    def _forme(self):
        o = self._objet()
        if not o:
            s = self._couleur()
            if s and lumiere(s[0]) > 0.93 and s[1] < 0.95 and self._taille() < 30:
                return                                   # reflet blanc : invisible sur du papier
            cairo.Context.fill_preserve(self)
            return
        self.rang += 1
        coul = o[0]
        self._remplir(_mix(coul, (1, 1, 1), 0.42))
        if lumiere(coul) < 0.95:
            self._hachures(coul, 0.75)
        trait = _mix(coul, (0.16, 0.12, 0.20), 0.62)
        self._main_levee(trait, 0.55, 0.38)
        if o[1] > 8:
            self._main_levee(trait, 0.35, 0.65, 0.6, 1)

    def _trait(self):
        coul = self._membre()
        if coul:
            self._elargir(_mix(coul, (0.16, 0.12, 0.20), 0.62), 0.9)
            self._elargir(_mix(coul, (1, 1, 1), 0.22), 0.0)
        else:
            cairo.Context.stroke_preserve(self)


class Craie(Style):
    """Traits de craie sur une ardoise."""

    def _forme(self):
        s = self._couleur()
        if s is None:
            cairo.Context.fill_preserve(self)
            return
        coul, a = s
        o = self._objet()
        if not o:
            if lumiere(coul) < 0.1 and a < 0.6:
                return                                   # ombre portée : une ardoise n'en a pas
            self._remplir(pastel(coul), a)
            return
        self.rang += 1
        p = pastel(coul)
        ardoise = _hexa(self.pal["bas"])
        self._remplir(_mix(ardoise, p, 0.20 if o[1] < IMMENSE else 0.07))
        self._main_levee(p, 0.75, 0.30, 0.95)
        self._main_levee(p, 0.55, 0.75, 0.40, 1)

    def _trait(self):
        coul = self._membre()
        s = self._couleur()
        if coul:
            p = pastel(coul)
            self._elargir(p, 0.5)
            self._elargir(_mix(_hexa(self.pal["bas"]), p, 0.20), -1.0)
        elif s:
            self.save()
            self.set_source_rgba(*(pastel(s[0]) + (s[1],)))
            cairo.Context.stroke_preserve(self)
            self.restore()
        else:
            cairo.Context.stroke_preserve(self)


class Neon(Style):
    """Tubes lumineux dans la nuit."""
    NUIT = (0.03, 0.03, 0.09)

    def _forme(self):
        s = self._couleur()
        if s is None:
            cairo.Context.fill_preserve(self)
            return
        coul, a = s
        v = lumineux(coul)
        o = self._objet()
        if not o:
            if lumiere(coul) < 0.1 and a < 0.6:
                return
            self._remplir(v, a)
            return
        self._remplir(_mix(self.NUIT, v, 0.10))
        for large, al in ((3.4, 0.09), (2.0, 0.16), (1.1, 0.35)):
            self._encrer(v, large, al)
        self._encrer(_mix(v, (1, 1, 1), 0.45), 0.5)

    def _trait(self):
        coul = self._membre()
        s = self._couleur()
        if coul:
            v = lumineux(coul)
            self._elargir(v, 2.2, 0.10)
            self._elargir(v, 1.1, 0.22)
            self._elargir(_mix(v, (1, 1, 1), 0.45), 0.2)
            self._elargir(_mix(self.NUIT, v, 0.10), -0.9)
        elif s:
            self.save()
            self.set_source_rgba(*(lumineux(s[0]) + (s[1],)))
            cairo.Context.stroke_preserve(self)
            self.restore()
        else:
            cairo.Context.stroke_preserve(self)


class Pixel(Style):
    """Dessiné tout petit et sans adoucir les bords ; core.py l'agrandit ensuite en gros pixels."""

    def regler(self, unite, t, pal):
        self.set_antialias(cairo.ANTIALIAS_NONE)
        return Style.regler(self, unite, t, pal)

    def _forme(self):
        if self._taille() * self.unite < 1.3:            # plus petit qu'un pixel : un pixel quand même
            x0, y0, x1, y1 = self.path_extents()
            x, y = self.user_to_device((x0 + x1) / 2, (y0 + y1) / 2)
            chemin = self.copy_path()
            self.save()
            self.identity_matrix()
            self.new_path()
            self.rectangle(math.floor(x), math.floor(y), 1, 1)
            cairo.Context.fill(self)
            self.restore()
            self.new_path()
            self.append_path(chemin)
        else:
            cairo.Context.fill_preserve(self)

    def _trait(self):
        self.save()
        self.set_line_width(max(self.get_line_width(), 1.0 / self._echelle()))
        cairo.Context.stroke_preserve(self)
        self.restore()


CLASSES = {"aplat": Style, "bd": BandeDessinee, "papier": Papier, "crayon": Crayon, "craie": Craie,
           "neon": Neon, "pixel": Pixel}


def contexte(surface, style, unite, t, pal):
    return CLASSES[style](surface).regler(unite, t, pal)


def bloc_pixel(petit_cote):
    """Côté d'un gros pixel, en pixels de la carte."""
    return max(1, int(round(petit_cote / float(PIXELS_PETIT_COTE))))
