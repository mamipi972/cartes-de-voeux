# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
"""
Tests du greffon « Cartes de vœux », sans GIMP :

    xvfb-run -a python3 -m unittest discover -s tests -t tests

Il faut pycairo ; PyGObject et GTK 3 pour le greffon ; un écran, réel ou virtuel, pour la fenêtre.
"""
import collections
import datetime
import json
import os
import random
import sys
import tempfile
import unittest

import cairo

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
sys.path[:0] = [ICI, RACINE]
sys.dont_write_bytecode = True
import cartes_de_voeux_core as core  # noqa: E402
import cartes_de_voeux_scenes as sc  # noqa: E402
import cartes_de_voeux_styles as styles  # noqa: E402
import cartes_de_voeux_i18n as i18n  # noqa: E402

try:
    import faux_gimp
    from gi.repository import Gtk
    ECRAN = Gtk.init_check()[0] if isinstance(Gtk.init_check(), tuple) else Gtk.init_check()
except Exception:
    faux_gimp, ECRAN = None, False

VOEUX = os.path.join(RACINE, "voeux.json")
VOEUX_EN = os.path.join(RACINE, "voeux-en.json")
JOUR = datetime.date(2026, 12, 30)
POLICES = core.polices_par_defaut()
MESSAGE = "Que cette nouvelle année nous garde proches, en bonne santé et toujours heureux de nous retrouver."


def pixels(s):
    s.flush()
    return bytes(s.get_data())


def photo(w=60, h=80, fond=False):
    """Fausse photo : un ovale rouge, sur fond transparent ou bleu."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    if fond:
        c.set_source_rgb(0, 0, 1)
        c.paint()
    c.set_source_rgb(1, 0, 0)
    sc.ovale(c, w / 2.0, h / 2.0, w * 0.3, h * 0.35)
    c.fill()
    s.flush()
    return s


class Reglages(unittest.TestCase):
    def test_valeurs_d_origine_valides(self):
        self.assertEqual(core.normalize({}), core.DEFAULTS)

    def test_mauvaises_valeurs(self):
        p = core.normalize(dict(scene="inconnue", cote="grand", duree=99, delai=81, peau="rouge", animee=1,
                                visage_angle=float("nan"), message=None, truc=3, _prive=1))
        self.assertEqual((p["scene"], p["cote"], p["duree"], p["delai"]), ("saut", 540, 12.0, 80))
        self.assertEqual((p["peau"], p["animee"], p["visage_angle"], p["message"]),
                         (core.DEFAULTS["peau"], True, 0, ""))
        self.assertNotIn("truc", p)
        self.assertIn("_prive", p)

    def test_annee_automatique(self):
        d = datetime.date
        self.assertEqual([core.annee_des_voeux(x) for x in (d(2026, 12, 31), d(2027, 1, 1), d(2027, 6, 30),
                                                            d(2027, 7, 1), d(2027, 12, 25))],
                         [2027, 2027, 2027, 2028, 2028])

    def test_prenom(self):
        p = core.normalize(dict(prenom="Marie", message="Belle année {annee}."))
        self.assertEqual(core.textes(p, JOUR), ("Bonne année 2027 !", "Marie,", "Belle année 2027.", ""))
        self.assertEqual(core.remplir("Bonne année, {prenom} !", p, JOUR), "Bonne année, Marie !")
        vide = core.normalize({})
        self.assertEqual(core.remplir("Bonne année, {prenom} !", vide, JOUR), "Bonne année !")
        self.assertEqual(core.remplir("{prenom}, que 2027 soit belle", vide, JOUR), "Que 2027 soit belle")
        self.assertEqual(core.textes(dict(p, titre="Vive {prenom} !"), JOUR)[1], "")

    def test_annee_ecrite_en_clair_puis_retrouvee(self):
        p = core.normalize({})
        t = "De {annee_passee} à {annee}, avant {annee_suivante}. En 12027, rien."
        clair = core.annees_en_clair(t, p, JOUR)
        self.assertEqual(clair, "De 2026 à 2027, avant 2028. En 12027, rien.")
        self.assertEqual(core.annees_en_repere(clair, p, JOUR), t)

    def test_nom_de_fichier(self):
        p = core.normalize(dict(prenom='Ana / "B":*?'))
        nom = core.nom_fichier(p, ".gif", JOUR)
        self.assertFalse(set('\\/:*?"<>|') & set(nom), nom)
        with tempfile.TemporaryDirectory() as d:
            a = core.nom_libre(os.path.join(d, nom))
            open(a, "w").close()
            self.assertNotEqual(core.nom_libre(a), a)


class Mention(unittest.TestCase):
    def setUp(self):
        self.avant = core.LIEN

    def tearDown(self):
        core.LIEN = self.avant

    def lien(self, texte):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "lien-video.txt")
            with open(f, "w", encoding="utf-8") as h:
                h.write("# commentaire\n#  https://youtu.be/XXXXXXXXXXX\n" + texte)
            return core.lire_lien(f)

    def test_adresses(self):
        court = "https://youtu.be/dQ-4w9_gXcQ"
        for a in ("https://www.youtube.com/watch?v=dQ-4w9_gXcQ", "https://youtu.be/dQ-4w9_gXcQ?si=suivi",
                  "https://m.youtube.com/watch?app=desktop&v=dQ-4w9_gXcQ&t=12s",
                  "https://youtube.com/shorts/dQ-4w9_gXcQ", "  " + court + "  \n\n"):
            self.assertEqual(self.lien(a), (court, ""), a)
        self.assertEqual(self.lien("https://exemple.fr/video"), ("https://exemple.fr/video", ""))
        self.assertEqual(self.lien(""), ("", ""))
        self.assertEqual(core.lire_lien("/absent.txt"), ("", ""))
        for a in ("bientôt", "javascript:alert(1)", 'https://a.fr/"><b>'):
            adresse, alerte = self.lien(a)
            self.assertEqual(adresse, "", a)
            self.assertIn("lien-video.txt", alerte)

    def test_textes(self):
        p = core.normalize({})
        core.LIEN = ""
        self.assertNotIn("http", core.message_a_envoyer(p, JOUR))
        core.LIEN = "https://youtu.be/dQ-4w9_gXcQ"
        for langue, titre in (("fr", "Bonne année 2027 !"), ("en", "Happy New Year 2027!")):
            q = dict(p, langue=langue, titre=titre)
            self.assertTrue(core.message_a_envoyer(q, JOUR).startswith(titre))
            self.assertTrue(core.message_a_envoyer(q, JOUR).endswith(": " + core.LIEN))    # rien ne colle au lien
        self.assertEqual(core.MENTIONS["fr"], "Réalisé dans GIMP 3")
        self.assertNotIn("Miguel", "".join(core.MENTIONS.values()))      # l'auteur : dans la fenêtre seulement

    def test_en_bas_de_la_carte_et_seulement_la(self):
        for langue in core.MENTIONS:
            for f, _n, _r in core.FORMATS:
                p = core.normalize(dict(format=f, titre="", cote=360, langue=langue))
                W, H = core.taille_carte(p)
                s = core.dessiner(p, POLICES, 0.0, W, H, decor=False)
                x0, y0, x1, y1 = core._bornes_visibles(s)
                self.assertGreater(y0, H * 0.93, f)
                self.assertTrue(0 < x0 and x1 < W and y1 < H, (f, x0, x1, y1))
                self.assertLess(abs(x0 + x1 - W), 5, "mention décentrée ou coupée : %s" % f)
                vide = core.dessiner(dict(p, mention=False), POLICES, 0.0, W, H, decor=False)
                self.assertIsNone(core._bornes_visibles(vide))


class Voeux(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.perso = os.path.join(self.dossier, "Cartes de vœux", "mes-voeux.json")

    def test_collection_fournie(self):
        col = core.Collection(VOEUX)
        self.assertRegex(col.version, r"^\d+\.\d+")            # la collection a son propre numéro
        cases = collections.Counter((v["categorie"], v["ton"]) for v in col.voeux)
        self.assertEqual(len(cases), 15)
        self.assertTrue(all(n >= 20 for n in cases.values()), cases)
        self.assertEqual(len({v["texte"] for v in col.voeux}), len(col.voeux))
        self.assertEqual([c[1] for c in col.fetes[0]["categories"]],
                         ["Famille", "Travail", "Amis", "Connaissances", "Divers"])
        for v in col.voeux:
            t = core.remplir(v["texte"], core.normalize({}), JOUR)
            self.assertNotIn("{", t)
            self.assertNotRegex(t, r"20\d\d.*{", t)
            self.assertRegex(t, r"[.!?…]$", t)

    def test_tutoiement(self):
        self.assertEqual([core.adresse_de(t) for t in ("Je te souhaite…", "Que votre année…", "Belle année.",
                                                       "Que {annee} t'apporte")], ["tu", "vous", "", "tu"])
        col = core.Collection(VOEUX)
        for v in col.chercher("nouvel-an", adresse="vous"):
            self.assertNotEqual(v["adresse"], "tu")

    def test_recherche_sans_accents(self):
        col = core.Collection(VOEUX)
        self.assertTrue(col.chercher("nouvel-an", mots="sante"))
        self.assertEqual(len(col.chercher("nouvel-an", mots="sante")), len(col.chercher("nouvel-an", mots="SANTÉ")))
        self.assertEqual(col.chercher("nouvel-an", mots="xyzzy"), [])

    def test_voeu_personnel_fusionne_puis_retire(self):
        self.assertTrue(core.ajouter_voeu(self.perso, "nouvel-an", "amis", "drole", "Mon  vœu à moi !"))
        self.assertFalse(core.ajouter_voeu(self.perso, "nouvel-an", "amis", "drole", "Mon vœu à moi !"))
        col = core.Collection(VOEUX, self.perso)
        self.assertEqual(col.chercher("nouvel-an", "amis", "drole")[0]["texte"], "Mon vœu à moi !")
        self.assertEqual(len(col.voeux), len(core.Collection(VOEUX).voeux) + 1)
        self.assertTrue(core.supprimer_voeu(self.perso, "nouvel-an", "Mon vœu à moi !"))
        self.assertTrue(os.path.exists(self.perso + ".bak"))
        self.assertEqual(len(core.Collection(VOEUX, self.perso).voeux), len(core.Collection(VOEUX).voeux))

    def test_fichier_personnel_abime_jamais_ecrase(self):
        os.makedirs(os.path.dirname(self.perso))
        with open(self.perso, "w", encoding="utf-8") as f:
            f.write('{"fetes": [ oubli')
        col = core.Collection(VOEUX, self.perso)
        self.assertIn("illisible", col.alerte)
        self.assertTrue(col.voeux)
        with self.assertRaises(core.FichierIllisible):
            core.ajouter_voeu(self.perso, "nouvel-an", "amis", "", "Bonjour")
        with open(self.perso, encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"fetes": [ oubli')

    def test_nouvelle_fete_sans_toucher_au_code(self):
        os.makedirs(os.path.dirname(self.perso))
        with open(self.perso, "w", encoding="utf-8") as f:
            json.dump({"fetes": [{"id": "anniversaire", "nom": "Anniversaire", "titres": ["Joyeux anniversaire !"],
                                  "voeux": [{"categorie": "amis", "ton": "drole", "texte": "Un an de plus !"},
                                            {"texte": 12}, "n'importe quoi"]}]}, f)
        col = core.Collection(VOEUX, self.perso)
        self.assertEqual([f["id"] for f in col.fetes], ["nouvel-an", "anniversaire"])
        self.assertEqual(len(col.chercher("anniversaire")), 1)

    def test_collection_anglaise(self):
        fr, en = core.Collection(VOEUX), core.Collection(VOEUX_EN, None, "en")
        self.assertEqual([c[0] for c in en.fetes[0]["categories"]], [c[0] for c in fr.fetes[0]["categories"]])
        self.assertEqual([t[0] for t in en.tons], [t[0] for t in fr.tons])
        cases = collections.Counter((v["categorie"], v["ton"]) for v in en.voeux)
        self.assertTrue(len(cases) == 15 and all(n >= 10 for n in cases.values()), cases)
        for v in en.voeux:
            self.assertNotIn("{", core.remplir(v["texte"], core.normalize({}), JOUR))
            self.assertNotRegex(v["texte"], "[éèàç«»]")

    def test_voeu_personnel_dans_sa_langue(self):
        core.ajouter_voeu(self.perso, "nouvel-an", "amis", "drole", "Salut !")
        core.ajouter_voeu(self.perso, "nouvel-an", "amis", "drole", "Hey there!", "en")
        for f, langue, attendu in ((VOEUX, "fr", "Salut !"), (VOEUX_EN, "en", "Hey there!")):
            miens = [v["texte"] for v in core.Collection(f, self.perso, langue).voeux if v["perso"]]
            self.assertEqual(miens, [attendu])

    def test_favoris(self):
        texte = core.Collection(VOEUX).voeux[7]["texte"]
        self.assertTrue(core.basculer_favori(self.perso, "nouvel-an", texte))
        col = core.Collection(VOEUX, self.perso)
        self.assertEqual([v["texte"] for v in col.chercher("nouvel-an", favoris=True)], [texte])
        self.assertEqual(len(col.voeux), 300)                    # un favori n'est pas un vœu de plus
        core.ajouter_voeu(self.perso, "nouvel-an", "amis", "", "À moi")
        core.basculer_favori(self.perso, "nouvel-an", "À moi")
        core.supprimer_voeu(self.perso, "nouvel-an", "À moi")
        self.assertEqual(core.Collection(VOEUX, self.perso).favoris, {("nouvel-an", texte)})
        self.assertFalse(core.basculer_favori(self.perso, "nouvel-an", texte))
        self.assertEqual(core.Collection(VOEUX, self.perso).favoris, set())

    def test_surprise_respecte_les_choix(self):
        col = core.Collection(VOEUX)
        p = core.normalize(dict(categorie="travail", ton="drole", adresse="vous"))
        permis = {v["texte"] for v in col.chercher("nouvel-an", "travail", "drole", "vous")}
        for i in range(40):
            q = core.surprise(p, col, random.Random(i))
            self.assertIn(q["message"], permis)
            self.assertNotEqual(q["scene"], p["scene"])
            self.assertNotIn("{prenom}", q["titre"])


class Dessin(unittest.TestCase):
    def test_texte_dans_sa_zone_et_dans_l_ordre(self):
        plus_long = max(core.Collection(VOEUX).voeux, key=lambda v: len(v["texte"]))["texte"]
        for f, _n, _r in core.FORMATS:
            for message in (MESSAGE, plus_long, "Oui."):
                p = core.normalize(dict(format=f, message=message, prenom="Marie", signature="Toute l'équipe"))
                W, H = core.taille_carte(p)
                page = core.mise_en_page(p, POLICES, W, H, JOUR)
                (x, y, l, h), _c = core.composition(W, H)
                self.assertFalse(page["trop_long"], (f, message))
                for role, _r2, mot, _pol, corps, mx, my, av in page["mots"]:
                    self.assertGreaterEqual(mx, x - 1, (f, mot))
                    self.assertLessEqual(mx + av, x + l + 1, (f, mot))
                    self.assertTrue(y - 1 <= my <= y + h + corps * 0.4, (f, role, mot))

    def test_message_demesure_signale(self):
        p = core.normalize(dict(message="mot " * 900))
        self.assertTrue(core.mise_en_page(p, POLICES, *core.taille_carte(p))["trop_long"])

    def test_toutes_les_histoires_a_tout_instant(self):
        for s in sc.SCENES:
            for f, _n, _r in core.FORMATS:
                p = core.normalize(dict(scene=s[0], format=f, message=MESSAGE))
                vues = {pixels(core.dessiner(p, POLICES, t, 160, 160, jour=JOUR)) for t in (0.0, 0.9, 2.1, 3.3, 5.99)}
                self.assertGreater(len(vues), 3, s[0])

    def test_tous_les_styles(self):
        for s in sc.SCENES:
            vus = set()
            for style, _nom in styles.STYLES:
                p = core.normalize(dict(scene=s[0], style=style))
                for t in (0.0, 2.05, s[6]):
                    d = pixels(core.dessiner(p, POLICES, t, 540, 540, texte=False, echelle=0.2, jour=JOUR))
                    self.assertEqual(d[3::4].count(255), 108 * 108, (s[0], style, t))
                vus.add(d)
            self.assertEqual(len(vus), len(styles.STYLES), s[0])         # chaque style change le dessin

    def test_style_ne_derange_pas_le_chemin(self):
        """Les styles tracent plusieurs fois une forme : fill_preserve doit la laisser intacte."""
        for style in styles.CLASSES:
            c = styles.contexte(cairo.ImageSurface(cairo.FORMAT_ARGB32, 100, 100), style, 1.0, 0.0,
                                styles.palette_style(sc.PALETTES[0][2], style))
            c.set_source_rgb(1, 0, 0)
            c.set_line_width(5)
            c.rectangle(20, 20, 50, 40)
            c.fill_preserve()
            for a, b in zip(c.path_extents(), (20, 20, 70, 60)):
                self.assertAlmostEqual(a, b, 1, style)
            self.assertEqual(c.get_source().get_rgba(), (1, 0, 0, 1), style)
            c.stroke()
            self.assertFalse(c.has_current_point(), style)

    def test_deux_verres_distincts(self):
        """Pendant le tchin, il reste du fond entre les deux mains."""
        p = core.normalize(dict(scene="toast", palette="nuit"))
        d = pixels(core.dessiner(p, POLICES, 2.2, 600, 600, texte=False))
        _z, (cx, sol, u, _W, _H) = core.composition(600, 600)
        y = int(sol - 45 * u)
        ligne = d[y * 2400:(y + 1) * 2400]
        fond = ligne[4 * int(cx):4 * int(cx) + 3]
        sombres = [x for x in range(int(cx - 6 * u), int(cx + 6 * u))
                   if all(abs(ligne[4 * x + i] - fond[i]) < 14 for i in range(3))]
        self.assertGreater(len(sombres), 5 * u)

    def test_groupes_decoches(self):
        v = photo()
        p = core.normalize(dict(scene="saut", visage="fichier", ajuster=True, visage_taille=200, visage_angle=40))
        a = pixels(core.dessiner(p, POLICES, 3.4, 200, 200, v, texte=False))
        b = pixels(core.dessiner(dict(p, ajuster=False), POLICES, 3.4, 200, 200, v, texte=False))
        c = pixels(core.dessiner(dict(p, visage_taille=100, visage_angle=0), POLICES, 3.4, 200, 200, v, texte=False))
        self.assertNotEqual(a, b)
        self.assertEqual(b, c)

    def test_reglages_d_une_version_precedente(self):
        self.assertFalse(core.normalize({"visage_taille": 100, "peau": core.DEFAULTS["peau"]})["ajuster"])
        p = core.normalize({"visage_taille": 106, "tenue": "#dd88dd"})      # version 1.1 : ces réglages agissaient
        self.assertTrue(p["ajuster"] and p["allure"])

    def test_meme_instant_meme_dessin(self):
        for s in sc.SCENES:
            p = core.normalize(dict(scene=s[0], message=MESSAGE))
            a, b = (pixels(core.dessiner(p, POLICES, 3.0, 120, 120, jour=JOUR)) for _ in (0, 1))
            self.assertEqual(a, b, s[0])

    def test_carte_opaque(self):
        for s in sc.SCENES:
            p = core.normalize(dict(scene=s[0]))
            alpha = pixels(core.dessiner(p, POLICES, 2.0, 100, 100))[3::4]
            self.assertEqual(alpha.count(255), len(alpha), s[0])

    def test_deroule(self):
        p = core.normalize(dict(message=MESSAGE, duree=6.0, delai=80))
        page = core.mise_en_page(p, POLICES, 540, 540)
        d = core.deroule(p, page)
        self.assertEqual(len(d), 75)
        self.assertTrue(all(0 <= t < sc.DUREE_ECRITE for t, _ms in d))
        self.assertGreaterEqual(d[-1][1], core.PAUSE_MIN * 1000)
        self.assertEqual(d[-1][1] % 10, 0)                      # le GIF compte en centièmes de seconde
        for s in sc.SCENES:                                     # tout le texte est là à la dernière image
            q = core.normalize(dict(scene=s[0], message=MESSAGE, signature="Miguel"))
            self.assertLess(max(core.calendrier(page, s[5])) + 0.45, sc.DUREE_ECRITE, s[0])
            self.assertEqual(len(core.deroule(dict(q, animee=False), page)), 1)

    def test_visage_pose_et_suivi(self):
        def rouge(p, t, v):
            s = core.dessiner(p, POLICES, t, 300, 300, v, texte=False)
            d = pixels(s)
            pts = [(i % 300, i // 300) for i in range(300 * 300)
                   if d[4 * i + 2] > 250 and d[4 * i + 1] < 4 and d[4 * i] < 4]
            return (sum(x for x, _y in pts) / len(pts), sum(y for _x, y in pts) / len(pts), len(pts)) if pts else None
        for s in sc.SCENES:
            p = core.normalize(dict(scene=s[0], visage="fichier"))
            v = core.preparer_visage(photo(), p)
            self.assertEqual(rouge(p, s[6], v) is not None, s[3], s[0])
        p = core.normalize(dict(scene="saut", visage="fichier"))
        a, b = rouge(p, 0.5, v), rouge(p, 3.4, v)
        self.assertGreater(b[0] - a[0], 60)                     # la tête a sauté avec le corps
        gros = rouge(dict(p, ajuster=True, visage_taille=200), 0.5, v)
        self.assertGreater(gros[2], a[2] * 2)

    def test_preparer_visage(self):
        p = core.normalize({})
        v = core.preparer_visage(photo(200, 300), p)
        self.assertLess(abs(v.get_width() - 120), 5)            # recadré au plus juste
        self.assertTrue(core.est_detouree(photo()))
        self.assertFalse(core.est_detouree(photo(fond=True)))
        ov = core.preparer_visage(photo(200, 300, True), dict(p, ovale=True, ovale_y=50))
        self.assertEqual(pixels(ov)[3], 0)                      # coin de l'ovale : transparent
        self.assertIsNone(core.preparer_visage(cairo.ImageSurface(cairo.FORMAT_ARGB32, 20, 20), p))


def quadrants(w=200, h=100):
    """Fausse photo d'arrière-plan : moitié gauche rouge, moitié droite verte, bande bleue en haut."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    for x, y, l, k, coul in ((0, 0, w / 2.0, h, (1, 0, 0)), (w / 2.0, 0, w / 2.0, h, (0, 1, 0)),
                             (0, 0, w, h / 10.0, (0, 0, 1))):
        c.set_source_rgb(*coul)
        c.rectangle(x, y, l, k)
        c.fill()
    s.flush()
    return s


def point(s, x, y):
    """(rouge, vert, bleu) du pixel situé à x, y (fractions de l'image)."""
    i = int(y * (s.get_height() - 1)) * s.get_stride() + int(x * (s.get_width() - 1)) * 4
    b, v, r = pixels(s)[i:i + 3]
    return r, v, b


class ArrierePlan(unittest.TestCase):
    def fond(self, W=100, H=100, **k):
        return core.preparer_fond(quadrants(), core.normalize(dict(fond="fichier", **k)), W, H)

    def test_cadrage(self):
        f = self.fond()                                          # photo 2:1 dans un carré : le milieu
        self.assertEqual((f.get_width(), f.get_height()), (100, 100))
        self.assertEqual((point(f, 0.2, 0.5), point(f, 0.8, 0.5)), ((255, 0, 0), (0, 255, 0)))
        self.assertEqual(point(self.fond(fond_x=0), 0.8, 0.5), (255, 0, 0))
        self.assertEqual(point(self.fond(fond_x=100), 0.2, 0.5), (0, 255, 0))
        self.assertEqual(point(self.fond(), 0.5, 0.02), (0, 0, 255))
        self.assertNotEqual(point(self.fond(fond_zoom=200, fond_y=100), 0.5, 0.02), (0, 0, 255))

    def test_couvre_toujours_la_carte(self):
        for W, H in ((90, 160), (160, 90), (148, 105), (100, 100)):
            for k in (dict(fond_x=0, fond_y=0), dict(fond_x=100, fond_y=100, fond_zoom=400), dict(fond_flou=100)):
                self.assertEqual(min(pixels(self.fond(W, H, **k))[3::4]), 255, (W, H, k))

    def test_curseurs_utiles(self):
        p = core.normalize({})
        _k, dx, dy = core.jeu_du_cadrage(quadrants(), p, 100, 100)
        self.assertTrue(dx > 1 and abs(dy) < 1e-6)

    def test_flou(self):
        net, flou = self.fond(), self.fond(fond_flou=100)
        self.assertEqual((flou.get_width(), flou.get_height()), (100, 100))
        ecart = lambda s: abs(point(s, 0.47, 0.5)[0] - point(s, 0.53, 0.5)[0])  # noqa: E731
        self.assertEqual(ecart(net), 255)
        self.assertLess(ecart(flou), 180)

    def test_dans_toutes_les_histoires_et_tous_les_styles(self):
        """La photo remplace le ciel partout ; le décor dessiné ne revient que si on le demande."""
        for i, s in enumerate(sc.SCENES):
            style = styles.STYLES[i % len(styles.STYLES)][0]
            r = dict(scene=s[0], style=style, fond="fichier", fond_voile=0, titre="", mention=False)
            nu, avec, sans = [core.dessiner(core.normalize(dict(r, fond_decor=d)), POLICES, s[6], 120, 120, fond=f)
                              for d, f in ((False, self.fond(120, 120)), (True, self.fond(120, 120)), (True, None))]
            self.assertEqual(point(nu, 0.02, 0.60), (255, 0, 0), s[0])
            self.assertNotEqual(pixels(nu), pixels(sans), s[0])
            self.assertNotEqual(pixels(nu), pixels(avec), s[0])

    def test_voile_plus_dense_sous_le_texte(self):
        for palette in ("nuit", "givre"):
            p = core.normalize(dict(scene="cadeau", palette=palette, titre="", fond="fichier", fond_voile=80))
            s = core.dessiner(p, POLICES, 0.0, 200, 200, fond=self.fond(200, 200), texte=False)
            haut, bas = point(s, 0.03, 0.25), point(s, 0.03, 0.75)
            ecart = lambda c: sum(abs(a - b) for a, b in zip(c, (255, 0, 0)))  # noqa: E731
            self.assertGreater(ecart(haut), ecart(bas) + 40, palette)
            self.assertGreater(ecart(bas), 20, palette)

    def test_carte_d_une_version_precedente(self):
        self.assertEqual(core.normalize({"scene": "chat"})["fond"], "dessin")
        self.assertEqual(core.normalize({"fond": "bizarre", "fond_zoom": 9999})["fond_zoom"], 400)


class Boucles(unittest.TestCase):
    PALETTE = bytes(range(12))
    GIF = b"GIF89a" + b"\x01\x00\x01\x00\x81\x00\x00" + PALETTE
    NETSCAPE = b"\x21\xff\x0bNETSCAPE2.0\x03\x01"
    SUITE = b"\x2c reste du fichier \x3b"

    def test_gif(self):
        for avant in (self.GIF + self.SUITE, self.GIF + self.NETSCAPE + b"\x00\x00\x00" + self.SUITE):
            for n, note in ((0, 0), (2, 1), (3, 2)):
                self.assertEqual(core.boucles_gif(avant, n),
                                 self.GIF + self.NETSCAPE + bytes([note, 0, 0]) + self.SUITE)
            self.assertEqual(core.boucles_gif(avant, 1), self.GIF + self.SUITE)

    def test_webp(self):
        def webp(n):
            return (b"RIFF\x00\x00\x00\x00WEBPVP8X\x0a\x00\x00\x00" + b"\x02" + bytes(9)
                    + b"ANIM\x06\x00\x00\x00\xff\xff\xff\xff" + bytes([n, 0]) + b"ANMF\x02\x00\x00\x00ab")
        for n in range(4):
            self.assertEqual(core.boucles_webp(webp(0), n), webp(n))
        self.assertEqual(core.boucles_webp(b"RIFF\x00\x00\x00\x00WEBPVP8 \x02\x00\x00\x00ab", 2)[-2:], b"ab")


class Anglais(unittest.TestCase):
    def test_rien_n_est_oublie(self):
        """Tout texte passé à _() et tous les choix des listes ont leur traduction, avec les mêmes trous."""
        import ast
        import re
        textes = {x for l in (core.FORMATS, core.COTES, core.COTES_FIXES, core.DELAIS, core.ADRESSES, core.VISAGES, core.FONDS,
                              core.ECRITURES, core.BOUCLES, core.FICHIERS_ANIMES, core.FICHIERS_FIXES,
                              styles.STYLES, sc.PALETTES) for x in [e[1] for e in l]}
        textes |= {x for s in sc.SCENES for x in s[1:3]}
        for f in ("cartes-de-voeux.py", "cartes_de_voeux_core.py"):
            with open(os.path.join(RACINE, f), encoding="utf-8") as h:
                arbre = ast.parse(h.read())
            for n in ast.walk(arbre):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_":
                    textes |= {c.value for c in ast.walk(n.args[0])
                               if isinstance(c, ast.Constant) and isinstance(c.value, str) and len(c.value) > 1}
        self.assertEqual(sorted(textes - set(i18n.EN)), [])
        for fr, en in i18n.EN.items():
            self.assertEqual(re.findall(r"%[a-z%]", fr.replace("(%)", "")), re.findall(r"%[a-z%]", en.replace("(%)", "")), fr)

    def test_langue_de_gimp(self):
        i18n.choisir("en")
        self.assertEqual(i18n.tr("Histoire"), "Story")
        i18n.choisir("fr")
        self.assertEqual(i18n.tr("Histoire"), "Histoire")


@unittest.skipIf(faux_gimp is None or not ECRAN, "il faut PyGObject, GTK 3 et un écran (xvfb-run)")
class Greffon(unittest.TestCase):
    def setUp(self):
        self.profil = tempfile.mkdtemp()
        i18n.choisir("fr")
        i18n.langue_du_systeme = lambda: "fr"
        self.g, self.Gimp = faux_gimp.charger("cartes-de-voeux.py", self.profil)
        self.docs = os.path.join(tempfile.mkdtemp(), "Cartes de vœux")
        self.g.dossier_perso = lambda: self.docs
        for l in (faux_gimp.EXPORTS, faux_gimp.IMAGES, faux_gimp.HORS_GROUPE, faux_gimp.MESSAGES):
            del l[:]
        faux_gimp.PROCS_PDB.clear()
        for n in ("file-gif-export", "file-webp-export", "file-jpeg-export", "file-png-export"):
            faux_gimp.PROCS_PDB[n] = faux_gimp.export_factice
        self.plugin = self.g.CartesDeVoeux()
        self.proc = self.plugin.do_create_procedure(self.g.PROC)
        self.fenetres = []
        self.demandes = []                       # le message d'accord, sans l'afficher
        self.accord = True
        self.g.Dialogue._demander_dossier = lambda d: self.demandes.append(1) or self.accord

    def tearDown(self):
        for d in self.fenetres:
            d._fermer()
        i18n.choisir("fr")
        core.contour_mot = core.contour_mot_cairo

    def reglages(self, **k):
        return core.normalize(dict(dict(message="Belle année à toi !", cote=360, duree=3.0, delai=120), **k))

    def dialogue(self, params=None, **k):
        params = params or {"message": MESSAGE}
        d = self.g.Dialogue(params, self.g.charger_voeux(params.get("langue", "fr")), **k)
        self.fenetres.append(d)
        return d

    # --------------------------------------------------- hors fenêtre
    def test_enregistrement_de_la_procedure(self):
        self.assertEqual(self.proc.menu_paths, ["<Image>/File/Create"])
        self.assertEqual(self.proc.sensitivity, self.Gimp.ProcedureSensitivityMask.ALWAYS)
        self.assertIn(self.g.VERSION, self.proc.documentation[1])
        self.assertEqual({self.g.VERSION, core.VERSION, sc.VERSION, styles.VERSION, i18n.VERSION}, {self.g.VERSION})

    def test_versions_melangees_refusees(self):
        self.g.VERSION = "0.9"
        st, err = self.plugin.run(self.proc, self.Gimp.RunMode.INTERACTIVE, None, [], faux_gimp.FauxConfig(), None)
        self.assertEqual(st, self.Gimp.PDBStatusType.EXECUTION_ERROR)
        self.assertIn("recopiez", str(err))

    def test_gif_animé(self):
        p = self.reglages()
        chemin = os.path.join(self.docs, "a.gif")
        etapes = []
        self.g.enregistrer(p, None, chemin, lambda i, n, s: etapes.append(i))
        cfg, noms = faux_gimp.EXPORTS[0]
        self.assertTrue(cfg.values["as-animation"] and cfg.values["loop"])
        self.assertEqual(len(noms), 25)
        self.assertEqual(len(etapes), 25)
        self.assertRegex(noms[-1], r"^Carte 01 \(120ms\) \(replace\)$")     # le bas de la pile passe en premier
        self.assertRegex(noms[0], r"^Carte 25 \(\d{4,5}ms\) \(replace\)$")
        self.assertEqual(os.listdir(self.docs), ["a.gif"])                  # pas de fichier de travail oublié
        self.assertTrue(all(im.deleted for im in faux_gimp.IMAGES))

    def test_jpeg_fixe_et_impression(self):
        p = self.reglages(animee=False, cote_fixe=1240, format="carte")
        self.g.enregistrer(p, None, os.path.join(self.docs, "a.jpg"))
        cfg, noms = faux_gimp.EXPORTS[0]
        self.assertEqual(len(noms), 1)
        self.assertEqual(cfg.values["image"].resolution, (300.0, 300.0))

    def test_export_rate_garde_l_ancien_fichier(self):
        chemin = os.path.join(self.docs, "a.gif")
        os.makedirs(self.docs)
        with open(chemin, "w") as f:
            f.write("ancienne carte")
        faux_gimp.PROCS_PDB["file-gif-export"] = lambda cfg: faux_gimp.Retour(
            [self.Gimp.PDBStatusType.EXECUTION_ERROR])
        with self.assertRaises(RuntimeError):
            self.g.enregistrer(self.reglages(), None, chemin)
        with open(chemin) as f:
            self.assertEqual(f.read(), "ancienne carte")
        self.assertEqual(os.listdir(self.docs), ["a.gif"])
        self.assertTrue(all(im.deleted for im in faux_gimp.IMAGES))

    def test_annuler_ne_laisse_rien(self):
        def pas(i, n, s):
            if i == 3:
                raise self.g.Annule()
        with self.assertRaises(self.g.Annule):
            self.g.enregistrer(self.reglages(), None, os.path.join(self.docs, "a.gif"), pas)
        self.assertEqual(os.listdir(self.docs), [])
        self.assertTrue(all(im.deleted for im in faux_gimp.IMAGES))

    def test_reglages_et_visage_gardes_dans_l_image(self):
        p = self.reglages(visage="fichier", prenom="Zoé", _prive=1)
        im = self.g.nouvelle_image(p, None)
        self.g.write_params(im, p, photo())
        self.assertTrue(all(b < 128 for b in im.parasites[self.g.PARASITE].get_data()))
        q, v = self.g.read_params(im)
        self.assertEqual(q, self.g.public(p))
        self.assertEqual((v.get_width(), v.get_height()), (60, 80))
        self.assertEqual(self.g.read_params(faux_gimp.FauxImage(5, 5)), (None, None))

    def test_arriere_plan_garde_dans_l_image(self):
        p = self.reglages(fond="fichier")
        for photo_, ext in ((quadrants(), b"\xff\xd8"), (photo(), b"\x89P")):       # JPEG, PNG si transparente
            im = self.g.nouvelle_image(p, None, fond=photo_)
            self.g.write_fond(im, p, photo_)
            data = im.parasites[self.g.PARASITE_FOND].get_data()
            self.assertEqual(__import__("base64").b64decode(bytes(data))[:2], ext)
            relu = self.g.read_fond(im)
            self.assertEqual((relu.get_width(), relu.get_height()), (photo_.get_width(), photo_.get_height()))
        self.assertIsNone(self.g.read_fond(faux_gimp.FauxImage(5, 5)))

    def test_calques_ouverts(self):
        a, b = faux_gimp.FauxImage(20, 10), faux_gimp.FauxImage(8, 8)
        for im, noms in ((a, ("Ciel", "Tête")), (b, ("Mer",))):
            for n in noms:
                im.insert_layer(faux_gimp.FauxLayer(im, n, im.w, im.h), None, 0)
        carte = self.g.nouvelle_image(self.reglages(), None)
        self.g.write_params(carte, self.reglages(), None)
        choix = self.g.calques_ouverts(b)
        self.assertTrue(choix[0][0].endswith("Mer"))                     # l'image de départ d'abord
        self.assertEqual([c[0].split(" ▸ ")[-1] for c in choix], ["Mer", "toute l'image", "Tête", "Ciel"])
        for _nom, lire, _calque in choix:
            self.assertGreater(lire().get_width(), 7)
        self.assertEqual([im for im in faux_gimp.IMAGES if not im.deleted], [a, b, carte])    # la copie est refermée
        carte.delete()
        a.delete()
        self.assertEqual([c[0] for c in self.g.calques_ouverts(b)], ["Mer"])

    def test_onglet_arriere_plan(self):
        lus = []
        d = self.dialogue(calques=[("Ciel", lambda: lus.append("Ciel") or quadrants(), None),
                                   ("Mer", lambda: lus.append("Mer") or quadrants(100, 300), None)], calque_choisi=1)
        vu = lambda *ks: [self.visible(d, k) for k in ks]  # noqa: E731
        tout = ("_calque", "fond_fichier", "fond_zoom", "fond_voile", "fond_flou", "fond_decor")
        self.assertEqual(vu(*tout), [False] * 6)
        self.assertEqual(lus, [])                                        # rien n'est lu sans nécessité
        d.radios_fond["calque"].set_active(True)
        d._refresh()
        self.assertEqual((vu(*tout), lus), ([True, False] + [True] * 4, ["Mer"]))
        self.assertEqual(vu("fond_x", "fond_y"), [False, True])          # photo haute : seul « haut ou bas » agit
        d.choix_calque.set_active_id("0")
        d._refresh()
        self.assertEqual(vu("fond_x", "fond_y"), [True, False])
        f = d._preparer_fond(0.5)
        self.assertIs(d._preparer_fond(0.5), f)                          # recalculée seulement si besoin
        d.widgets["fond_flou"][1].set_value(40)
        self.assertIsNot(d._preparer_fond(0.5), f)
        self.assertEqual(lus, ["Mer", "Ciel"])
        self.assertTrue(d.notes["fond_gif"].get_visible())
        d.widgets["fichier_anime"][1].set_active_id("webp")
        self.assertFalse(d.notes["fond_gif"].get_visible())
        d._on_reset(None)
        self.assertEqual((d.p["fond"], d.p["fond_flou"]), ("calque", 0))
        d.radios_fond["fichier"].set_active(True)
        d._refresh()
        self.assertIn("Arrière-plan", d.status.get_text())
        self.assertFalse(self.dialogue().radios_fond["calque"].get_sensitive())

    def test_carte_rouverte_avec_sa_photo(self):
        d = self.dialogue(dict(message=MESSAGE, fond="calque"), carte="x", fond=quadrants(),
                          calques=[("Autre", lambda: photo(), None)])
        self.assertEqual(d.choix_calque.get_active_text(), "Photo gardée dans la carte")
        self.assertEqual(d.fond_brut().get_width(), 200)
        d = self.dialogue(dict(message=MESSAGE, fond="fichier", fond_fichier="/absent.png"), carte="x", fond=quadrants())
        self.assertEqual(d.fond_brut().get_width(), 200)
        d = self.dialogue(dict(message=MESSAGE, fond="calque"))           # calque disparu : retour au dessin
        self.assertEqual(d.p["fond"], "dessin")

    def test_mise_a_jour_garde_les_calques_ajoutes(self):
        im = self.g.nouvelle_image(self.reglages(), None)
        ajout = faux_gimp.FauxLayer(im, "Mon dessin", 10, 10)
        im.insert_layer(ajout, None, 0)
        im.undo_enable()
        im.undo_group_start()
        self.g.mettre_a_jour(im, self.reglages(duree=4.2, scene="feux"), None)
        im.undo_group_end()
        self.assertIs(im.layers[0], ajout)
        self.assertEqual(len(im.layers), 1 + 35)
        self.assertEqual(faux_gimp.HORS_GROUPE, [])

    def test_mise_a_jour_annulee(self):
        im = self.g.nouvelle_image(self.reglages(), None)
        avant = list(im.layers)

        def pas(i, n, s):
            if i == 4:
                raise self.g.Annule()
        with self.assertRaises(self.g.Annule):
            self.g.mettre_a_jour(im, self.reglages(scene="feux"), None, pas)
        self.assertEqual(im.layers, avant)

    def test_carte_fixe_mise_a_jour_sur_place(self):
        p = self.reglages(animee=False, cote_fixe=720)
        im = self.g.nouvelle_image(p, None)
        avant = list(im.layers)
        self.assertEqual([l.name for l in avant], [self.g.CALQUE_TEXTE, self.g.CALQUE_DECOR])
        contenu = avant[1].buffer.bgra()
        self.g.mettre_a_jour(im, dict(p, scene="feux"), None)
        self.assertEqual(im.layers, avant)
        self.assertNotEqual(im.layers[1].buffer.bgra(), contenu)

    def test_appel_en_script(self):
        def lancer(**k):
            cfg = faux_gimp.FauxConfig(settings=json.dumps(k.pop("settings", {})), **k)
            return self.plugin.run(self.proc, self.Gimp.RunMode.NONINTERACTIVE, None, [], cfg, None)
        S = self.Gimp.PDBStatusType
        sortie = os.path.join(self.docs, "x.jpeg")
        self.assertEqual(lancer(output=sortie, settings=dict(scene="toast"))[0], S.SUCCESS)
        self.assertTrue(os.path.exists(sortie))
        self.assertEqual(lancer(output="x.bmp")[0], S.EXECUTION_ERROR)
        self.assertEqual(lancer(output=sortie, settings=[1])[0], S.EXECUTION_ERROR)
        st, err = lancer(output=sortie, settings=dict(visage="fichier", visage_fichier="/absent.png"))
        self.assertIn("introuvable", str(err))
        fond = os.path.join(self.profil, "fond.png")
        quadrants().write_to_png(fond)
        self.assertEqual(lancer(output=sortie, settings=dict(fond="fichier", fond_fichier=fond))[0], S.SUCCESS)
        st, err = lancer(output=sortie, settings=dict(fond="fichier", fond_fichier="/loin/plage.png"))
        self.assertIn("plage.png", str(err))
        self.assertTrue(os.path.exists(os.path.join(self.profil, self.g.LOG_FILE)))

    # -------------------------------------------------------- fenêtre
    def test_chaque_reglage_a_son_widget(self):
        d = self.dialogue()
        self.assertEqual(set(core.DEFAULTS) - set(d.widgets), set())

    def test_version_en_bas_a_gauche(self):
        d = self.dialogue()
        self.assertIn("version " + self.g.VERSION, d.l_version.get_text())
        self.assertIn(self.g.VERSION, d.dlg.get_title())
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        x, y = d.l_version.translate_coordinates(d.dlg, 0, 0)
        larg, haute = d.dlg.get_size()
        self.assertLess(x, larg * 0.1)
        self.assertGreater(y, haute * 0.85)
        self.assertLessEqual(larg, 1240)                        # tient sur un petit écran

    def test_mention_cliquable_quand_le_lien_est_connu(self):
        avant = core.LIEN
        try:
            core.LIEN = ""
            d = self.dialogue()
            self.assertIn("Greffon GIMP par Miguel", d.l_version.get_text())
            self.assertNotIn("href", d.l_version.get_label())
            core.LIEN = "https://youtu.be/dQ-4w9_gXcQ"
            d = self.dialogue()
            self.assertIn('href="https://youtu.be/dQ-4w9_gXcQ"', d.l_version.get_label())
            ouverts = []
            self.g.ouvrir_lien = lambda a, _f=None: ouverts.append(a)
            d.l_version.emit("activate-link", core.LIEN)
            self.assertEqual(ouverts, [core.LIEN])
            d._on_copier(None)
            presse = Gtk.Clipboard.get(self.g.Gdk.SELECTION_CLIPBOARD)
            self.assertIn(core.LIEN, presse.wait_for_text())
        finally:
            core.LIEN = avant

    def test_filtres_puis_choix_d_un_voeu(self):
        d = self.dialogue()
        self.assertEqual(len(d.voeux_montres), 300)
        d.widgets["categorie"][1]["amis"].set_active(True)
        d.widgets["ton"][1]["drole"].set_active(True)
        self.assertEqual(len(d.voeux_montres), 20)
        d.liste.get_selection().select_path(Gtk.TreePath.new_from_indices([2]))
        self.assertEqual(d.p["message"], d.voeux_montres[2]["texte"])

    def test_ajouter_puis_retirer_un_voeu(self):
        d = self.dialogue()
        d.widgets["categorie"][1]["famille"].set_active(True)
        d._on_ajouter(None)
        self.assertIn("déjà", d.status.get_text())
        an = core.annee_des_voeux()
        d.widgets["message"][1].get_buffer().set_text("Vive %d chez nous !" % an)
        d._on_ajouter(None)
        with open(self.g.chemin_perso(), encoding="utf-8") as f:
            self.assertIn("Vive {annee} chez nous !", f.read())   # juste aussi l'an prochain
        self.assertTrue(d.voeux_montres[0]["perso"])
        self.assertTrue(d.retirer_btn.get_sensitive())
        d._on_retirer(None)
        self.assertEqual(len(d.voeux_montres), 60)

    def test_dossier_jamais_cree_sans_prevenir(self):
        ouverts = []
        self.g.ouvrir_dossier = ouverts.append
        d = self.dialogue()
        self.assertFalse(os.path.exists(self.docs))              # ouvrir la fenêtre ne crée rien
        self.accord = False
        d._basculer_favori(0)
        d.widgets["message"][1].get_buffer().set_text("Un vœu à moi")
        d._on_ajouter(None)
        d._on_dossier(None)
        self.assertEqual((len(self.demandes), ouverts), (3, []))
        self.assertFalse(os.path.exists(self.docs))
        self.assertEqual(d.modele_voeux[0][0], "♡")
        self.accord = True
        d._on_dossier(None)
        self.assertEqual((len(self.demandes), ouverts), (4, [self.docs]))
        self.assertIn(self.docs, d.status.get_text())            # et la ligne d'état dit où
        self.assertEqual(os.listdir(self.docs), [])
        d._basculer_favori(0)
        d._on_dossier(None)
        self.assertEqual(len(self.demandes), 4)                  # une fois créé, plus de question

    def test_surprise_et_reinitialiser(self):
        d = self.dialogue()
        d.widgets["ton"][1]["poetique"].set_active(True)
        d._on_surprise(None)
        self.assertIn(d.p["message"], [v["texte"] for v in d.collection.chercher("nouvel-an", ton="poetique")])
        self.assertEqual(sc.SCENES[d.galerie.get_selected_children()[0].get_index()][0], d.p["scene"])
        message = d.p["message"]
        d.widgets["duree"][1].set_value(9)
        d._on_reset(None)
        self.assertEqual((d.p["duree"], d.p["message"]), (core.DEFAULTS["duree"], message))

    def visible(self, d, k):
        return d.rows[k][-1].get_visible()

    def test_seulement_les_reglages_utiles(self):
        d = self.dialogue()
        vu = lambda *ks: [self.visible(d, k) for k in ks]  # noqa: E731
        self.assertEqual(vu("cote", "duree", "boucles", "cote_fixe", "fichier_fixe"), [True] * 3 + [False] * 2)
        self.assertEqual(vu("delai", "annee_auto", "police_titre"), [False] * 3)
        d.widgets["boucles"][1].set_active_id("2")
        self.assertEqual(d.p["boucles"], 2)
        self.assertIn("Deux fois", d._resume())
        d.plus_btn.clicked()
        self.assertEqual(vu("delai", "annee_auto", "annee"), [True, True, False])
        d.widgets["animee"][1][False].set_active(True)
        self.assertEqual(vu("cote", "duree", "boucles", "delai", "cote_fixe", "fichier_fixe"), [False] * 4 + [True] * 2)
        self.assertFalse(d.titres["animee"].get_visible())
        self.assertTrue(d.titres["fixe"].get_visible())

    def test_personnage_se_devoile(self):
        d = self.dialogue({"message": MESSAGE, "ovale": True, "ajuster": True}, calque=lambda: photo(fond=True),
                          nom_calque="Tête")
        vu = lambda *ks: [self.visible(d, k) for k in ks]  # noqa: E731
        # personnage dessiné : les deux groupes de la photo sont décochés, grisés, fermés
        for k in ("ovale", "ajuster"):
            self.assertFalse(d.widgets[k][1].get_active() or d.widgets[k][1].get_sensitive(), k)
        self.assertEqual(vu("ovale_x", "visage_taille", "visage_fichier", "peau"), [False] * 4)
        self.assertFalse(d.vue_ovale.get_visible())
        d.widgets["allure"][1].set_active(True)
        self.assertEqual(vu("chapeau", "peau", "cheveux", "tenue"), [True] * 4)
        # une photo : l'ovale s'ouvre avec son aperçu, et « ajuster » revient comme il était
        d.radios["calque"].set_active(True)
        self.assertTrue(d.widgets["ovale"][1].get_active() and d.vue_ovale.get_visible())
        self.assertEqual(vu("ovale_x", "visage_taille", "cheveux"), [True, True, False])
        d.widgets["ovale"][1].set_active(False)
        self.assertEqual(vu("ovale_x"), [False])
        self.assertFalse(d.vue_ovale.get_visible())
        d.radios["dessin"].set_active(True)
        self.assertTrue(d.p["ajuster"])

    def test_reglages_en_retrait_sous_leur_titre(self):
        d = self.dialogue()
        for k in ("format", "cote", "visage_taille", "ecriture", "ovale_x"):
            self.assertEqual(d.rows[k][0].get_margin_start(), d.RETRAIT, k)
        self.assertEqual(d.titres["animee"].get_margin_start(), 0)

    def test_favori_au_clic_puis_filtre(self):
        d = self.dialogue()
        d._basculer_favori(3)
        texte = d.voeux_montres[3]["texte"]
        self.assertEqual(d.modele_voeux[3][0], "♥")
        self.assertIn("(1)", d.favoris_btn.get_label())
        d.favoris_btn.set_active(True)
        self.assertEqual([v["texte"] for v in d.voeux_montres], [texte])
        self.assertIn(("nouvel-an", texte), self.g.charger_voeux("fr").favoris)      # retrouvé la prochaine fois
        d._basculer_favori(0)
        self.assertEqual(d.voeux_montres, [])
        self.assertIn("cœur", d.compteur.get_text())

    def test_les_coeurs_restent_visibles(self):
        d = self.dialogue()
        d.onglets.set_current_page(2)

        def attendre(n=30):
            for _i in range(n):
                while Gtk.events_pending():
                    Gtk.main_iteration_do(False)
        for i in (0, 40, 120, 299, 3):
            d.liste.set_cursor(Gtk.TreePath.new_from_indices([i]), d.liste.get_column(1), False)
            attendre()
            self.assertEqual(d.cadre_liste.get_hadjustment().get_value(), 0, i)
        self.assertLessEqual(d.liste.get_preferred_width()[1], d.cadre_liste.get_allocated_width())

    def test_changer_de_langue(self):
        d = self.dialogue({"message": core.Collection(VOEUX).voeux[65]["texte"], "prenom": "Zoé"})
        d.widgets["langue"][1].set_active_id("en")
        self.assertEqual(d.p["titre"], "Happy New Year {annee}!")
        self.assertIn(d.p["message"], [v["texte"] for v in d.collection.voeux])
        self.assertEqual(len(d.voeux_montres), 150)
        self.assertFalse(self.visible(d, "adresse"))
        d.widgets["message"][1].get_buffer().set_text("My own words")
        d.widgets["langue"][1].set_active_id("fr")
        self.assertEqual((d.p["message"], d.p["prenom"]), ("My own words", "Zoé"))   # le texte écrit reste

    def test_fenetre_en_anglais(self):
        i18n.choisir("en")
        d = self.dialogue({"message": "Hi", "langue": "en"})
        self.assertIn("GIMP plug-in by Miguel", d.l_version.get_text())
        self.assertEqual(d.onglets.get_tab_label_text(d.onglets.get_nth_page(0)), "Story")
        self.assertIn("frames", d._resume())
        self.assertIn(".", self.g.poids(VOEUX) + ".")

    def test_visage_depuis_un_calque(self):
        d = self.dialogue(calque=lambda: photo(fond=True), nom_calque="Tête de Marie")
        self.assertIn("Tête de Marie", d.radios["calque"].get_label())
        d.radios["calque"].set_active(True)
        self.assertTrue(d.p["ovale"])                            # photo avec fond : ovale proposé
        d._refresh()
        self.assertIsNotNone(d.visage)
        self.assertFalse(self.dialogue().radios["calque"].get_sensitive())

    def test_erreur_affichee_sans_faire_tomber_la_fenetre(self):
        d = self.dialogue()
        d.p.update(visage="fichier", visage_fichier="/absent.png")
        d._refresh()
        self.assertIn("introuvable", d.status.get_text())
        d.p["visage"] = "dessin"
        d._refresh()
        self.assertNotIn("⚠", d.status.get_text())

    def test_plusieurs_fetes(self):
        os.makedirs(self.docs)
        with open(self.g.chemin_perso(), "w", encoding="utf-8") as f:
            json.dump({"fetes": [{"id": "noel", "nom": "Noël", "titres": ["Joyeux Noël !"],
                                  "categories": [{"id": "amis", "nom": "Amis"}],
                                  "voeux": [{"categorie": "amis", "ton": "drole", "texte": "Ho ho ho !"}]}]}, f)
        d = self.dialogue()
        d.widgets["fete"][1].set_active_id("noel")
        self.assertEqual([v["texte"] for v in d.voeux_montres], ["Ho ho ho !"])


if __name__ == "__main__":
    unittest.main()
