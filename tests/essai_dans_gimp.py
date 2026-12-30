# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
"""
Essai dans un vrai GIMP 3 (sans fenêtre). Le greffon doit être installé dans plug-ins.

    gimp-console-3.2 -i --batch-interpreter=python-fu-eval --quit \\
        -b 'exec(open("tests/essai_dans_gimp.py").read())'

Crée des cartes, les relit et les met à jour, puis écrit un compte rendu ligne par ligne.
"""
import glob
import importlib.util
import json
import os
import sys
import tempfile
import time

from gi.repository import Gimp

sys.dont_write_bytecode = True
_main, Gimp.main = Gimp.main, lambda *a: None              # charger le greffon sans le lancer
_chemin = os.path.join(Gimp.directory(), "plug-ins", "cartes-de-voeux", "cartes-de-voeux.py")
_spec = importlib.util.spec_from_file_location("greffon", _chemin)
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)
Gimp.main = _main
core = g.core
OK = []


def dire(quoi, bon):
    OK.append(bool(bon))
    print("%s  %s" % ("OK   " if bon else "ECHEC", quoi), flush=True)


print("GIMP %s, greffon %s" % (Gimp.version(), g.VERSION), flush=True)
Gimp.fonts_refresh()
base = dict(message="Belle année {annee} à toi !", signature="Miguel", cote=360, duree=3.0, delai=120)
seg, large = g.contour_mot_gimp("année", g.polices_de(core.normalize({}))["texte"])
dire("contour d'un mot par GIMP", len(seg) > 20 and large > 50)

for langue in ("fr", "en"):
    q = core.normalize(dict(titre="", cote=360, langue=langue))
    x0, _y0, x1, _y1 = core._bornes_visibles(core.dessiner(q, g.polices_de(q), 0.0, 360, 360, decor=False))
    dire("mention « %s » entière et centrée : de %d à %d sur 360" % (core.MENTIONS[langue], x0, x1),
         x0 > 0 and x1 < 360 and abs(x0 + x1 - 360) < 6)

# carte fixe : deux calques, puis mise à jour sur place
p = core.normalize(dict(base, animee=False, cote_fixe=720, visage="fichier", prenom="Zoé"))
s = core.dessiner(p, g.polices_de(p), 1.0, 90, 90)
im = g.nouvelle_image(p, s)
noms = [l.get_name() for l in im.get_layers()]
dire("carte fixe : calques %s" % noms, noms == [g.CALQUE_TEXTE, g.CALQUE_DECOR])
g.write_params(im, p, s)
q, v = g.read_params(im)
dire("réglages relus à l'identique", q == g.public(p))
dire("visage relu", v is not None and v.get_width() == 90)
im.undo_enable()
texte = im.get_layers()[0]
masque = texte.create_mask(Gimp.AddMaskType.WHITE)
texte.add_mask(masque)
texte.set_opacity(80.0)
avant = bytes(g.read_surface(im.get_layers()[1]).get_data())
im.undo_group_start()
g.mettre_a_jour(im, dict(p, scene="feux", visage="dessin"), None)
im.undo_group_end()
l = im.get_layers()
dire("mise à jour sur place : même calque, masque et opacité gardés",
     l[0].get_id() == texte.get_id() and l[0].get_mask() is not None and abs(l[0].get_opacity() - 80) < 1)
dire("mise à jour sur place : décor changé", bytes(g.read_surface(l[1]).get_data()) != avant)
im.delete()

# carte animée : mise à jour, autre format, calque de l'utilisateur gardé
p = core.normalize(base)
im = g.nouvelle_image(p, None)
dire("carte animée : 25 images", len(im.get_layers()) == 25)
im.undo_enable()
aj = Gimp.Layer.new(im, "Mon dessin", 20, 20, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
im.insert_layer(aj, None, 0)
im.undo_group_start()
g.mettre_a_jour(im, dict(p, format="vertical", scene="danse"), None)
im.undo_group_end()
l = im.get_layers()
dire("format changé : %d x %d" % (im.get_width(), im.get_height()), (im.get_width(), im.get_height()) == (360, 640))
dire("calque ajouté gardé en haut", l[0].get_name() == "Mon dessin" and len(l) == 26)
im.delete()

# arrière-plan : lu dans un calque, gardé dans la carte, relu, mis à jour
ph = core.cairo.ImageSurface(core.cairo.FORMAT_ARGB32, 900, 600)
c = core.cairo.Context(ph)
degrade = core.cairo.LinearGradient(0, 0, 900, 600)
degrade.add_color_stop_rgb(0, 0.95, 0.35, 0.15)
degrade.add_color_stop_rgb(1, 0.05, 0.45, 0.55)
c.set_source(degrade)
c.paint()
source = Gimp.Image.new(900, 600, Gimp.ImageBaseType.RGB)
g.write_layer(source, ph, "Plage", 0, False)
g.write_layer(source, core.reduire(ph, 90), "Vignette", 0, True)
choix = g.calques_ouverts(source)
dire("calques proposés : %s" % [x[0] for x in choix], [x[0].split(" ▸ ")[-1] for x in choix[1:3]] == ["Vignette", "Plage"])
lu = choix[2][1]()
dire("calque lu : %d x %d" % (lu.get_width(), lu.get_height()), (lu.get_width(), lu.get_height()) == (900, 600))
entiere = choix[0][1]()
dire("image entière lue, original intact", entiere.get_width() == 900 and len(source.get_layers()) == 2)
source.delete()
for animee in (True, False):
    p = core.normalize(dict(base, animee=animee, fond="calque", fond_flou=20, cote_fixe=720))
    nu = g.nouvelle_image(dict(p, fond="dessin"), None)
    im = g.nouvelle_image(p, None, fond=lu)
    g.write_params(im, p, None)
    g.write_fond(im, p, lu)
    bas = bytes(g.read_surface(im.get_layers()[-1]).get_data())
    dire("carte %s avec photo" % ("animée" if animee else "fixe"), bas != bytes(g.read_surface(nu.get_layers()[-1]).get_data()))
    relu = g.read_fond(im)
    dire("photo relue dans la carte (%d ko)" % (len(g._read(im, g.PARASITE_FOND)) / 1000),
         relu is not None and relu.get_width() == 900)
    brut = g.base64.b64decode(g._read(im, g.PARASITE_FOND))
    dire("photo gardée en JPEG, couleurs justes", brut[:2] == b"\xff\xd8" and
         max(abs(x - y) for x, y in zip(bytes(relu.get_data())[:3], bytes(lu.get_data())[:3])) < 12)
    dire("la carte n'est pas proposée comme arrière-plan", g.calques_ouverts(im)[:1] == [] or
         not any(x[0].split(" ▸ ")[-1].startswith(g.PREFIXE) for x in g.calques_ouverts(im) if x[2] in im.get_layers()))
    im.undo_enable()
    im.undo_group_start()
    g.mettre_a_jour(im, dict(p, scene="chat"), None, fond=relu)
    im.undo_group_end()
    dire("mise à jour avec la photo relue", bytes(g.read_surface(im.get_layers()[-1]).get_data()) != bas)
    im.delete()
    nu.delete()

# toutes les histoires, enregistrées en GIF ; une carte par format en JPEG
d = tempfile.mkdtemp()
for x in g.scenes.SCENES:
    f = os.path.join(d, x[0] + ".gif")
    g.enregistrer(core.normalize(dict(base, scene=x[0])), None, f)
    dire("GIF « %s » : %s" % (x[1], g.poids(f)), open(f, "rb").read(6) == b"GIF89a")
for cle, nom in g.styles.STYLES:
    f = os.path.join(d, "style-" + cle + ".jpg")
    debut = time.time()
    g.enregistrer(core.normalize(dict(base, animee=False, scene="toast", style=cle)), None, f)
    dire("style « %s » : %s en %.1f s" % (nom, g.poids(f), time.time() - debut), os.path.getsize(f) > 5000)
for n in (0, 1, 2, 3):
    for ext in ("gif", "webp"):
        f = os.path.join(d, "boucles%d.%s" % (n, ext))
        g.enregistrer(core.normalize(dict(base, fichier_anime=ext, boucles=n)), None, f)
        data = open(f, "rb").read()
        if ext == "gif":
            i = data.find(b"NETSCAPE2.0")
            lu = 1 if i < 0 else 0 if data[i + 13] == 0 else data[i + 13] + 1
        else:
            lu = data[data.find(b"ANIM") + 12]
        relu = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, g.Gio.File.new_for_path(f))
        images = len(relu.get_layers())
        relu.delete()
        dire("%s, boucles demandées %d : notées %d, %d images relues" % (ext, n, lu, images), lu == n and images == 25)
for x in core.FORMATS:
    f = os.path.join(d, x[0] + ".jpg")
    g.enregistrer(core.normalize(dict(base, animee=False, format=x[0])), None, f)
    dire("JPEG « %s » : %s" % (x[0], g.poids(f)), open(f, "rb").read(3) == b"\xff\xd8\xff")
relu = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, g.Gio.File.new_for_path(os.path.join(d, "saut.gif")))
dire("GIF rouvert par GIMP : 25 images", len(relu.get_layers()) == 25)
relu.delete()
dire("aucun fichier de travail oublié", not glob.glob(os.path.join(d, "*en-cours*")))
print("%d contrôles, %d échecs" % (len(OK), OK.count(False)), flush=True)
