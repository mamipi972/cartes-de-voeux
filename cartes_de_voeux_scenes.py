# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
"""
Les histoires du greffon « Cartes de vœux » : dessins vectoriels animés.

Indépendant de GIMP : bibliothèque standard et pycairo seulement.

Chaque histoire est une fonction qui reçoit un « Plateau » et dessine un instant.
Repère du plateau : x = 0 au centre de l'action, y = 0 au sol, y négatif vers le haut.
L'action tient dans x de -50 à 50 et y de -100 à 0 ; le décor, lui, va jusqu'aux
bords de la carte (P.gauche, P.droite, P.haut, P.bas).

Le temps P.t va de 0 à DUREE_ECRITE secondes. Une carte plus longue ou plus courte joue
la même histoire, plus lentement ou plus vite.

Point d'ancrage de la tête : le corps est calculé à chaque instant (squelette), et la tête
est posée au bout du cou, avec son angle. Une photo détourée suit donc le corps toute seule.
"""
import math
import random

import cairo

VERSION = "1.4"
DUREE_ECRITE = 6.0                     # secondes : durée pour laquelle les histoires sont écrites
TAU = 2 * math.pi

PALETTES = [
    ("nuit", "Nuit dorée", dict(
        haut="#0b1437", bas="#43307a", sol="#1a1f4a", accent="#ffd166", accent2="#ff6b8b",
        accent3="#6fe0d2", texte="#fff8e6", sombre=True)),
    ("noir", "Noir et or", dict(
        haut="#0c0c12", bas="#2c2733", sol="#17151d", accent="#e6b94a", accent2="#f5e6b8",
        accent3="#b0782e", texte="#f7ecd0", sombre=True)),
    ("emeraude", "Émeraude", dict(
        haut="#06302c", bas="#127262", sol="#08423a", accent="#f2c14e", accent2="#f78154",
        accent3="#b4e7ce", texte="#fdf6e3", sombre=True)),
    ("fete", "Fête", dict(
        haut="#4a2378", bas="#d93f7c", sol="#3c1a5b", accent="#ffe45e", accent2="#5de2e7",
        accent3="#ff914d", texte="#ffffff", sombre=True)),
    ("givre", "Givre", dict(
        haut="#e6f4fc", bas="#a9d3ee", sol="#f7fcff", accent="#d7263d", accent2="#1b6ca8",
        accent3="#f4b942", texte="#14365c", sombre=False)),
    ("aurore", "Aurore", dict(
        haut="#fff0dc", bas="#ffb8a3", sol="#e98a80", accent="#c8324f", accent2="#f2a541",
        accent3="#3a7ca5", texte="#5a1f3a", sombre=False)),
]


# --------------------------------------------------------------------------
# Petits outils
# --------------------------------------------------------------------------
def hexa(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def melange(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def borne(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def avance(t, debut, duree):
    """Part accomplie (0 à 1) d'une étape qui commence à `debut` et dure `duree` secondes."""
    return borne((t - debut) / float(duree))


def doux(k):
    return k * k * (3 - 2 * k)


def rebond(k):
    """Arrivée élastique : dépasse un peu 1 puis y revient."""
    if k <= 0:
        return 0.0
    if k >= 1:
        return 1.0
    s = 1.9
    k -= 1
    return k * k * ((s + 1) * k + s) + 1


def rouler(c, x, y, w, h, r):
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -TAU / 4, 0)
    c.arc(x + w - r, y + h - r, r, 0, TAU / 4)
    c.arc(x + r, y + h - r, r, TAU / 4, TAU / 2)
    c.arc(x + r, y + r, r, TAU / 2, TAU * 3 / 4)
    c.close_path()


def rond(c, x, y, r):
    c.new_sub_path()
    c.arc(x, y, max(0.01, r), 0, TAU)


def ovale(c, x, y, rx, ry):
    c.save()
    c.translate(x, y)
    c.scale(max(0.01, rx), max(0.01, ry))
    c.new_sub_path()
    c.arc(0, 0, 1, 0, TAU)
    c.restore()


def etoile(c, x, y, r, branches=5, creux=0.45, angle=0.0):
    c.new_sub_path()
    for i in range(branches * 2):
        a = angle - TAU / 4 + i * TAU / (branches * 2)
        q = r if i % 2 == 0 else r * creux
        c.line_to(x + q * math.cos(a), y + q * math.sin(a))
    c.close_path()


class Plateau:
    """Tout ce dont une histoire a besoin pour dessiner un instant."""

    def __init__(self, c, cadre, t, pal, perso, annee, texte, zone=None, fond=None, voile=0.0,
                 decor=True):
        """fond : photo aux proportions de la carte, à la place du ciel. decor : dessiner aussi le sol,
        les collines, les étoiles… ; toujours vrai sans photo."""
        self.c = c
        self.fond = fond
        self.voile = voile                     # 0 à 1 : force du voile qui aide à lire le texte
        self.decor = decor or fond is None
        self.cx, self.sol, self.u, self.W, self.H = cadre
        self.t = t
        self.pal = pal
        self.perso = perso
        self.annee = annee
        self.zone = zone                       # (x0, y0, x1, y1) où sera le texte, ou None
        self.texte = texte                     # texte(c, mot, x, y, hauteur) : mot centré en x
        self.gauche = -self.cx / self.u
        self.droite = (self.W - self.cx) / self.u
        self.haut = -self.sol / self.u
        self.bas = (self.H - self.sol) / self.u
        self.accents = [hexa(pal[k]) for k in ("accent", "accent2", "accent3")]

    def sous_le_texte(self, x, y):
        return self.zone is not None and (self.zone[0] <= x <= self.zone[2] and self.zone[1] <= y <= self.zone[3])

    def col(self, nom, alpha=1.0):
        self.c.set_source_rgba(*(hexa(self.pal[nom]) + (alpha,)))

    # ------------------------------------------------------------- décors
    def photo_de_fond(self):
        """La photo, telle quelle dans tous les styles, puis un voile plus dense sous le texte."""
        c = self.c
        larg, haute = self.droite - self.gauche, self.bas - self.haut
        c.save()
        c.translate(self.gauche, self.haut)
        c.scale(larg / self.fond.get_width(), haute / self.fond.get_height())
        c.set_source_surface(self.fond, 0, 0)
        c.get_source().set_extend(cairo.EXTEND_PAD)
        cairo.Context.paint(c)
        c.restore()
        if self.voile <= 0:
            return
        teinte = hexa(self.pal["haut"])
        partout, texte = (0.35, 0.75) if self.pal["sombre"] else (0.45, 1.25)   # texte foncé : voile clair, plus fort
        c.set_source_rgba(*(teinte + (partout * self.voile,)))
        cairo.Context.paint(c)
        if self.zone is None:
            return
        x0, _y0, x1, y1 = self.zone
        if x1 < 0:                             # carte couchée : le texte est à gauche
            g = cairo.LinearGradient(x1 - 0.15 * (x1 - x0), 0, x1 + 0.22 * (x1 - x0), 0)
        else:                                  # sinon il est en haut
            g = cairo.LinearGradient(0, y1 - 0.30 * (y1 - self.haut), 0, y1 + 0.25 * (y1 - self.haut))
        g.add_color_stop_rgba(0, *(teinte + (min(1.0, texte * self.voile),)))
        g.add_color_stop_rgba(1, *(teinte + (0.0,)))
        c.set_source(g)
        cairo.Context.paint(c)

    def plein(self):
        """Remplit une forme du décor ; rien si le décor dessiné est retiré pour laisser voir la photo."""
        if self.decor:
            self.c.fill()
        else:
            self.c.new_path()

    def ciel(self):
        if self.fond is not None:
            self.photo_de_fond()
            return
        g = cairo.LinearGradient(0, self.haut, 0, self.bas)
        g.add_color_stop_rgb(0, *hexa(self.pal["haut"]))
        g.add_color_stop_rgb(1, *hexa(self.pal["bas"]))
        self.c.set_source(g)
        self.c.rectangle(self.gauche - 1, self.haut - 1, self.droite - self.gauche + 2,
                         self.bas - self.haut + 2)
        self.c.fill()
        fond = getattr(self.c, "fond", None)            # trame, hachures… selon le style de dessin
        if fond:
            fond(self.gauche - 1, self.haut - 1, self.droite - self.gauche + 2, self.bas - self.haut + 2)

    def etoiles(self, n=60, graine=3, bas=-25, force=0.9):
        """Étoiles (palette sombre) ou petits points clairs (palette claire)."""
        r = random.Random(graine)
        for _i in range(n):
            x = r.uniform(self.gauche, self.droite)
            y = r.uniform(self.haut, bas)
            d = r.uniform(0.18, 0.55)
            ph = r.uniform(0, TAU)
            a = force * (0.45 + 0.4 * math.sin(ph + self.t * TAU * r.choice((1, 2)) / 3.0))
            self.c.set_source_rgba(1, 1, 1, a)
            rond(self.c, x, y, d)
            self.plein()

    def terrain(self, couleur="sol", bosse=0.0, y=0.0):
        c = self.c
        self.col(couleur)
        c.move_to(self.gauche - 1, self.bas + 1)
        c.line_to(self.gauche - 1, y)
        if bosse:
            m = (self.gauche + self.droite) / 2
            c.curve_to(self.gauche / 2, y - bosse, m, y + bosse * 0.6, self.droite / 2, y - bosse * 0.5)
            c.curve_to(self.droite * 0.8, y - bosse, self.droite, y, self.droite + 1, y)
        else:
            c.line_to(self.droite + 1, y)
        c.line_to(self.droite + 1, self.bas + 1)
        c.close_path()
        self.plein()

    def flocons(self, n=45, graine=8, vitesse=9.0):
        """Neige qui boucle : chaque flocon retombe d'où il est parti en DUREE_ECRITE secondes."""
        r = random.Random(graine)
        haut = self.haut - 3
        haute = self.bas - haut + 3
        for _i in range(n):
            x = r.uniform(self.gauche, self.droite)
            y0 = r.uniform(0, haute)
            tours = r.choice((1, 1, 2))
            y = haut + (y0 + haute * tours * self.t / DUREE_ECRITE) % haute
            x += 1.6 * math.sin(r.uniform(0, TAU) + TAU * self.t / 3.0)
            d = r.uniform(0.35, 0.95)
            if self.pal["sombre"]:
                self.c.set_source_rgba(1, 1, 1, 0.8)
            else:
                self.c.set_source_rgba(*(melange(hexa(self.pal["accent2"]), (1, 1, 1), 0.75) + (0.95,)))
            rond(self.c, x, y, d)
            self.c.fill()

    def lumieres(self, n=16, graine=23):
        """Lumières floues d'une salle de fête, qui respirent doucement."""
        r = random.Random(graine)
        for i in range(n):
            x, y = r.uniform(self.gauche, self.droite), r.uniform(-88, -8)
            q = r.uniform(4, 10)
            a = 0.10 + 0.05 * math.sin(self.t * TAU / 3 + i * 1.7)
            self.c.set_source_rgba(*(self.accents[i % 3] + (a,)))
            rond(self.c, x, y, q)
            self.plein()

    # ------------------------------------------------------------- fête
    def confettis(self, debut, n=70, x0=0.0, y0=-30.0, graine=5, puissance=1.0, largeur=1.0):
        """Gerbe de confettis lancée à l'instant `debut`, qui retombe en tournoyant."""
        dt = self.t - debut
        if dt <= 0:
            return
        c = self.c
        r = random.Random(graine)
        for i in range(n):
            a = math.radians(r.uniform(-160, -20))
            v = r.uniform(25, 78) * puissance
            vx, vy = v * math.cos(a) * largeur, v * math.sin(a)
            frein = 1 - math.exp(-2.0 * dt)
            x = x0 + vx * frein / 2.0 * 1.6 + 1.6 * math.sin(dt * 3 + i)
            y = y0 + vy * frein / 2.0 * 2.2 + 9.5 * r.uniform(0.6, 1.2) * dt
            tourne = r.uniform(0, TAU) + dt * r.uniform(3, 8)
            col = self.accents[i % 3] if i % 7 else (1, 1, 1)
            if y > 1.5:
                y, tourne = 1.0 + r.uniform(0, min(4.0, self.bas)), r.uniform(0, 0.6)
            c.save()
            c.translate(x, y)
            c.rotate(tourne)
            c.scale(1, 0.35 + 0.65 * abs(math.cos(tourne * 1.3)))
            c.set_source_rgb(*col)
            if i % 3 == 0:
                rond(c, 0, 0, 1.05)
            else:
                c.rectangle(-1.25, -0.7, 2.5, 1.4)
            c.fill()
            c.restore()

    def feu(self, debut, x, y, rayon=20.0, i=0, monte=0.55):
        """Une fusée monte puis éclate à l'instant `debut` ; elle s'éteint en 1,7 s."""
        c = self.c
        dt = self.t - debut
        col = self.accents[i % 3]
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        if -monte < dt <= 0:
            k = 1 + dt / monte
            yy = y * doux(k)
            c.set_source_rgba(*(col + (0.9,)))
            c.set_line_width(0.6)
            c.move_to(x, min(0, yy + 7 * (1 - k * 0.6)))
            c.line_to(x, yy)
            c.stroke()
            return
        if dt <= 0 or dt > 1.7:
            return
        k = 1 - math.exp(-3.2 * dt)
        fondu = borne(1.0 - (dt - 0.7) / 1.0)
        for couche, (nb, part) in enumerate(((18, 1.0), (12, 0.66), (7, 0.34))):
            q = rayon * part * k
            teinte = col if couche != 1 else melange(col, (1, 1, 1), 0.55)
            for j in range(nb):
                a = TAU * (j + 0.5 * couche) / nb + i * 0.4
                px, py = x + q * math.cos(a), y + q * math.sin(a) + 3.2 * dt * dt
                trait = max(0.0, 1 - dt / 0.9) * 0.42
                c.set_source_rgba(*(teinte + (fondu,)))
                c.set_line_width(0.55)
                if trait > 0:
                    c.move_to(px - q * trait * math.cos(a), py - q * trait * math.sin(a))
                    c.line_to(px, py)
                    c.stroke()
                rond(c, px, py, 0.62 * (0.5 + 0.5 * fondu))
                c.fill()

    # ------------------------------------------------------- personnage
    def tete(self, x, y, angle=0.0, haute=36.0, joie=1.0, chapeau=None, nue=False):
        """
        Tête posée sur son point d'ancrage (x, y) : le bas du cou. `angle` en degrés.
        Avec une photo, c'est elle qui est posée là, à la taille et à l'angle choisis.
        `nue` : ni cheveux ni chapeau (bonhomme de neige).
        """
        c, pr = self.c, self.perso
        photo = pr.get("photo")
        c.save()
        c.translate(x, y)
        c.rotate(math.radians(angle))
        if pr.get("silhouette"):                                # figurant à contre-jour : pas de visage
            c.set_source_rgb(*hexa(pr["peau"]))
            ovale(c, 0, -haute * 0.53, haute * 0.41, haute * 0.45)
            c.fill()
            c.restore()
            return
        sommet = -haute
        if photo is not None:
            pw, ph = photo.get_width(), photo.get_height()
            c.translate(pr["photo_x"] / 100.0 * haute, pr["photo_y"] / 100.0 * haute)
            c.rotate(math.radians(pr["photo_angle"]))
            k = haute * 1.12 * pr["photo_taille"] / 100.0 / ph
            c.scale(k, k)
            c.set_source_surface(photo, -pw / 2.0, -ph + 0.06 * ph)
            c.get_source().set_filter(cairo.FILTER_GOOD)
            c.paint()
            c.scale(1 / k, 1 / k)
            sommet = -ph * k * 0.90
        else:
            r = haute * 0.40
            cy = -haute * 0.53
            peau = hexa(pr["peau"])
            if not nue:
                cheveux = hexa(pr["cheveux"])
                c.set_source_rgb(*cheveux)                      # cheveux, derrière
                ovale(c, 0, cy - r * 0.16, r * 1.10, r * 1.08)
                c.fill()
                c.set_source_rgb(*peau)
                for s in (-1, 1):
                    rond(c, s * r * 0.98, cy + r * 0.12, r * 0.20)
                    c.fill()
            c.set_source_rgb(*((1, 1, 1) if nue else peau))
            ovale(c, 0, cy, r * 0.98, r * 1.06)
            c.fill()
            if not nue:
                c.set_source_rgb(*cheveux)                      # mèche
                c.move_to(-r * 1.0, cy - r * 0.15)
                c.curve_to(-r * 0.9, cy - r * 1.25, r * 0.9, cy - r * 1.3, r * 1.0, cy - r * 0.15)
                c.curve_to(r * 0.7, cy - r * 0.75, r * 0.1, cy - r * 0.62, -r * 0.25, cy - r * 0.72)
                c.curve_to(-r * 0.6, cy - r * 0.6, -r * 0.9, cy - r * 0.5, -r * 1.0, cy - r * 0.15)
                c.fill()
            # yeux : ils clignent, et sourient quand la joie est là
            clin = (self.t % 2.4) > 2.25
            c.set_source_rgb(0.13, 0.12, 0.18)
            c.set_line_width(r * 0.11)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            for s in (-1, 1):
                ex, ey = s * r * 0.38, cy + r * 0.02
                if clin or joie > 1.2:
                    c.new_sub_path()
                    c.arc(ex, ey + r * 0.05, r * 0.15, TAU / 2 + 0.2, TAU - 0.2)
                    c.stroke()
                else:
                    ovale(c, ex, ey, r * 0.10, r * 0.14)
                    c.fill()
            c.set_source_rgba(0.95, 0.35, 0.35, 0.28)
            for s in (-1, 1):
                rond(c, s * r * 0.60, cy + r * 0.36, r * 0.19)
                c.fill()
            if nue:
                c.set_source_rgb(0.95, 0.50, 0.13)              # nez carotte
                c.move_to(-r * 0.05, cy + r * 0.10)
                c.line_to(r * 0.75, cy + r * 0.30)
                c.line_to(-r * 0.05, cy + r * 0.34)
                c.close_path()
                c.fill()
            by = cy + r * 0.40
            if joie > 0.8 and not nue:
                c.set_source_rgb(0.45, 0.10, 0.16)
                c.move_to(-r * 0.34, by)
                c.curve_to(-r * 0.25, by + r * 0.48, r * 0.25, by + r * 0.48, r * 0.34, by)
                c.close_path()
                c.fill()
                c.set_source_rgb(1, 1, 1)
                c.rectangle(-r * 0.24, by, r * 0.48, r * 0.10)
                c.fill()
            else:
                c.set_source_rgb(0.30, 0.10, 0.14)
                c.new_sub_path()
                c.arc(0, by - r * 0.05, r * 0.32, 0.45, TAU / 2 - 0.45)
                c.stroke()
            sommet = cy - r * 1.02
        if pr.get("couronne") is not None:                      # hauteur de chute restante
            self._couronne(sommet - pr["couronne"], haute)
        elif (pr["chapeau"] if chapeau is None else chapeau) and not nue:
            self._cone(sommet, haute)
        c.restore()

    def _couronne(self, y, haute):
        """Couronne de galette, en carton doré."""
        c = self.c
        l, h = haute * 0.34, haute * 0.27
        c.save()
        c.translate(0, y + haute * 0.13)
        c.set_source_rgb(0.98, 0.80, 0.30)
        c.move_to(-l, 0)
        c.curve_to(-l * 0.5, l * 0.22, l * 0.5, l * 0.22, l, 0)
        c.line_to(l * 1.16, -h)
        for i in range(4, -1, -1):
            x = l * 1.16 * (i - 2.5) / 2.5
            c.line_to(x + l * 0.23, -h * 0.42)
            c.line_to(x, -h * (1.0 if i != 2 else 1.0))
        c.close_path()
        c.fill()
        for i in range(3):
            c.set_source_rgb(*self.accents[(i + 1) % 3])
            rond(c, (i - 1) * l * 0.55, -h * 0.14 + (0.05 if i == 1 else 0) * h, haute * 0.038)
            c.fill()
        c.restore()

    def _cone(self, y, haute):
        """Chapeau pointu de fête, posé un peu de travers."""
        c = self.c
        a, b, d = self.accents
        l, h = haute * 0.25, haute * 0.52
        c.save()
        c.translate(0, y + haute * 0.09)
        c.rotate(0.13)
        c.move_to(-l, 0)
        c.curve_to(-l * 0.5, l * 0.30, l * 0.5, l * 0.30, l, 0)
        c.line_to(0, -h)
        c.close_path()
        c.set_source_rgb(*b)
        c.fill_preserve()
        c.save()
        c.clip()
        c.set_source_rgb(*a)
        c.set_line_width(h * 0.13)
        for i in range(4):
            yy = -h * 0.95 + i * h * 0.34
            c.move_to(-l * 1.2, yy + h * 0.20)
            c.line_to(l * 1.2, yy)
            c.stroke()
        c.restore()
        c.new_path()
        c.set_source_rgb(*d)
        etoile(c, 0, -h, haute * 0.12, 8, 0.55, self.t * 0.6)
        c.fill()
        c.restore()

    def bonhomme(self, x, y, k=0.5, pose=None, qui=None, objet_g=None, objet_d=None, masque=None):
        """
        Personnage articulé. (x, y) : le sol entre ses pieds ; k = 0.5 : 50 unités de haut.
        pose : angles en degrés, 0 = membre qui pend, positif = vers la droite.
        objet_g / objet_d : fonctions qui dessinent ce que tient la main (repère de la main).
        """
        c = self.c
        q = dict(corps=0, tete=0, haut=0, joie=1.0, ecrase=1.0, bg=(-20, -12), bd=(20, 12),
                 jg=(-6, -4), jd=(6, 4))
        q.update(pose or {})
        sauve = self.perso
        if qui:
            self.perso = dict(sauve, **qui)
        pr = self.perso
        tenue, peau = hexa(pr["tenue"]), hexa(pr["peau"])
        ombre_t = melange(tenue, (0, 0, 0), 0.18)
        pantalon = hexa(pr.get("pantalon", "#2b2d42"))

        def bout(px, py, angle, longueur):
            a = math.radians(angle)
            return px + math.sin(a) * longueur, py + math.cos(a) * longueur

        c.save()
        c.translate(x, y)
        c.scale(k, k * q["ecrase"])
        c.translate(0, -q["haut"])
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        hx, hy = 0.0, -36.0
        for (a1, a2), cote in ((q["jg"], -1), (q["jd"], 1)):          # jambes
            x0 = hx + cote * 4.6
            x1, y1 = bout(x0, hy, a1, 17)
            x2, y2 = bout(x1, y1, a2, 16)
            c.set_source_rgb(*(pantalon if cote > 0 else melange(pantalon, (0, 0, 0), 0.22)))
            c.set_line_width(8.2)
            c.move_to(x0, hy)
            c.line_to(x1, y1)
            c.line_to(x2, y2)
            c.stroke()
            c.set_source_rgb(*(pantalon if pr.get("silhouette") else melange(self.accents[1], (0, 0, 0), 0.12)))
            c.save()
            c.translate(x2 + cote * 2.0, y2 + 1.2)
            c.rotate(math.radians(-a2 * 0.5))
            ovale(c, 0, 0, 6.4, 3.6)
            c.fill()
            c.restore()
        a = math.radians(q["corps"])
        nx, ny = hx + math.sin(a) * 29, hy - math.cos(a) * 29           # cou
        mains = {}
        epaules = {}
        for nom, cote in (("bg", -1), ("bd", 1)):
            ex = nx + math.cos(a) * cote * 9.0 + math.sin(a) * -4
            ey = ny + math.sin(a) * cote * 9.0 + math.cos(a) * 5
            a1, a2 = q[nom]
            cx1, cy1 = bout(ex, ey, a1, 14)
            mx, my = bout(cx1, cy1, a2, 13)
            epaules[nom] = (ex, ey, cx1, cy1)
            mains[nom] = (mx, my, a2)

        def bras(nom, teinte):
            ex, ey, cx1, cy1 = epaules[nom]
            mx, my, _ang = mains[nom]
            c.set_source_rgb(*teinte)
            c.set_line_width(7.0)
            c.move_to(ex, ey)
            c.line_to(cx1, cy1)
            c.line_to(mx, my)
            c.stroke()
            obj = objet_g if nom == "bg" else objet_d
            if obj:
                c.save()
                c.translate(mx, my)
                obj(c)
                c.restore()
            c.set_source_rgb(*peau)
            rond(c, mx, my, 4.4)
            c.fill()

        bras("bg", ombre_t)
        c.save()                                                         # buste
        c.translate(hx, hy)
        c.rotate(a)
        c.set_source_rgb(*tenue)
        c.move_to(-9.5, 3.5)
        c.curve_to(-11, -10, -14, -24, -9.5, -28.5)
        c.curve_to(-5, -31, 5, -31, 9.5, -28.5)
        c.curve_to(14, -24, 11, -10, 9.5, 3.5)
        c.close_path()
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.0 if pr.get("silhouette") else 0.85)
        for i in range(3):
            rond(c, 0, -20 + i * 7.5, 1.1)
            c.fill()
        c.restore()
        self.c.save()
        self.tete(nx, ny + 1.5, q["corps"] * 0.5 + q["tete"], 40.0, q["joie"],
                  chapeau=pr.get("chapeau"))
        self.c.restore()
        if not pr.get("silhouette"):
            c.save()                                                     # nœud papillon
            c.translate(nx, ny + 0.5)
            c.rotate(a)
            c.set_source_rgb(*self.accents[0])
            for cote in (-1, 1):
                c.move_to(0, 0)
                c.line_to(cote * 6.5, -3.6)
                c.line_to(cote * 6.5, 3.6)
                c.close_path()
                c.fill()
            c.set_source_rgb(*melange(self.accents[0], (0, 0, 0), 0.2))
            rond(c, 0, 0, 1.9)
            c.fill()
            c.restore()
        bras("bd", tenue)
        c.restore()
        self.perso = sauve

    def ombre(self, x, y, rx, force=0.22):
        self.c.set_source_rgba(0, 0, 0, force)
        ovale(self.c, x, y, rx, rx * 0.16)
        self.c.fill()


AMI = dict(peau="#8d5a3b", cheveux="#1f1a24", tenue="#f4f1de", pantalon="#3d405b", photo=None)


def bras_en_l_air(t, ampl=12):
    b = ampl * math.sin(t * TAU * 1.5)
    return dict(bg=(-126 + b, -160 - b), bd=(126 - b, 160 + b))


def coupe(col_vin, angle=0.0):
    """Flûte tenue à la main, penchée de `angle` degrés."""
    def dessin(c):
        c.rotate(math.radians(angle))
        c.scale(1.35, 1.35)
        c.set_source_rgba(1, 1, 1, 0.95)
        c.set_line_width(1.2)
        c.move_to(0, 6)
        c.line_to(0, -4)
        c.stroke()
        c.move_to(-3.6, 6.4)
        c.line_to(3.6, 6.4)
        c.stroke()

        def verre():
            c.move_to(-3.9, -24)
            c.curve_to(-4.6, -12, -3.4, -5, 0, -4)
            c.curve_to(3.4, -5, 4.6, -12, 3.9, -24)
            c.close_path()
        verre()
        c.set_source_rgba(1, 1, 1, 0.28)
        c.fill()
        c.set_source_rgb(*col_vin)
        c.move_to(-4.2, -18.5)
        c.curve_to(-4.3, -11, -3.0, -5.8, 0, -4.9)
        c.curve_to(3.0, -5.8, 4.3, -11, 4.2, -18.5)
        c.close_path()
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.95)
        for i, yy in enumerate((-8, -11.5, -15)):
            rond(c, (-1.3, 1.2, -0.3)[i], yy, 0.6)
            c.fill()
        verre()                                         # bord du verre : c'est lui qui les distingue
        c.set_line_width(0.7)
        c.stroke()
    return dessin


# --------------------------------------------------------------------------
# Histoires avec personnage
# --------------------------------------------------------------------------
def saut(P):
    """Il prend son élan sur l'ancienne année et saute dans la nouvelle."""
    c, t = P.c, P.t
    P.ciel()
    P.etoiles()
    P.terrain("sol", 5, 3)
    # deux tours, une par année
    for x0, an, teinte in ((-33, P.annee - 1, melange(hexa(P.pal["sol"]), (0.5, 0.5, 0.55), 0.45)),
                           (31, P.annee, P.accents[0])):
        tremble = 0.0
        if x0 > 0 and 2.75 < t < 3.2:
            tremble = 1.6 * math.sin((t - 2.75) * 40) * (1 - (t - 2.75) / 0.45)
        haute = 24
        c.set_source_rgb(*teinte)
        rouler(c, x0 - 21, -haute + tremble, 42, haute + P.bas + 6, 3.5)
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.25)
        rouler(c, x0 - 21, -haute + tremble, 42, 4.5, 3)
        c.fill()
        c.set_source_rgb(*((0.13, 0.12, 0.25) if x0 > 0 else (0.94, 0.94, 0.97)))
        P.texte(c, str(an), x0, -5.5 + tremble, 14)
    if t < 1.5:                                         # course d'élan
        k = t / 1.5
        x = -49 + 27 * k
        f = math.sin(t * TAU * 2.4)
        pose = dict(corps=10, tete=-4, bg=(38 * f, 38 * f + 55), bd=(-38 * f, -38 * f + 55),
                    jg=(-36 * f, -36 * f - 18), jd=(36 * f, 36 * f - 18), haut=2.5 * abs(f), joie=0.9)
        y = -24
    elif t < 1.85:                                      # il se ramasse
        k = (t - 1.5) / 0.35
        x, y = -22 + 2 * k, -24
        pose = dict(corps=16 * k, ecrase=1 - 0.2 * doux(k), bg=(-55, -70), bd=(-50, -65),
                    jg=(28 * k, -34 * k), jd=(34 * k, -30 * k), joie=0.6)
    elif t < 2.8:                                       # le grand saut
        k = (t - 1.85) / 0.95
        x = -20 + 51 * k
        y = -24 - 26 * 4 * k * (1 - k)
        pose = dict(corps=14 - 14 * k, tete=-6, bg=(-122, -150), bd=(126, 150),
                    jg=(-48 + 30 * k, -20), jd=(52 - 34 * k, 10), joie=1.4)
    else:                                               # atterrissage, puis la joie
        k = avance(t, 2.8, 0.35)
        s = max(0.0, math.sin((t - 3.2) * TAU * 1.25)) if t > 3.2 else 0
        x, y = 31, -24
        pose = dict(ecrase=1 - 0.22 * math.sin(k * math.pi), haut=11 * s, joie=1.4,
                    jg=(-8 - 16 * s, -6), jd=(8 + 16 * s, 6), **bras_en_l_air(t))
    P.bonhomme(x, y, 0.62, pose)
    P.confettis(2.8, 90, 31, -28, 5, 1.1, 1.2)


def compte(P):
    """3, 2, 1… et le ciel s'allume."""
    c, t = P.c, P.t
    P.ciel()
    P.etoiles()
    pas = 0.8
    fin = 3 * pas
    for i, (d, x, y, r) in enumerate(((0, -31, -72, 21), (0.35, 30, -80, 23), (0.8, 2, -90, 20),
                                      (1.35, -36, -88, 19), (1.8, 34, -62, 19), (2.2, -4, -76, 23),
                                      (2.7, -30, -66, 17), (2.95, 28, -88, 20))):
        P.feu(fin + d, x, y, r, i)
    P.terrain("sol", 4, 1)
    if t < fin:
        n = 3 - int(t / pas)
        k = (t % pas) / pas
        z = max(0.02, rebond(min(1, k * 2.6)))       # une échelle nulle arrêterait cairo
        c.save()
        c.translate(-21, -52)
        c.scale(z, z)
        P.col("accent")
        rond(c, 0, 0, 27)
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.9)
        c.set_line_width(2.4)
        c.new_sub_path()
        c.arc(0, 0, 23, -TAU / 4, -TAU / 4 + TAU * (1 - k) + 0.001)
        c.stroke()
        c.set_source_rgb(0.13, 0.12, 0.25)
        P.texte(c, str(n), 0, 12, 33)
        c.restore()
        f = abs(math.sin(k * math.pi))
        doigts = dict(bg=(-112 - 8 * f, -118), bd=(30, -20), jg=(-7, -5), jd=(7, 5))
        P.ombre(27, 1, 17 - 3 * f)
        P.bonhomme(27, 0, 0.66, dict(doigts, haut=7 * f, tete=5 * math.sin(t * 6), joie=0.9))
    else:
        s = abs(math.sin((t - fin) * TAU * 0.9))
        x = 27 * (1 - doux(avance(t, fin, 0.55)))
        P.ombre(x, 1, 17 - 4 * s)
        P.bonhomme(x, 0, 0.66, dict(haut=14 * s, joie=1.4, jg=(-8 - 14 * s, -6 + 20 * s),
                                   jd=(8 + 14 * s, 6 - 20 * s), **bras_en_l_air(t)))
        P.confettis(fin, 80, 0, -20, 11, 1.1, 1.3)


def danse(P):
    """La piste, la boule à facettes et un danseur infatigable."""
    c, t = P.c, P.t
    P.ciel()
    # faisceaux
    for i in range(6):
        a = math.radians(-58 + i * 23 + 9 * math.sin(t * TAU / 3 + i))
        c.set_source_rgba(*(P.accents[i % 3] + (0.17,)))
        c.move_to(0, -96)
        c.line_to(230 * math.sin(a - 0.07), -96 + 230 * math.cos(a - 0.07))
        c.line_to(230 * math.sin(a + 0.07), -96 + 230 * math.cos(a + 0.07))
        c.close_path()
        c.fill()
    # piste lumineuse
    P.terrain("sol", 0, -6)
    bat = int(t * 2)
    r = random.Random(4)
    pas = 14.0
    nb = int(max(-P.gauche, P.droite) / pas) + 2
    for rang in range(3):
        y0, y1 = -6 + rang * 5, -6 + (rang + 1) * 5
        e0, e1 = 0.75 + rang * 0.18, 0.75 + (rang + 1) * 0.18
        for i in range(-nb - 4, nb + 4):
            v = r.random()
            if (i + rang + bat) % 3 == 0 or v < 0.12:
                c.set_source_rgba(*(P.accents[(i + rang + bat) % 3 - 1] + (0.55,)))
            else:
                c.set_source_rgba(1, 1, 1, 0.06)
            c.move_to(i * pas * e0 + 0.5, y0 + 0.3)
            c.line_to((i + 1) * pas * e0 - 0.5, y0 + 0.3)
            c.line_to((i + 1) * pas * e1 - 0.5, y1 - 0.3)
            c.line_to(i * pas * e1 + 0.5, y1 - 0.3)
            c.close_path()
            P.plein()
    # boule à facettes
    c.set_source_rgba(1, 1, 1, 0.16)
    c.set_line_width(0.5)
    c.move_to(0, P.haut)
    c.line_to(0, -104)
    c.stroke()
    c.save()
    rond(c, 0, -94, 10.5)
    c.clip()
    c.set_source_rgb(0.55, 0.58, 0.70)
    c.paint()
    for j in range(-4, 5):
        ry = j * 2.5
        lar = math.sqrt(max(0, 110 - ry * ry))
        for i in range(12):
            a = (i / 12.0 + t / DUREE_ECRITE * 2 + (j % 2) / 24.0) % 1.0
            if a > 0.5:
                continue
            xx = -math.cos(a * TAU) * lar
            ll = max(0.4, math.sin(a * TAU) * 2.6)
            br = 0.45 + 0.55 * (((i * 7 + j * 5) % 9) / 8.0)
            c.set_source_rgb(br, br, min(1, br + 0.08))
            c.rectangle(xx - ll / 2, -94 + ry - 1.1, ll * 0.9, 2.2)
            c.fill()
    c.restore()
    e = 0.6 + 0.4 * math.sin(t * TAU)
    c.set_source_rgba(1, 1, 1, 0.9)
    etoile(c, -4.5, -98.5, 4.2 * e, 4, 0.2)
    c.fill()
    # danseurs au fond, en ombre
    b = t * TAU * 1.0
    for x, dec in ((-34, 0.6), (35, 2.1)):
        s = math.sin(b + dec)
        noir = dict(peau="#1b1530", cheveux="#1b1530", tenue="#1b1530", pantalon="#1b1530",
                    photo=None, silhouette=True)
        c.push_group()
        P.bonhomme(x, -4, 0.36, dict(corps=9 * s, tete=-10 * s, bg=(-120 - 30 * s, -165),
                                     bd=(60 + 60 * s, 150), haut=5 * abs(math.cos(b + dec))), noir)
        c.pop_group_to_source()
        c.paint_with_alpha(0.55)
    # le danseur
    s, co = math.sin(b), math.cos(b)
    phase = int(t / 1.5) % 4
    if phase == 0:
        pose = dict(bg=(-60, -150), bd=(150, 160 + 14 * s))
    elif phase == 1:
        pose = dict(bg=(-150, -160 + 14 * s), bd=(60, 150))
    elif phase == 2:
        pose = dict(bg=(-95 - 12 * s, -150 + 40 * s), bd=(95 - 12 * s, 150 + 40 * s))
    else:
        pose = bras_en_l_air(t, 20)
    pose.update(corps=11 * s, tete=-12 * s, haut=6 * abs(co), joie=1.4,
                jg=(-14 - 12 * s, -4 + 14 * s), jd=(14 - 12 * s, 4 + 14 * s))
    P.ombre(5 * s, 1.5, 15, 0.3)
    P.bonhomme(5 * s, 1, 0.64, pose)
    P.confettis(0.0, 45, 0, -92, 21, 0.42, 2.6)
    P.confettis(2.6, 55, 0, -92, 22, 0.42, 2.6)


def cadeau(P):
    """Une boîte s'agite… et la surprise en jaillit."""
    c, t = P.c, P.t
    P.ciel()
    P.etoiles(50)
    P.terrain("sol", 4, 1)
    ouvre = 2.0
    s = 0.0
    if t < ouvre:
        force = doux(borne(t / ouvre)) * (0.5 + 0.5 * math.sin(t * TAU * 1.5))
        s = 5.0 * force * math.sin(t * 42)
    boite, ruban = P.accents[1], P.accents[0]
    L, h = 25.0, 32.0
    dt = t - ouvre
    P.ombre(0, 1.2, 30, 0.25)

    def interieur():
        c.set_source_rgb(*melange(boite, (0, 0, 0), 0.45))
        ovale(c, 0, -h, L, 3.6)
        c.fill()

    def couvercle():
        c.set_source_rgb(*melange(boite, (1, 1, 1), 0.12))
        rouler(c, -L - 3, -9, 2 * L + 6, 10, 1.8)
        c.fill()
        c.set_source_rgb(*ruban)
        c.rectangle(-4, -9, 8, 10)
        c.fill()
        for sg in (-1, 1):
            c.move_to(0, -9)
            c.curve_to(sg * 6, -24, sg * 20, -22, sg * 15, -13)
            c.curve_to(sg * 12, -8, sg * 5, -8, 0, -9)
            c.fill()
        c.set_source_rgb(*melange(ruban, (0, 0, 0), 0.18))
        rond(c, 0, -10.5, 3.2)
        c.fill()

    c.save()
    c.rotate(math.radians(s))
    if dt > 0:
        interieur()
        k = rebond(avance(t, ouvre, 0.55))
        w = math.sin((t - ouvre) * TAU * 0.9)
        monte = -4 + 24 * k + (3 * w if dt > 0.6 else 0)
        # le bas du corps reste dans la boîte
        c.save()
        c.rectangle(-300, -400, 600, 400 - h + 1.5)
        c.clip()
        P.bonhomme(0, -monte + 2, 0.62, dict(corps=6 * w, tete=-7 * w, joie=1.4, **bras_en_l_air(t, 14)))
        c.restore()
    c.set_source_rgb(*boite)
    rouler(c, -L, -h, 2 * L, h + 1, 1.6)
    c.fill()
    c.set_source_rgba(0, 0, 0, 0.10)
    c.rectangle(L * 0.45, -h, L * 0.55, h + 1)
    c.fill()
    c.set_source_rgb(*ruban)
    c.rectangle(-4, -h, 8, h + 1)
    c.fill()
    c.rectangle(-L, -h * 0.58, 2 * L, 6.5)
    c.fill()
    if dt <= 0:
        c.save()
        c.translate(0, -h - (2.2 * abs(math.sin(t * 21)) * doux(borne(t / ouvre))))
        couvercle()
        c.restore()
    c.restore()
    if dt > 0:                                          # le couvercle s'envole et retombe à côté
        kk = min(dt, 1.15)
        c.save()
        c.translate(-37 * kk / 1.15, -h - 95 * kk + 107 * kk * kk)
        c.rotate(-math.radians(385) * doux(kk / 1.15))
        couvercle()
        c.restore()
    P.confettis(ouvre, 95, 0, -34, 9, 1.2, 1.2)


def fusee(P):
    """Décollage immédiat vers la nouvelle année."""
    c, t = P.c, P.t
    P.ciel()
    part = 1.3
    vol = max(0.0, t - part)
    defile = 60 * vol * vol / (1 + vol * 0.9)
    r = random.Random(12)                               # étoiles qui défilent
    haute = P.bas - P.haut + 10
    for _i in range(70):
        x = r.uniform(P.gauche, P.droite)
        y = P.haut - 5 + (r.uniform(0, haute) + defile * r.uniform(0.4, 1.1)) % haute
        etire = min(9.0, 0.10 * vol * 26)
        voile = 1 - 0.85 * avance(t, 2.4, 0.6) if P.sous_le_texte(x, y) else 1.0      # discrètes derrière le texte
        c.set_source_rgba(1, 1, 1, r.uniform(0.4, 0.95) * voile)
        c.set_line_width(r.uniform(0.35, 0.8))
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(x, y)
        c.line_to(x, y - etire * r.uniform(0.5, 1) - 0.01)
        c.stroke()
    # une planète passe
    py = -120 + defile * 0.35
    c.set_source_rgb(*P.accents[2])
    rond(c, 40, py, 9)
    P.plein()
    c.set_source_rgba(1, 1, 1, 0.6)
    c.set_line_width(1.4)
    c.save()
    c.translate(40, py)
    c.rotate(-0.35)
    c.scale(1, 0.28)
    c.new_sub_path()
    c.arc(0, 0, 15, -0.25, TAU / 2 + 0.25)
    c.restore()
    if P.decor:
        c.stroke()
    c.new_path()
    descend = defile * 1.4
    if descend < 90:
        c.save()
        c.translate(0, descend)
        P.terrain("sol", 5, 1)
        c.restore()
    monte = 10 * doux(avance(t, part, 1.6))
    vib = 0.7 * math.sin(t * 55) * (1 if t < part + 0.6 else 0.35)
    bal = 2.2 * math.sin(vol * TAU / 3.2)
    if t > 0.45:                                        # fumée au départ
        for i in range(26):
            a = r.uniform(0, 1)
            age = (t - 0.45) * r.uniform(0.6, 1.2) - a * 0.6
            if age <= 0:
                continue
            sens = -1 if i % 2 else 1
            q = 4 + 9 * min(1, age)
            al = borne(1.15 - age / 2.2)
            c.set_source_rgba(1, 1, 1, 0.75 * al)
            rond(c, sens * (6 + 26 * (1 - math.exp(-age))) * r.uniform(0.6, 1.3),
                 descend + 1 - r.uniform(0, 7) * age, q * r.uniform(0.6, 1))
            c.fill()
    c.save()
    c.translate(vib * 0.5, -14 - monte)
    c.rotate(math.radians(bal))
    if t > 0.45:                                        # flamme
        f = 1 + 0.18 * math.sin(t * 47)
        long_ = (9 + 15 * avance(t, part - 0.3, 0.8)) * f
        for teinte, l, w in ((P.accents[1], long_, 9), (P.accents[0], long_ * 0.72, 6.2),
                             ((1, 1, 1), long_ * 0.42, 3.4)):
            c.set_source_rgb(*teinte)
            c.move_to(-w, 0)
            c.curve_to(-w * 1.1, l * 0.5, -w * 0.2, l * 0.8, 0, l)
            c.curve_to(w * 0.2, l * 0.8, w * 1.1, l * 0.5, w, 0)
            c.close_path()
            c.fill()
    for sg in (-1, 1):                                  # ailerons
        c.set_source_rgb(*P.accents[1])
        c.move_to(sg * 14, -26)
        c.curve_to(sg * 27, -18, sg * 28, -4, sg * 27, 4)
        c.curve_to(sg * 22, -2, sg * 16, -3, sg * 11, -2)
        c.close_path()
        c.fill()
    c.set_source_rgb(0.96, 0.96, 0.99)                  # corps
    c.move_to(-12, 0)
    c.curve_to(-22, -22, -20, -54, 0, -76)
    c.curve_to(20, -54, 22, -22, 12, 0)
    c.close_path()
    c.fill_preserve()
    c.save()
    c.clip()
    c.set_source_rgba(0, 0, 0, 0.09)
    c.rectangle(6, -80, 30, 90)
    c.fill()
    c.set_source_rgb(*P.accents[1])
    c.rectangle(-30, -80, 60, 21)
    c.fill()
    c.set_source_rgb(*P.accents[0])
    c.rectangle(-30, -11, 60, 11)
    c.fill()
    c.restore()
    c.new_path()
    c.set_source_rgb(0.13, 0.12, 0.25)
    P.texte(c, str(P.annee), 0, -2.6, 7.2)
    c.set_source_rgb(*melange(P.accents[2], (0, 0, 0), 0.25))     # hublot
    rond(c, 0, -35, 17.4)
    c.fill()
    c.set_source_rgb(0.75, 0.90, 0.98)
    rond(c, 0, -35, 14.9)
    c.fill()
    c.save()
    c.rectangle(-60, -120, 120, 120 - 35)
    c.new_sub_path()
    c.arc(0, -35, 14.9, 0, TAU / 2)
    c.clip()
    P.tete(0, -20.0 + 0.8 * math.sin(t * 9), 6 * math.sin(t * 2.4), 29, 1.4 if t > part else 0.9,
           chapeau=False)
    c.restore()
    c.set_source_rgba(1, 1, 1, 0.45)
    c.set_line_width(1.5)
    c.new_sub_path()
    c.arc(0, -35, 12.6, TAU * 0.52, TAU * 0.68)
    c.stroke()
    c.restore()
    if t > 2.9:
        for i in range(9):
            a = TAU * i / 9
            k = avance(t, 2.9 + 0.05 * i, 0.7)
            q = 34 + 12 * k
            c.set_source_rgba(*(P.accents[i % 3] + (doux(k) * (0.7 + 0.3 * math.sin(t * 5 + i)),)))
            etoile(c, q * math.cos(a), -58 + q * 0.9 * math.sin(a), 2.6 * rebond(k) + 0.01, 5, 0.45, a + t * 0.4)
            c.fill()


def toast(P):
    """Deux amis, deux flûtes, et tchin !"""
    c, t = P.c, P.t
    P.ciel()
    # guirlande de lampions
    c.set_source_rgba(1, 1, 1, 0.45)
    c.set_line_width(0.45)
    pas = 30.0
    n0 = int(P.gauche / pas) - 1
    # carte couchée : le texte est à côté, la guirlande monte tout en haut pour ne pas le barrer
    leve = min(0.0, P.haut + 102) if P.zone and P.zone[2] < 0 else 0.0
    c.save()
    c.translate(0, leve)
    for i in range(n0, int(P.droite / pas) + 1):
        c.move_to(i * pas, -93)
        c.curve_to(i * pas + 9, -85, i * pas + 21, -85, i * pas + 30, -93)
        c.stroke()
        for j, (dx, dy) in enumerate(((5, -89.6), (15, -87), (25, -89.6))):
            col = P.accents[(i * 3 + j) % 3]
            a = 0.65 + 0.35 * math.sin(t * TAU * 0.7 + i * 2 + j * 1.9)
            c.set_source_rgba(*(col + (0.25 * a,)))
            rond(c, i * pas + dx, dy + 1.8, 4.4)
            c.fill()
            c.set_source_rgba(*(melange(col, (1, 1, 1), 0.25 * a) + (0.55 + 0.45 * a,)))
            rond(c, i * pas + dx, dy + 1.8, 1.9)
            c.fill()
            c.set_source_rgba(1, 1, 1, 0.45)
    c.restore()
    P.terrain("sol", 0, -3)
    tchin = 1.9
    vin = melange(P.accents[0], (1, 0.93, 0.6), 0.45)
    k = rebond(avance(t, tchin - 0.35, 0.4)) if t < tchin + 1.4 else 1 - doux(avance(t, tchin + 1.4, 0.6))
    approche = doux(avance(t, 0, 1.2))
    s = math.sin(t * TAU * 0.8)
    x = 52 - 17.9 * approche                         # les mains s'arrêtent avant de se toucher
    marche = math.sin(t * TAU * 2) if t < 1.2 else 0
    joie = 1.4 if t > tchin else 1.0
    haut = 5 * abs(math.sin((t - tchin) * TAU * 0.8)) if t > tchin + 1.6 else 0
    bas_, haut_ = (62, 128), (86, 122)
    brandi = (118, 158)
    a1 = [bas_[i] + (haut_[i] - bas_[i]) * k for i in (0, 1)]
    if t > tchin + 1.4:
        q = doux(avance(t, tchin + 1.4, 0.6))
        a1 = [haut_[i] + (brandi[i] - haut_[i]) * q for i in (0, 1)]
    penche = 17 * k                                     # les verres se penchent l'un vers l'autre
    P.ombre(-x, -0.5, 14)
    P.ombre(x, -0.5, 14)
    P.bonhomme(x, -1, 0.68, dict(corps=-3 - 3 * k, tete=3 * s, joie=joie, haut=haut,
                                 jg=(18 * marche, 10 * marche), jd=(-18 * marche, -10 * marche),
                                 bg=(-a1[0], -a1[1]), bd=(24, 40 + 6 * s)), AMI, objet_g=coupe(vin, -penche))
    P.bonhomme(-x, -1, 0.68, dict(corps=3 + 3 * k, tete=-3 * s, joie=joie, haut=haut,
                                  jg=(-18 * marche, -10 * marche), jd=(18 * marche, 10 * marche),
                                  bd=(a1[0], a1[1]), bg=(-24, -40 - 6 * s)), objet_d=coupe(vin, penche))
    dt = t - tchin
    if 0 < dt < 0.9:                                    # éclat du tchin
        f = 1 - dt / 0.9
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(10):
            a = TAU * i / 10 + 0.3
            d0, d1 = 4 + 16 * dt, 7 + 26 * dt
            c.set_source_rgba(1, 0.96, 0.75, f)
            c.set_line_width(1.1 * f + 0.2)
            c.move_to(d0 * math.cos(a), -75 + d0 * math.sin(a))
            c.line_to(d1 * math.cos(a), -75 + d1 * math.sin(a))
            c.stroke()
    if dt > 0:                                          # bulles
        r = random.Random(6)
        for i in range(34):
            d = r.uniform(0, 2.6)
            age = dt - d
            if age <= 0:
                r.random(), r.random()
                continue
            bx = r.uniform(-15, 15) + 3 * math.sin(age * 3 + i)
            by = -76 - age * r.uniform(10, 20)
            c.set_source_rgba(1, 1, 1, 0.75 * borne(1.4 - age / 2.2))
            c.set_line_width(0.45)
            rond(c, bx, by, 0.7 + 0.25 * age + (i % 3) * 0.3)
            c.stroke()
    P.confettis(tchin + 1.6, 60, 0, -52, 31, 0.9, 1.5)


def bonhomme_de_neige(P):
    """Trois boules, un chapeau, et le voilà qui salue."""
    c, t = P.c, P.t
    P.ciel()
    r = random.Random(2)                                # sapins au loin
    for i in range(int((P.droite - P.gauche) / 9) + 2):
        x = P.gauche + i * 9 + r.uniform(-3, 3)
        h = r.uniform(14, 28)
        c.set_source_rgba(*(melange(hexa(P.pal["bas"]), (0.05, 0.25, 0.25), 0.55) + (0.75,)))
        for j in range(3):
            y = -h * 0.28 * j - 1
            c.move_to(x - (6.5 - 1.6 * j), y)
            c.line_to(x, y - h * 0.48)
            c.line_to(x + (6.5 - 1.6 * j), y)
            c.close_path()
        P.plein()
    neige = (0.95, 0.98, 1.0)
    c.save()
    c.set_source_rgb(*neige)
    P.pal = dict(P.pal, sol="#f1f8fd")
    P.terrain("sol", 5, 0)
    c.restore()

    def boule(x, y, q, angle=0.0):
        c.set_source_rgb(1, 1, 1)
        rond(c, x, y, q)
        c.fill()
        c.save()
        rond(c, x, y, q)
        c.clip()
        c.set_source_rgba(0.45, 0.62, 0.82, 0.28)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        rond(c, x, y, q * 1.4)
        rond(c, x - q * 0.22, y - q * 0.20, q * 1.02)
        c.fill()
        c.set_fill_rule(cairo.FILL_RULE_WINDING)
        c.set_source_rgba(0.45, 0.62, 0.82, 0.25)
        for a in (0.4, 2.3, 4.1):
            rond(c, x + q * 0.55 * math.cos(a + angle), y + q * 0.55 * math.sin(a + angle), q * 0.09)
            c.fill()
        c.restore()

    k = doux(avance(t, 0, 1.0))                         # la grosse boule roule
    x1 = P.gauche - 20 + (0 - P.gauche + 20) * k
    P.ombre(x1, 1.5, 19, 0.12)
    q2 = avance(t, 0.9, 0.5)
    q3 = avance(t, 1.5, 0.5)
    q4 = avance(t, 2.1, 0.45)
    saute = 3.0 * abs(math.sin((t - 2.7) * TAU * 0.8)) if t > 2.7 else 0
    pench = 4 * math.sin((t - 2.7) * TAU * 0.8) if t > 2.7 else 0
    c.save()
    c.translate(0, -saute)
    c.translate(x1, 0)
    c.rotate(math.radians(pench))
    c.translate(-x1, 0)
    boule(x1, -17, 19.5, (x1 - 0) / 19.5)
    if q2 > 0:
        y = -43 - 70 * (1 - q2) ** 2
        if q2 >= 1:                                     # bras en branches
            c.set_source_rgb(0.42, 0.27, 0.17)
            c.set_line_width(1.6)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            b = rebond(avance(t, 1.4, 0.4))
            onde = 16 * math.sin(t * TAU * 1.6) if t > 2.7 else 0
            for sg, ang in ((-1, 25), (1, -48 + onde)):
                a = math.radians(ang)
                c.save()
                c.translate(sg * 11, -46)
                c.rotate(a if sg > 0 else -a)
                lon = 21 * b
                c.move_to(0, 0)
                c.line_to(sg * lon, 0)
                c.move_to(sg * lon * 0.72, 0)
                c.line_to(sg * lon * 0.95, -4.5 * b)
                c.move_to(sg * lon * 0.72, 0)
                c.line_to(sg * lon * 0.92, 4.2 * b)
                c.stroke()
                c.restore()
        boule(0, y, 14.2)
        c.set_source_rgb(0.15, 0.15, 0.22)
        for j in range(3):
            rond(c, 0.6, y - 5 + j * 5.6, 1.15)
            c.fill()
    if q3 > 0:
        dy = -75 * (1 - q3) ** 2
        P.tete(0, -52.5 + dy, 0, 29, 1.0, chapeau=False, nue=True)
        if q3 >= 1:                                     # écharpe
            b = rebond(avance(t, 2.0, 0.35))
            c.set_source_rgb(*P.accents[0])
            rouler(c, -11.5 * b, -56.5, 23 * b, 5.4, 2.6)
            c.fill()
            c.save()
            c.translate(6, -53)
            c.rotate(-0.15 + 0.10 * math.sin(t * 5))
            c.rectangle(-2.4, 0, 5, 14 * b)
            c.fill()
            c.set_source_rgb(*melange(P.accents[0], (1, 1, 1), 0.55))
            c.rectangle(-2.4, 8.5 * b, 5, 1.8 * b)
            c.fill()
            c.restore()
    if q4 > 0:                                          # haut-de-forme
        photo = P.perso.get("photo")
        sommet = -52.5 - 26.0
        if photo is not None:
            sommet = -52.5 - 29 * 1.12 * P.perso["photo_taille"] / 100.0 * 0.86
        y = sommet - 60 * (1 - q4) ** 2 + 1.5
        c.save()
        c.translate(0, y)
        c.rotate(0.10 + 0.5 * (1 - q4))
        c.set_source_rgb(0.14, 0.14, 0.22)
        ovale(c, 0, 0, 13.5, 2.8)
        c.fill()
        rouler(c, -8.6, -15, 17.2, 15.5, 1.4)
        c.fill()
        c.set_source_rgb(*P.accents[0])
        c.rectangle(-8.6, -5.2, 17.2, 3.4)
        c.fill()
        c.restore()
    c.restore()
    P.flocons(60)


def ballon(P):
    """Il s'envole au-dessus des collines, l'année en grand sur la toile."""
    c, t = P.c, P.t
    P.ciel()
    if P.pal["sombre"]:
        P.etoiles(45)
    glisse = 16 * t / DUREE_ECRITE
    r = random.Random(17)                               # nuages
    lar = P.droite - P.gauche + 60
    for i in range(6):
        x = P.gauche - 30 + (r.uniform(0, lar) - glisse * r.uniform(0.8, 2.0)) % lar
        y = r.uniform(-88, -30)
        q = r.uniform(0.6, 1.15)
        c.set_source_rgba(1, 1, 1, 0.16 if P.pal["sombre"] else 0.72)
        for dx, dy, d in ((-7, 0, 4.4), (0, -2.6, 6.4), (7, 0, 4.8), (0, 1.4, 5.0)):
            rond(c, x + dx * q, y + dy * q, d * q)
        P.plein()
    for rang, (haute, ton, vit) in enumerate(((20, 0.55, 0.5), (11, 0.28, 1.0), (4, 0.0, 1.7))):
        c.set_source_rgb(*melange(hexa(P.pal["sol"]), hexa(P.pal["bas"]), ton))
        c.move_to(P.gauche - 2, P.bas + 2)
        x = P.gauche - 2
        while x <= P.droite + 2:
            z = (x + glisse * vit) / (17.0 + 5 * rang)
            c.line_to(x, -haute + (6 - 1.5 * rang) * math.sin(z + rang * 2) + 2 * math.sin(z * 2.3 + rang))
            x += 1.5
        c.line_to(P.droite + 2, P.bas + 2)
        c.close_path()
        P.plein()
    k = doux(avance(t, 0, 2.6))
    y = 24 * (1 - k) - 6 + 1.6 * math.sin(t * TAU / 3)
    x = -10 * (1 - k) + 2 * math.sin(t * TAU / 6)
    c.save()
    c.translate(x, y)
    c.rotate(math.radians(2.4 * math.sin(t * TAU / 3 + 1)))
    c.set_source_rgba(*(melange(P.accents[0], (0, 0, 0), 0.35) + (0.9,)))
    c.set_line_width(0.55)
    for sg in (-1, 1):
        c.move_to(sg * 13, -15)
        c.line_to(sg * 9.4, -53)
        c.stroke()
    # nacelle et passager (le bas du corps est caché par la nacelle)
    c.save()
    c.rectangle(-40, -120, 80, 120 - 12.5)
    c.clip()
    f = 18 * math.sin(t * TAU * 1.4)
    P.bonhomme(0, 9.5, 0.60, dict(tete=5 * math.sin(t * 3), joie=1.4, bg=(-28, 40),
                                  bd=(112 + f * 0.4, 150 + f)), dict(chapeau=False))
    c.restore()
    c.set_source_rgb(0.62, 0.40, 0.22)
    rouler(c, -14, -14, 28, 14, 2.8)
    c.fill()
    c.set_source_rgba(0, 0, 0, 0.16)
    for i in range(3):
        c.rectangle(-14, -10.6 + 3.8 * i, 28, 0.8)
    c.fill()
    c.set_source_rgb(0.48, 0.30, 0.16)
    rouler(c, -15.4, -15.4, 30.8, 3.2, 1.5)
    c.fill()
    # toile à quartiers
    c.translate(0, -17.5)
    c.scale(0.82, 0.82)

    def toile():
        c.move_to(-11.5, -43)
        c.curve_to(-20, -52, -29, -60, -29, -73)
        c.curve_to(-29, -108, 29, -108, 29, -73)
        c.curve_to(29, -60, 20, -52, 11.5, -43)
        c.close_path()
    toile()
    c.set_source_rgb(*P.accents[0])
    c.fill()
    c.save()
    toile()
    c.clip()
    c.set_source_rgb(*P.accents[1])
    for e0, e1 in ((-29, -17.5), (-6, 6), (17.5, 29)):
        c.move_to(e0 * 0.4, -43)
        c.curve_to(e0 * 0.8, -55, e0, -62, e0, -73)
        c.curve_to(e0, -92, e0 * 0.5, -99.5, 0, -99.5)
        c.curve_to(e1 * 0.5, -99.5, e1, -92, e1, -73)
        c.curve_to(e1, -62, e1 * 0.8, -55, e1 * 0.4, -43)
        c.close_path()
        c.fill()
    c.set_source_rgb(0.99, 0.98, 0.94)
    c.rectangle(-40, -81, 80, 16)
    c.fill()
    c.set_source_rgb(0.13, 0.12, 0.25)
    P.texte(c, str(P.annee), 0, -68.8, 12)
    c.set_source_rgba(0, 0, 0, 0.10)
    c.rectangle(12, -110, 30, 80)
    c.fill()
    c.restore()
    c.restore()


def luge(P):
    """Une descente à toute allure, et la nouvelle année à l'arrivée."""
    c, t = P.c, P.t
    P.ciel()
    # distance parcourue : la luge accélère, passe l'arrivée à 2,5 s, puis glisse jusqu'à l'arrêt
    def parcours(s):
        if s < 1.0:
            return 32 * s * s
        if s < 2.6:
            return 32 + 64 * (s - 1.0)
        k = min(1.0, (s - 2.6) / 1.1)
        return 134.4 + 64 * 1.1 * (k - k * k / 2)
    d = parcours(t)
    vite = (parcours(t + 0.02) - d) / 0.02 / 64.0
    r = random.Random(27)                               # montagnes lointaines
    c.set_source_rgb(*melange(hexa(P.pal["bas"]), (1, 1, 1), 0.30))
    lar = P.droite - P.gauche + 80
    for i in range(7):
        x = P.gauche - 40 + (i * lar / 7.0 - d * 0.12) % lar
        h = r.uniform(26, 46)
        c.move_to(x - h * 0.95, 14)
        c.line_to(x, -h)
        c.line_to(x + h * 0.95, 14)
        c.close_path()
        P.plein()
    P.pal = dict(P.pal, sol="#f1f8fd")
    pente = 9 * (1 - doux(avance(t, 2.5, 1.0)))
    c.save()
    c.rotate(math.radians(pente))
    c.set_source_rgb(0.945, 0.972, 0.992)
    c.rectangle(P.gauche * 1.4, 0, (P.droite - P.gauche) * 1.4, 120)
    c.fill()
    vert = melange(hexa(P.pal["bas"]), (0.05, 0.30, 0.25), 0.65)
    for i in range(16):                                 # sapins qui défilent
        x = -110 + (i * 23.0 + r.uniform(-6, 6) - d) % 368 - 50
        h = r.uniform(20, 32)
        c.set_source_rgb(0.42, 0.28, 0.18)
        c.rectangle(x - 1.1, -3, 2.2, 4)
        c.fill()
        c.set_source_rgb(*vert)
        for j in range(3):
            y = -2.5 - h * 0.25 * j
            w = h * (0.30 - 0.06 * j)
            c.move_to(x - w, y)
            c.line_to(x, y - h * 0.45)
            c.line_to(x + w, y)
            c.close_path()
            c.fill()
    xa = 134.4 + 6 - d                                  # l'arche d'arrivée
    if xa < 160:
        c.set_source_rgb(*P.accents[1])
        for sg in (-1, 1):
            rouler(c, xa + sg * 25 - 1.8, -70, 3.6, 71, 1.2)
            c.fill()
        c.set_source_rgb(*P.accents[0])
        rouler(c, xa - 29, -80, 58, 18, 3)
        c.fill()
        c.set_source_rgb(0.99, 0.98, 0.95)
        P.texte(c, str(P.annee), xa, -66, 14)
    # la luge et son passager, assis
    bosse = 1.6 * abs(math.sin(d * 0.21)) * vite
    c.save()
    c.translate(-4, -bosse)
    c.set_source_rgb(0.45, 0.29, 0.18)
    c.set_line_width(2.0)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-19, -0.8)
    c.line_to(20, -0.8)
    c.curve_to(27, -0.8, 28, -9, 21, -9.5)
    c.stroke()
    for x in (-12, 10):
        c.move_to(x, -1)
        c.line_to(x, -6)
        c.stroke()
    c.set_source_rgb(*melange(P.accents[0], (0.4, 0.2, 0.1), 0.25))
    rouler(c, -20, -8.6, 40, 3.8, 1.6)
    c.fill()
    s = math.sin(t * TAU * 1.5)
    if t < 0.7:
        pose = dict(corps=-8 + 14 * avance(t, 0, 0.7), bg=(-30, 30), bd=(40, 80), joie=0.9)
    elif t < 2.5:
        pose = dict(corps=-10, tete=4 * s, joie=1.4, **bras_en_l_air(t, 8))
    else:
        pose = dict(corps=3 * s, tete=-5 * s, joie=1.4, **bras_en_l_air(t, 14))
    pose.update(jg=(84, 70), jd=(88, 76))
    P.bonhomme(-7, 11.5, 0.64, pose)
    c.restore()
    if vite > 0.15:                                     # neige soulevée
        rr = random.Random(int(t * 12.5))
        for _i in range(int(26 * vite)):
            q = rr.uniform(0, 1)
            c.set_source_rgba(1, 1, 1, 0.9 * (1 - q))
            rond(c, -22 - 34 * q, -1 - rr.uniform(0, 16) * q, rr.uniform(0.6, 1.9))
            c.fill()
    c.restore()
    P.confettis(2.45, 85, 4, -58, 44, 0.85, 1.4)
    P.flocons(40)


def magie(P):
    """Un, deux, trois coups de baguette… et l'année sort du chapeau."""
    c, t = P.c, P.t
    P.ciel()
    P.lumieres(12, 61)
    # rideaux de scène
    rideau = (0.56, 0.08, 0.17)
    for sg in (-1, 1):
        bord = P.gauche if sg < 0 else P.droite
        for i in range(3):
            x = bord - sg * (i * 6 - 5)
            if abs(x) < 52:
                continue
            c.set_source_rgb(*melange(rideau, (0, 0, 0), 0.10 * (i % 2)))
            c.move_to(x + sg * 9, P.haut)
            c.line_to(x - sg * 5, P.haut)
            c.curve_to(x - sg * 1, -60, x - sg * 9, -30, x - sg * 4, 2)
            c.line_to(x + sg * 9, 2)
            c.close_path()
            P.plein()
    P.terrain("sol", 0, -1)
    coups = (1.0, 1.5, 2.0)
    appel = 0.0
    for tc in coups:
        appel = max(appel, 1 - abs(t - tc) / 0.22)
    appel = doux(borne(appel))
    apres = t > 2.05
    s = math.sin(t * TAU * 0.9)

    def baguette(ctx):
        ctx.save()
        ctx.rotate(math.radians(62 + 34 * appel))
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(0.12, 0.10, 0.18)
        ctx.set_line_width(2.6)
        ctx.move_to(0, 4)
        ctx.line_to(0, -22)
        ctx.stroke()
        ctx.set_source_rgb(1, 1, 1)
        ctx.move_to(0, -18)
        ctx.line_to(0, -22)
        ctx.stroke()
        ctx.restore()
    P.ombre(-24, 0.3, 15)
    pose = dict(corps=3 + 5 * appel, tete=4 * s, joie=1.4 if apres else 0.9, bg=(-35, 20),
                bd=(96 - 22 * appel, 112 - 30 * appel))
    if t > 3.0:
        pose.update(bg=(-128 + 10 * s, -160), corps=2 * s)
    P.bonhomme(-24, 0, 0.66, pose, objet_d=baguette)
    # table et chapeau retourné
    tx = 20
    P.ombre(tx, 0.3, 17)
    nappe = P.accents[2]
    c.set_source_rgb(*nappe)
    c.move_to(tx - 17, -23)
    c.line_to(tx + 17, -23)
    c.line_to(tx + 15, 0)
    c.line_to(tx - 15, 0)
    c.close_path()
    c.fill()
    for i in range(4):
        c.set_source_rgb(*melange(nappe, (0, 0, 0), 0.18))
        c.rectangle(tx - 13 + i * 7.6, -21, 2.4, 20.5)
        c.fill()
    c.set_source_rgb(*melange(nappe, (1, 1, 1), 0.35))
    rouler(c, tx - 18.5, -25.5, 37, 4, 1.8)
    c.fill()
    trem = 1.2 * math.sin(t * 46) * (appel if not apres else 0.25 * (t < 3.0))
    noir = (0.13, 0.12, 0.21)
    lapin = rebond(avance(t, 3.15, 0.5))
    c.save()
    c.translate(tx + trem, -25.5)
    c.set_source_rgb(0.05, 0.05, 0.1)                   # fond du chapeau, puis le lapin, puis le devant
    ovale(c, 0, -17, 12.5, 2.6)
    c.fill()
    if lapin > 0:
        c.save()
        c.rectangle(-30, -80, 60, 63)
        c.clip()
        y = -17 + 14 * (1 - lapin)
        for sg in (-1, 1):
            c.save()
            c.translate(sg * 3.2, y - 13)
            c.rotate(math.radians(sg * (9 + 5 * math.sin(t * 5))))
            c.set_source_rgb(0.97, 0.96, 0.98)
            ovale(c, 0, -7, 2.5, 8.2)
            c.fill()
            c.set_source_rgb(1, 0.72, 0.78)
            ovale(c, 0, -6.6, 1.2, 5.6)
            c.fill()
            c.restore()
        c.set_source_rgb(0.97, 0.96, 0.98)
        ovale(c, 0, y - 7, 7.4, 7.2)
        c.fill()
        c.set_source_rgb(0.13, 0.12, 0.18)
        for sg in (-1, 1):
            rond(c, sg * 2.7, y - 8.2, 0.95)
            c.fill()
        c.set_source_rgb(1, 0.55, 0.65)
        ovale(c, 0, y - 5.4, 1.1, 0.8)
        c.fill()
        c.restore()
    c.set_source_rgb(*noir)
    c.move_to(-9, 0)
    c.line_to(9, 0)
    c.line_to(12, -16.5)
    c.curve_to(6, -13.6, -6, -13.6, -12, -16.5)
    c.close_path()
    c.fill()
    c.set_source_rgb(*P.accents[0])
    c.move_to(-9.6, -3)
    c.line_to(9.6, -3)
    c.line_to(10.4, -7)
    c.line_to(-10.4, -7)
    c.close_path()
    c.fill()
    c.set_source_rgb(*noir)
    c.set_line_width(2.2)
    c.save()
    c.translate(0, -17)
    c.scale(1, 0.24)
    c.new_sub_path()
    c.arc(0, 0, 14.5, 0, TAU / 2)
    c.restore()
    c.stroke()
    c.restore()
    for n, tc in enumerate(coups):                      # étincelles à chaque coup
        dt = t - tc
        if 0 < dt < 0.6:
            for i in range(9):
                a = math.radians(-160 + i * 17.5)
                q = 6 + 30 * dt * (1 + 0.3 * n)
                c.set_source_rgba(*(P.accents[(i + n) % 3] + (1 - dt / 0.6,)))
                etoile(c, tx + q * math.cos(a), -44 + q * math.sin(a), 2.0, 5, 0.42, dt * 5 + i)
                c.fill()
    for i, ch in enumerate(str(P.annee)):               # les chiffres jaillissent un à un
        k = avance(t, 2.05 + 0.16 * i, 0.75)
        if k <= 0:
            continue
        q = doux(k)
        x = tx + (i * 13.5 - 20.2 - 2) * q
        y = -42 - 42 * q - 16 * math.sin(math.pi * k) + 1.6 * math.sin(t * 3 + i)
        c.save()
        c.translate(x, y + 7)
        c.rotate((1 - q) * 5 + 0.08 * math.sin(t * 2.5 + i * 1.7))
        c.scale(0.3 + 0.7 * q, 0.3 + 0.7 * q)
        c.set_source_rgb(*P.accents[i % 3])
        P.texte(c, ch, 0, 7, 19)
        c.restore()
    P.confettis(2.05, 60, tx, -44, 71, 0.8, 1.3)


def train(P):
    """Le petit train de l'année entre en gare."""
    c, t = P.c, P.t
    P.ciel()
    if P.pal["sombre"]:
        P.etoiles(45)
    k = avance(t, 0, 2.7)
    q = 1 - (1 - k) ** 2                                # il ralentit et s'arrête à 2,7 s
    d = 150 * q
    for rang, (haute, ton) in enumerate(((22, 0.55), (11, 0.25))):
        c.set_source_rgb(*melange(hexa(P.pal["sol"]), hexa(P.pal["bas"]), ton))
        c.move_to(P.gauche - 2, 4)
        x = P.gauche - 2
        while x <= P.droite + 2:
            z = x / (20.0 + 6 * rang)
            c.line_to(x, -haute + 5 * math.sin(z + rang * 2) + 2 * math.sin(z * 2.1))
            x += 1.5
        c.line_to(P.droite + 2, 4)
        c.close_path()
        P.plein()
    P.terrain("sol", 0, 0)
    c.set_source_rgb(0.45, 0.32, 0.24)                  # voie
    x = math.floor(P.gauche / 6.0) * 6
    while x < P.droite:
        c.rectangle(x, 0.6, 3, 2.0)
        x += 6
    c.fill()
    c.set_source_rgb(0.70, 0.73, 0.80)
    c.rectangle(P.gauche - 1, -0.5, P.droite - P.gauche + 2, 1.3)
    c.fill()
    X = -150 + d
    secousse = 0.5 * math.sin(d * 0.9) if k < 1 else 0
    fete = t > 2.7
    s = math.sin(t * TAU)

    def roue(x, y, r):
        c.set_source_rgb(0.16, 0.15, 0.24)
        rond(c, x, y, r)
        c.fill()
        c.set_source_rgb(*P.accents[0])
        c.set_line_width(r * 0.20)
        for i in range(3):
            a = d / r + i * TAU / 6
            c.move_to(x - r * 0.72 * math.cos(a), y - r * 0.72 * math.sin(a))
            c.line_to(x + r * 0.72 * math.cos(a), y + r * 0.72 * math.sin(a))
        c.stroke()
        rond(c, x, y, r * 0.26)
        c.fill()

    for i in range(16):                                 # fumée
        ne = i * 0.24
        age = t - ne
        if age <= 0 or age > 2.2 or ne > 2.9:
            continue
        kk = min(1.0, ne / 2.7)
        xx = -150 + 150 * (1 - (1 - kk) ** 2) + 44
        c.set_source_rgba(1, 1, 1, 0.75 * (1 - age / 2.2))
        rond(c, xx - 5 * age, -36 - 13 * age, 2.6 + 4.2 * age)
        c.fill()
    c.save()
    c.translate(X, -0.6)
    # wagons : un chiffre chacun
    for i, ch in enumerate(str(P.annee)):
        x = -47 + i * 15.4
        saute = 2.4 * abs(math.sin((t - 2.7) * TAU * 0.8 + i * 0.6)) if fete else 0
        c.set_source_rgb(0.16, 0.15, 0.24)
        c.rectangle(x + 12.6, -7.2, 4, 1.4)
        c.fill()
        col = P.accents[(i + 1) % 3]
        c.save()
        c.translate(0, -saute + secousse * (1 if i % 2 else -1))
        c.set_source_rgb(*col)
        rouler(c, x, -23, 13.6, 18.5, 2)
        c.fill()
        c.set_source_rgb(*melange(col, (1, 1, 1), 0.35))
        rouler(c, x - 0.6, -24.6, 14.8, 3.2, 1.4)
        c.fill()
        c.set_source_rgb(0.13, 0.12, 0.25)
        P.texte(c, ch, x + 6.8, -7.6, 14)
        c.restore()
        roue(x + 3.4, -3.4, 3.2)
        roue(x + 10.2, -3.4, 3.2)
    # locomotive et son conducteur
    x = 15
    rouge = P.accents[1]
    c.save()
    c.translate(0, secousse)
    f = 16 * s
    pose = dict(bg=(-30, 20), bd=(128 + f * 0.4, 158 + f), tete=4 * s, joie=1.4 if fete else 1.0)
    c.save()
    c.rectangle(-80, -140, 220, 140 - 22)
    c.clip()
    P.bonhomme(x + 8, 5, 0.60, pose, dict(chapeau=False))
    c.restore()
    c.set_source_rgb(*rouge)                            # cabine, corps, cheminée
    rouler(c, x - 1, -24, 18.6, 19, 1.6)
    c.fill()
    c.set_source_rgb(*melange(rouge, (1, 1, 1), 0.30))
    rouler(c, x - 2, -25.6, 20.6, 3.2, 1.4)
    c.fill()
    c.set_source_rgb(*melange(rouge, (0, 0, 0), 0.22))
    rouler(c, x + 16, -21, 18, 15, 5)
    c.fill()
    c.set_source_rgb(*P.accents[0])
    c.rectangle(x + 22, -21, 2.6, 15)
    c.fill()
    c.set_source_rgb(0.16, 0.15, 0.24)
    c.move_to(x + 26.5, -20)
    c.line_to(x + 31.5, -20)
    c.line_to(x + 33.4, -32)
    c.line_to(x + 24.6, -32)
    c.close_path()
    c.fill()
    c.move_to(x + 33, -7)
    c.line_to(x + 40, 0)
    c.line_to(x + 30, 0)
    c.close_path()
    c.fill()
    c.set_source_rgb(1, 0.95, 0.70)
    rond(c, x + 34.6, -14, 2.6)
    c.fill()
    c.restore()
    roue(x + 7, -5.4, 5.2)
    roue(x + 21, -3.6, 3.4)
    roue(x + 29, -3.6, 3.4)
    c.restore()
    P.confettis(2.7, 95, 0, -26, 83, 1.1, 1.6)


def galette(P):
    """La part se soulève, la fève apparaît : vive le roi, vive la reine !"""
    c, t = P.c, P.t
    P.ciel()
    P.lumieres(14, 37)
    P.terrain("sol", 0, -1)
    trouve, couronne = 1.9, 2.5
    s = math.sin(t * TAU * 0.9)
    fete = t > couronne + 0.35
    pose = dict(corps=2 * s, joie=1.4 if t > trouve else 0.9, tete=0 if not fete else 5 * s,
                bg=(-42, 30), bd=(42, -30))
    if t > trouve:
        pose.update(bg=(-120, -150), bd=(120, 150))
    if fete:
        pose.update(bras_en_l_air(t, 12))
        pose["haut"] = 5 * abs(s)
    chute = None if t < couronne else 60 * (1 - avance(t, couronne, 0.35)) ** 2
    P.bonhomme(0, -4, 0.74, pose, dict(chapeau=False, couronne=chute))
    # table
    bois = (0.55, 0.36, 0.22)
    c.set_source_rgb(*melange(bois, (0, 0, 0), 0.25))
    for sg in (-1, 1):
        rouler(c, sg * 36 - 2.4, -18, 4.8, 19, 1.4)
        c.fill()
    c.set_source_rgb(*bois)
    rouler(c, -46, -22, 92, 5.4, 2.4)
    c.fill()
    # plat et galette (vue de trois quarts)
    c.set_source_rgb(0.96, 0.96, 0.99)
    ovale(c, 0, -23, 31, 5.6)
    c.fill()
    dore, croute = (0.93, 0.66, 0.26), (0.74, 0.44, 0.15)
    c.set_source_rgb(*croute)
    ovale(c, 0, -25, 27, 5.4)
    c.fill()
    c.set_source_rgb(*dore)
    ovale(c, 0, -27.6, 27, 5.2)
    c.fill()
    c.set_source_rgb(*melange(dore, croute, 0.6))
    c.set_line_width(0.6)
    for i in range(12):
        a = TAU * i / 12
        c.move_to(3 * math.cos(a), -27.6 + 0.6 * math.sin(a))
        c.curve_to(12 * math.cos(a + 0.35), -27.6 + 2.4 * math.sin(a + 0.35),
                   18 * math.cos(a + 0.35), -27.6 + 3.5 * math.sin(a + 0.35),
                   25 * math.cos(a), -27.6 + 4.8 * math.sin(a))
    c.stroke()
    leve = rebond(avance(t, 1.0, 0.6))
    if leve > 0:                                        # la part manquante, puis la part qui monte
        c.set_source_rgb(0.98, 0.86, 0.55)
        c.move_to(0, -27.6)
        c.line_to(9, -22.4)
        c.curve_to(14, -23.0, 18, -23.8, 20.6, -24.9)
        c.close_path()
        c.fill()
        c.save()
        c.translate(26 * leve, -20 * leve)
        c.rotate(0.10 * leve + 0.03 * s)
        c.set_source_rgb(*croute)
        c.move_to(0, -27.6)
        c.line_to(9, -22.4)
        c.curve_to(14, -23.0, 18, -23.8, 20.6, -24.9)
        c.line_to(20.6, -21.4)
        c.curve_to(18, -20.3, 14, -19.5, 9, -18.9)
        c.line_to(0, -24.1)
        c.close_path()
        c.fill()
        c.set_source_rgb(*dore)
        c.move_to(0, -27.6)
        c.line_to(9, -22.4)
        c.curve_to(14, -23.0, 18, -23.8, 20.6, -24.9)
        c.close_path()
        c.fill()
        c.restore()
    if t < 1.6:                                         # fumet
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_width(1.0)
        for i in (-1, 0, 1):
            c.set_source_rgba(1, 1, 1, 0.45 * (1 - avance(t, 1.0, 0.6)))
            c.move_to(i * 15 - 6, -34)
            c.curve_to(i * 15 - 10, -39, i * 15 - 2, -42, i * 15 - 6 + 2 * s, -48)
            c.stroke()
    f = rebond(avance(t, trouve, 0.55))                 # la fève : une étoile d'or
    if f > 0:
        fx, fy = -27, -34 - 24 * f + 1.5 * s
        for i in range(8):
            a = TAU * i / 8 + t * 0.5
            c.set_source_rgba(1, 0.95, 0.65, 0.55 * borne(f))
            c.set_line_width(0.8)
            c.move_to(fx + 8.5 * math.cos(a), fy + 8.5 * math.sin(a))
            c.line_to(fx + 12 * math.cos(a), fy + 12 * math.sin(a))
            c.stroke()
        c.set_source_rgb(*P.accents[0])
        etoile(c, fx, fy, 6.8 * f, 5, 0.5, 0.2 * s)
        c.fill()
    P.confettis(couronne + 0.3, 90, 0, -60, 91, 0.9, 1.5)


def boule_a_neige(P):
    """On secoue la boule : la neige tourbillonne autour de lui."""
    c, t = P.c, P.t
    P.ciel()
    P.lumieres(16, 47)
    P.terrain("sol", 0, -1)
    force = doux(avance(t, 0.4, 0.4)) * (1 - doux(avance(t, 1.7, 0.4)))
    allume = t > 2.4
    P.ombre(0, 0, 34, 0.28)
    c.save()
    c.translate(6 * force * math.sin(t * TAU * 2.2), -3 * force)
    c.rotate(math.radians(9 * force * math.sin(t * TAU * 2.2 + 0.6)))
    R, cy = 39, -50
    c.save()                                            # l'intérieur
    rond(c, 0, cy, R)
    c.clip()
    c.set_source_rgb(*melange(hexa(P.pal["bas"]), (0.62, 0.82, 0.96), 0.60))
    rond(c, 0, cy, R)
    c.fill()
    c.set_source_rgb(0.95, 0.98, 1.0)
    c.move_to(-60, 10)
    c.line_to(-60, cy + 20)
    c.curve_to(-20, cy + 12, 10, cy + 26, 60, cy + 16)
    c.line_to(60, 10)
    c.close_path()
    c.fill()
    bois, toit = (0.68, 0.36, 0.26), (0.97, 0.98, 1.0)   # la maisonnette
    c.set_source_rgb(*bois)
    c.rectangle(-31, cy + 1, 16, 16)
    c.fill()
    c.set_source_rgb(*toit)
    c.move_to(-34, cy + 2)
    c.line_to(-23, cy - 9)
    c.line_to(-12, cy + 2)
    c.close_path()
    c.fill()
    c.set_source_rgb(*((1, 0.86, 0.42) if allume else (0.28, 0.24, 0.36)))
    c.rectangle(-26, cy + 5, 5.4, 5.4)
    c.fill()
    vert = (0.12, 0.42, 0.32)                           # le sapin
    for j in range(3):
        c.set_source_rgb(*melange(vert, (0, 0, 0), 0.08 * j))
        y = cy + 18 - 7.5 * j
        w = 9.5 - 2.2 * j
        c.move_to(23 - w, y)
        c.line_to(23, y - 12)
        c.line_to(23 + w, y)
        c.close_path()
        c.fill()
    if allume:
        for i in range(7):
            c.set_source_rgba(*(P.accents[i % 3] + (0.7 + 0.3 * math.sin(t * 7 + i * 2),)))
            rond(c, 23 + 5.5 * math.sin(i * 2.3) * (1 - i * 0.09), cy + 15 - i * 3.2, 1.15)
            c.fill()
        c.set_source_rgb(*P.accents[0])
        etoile(c, 23, cy - 10.5, 3.6 * rebond(avance(t, 2.4, 0.4)) + 0.01, 5, 0.45)
        c.fill()
    s = math.sin(t * TAU * 1.1)
    if force > 0.1:
        pose = dict(corps=12 * force * math.sin(t * TAU * 2.2), bg=(-95, -100 + 20 * s), bd=(95, 100 + 20 * s),
                    jg=(-18, -8), jd=(18, 8), joie=0.6)
    elif allume:
        pose = dict(joie=1.4, haut=7 * abs(s), corps=3 * s, **bras_en_l_air(t, 12))
    else:
        pose = dict(joie=1.0, bg=(-40, 20), bd=(110, 150), tete=-8)
    P.bonhomme(0, cy + 27, 0.56, pose)
    r = random.Random(15)                               # la neige : tourbillon, puis chute lente
    dt = max(0.0, t - 0.5)
    for i in range(75):
        a0, q0, v = r.uniform(0, TAU), R * math.sqrt(r.uniform(0.02, 0.95)), r.uniform(0.7, 1.4)
        fond_y = cy + 22 + r.uniform(0, 9)
        x1 = q0 * math.cos(a0 + 5.5 * dt * v)
        y1 = cy + q0 * math.sin(a0 + 5.5 * dt * v)
        apaise = doux(avance(t, 1.7, 1.0))
        chute = (t - 1.9) * 7.5 * v if t > 1.9 else 0
        tourne = 5.5 * v * (min(dt, 1.4) + 0.25 * max(0, dt - 1.4))
        x = x1 * (1 - apaise) + (q0 * math.cos(a0 + tourne) + 2 * math.sin(t * 1.5 + i)) * apaise
        y = y1 * (1 - apaise) + (cy + q0 * math.sin(a0 + tourne * 0.3) + chute) * apaise
        if t < 0.5:
            y, x = fond_y, 0.85 * R * math.cos(a0)
        else:
            y = min(y, fond_y)
        c.set_source_rgba(1, 1, 1, 0.95)
        rond(c, x, y, r.uniform(0.6, 1.25))
        c.fill()
    c.restore()
    c.set_source_rgba(1, 1, 1, 0.75)                    # le verre
    c.set_line_width(1.3)
    rond(c, 0, cy, R)
    c.stroke()
    c.set_source_rgba(1, 1, 1, 0.55)
    c.set_line_width(2.4)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.new_sub_path()
    c.arc(0, cy, R - 5, TAU * 0.53, TAU * 0.66)
    c.stroke()
    socle = P.accents[1]                                # le socle
    c.set_source_rgb(*melange(socle, (0, 0, 0), 0.20))
    c.move_to(-27, -19)
    c.line_to(27, -19)
    c.line_to(33, 0)
    c.line_to(-33, 0)
    c.close_path()
    c.fill()
    c.set_source_rgb(*socle)
    rouler(c, -29.5, -21.5, 59, 5.4, 2.4)
    c.fill()
    c.set_source_rgb(0.99, 0.98, 0.94)
    P.texte(c, str(P.annee), 0, -4.2, 11)
    c.restore()


# --------------------------------------------------------------------------
# Histoires sans personnage
# --------------------------------------------------------------------------
def feux(P):
    """Le ciel de minuit au-dessus de la ville."""
    c, t = P.c, P.t
    P.ciel()
    P.etoiles(70)
    lar = P.droite - P.gauche
    r = random.Random(33)
    n = max(8, int(DUREE_ECRITE * 2.4))
    for i in range(n):
        d = 0.35 + (DUREE_ECRITE - 1.3) * i / (n - 1.0)
        x = ((i * 0.381966 + 0.13) % 1.0 - 0.5) * min(lar * 0.92, 170)
        P.feu(d, x * 0.95 + r.uniform(-4, 4), -r.uniform(50, 80), r.uniform(18, 29), i)
    r = random.Random(41)                               # la ville
    for rang, (hmin, hmax, ton) in enumerate(((16, 34, 0.42), (8, 22, 0.0))):
        x = P.gauche - 4
        teinte = melange(melange(hexa(P.pal["sol"]), (0, 0, 0), 0.35), hexa(P.pal["bas"]), ton)
        while x < P.droite + 4:
            w, h = r.uniform(8, 15), r.uniform(hmin, hmax)
            c.set_source_rgb(*teinte)
            c.rectangle(x, -h - 2, w + 0.3, h + 4)
            P.plein()
            if r.random() < 0.35:
                c.move_to(x, -h - 1.8)
                c.line_to(x + w / 2, -h - 7)
                c.line_to(x + w, -h - 1.8)
                P.plein()
            if rang:
                yy = -h + 1.5
                while yy < -2:
                    xx = x + 1.6
                    while xx < x + w - 2:
                        if r.random() < 0.55:
                            c.set_source_rgba(*(P.accents[0] + (0.85,)))
                            c.rectangle(xx, yy, 1.3, 1.9)
                            P.plein()
                        xx += 2.7
                    yy += 3.7
            x += w
    c.set_source_rgb(*melange(hexa(P.pal["sol"]), (0, 0, 0), 0.55))
    c.rectangle(P.gauche - 1, 0, lar + 2, P.bas + 2)
    P.plein()
    r = random.Random(9)                                # reflets dans l'eau
    for i in range(int(lar / 3)):
        x = r.uniform(P.gauche, P.droite)
        y = r.uniform(0.8, max(1.5, P.bas - 0.5))
        a = 0.10 + 0.16 * abs(math.sin(t * 2 + i))
        c.set_source_rgba(*(P.accents[i % 3] + (a,)))
        c.rectangle(x, y, r.uniform(2, 7), 0.5)
        P.plein()


def bouchon(P):
    """La bouteille frémit, le bouchon saute, les étoiles jaillissent."""
    c, t = P.c, P.t
    P.ciel()
    P.lumieres()
    P.terrain("sol", 0, -2)
    pop = 1.7
    dt = t - pop
    trem = 1.8 * math.sin(t * 48) * doux(borne(t / pop)) if dt < 0 else -7 * math.exp(-4 * dt) * math.cos(dt * 14)
    vin = melange(P.accents[0], (1, 0.95, 0.7), 0.45)
    if dt > 0:                                          # jaillissement
        r = random.Random(14)
        for i in range(120):
            d = r.uniform(0, DUREE_ECRITE - pop - 0.3) * (0.35 if i < 45 else 1.0)
            age = dt - d
            a = math.radians(-90 + r.uniform(-24, 24))
            v = r.uniform(42, 66) * (1.1 if i < 45 else 0.82)
            typ, tourne = i % 4, r.uniform(0, TAU)
            if age <= 0 or age > 2.4:
                continue
            x = v * math.cos(a) * age * 1.25
            y = -71 + v * math.sin(a) * age + 34 * age * age
            if y > 0:
                continue
            al = borne(2.4 - age)
            c.set_source_rgba(*((P.accents[i % 3] if typ else (1, 1, 1)) + (al,)))
            if typ in (1, 2):
                etoile(c, x, y, 2.3, 5, 0.45, tourne + age * 3)
            else:
                rond(c, x, y, 0.95)
            c.fill()
    P.ombre(0, -0.6, 17)
    c.save()
    c.rotate(math.radians(trem))
    vert = (0.10, 0.36, 0.27)
    c.set_source_rgb(*vert)                             # bouteille
    c.move_to(-12, -1)
    c.line_to(-12, -34)
    c.curve_to(-12, -48, -4.8, -46, -4.6, -60)
    c.line_to(-4.6, -69)
    c.line_to(4.6, -69)
    c.line_to(4.6, -60)
    c.curve_to(4.8, -46, 12, -48, 12, -34)
    c.line_to(12, -1)
    c.curve_to(6, 1, -6, 1, -12, -1)
    c.close_path()
    c.fill()
    c.set_source_rgba(1, 1, 1, 0.20)
    rouler(c, -9.6, -37, 2.6, 33, 1.3)
    c.fill()
    c.set_source_rgb(*P.accents[0])                     # coiffe dorée
    c.move_to(-4.9, -69.5)
    c.line_to(4.9, -69.5)
    c.line_to(5.2, -54)
    c.line_to(-5.2, -54)
    c.close_path()
    c.fill()
    c.set_source_rgb(0.99, 0.97, 0.91)                  # étiquette
    rouler(c, -11.9, -30, 23.8, 18, 1.0)
    c.fill()
    c.set_source_rgb(0.13, 0.12, 0.25)
    P.texte(c, str(P.annee), 0, -17.6, 9)
    c.set_source_rgb(*P.accents[1])
    etoile(c, 0, -26.8, 1.9)
    c.fill()

    def liege():
        c.set_source_rgb(0.82, 0.62, 0.40)
        rouler(c, -3.4, -5.5, 6.8, 6.5, 1)
        c.fill()
        rouler(c, -4.6, -9.4, 9.2, 5.2, 2.4)
        c.fill()
        c.set_source_rgba(0, 0, 0, 0.18)
        rond(c, -1.4, -2.6, 0.5)
        rond(c, 1.6, -1, 0.5)
        c.fill()

    if dt <= 0:
        c.save()
        c.translate(0, -69 - 2.4 * doux(borne(t / pop)))
        liege()
        c.restore()
    c.restore()
    if 0 < dt < 2.2:                                    # le bouchon s'envole
        c.save()
        c.translate(20 * dt, -72 - 105 * dt + 62 * dt * dt)
        c.rotate(dt * 9)
        liege()
        c.restore()
    if 0 < dt < 0.5:
        c.set_source_rgba(1, 1, 1, 1 - dt / 0.5)
        c.set_line_width(1.2)
        for i in range(7):
            a = math.radians(-160 + i * 23.3)
            c.move_to((5 + 22 * dt) * math.cos(a), -72 + (5 + 22 * dt) * math.sin(a))
            c.line_to((9 + 38 * dt) * math.cos(a), -72 + (9 + 38 * dt) * math.sin(a))
            c.stroke()
    for sg in (-1, 1):                                  # deux flûtes qui se remplissent
        plein = doux(avance(t, pop + 0.6 + (0.3 if sg > 0 else 0), 1.6))
        c.save()
        c.translate(sg * 29, -0.5)
        c.set_source_rgba(1, 1, 1, 0.75)
        c.set_line_width(1.1)
        c.move_to(0, -1)
        c.line_to(0, -15)
        c.move_to(-6, -0.6)
        c.line_to(6, -0.6)
        c.stroke()

        def verre():
            c.move_to(-6.4, -41)
            c.curve_to(-7, -24, -5, -16, 0, -15)
            c.curve_to(5, -16, 7, -24, 6.4, -41)
            c.close_path()
        c.save()
        verre()
        c.clip()
        c.set_source_rgba(1, 1, 1, 0.20)
        c.paint()
        niveau = -15 - 20.5 * plein
        c.set_source_rgb(*vin)
        c.rectangle(-10, niveau, 20, 40)
        c.fill()
        if plein > 0.05:
            c.set_source_rgb(1, 0.99, 0.93)
            c.rectangle(-10, niveau - 1.6, 20, 2.0)
            c.fill()
            for j in range(7):
                m = ((t * 0.8 + j / 7.0) % 1.0)
                yy = -16 + (niveau + 16) * m
                c.set_source_rgba(1, 1, 1, 0.85)
                rond(c, 2.6 * math.sin(j * 2.2) * (0.4 + m), yy, 0.55)
                c.fill()
        c.restore()
        c.set_source_rgba(1, 1, 1, 0.65)
        c.set_line_width(0.7)
        verre()
        c.stroke()
        c.restore()


def lanternes(P):
    """Des lanternes de papier montent, chacune avec son vœu."""
    c, t = P.c, P.t
    P.ciel()
    P.etoiles(80)
    lar = P.droite - P.gauche
    for rang, (h, ton) in enumerate(((24, 0.55), (13, 0.25))):      # montagnes
        r = random.Random(50 + rang)
        c.set_source_rgb(*melange(hexa(P.pal["sol"]), hexa(P.pal["bas"]), ton))
        c.move_to(P.gauche - 2, 0)
        x = P.gauche - 8
        haut = True
        while x < P.droite + 14:
            c.line_to(x, -h * (r.uniform(0.8, 1.15) if haut else r.uniform(0.3, 0.5)))
            haut = not haut
            x += r.uniform(9, 16)
        c.line_to(P.droite + 14, 0)
        c.close_path()
        P.plein()
    c.set_source_rgb(*melange(hexa(P.pal["sol"]), hexa(P.pal["haut"]), 0.35))   # lac
    c.rectangle(P.gauche - 1, -0.3, lar + 2, P.bas + 2)
    P.plein()

    def lanterne(x, y, q, a, miroir=False):
        c.save()
        c.translate(x, y)
        c.rotate(math.radians(a))
        c.scale(q, -q if miroir else q)
        al = 0.22 if miroir else 1.0
        if not miroir:
            g = cairo.RadialGradient(0, -5, 1, 0, -5, 17)
            g.add_color_stop_rgba(0, 1, 0.78, 0.36, 0.50)
            g.add_color_stop_rgba(1, 1, 0.70, 0.30, 0.0)
            c.set_source(g)
            rond(c, 0, -5, 17)
            c.fill()
        g = cairo.LinearGradient(0, -14, 0, 1)
        g.add_color_stop_rgba(0, 0.93, 0.36, 0.22, al)
        g.add_color_stop_rgba(0.55, 1, 0.66, 0.28, al)
        g.add_color_stop_rgba(1, 1, 0.93, 0.62, al)
        c.set_source(g)
        c.move_to(-4.2, 0)
        c.curve_to(-6.4, -5, -6.6, -10, -5.2, -13)
        c.curve_to(-3, -15.4, 3, -15.4, 5.2, -13)
        c.curve_to(6.6, -10, 6.4, -5, 4.2, 0)
        c.close_path()
        c.fill()
        if not miroir:
            c.set_source_rgba(0.55, 0.16, 0.10, 0.5)
            c.set_line_width(0.35)
            for dx in (-2.2, 2.2):
                c.move_to(dx * 0.9, 0)
                c.curve_to(dx * 1.5, -5, dx * 1.5, -11, dx, -14.4)
                c.stroke()
            c.set_source_rgb(0.50, 0.18, 0.10)
            c.rectangle(-4.4, -0.5, 8.8, 1.0)
            c.fill()
            f = 1 + 0.15 * math.sin(t * 11 + x)
            c.set_source_rgb(1, 1, 0.86)
            ovale(c, 0, -2.4 * f, 1.15, 2.1 * f)
            c.fill()
        c.restore()

    r = random.Random(77)
    lots = []
    for i in range(26):
        x = r.uniform(P.gauche + 3, P.droite - 3)
        q = r.uniform(0.28, 0.62) if i < 19 else r.uniform(0.75, 1.05)
        y0 = r.uniform(-74, 14) if i < 19 else r.uniform(-20, 12)
        vit = (9 + 9 * q)
        lots.append((q, x, y0 - vit * t * 0.62, i))
    lots.append((1.75, 0, 14 - 62 * doux(avance(t, 0, 4.6)) - 1.4 * t, 99))
    for q, x, y, i in sorted(lots):
        x += 1.8 * math.sin(t * TAU / 6 + i)
        if P.decor and y < -1 and -y * 0.28 < P.bas and q < 1.5:
            lanterne(x, 1.0 - y * 0.14, q * 0.8, 0, True)
        reste = borne((y + 97) / 14.0)                  # elles s'effacent avant d'atteindre le texte
        if y < 3 and reste > 0:
            c.push_group()
            lanterne(x, y, q, 3.5 * math.sin(t * TAU / 3 + i))
            c.pop_group_to_source()
            c.paint_with_alpha(reste)
    c.set_source_rgba(1, 1, 1, 0.10)
    r = random.Random(5)
    for i in range(int(lar / 5)):
        c.rectangle(r.uniform(P.gauche, P.droite) + 2 * math.sin(t + i), r.uniform(0.6, max(1, P.bas)),
                    r.uniform(4, 13), 0.35)
    P.plein()


def minuit(P):
    """Les aiguilles se rejoignent : il est minuit."""
    c, t = P.c, P.t
    P.ciel()
    sonne = 2.5
    dt = t - sonne
    cx, cy, R = 0, -48, 37
    if dt > 0:                                          # rayons
        for i in range(16):
            a = TAU * i / 16 + dt * 0.16
            k = doux(avance(t, sonne, 0.6))
            c.set_source_rgba(*(P.accents[0] + (0.15 * k,)))
            c.move_to(cx, cy)
            c.line_to(cx + 260 * math.cos(a - 0.09), cy + 260 * math.sin(a - 0.09))
            c.line_to(cx + 260 * math.cos(a + 0.09), cy + 260 * math.sin(a + 0.09))
            c.close_path()
            c.fill()
    P.etoiles(70)
    P.terrain("sol", 0, -2)
    # pied de l'horloge
    c.set_source_rgb(*melange(P.accents[0], (0, 0, 0), 0.40))
    c.move_to(-10, -14)
    c.line_to(10, -14)
    c.line_to(19, 0)
    c.line_to(-19, 0)
    c.close_path()
    c.fill()
    coup = 0.0
    if dt > 0:
        ph = dt % 0.58
        coup = math.exp(-7 * ph) * math.sin(ph * 40) if dt < 3.2 else 0
    z = 1 + 0.045 * abs(coup)
    c.save()
    c.translate(cx, cy)
    c.scale(z, z)
    c.rotate(math.radians(2.4 * coup))
    if dt > 0:                                          # ondes du carillon
        for j in range(3):
            k = (dt / 1.16 + j / 3.0) % 1.0
            c.set_source_rgba(*(P.accents[0] + (0.45 * (1 - k),)))
            c.set_line_width(1.0)
            rond(c, 0, 0, R + 14 * k)
            c.stroke()
    c.set_source_rgb(*P.accents[0])
    rond(c, 0, 0, R)
    c.fill()
    c.set_source_rgb(*melange(P.accents[0], (0, 0, 0), 0.25))
    c.set_line_width(1)
    rond(c, 0, 0, R - 2.6)
    c.stroke()
    c.set_source_rgb(0.99, 0.97, 0.91)
    rond(c, 0, 0, R - 4.5)
    c.fill()
    c.set_source_rgb(0.13, 0.12, 0.25)
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    for i in range(60):
        a = TAU * i / 60
        long_ = 3.4 if i % 5 == 0 else 1.2
        c.set_line_width(1.1 if i % 5 == 0 else 0.4)
        c.move_to((R - 6) * math.sin(a), -(R - 6) * math.cos(a))
        c.line_to((R - 6 - long_) * math.sin(a), -(R - 6 - long_) * math.cos(a))
        c.stroke()
    for n, x, y in (("12", 0, -17.0), ("3", 20.5, 3.0), ("6", 0, 23.2), ("9", -20.5, 3.0)):
        P.texte(c, n, x, y, 6.6)
    reste = 14.0 * (1 - doux(borne(t / sonne)))         # minutes avant minuit
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for minutes, long_, lar in ((-reste / 12.0, 15.5, 2.6), (-reste, 23.5, 1.7)):
        a = TAU * minutes / 60.0
        c.set_line_width(lar)
        c.move_to(-3 * math.sin(a), 3 * math.cos(a))
        c.line_to(long_ * math.sin(a), -long_ * math.cos(a))
        c.stroke()
    c.set_source_rgb(*P.accents[1])
    rond(c, 0, 0, 2.3)
    c.fill()
    c.restore()
    if dt > 0:
        r = random.Random(19)
        for i in range(26):
            d = r.uniform(0, 0.5)
            k = avance(t, sonne + d, 1.3)
            a = r.uniform(0, TAU)
            q = R + 4 + r.uniform(8, 42) * (1 - (1 - k) ** 3)
            scint = 0.75 + 0.25 * math.sin(t * 6 + i)
            c.set_source_rgba(*(P.accents[i % 3] + (doux(k) * scint,)))
            etoile(c, cx + q * math.cos(a) * 1.25, cy + q * math.sin(a), r.uniform(1.1, 2.9) * rebond(k) + 0.01,
                   r.choice((4, 5)), 0.42, a)
            c.fill()


def chat(P):
    """Le chat, la boule qui pend, et ce qui devait arriver."""
    c, t = P.c, P.t
    P.ciel()
    P.etoiles(40)
    P.terrain("sol", 0, -1)
    # tapis
    c.set_source_rgb(*melange(P.accents[1], hexa(P.pal["sol"]), 0.35))
    ovale(c, -4, 1.5, 44, 4.6)
    c.fill()
    coup1, coup2 = 1.2, 2.2
    pelage, clair = (0.93, 0.58, 0.27), (1.0, 0.90, 0.76)
    fonce = melange(pelage, (0.35, 0.12, 0), 0.45)
    # la boule : elle pend, se balance après le premier coup, éclate au second
    bal = 0.0
    if t > coup1:
        bal = 30 * math.exp(-0.9 * (t - coup1)) * math.sin((t - coup1) * TAU * 1.0)
    a = math.radians(-bal)
    ancre = (28, -112)
    long_ = 58.0
    bx, by = ancre[0] + long_ * math.sin(-a), ancre[1] + long_ * math.cos(a)
    patte = 0.0
    for tc in (coup1, coup2):
        patte = max(patte, 1 - abs(t - tc) / 0.28)
    patte = doux(borne(patte))
    fete = t > coup2
    s = math.sin(t * TAU * 0.8)
    if not fete:
        c.set_source_rgba(1, 1, 1, 0.6)
        c.set_line_width(0.6)
        c.move_to(ancre[0] - (P.haut - ancre[1]) * math.tan(a), P.haut)      # le fil vient du haut de la carte
        c.line_to(bx, by - 11)
        c.stroke()
        c.save()
        c.translate(bx, by)
        c.rotate(-a * 0.6)
        c.set_source_rgb(0.85, 0.72, 0.35)
        rouler(c, -2.6, -13.6, 5.2, 4, 1)
        c.fill()
        c.set_source_rgb(*P.accents[1])
        rond(c, 0, 0, 11)
        c.fill()
        c.set_source_rgb(0.99, 0.98, 0.94)
        P.texte(c, str(P.annee), 0, 2.8, 7.6)
        c.set_source_rgba(1, 1, 1, 0.45)
        ovale(c, -4.4, -5.6, 2.4, 1.6)
        c.fill()
        c.restore()
    saute = 5 * abs(math.sin((t - coup2 - 0.7) * TAU * 0.8)) if t > coup2 + 0.7 else 0
    P.ombre(-8, 0.8, 24)
    c.save()
    c.translate(-10, -saute)
    # queue
    c.set_source_rgb(*fonce)
    c.set_line_width(5.2)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-14, -5)
    c.curve_to(-34, -2, -34, -20 + 5 * s, -27 + 5 * s, -30 + 3 * s)
    c.stroke()
    # corps
    c.set_source_rgb(*pelage)
    c.move_to(-17, 0)
    c.curve_to(-22, -20, -14, -38, 0, -39)
    c.curve_to(14, -38, 20, -20, 15, 0)
    c.close_path()
    c.fill()
    c.set_source_rgb(*clair)
    ovale(c, 1, -14, 8.6, 13)
    c.fill()
    for sg in (-1, 1):
        c.set_source_rgb(*clair)
        ovale(c, sg * 7, -1.4, 5.4, 3.2)
        c.fill()
    # patte qui frappe
    ep = (10, -28)
    cible = (bx + 10 - 8, by + 6)
    bout = (13 + (cible[0] - 13) * patte, -8 + (cible[1] + 8) * patte)
    if fete and t > coup2 + 0.3:
        bout = (24 + 2 * s, -52 + 3 * s)
    c.set_source_rgb(*pelage)
    c.set_line_width(7.0)
    c.move_to(*ep)
    c.line_to(*bout)
    c.stroke()
    c.set_source_rgb(*clair)
    rond(c, bout[0], bout[1], 4.0)
    c.fill()
    # tête : elle suit la boule des yeux
    c.save()
    c.translate(0, -46)
    c.rotate(math.radians(4 * s if fete else 5 * math.sin(math.radians(bal))))
    for sg in (-1, 1):
        for col, q in ((pelage, 1.0), ((1, 0.70, 0.70), 0.55)):
            c.set_source_rgb(*col)
            c.move_to(sg * (15 - 2 * (1 - q)), -4 - 5 * (1 - q))
            c.line_to(sg * (13.5 - 1.5 * (1 - q)), -4 - 19 * (0.35 + 0.65 * q))
            c.line_to(sg * (3.5 + 4 * (1 - q)), -12 - 1.5 * (1 - q))
            c.close_path()
            c.fill()
    c.set_source_rgb(*pelage)
    ovale(c, 0, 0, 17.5, 14.8)
    c.fill()
    c.set_source_rgb(*fonce)
    for dx in (-4.6, 0, 4.6):
        c.move_to(dx - 1.1, -14.2 + abs(dx) * 0.12)
        c.line_to(dx + 1.1, -14.2 + abs(dx) * 0.12)
        c.line_to(dx * 0.8, -8.4)
        c.close_path()
        c.fill()
    c.set_source_rgb(*clair)
    ovale(c, 0, 6.2, 8.4, 5.8)
    c.fill()
    rx = borne((bx + 10) / 40.0, -1, 1) * 1.7
    ry = -1.2 if not fete else -0.4
    for sg in (-1, 1):
        if t > coup2 + 0.5:
            c.set_source_rgb(0.13, 0.12, 0.18)
            c.set_line_width(1.5)
            c.new_sub_path()
            c.arc(sg * 7.2, -0.6, 3.2, TAU / 2 + 0.2, TAU - 0.2)
            c.stroke()
        else:
            grand = 1.0 + 0.25 * patte
            c.set_source_rgb(1, 1, 1)
            ovale(c, sg * 7.2, -2, 4.0 * grand, 4.6 * grand)
            c.fill()
            c.set_source_rgb(0.13, 0.12, 0.18)
            ovale(c, sg * 7.2 + rx, -2 + ry, 2.3 * grand, 3.1 * grand)
            c.fill()
            c.set_source_rgb(1, 1, 1)
            rond(c, sg * 7.2 + rx - 0.8, -3.4 + ry, 0.8)
            c.fill()
    c.set_source_rgb(0.95, 0.45, 0.50)
    c.move_to(-1.9, 3.2)
    c.line_to(1.9, 3.2)
    c.line_to(0, 5.2)
    c.close_path()
    c.fill()
    c.set_source_rgb(0.35, 0.16, 0.12)
    c.set_line_width(0.9)
    for sg in (-1, 1):
        c.new_sub_path()
        c.arc(sg * 2.2, 5.6, 2.2, 0.15, TAU / 2 - 0.15)
        c.stroke()
        c.set_source_rgba(1, 1, 1, 0.8)
        c.set_line_width(0.5)
        for dy in (-1.4, 1.0, 3.4):
            c.move_to(sg * 9, 5.4 + dy * 0.4)
            c.line_to(sg * 21, 4 + dy * 1.7)
        c.stroke()
        c.set_source_rgb(0.35, 0.16, 0.12)
        c.set_line_width(0.9)
    if t > coup2 + 0.45:                                # un chapeau de fête lui tombe sur la tête
        k = avance(t, coup2 + 0.45, 0.35)
        c.save()
        c.translate(0, -60 * (1 - k) ** 2)
        P._cone(-14, 34)
        c.restore()
    c.restore()
    c.restore()
    dt = t - coup2
    if dt > 0:                                          # l'année s'échappe de la boule
        k = rebond(avance(t, coup2, 0.6))
        c.save()
        c.translate(28, -56 - 14 * k + 1.5 * s)
        c.scale(max(0.02, k), max(0.02, k))
        c.set_source_rgb(*P.accents[0])
        P.texte(c, str(P.annee), 0, 0, 17)
        c.restore()
    P.confettis(coup2, 100, 26, -54, 52, 1.0, 1.4)


# clé, titre, ce qui s'y passe, visage possible, palette conseillée, instant où le titre arrive,
# instant montré sur une carte fixe, fonction
SCENES = [
    ("saut", "Le grand saut", "Il saute de l'ancienne année à la nouvelle.", True, "nuit", 2.8, 3.55, saut),
    ("compte", "3, 2, 1…", "Compte à rebours, puis feux d'artifice.", True, "fete", 2.4, 3.45, compte),
    ("cadeau", "La boîte à surprise", "Une boîte s'agite, il en jaillit.", True, "emeraude", 2.0, 2.85, cadeau),
    ("danse", "La piste de danse", "Il danse sous la boule à facettes.", True, "fete", 0.6, 3.5, danse),
    ("fusee", "Vers les étoiles", "La fusée décolle, visage au hublot.", True, "nuit", 2.7, 4.6, fusee),
    ("toast", "On trinque", "Deux amis lèvent leur verre.", True, "nuit", 1.9, 2.2, toast),
    ("neige", "Le bonhomme de neige", "Il se construit boule après boule, puis salue.", True, "givre", 2.4, 4.45, bonhomme_de_neige),
    ("ballon", "La montgolfière", "Il s'envole au-dessus des collines.", True, "aurore", 1.6, 5.0, ballon),
    ("luge", "La descente en luge", "Il file sur la neige jusqu'à l'arche de la nouvelle année.", True, "givre", 2.5, 3.6, luge),
    ("magie", "Le tour de magie", "L'année sort du chapeau, suivie d'un lapin.", True, "fete", 2.1, 3.9, magie),
    ("train", "Le petit train", "Il entre en gare, un chiffre par wagon.", True, "aurore", 2.6, 3.6, train),
    ("galette", "La galette des rois", "Il trouve la fève et reçoit la couronne.", True, "nuit", 2.5, 3.6, galette),
    ("boule", "La boule à neige", "On la secoue, la neige tourbillonne autour de lui.", True, "emeraude", 2.4, 3.6, boule_a_neige),
    ("feux", "Feux d'artifice", "Le ciel de minuit au-dessus de la ville.", False, "nuit", 0.9, 3.1, feux),
    ("bouchon", "Le bouchon saute", "La bouteille s'ouvre dans une pluie d'étoiles.", False, "noir", 1.7, 3.1, bouchon),
    ("lanternes", "Les lanternes", "Des lanternes montent au-dessus du lac.", False, "nuit", 1.2, 4.6, lanternes),
    ("minuit", "Les douze coups", "Les aiguilles se rejoignent à minuit.", False, "noir", 2.5, 4.6, minuit),
    ("chat", "Le chat et la boule", "Il joue avec la boule du sapin… qui finit par éclater.", False, "emeraude", 2.2, 3.7, chat),
]


def scene(cle):
    for s in SCENES:
        if s[0] == cle:
            return s
    return SCENES[0]
