#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""
Cartes de vœux — greffon GIMP 3
Petites histoires animées ou fixes pour souhaiter la bonne année, avec des centaines de vœux
classés, le visage d'un proche si on le souhaite, et l'enregistrement direct en GIF ou en JPEG.

Installation : copier tout le dossier « cartes-de-voeux » dans le dossier plug-ins de GIMP 3.
Menu : Fichier ▸ Créer ▸ Cartes de vœux…
"""
import base64
import datetime
import io
import json
import os
import subprocess
import sys
import time
import traceback
import webbrowser

import gi
gi.require_version("Gimp", "3.0")
gi.require_version("GimpUi", "3.0")
gi.require_version("Gegl", "0.4")
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gimp, GimpUi, Gegl, Gio, GLib, GObject, Gtk, Gdk, GdkPixbuf  # noqa: E402

DOSSIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DOSSIER)
import cairo  # noqa: E402  (active aussi le lien pycairo <-> GTK pour le dessin)
import cartes_de_voeux_core as core  # noqa: E402
import cartes_de_voeux_scenes as scenes  # noqa: E402
import cartes_de_voeux_styles as styles  # noqa: E402
import cartes_de_voeux_i18n as i18n  # noqa: E402
from cartes_de_voeux_i18n import tr as _  # noqa: E402

VERSION = "1.4"                                 # montrée à l'utilisateur ; la même dans tous les fichiers .py
PROC = "plug-in-cartes-de-voeux"                # nom de la procédure : stable, jamais renommé
PARASITE = "cartes-de-voeux-params"             # réglages gardés dans l'image
PARASITE_VISAGE = "cartes-de-voeux-visage"      # photo du visage, gardée dans l'image
PARASITE_FOND = "cartes-de-voeux-fond"          # photo d'arrière-plan, gardée dans l'image
LAST_FILE = "cartes-de-voeux-last.json"         # derniers réglages, dans le profil GIMP
LOG_FILE = "cartes-de-voeux-erreurs.log"        # détail des erreurs, dans le profil GIMP
NOM = "Cartes de vœux"
AUTEUR = "Greffon GIMP par Miguel"              # sous le numéro de version, dans la fenêtre seulement
VOEUX_FOURNIS = {"fr": os.path.join(DOSSIER, "voeux.json"), "en": os.path.join(DOSSIER, "voeux-en.json")}
DOSSIER_PERSO = "Cartes de vœux"                # dans Documents : hors de GIMP, jamais écrasé
FICHIER_PERSO = "mes-voeux.json"
PREFIXE = "Carte "                              # début du nom des calques créés
CALQUE_DECOR, CALQUE_TEXTE = "Carte : décor", "Carte : texte"
QUALITE_JPEG, QUALITE_WEBP = 0.92, 80.0


class Annule(Exception):
    """L'utilisateur a cliqué sur Annuler pendant la création."""


# --------------------------------------------------------------------------
# Fichiers
# --------------------------------------------------------------------------
def _cfg_path(name):
    return os.path.join(Gimp.directory(), name)


def load_json(name, default):
    try:
        with open(_cfg_path(name), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, type(default)) else default
    except Exception:
        return default


def save_json(name, data):
    try:
        with open(_cfg_path(name), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


def public(p):
    return {k: v for k, v in p.items() if not k.startswith("_")}


def log_error(where):
    """Écrit le détail de l'erreur dans le journal du profil GIMP."""
    try:
        with open(_cfg_path(LOG_FILE), "a", encoding="utf-8") as f:
            f.write("---- %s — version %s — %s\n" % (
                datetime.datetime.now().isoformat(" ", "seconds"), VERSION, where))
            f.write(traceback.format_exc())
    except Exception:
        pass


def dossier_perso():
    """Documents/Cartes de vœux : ni GIMP ni le greffon ne l'effacent lors d'une mise à jour."""
    docs = None
    try:
        docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
    except Exception:
        pass
    return os.path.join(docs or os.path.expanduser("~"), DOSSIER_PERSO)


def charger_voeux(langue):
    """Collection fournie dans cette langue, avec les vœux personnels et les favoris."""
    return core.Collection(VOEUX_FOURNIS[langue], chemin_perso(), langue)


def chemin_perso():
    return os.path.join(dossier_perso(), FICHIER_PERSO)


def open_folder(path):
    """Ouvre l'explorateur sur le fichier créé."""
    try:
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(path)])
    except OSError:
        log_error("ouverture du dossier")


def ouvrir_dossier(dossier):
    """Ouvre un dossier dans l'explorateur."""
    try:
        if sys.platform == "win32":
            os.startfile(os.path.normpath(dossier))
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", dossier])
    except OSError:
        log_error("ouverture du dossier des vœux")
        raise


def ouvrir_lien(adresse, parent=None):
    """Ouvre la vidéo dans le navigateur."""
    try:
        Gtk.show_uri_on_window(parent, adresse, Gdk.CURRENT_TIME)
    except GLib.Error:
        try:
            webbrowser.open(adresse)
        except Exception:
            log_error("ouverture de la vidéo")


def nombre(x, format_="%.1f"):
    """Nombre à lire : virgule en français, point en anglais."""
    t = format_ % x
    return t.replace(".", ",") if i18n.langue() == "fr" else t


def poids(path):
    o = os.path.getsize(path)
    return nombre(o / 1e6) + " " + _("Mo") if o >= 1e5 else "%d %s" % (max(1, round(o / 1e3)), _("ko"))


# --------------------------------------------------------------------------
# Lecture et écriture de pixels (appels repris de Chute de neige et de Fontwork)
# --------------------------------------------------------------------------
def read_surface(drawable):
    """Pixels d'un calque dans une surface cairo ARGB32 (prémultipliée)."""
    w, h = drawable.get_width(), drawable.get_height()
    rect = Gegl.Rectangle.new(0, 0, w, h)
    buf = drawable.get_buffer()
    try:
        data = bytearray(buf.get(rect, 1.0, "cairo-ARGB32", Gegl.AbyssPolicy.CLAMP))
    except Exception:
        # repli : RGBA prémultiplié -> BGRA prémultiplié (ordre de cairo, petit-boutiste)
        data = bytearray(buf.get(rect, 1.0, "R'aG'aB'aA u8", Gegl.AbyssPolicy.CLAMP))
        data[0::4], data[2::4] = data[2::4], data[0::4]
    if len(data) != w * h * 4:
        raise ValueError("lecture du calque : %d octets reçus, %d attendus" % (len(data), w * h * 4))
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, w * 4)


def _fill_buffer(buf, surf, alpha):
    w, h = surf.get_width(), surf.get_height()
    surf.flush()
    data = bytes(surf.get_data())
    rect = Gegl.Rectangle.new(0, 0, w, h)
    if not alpha:                               # carte opaque : BGRA -> RGB
        rgb = bytearray(w * h * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = data[2::4], data[1::4], data[0::4]
        buf.set(rect, "R'G'B' u8", bytes(rgb))
    else:
        try:
            buf.set(rect, "cairo-ARGB32", data)
        except Exception:
            b = bytearray(data)
            b[0::4], b[2::4] = b[2::4], b[0::4]
            buf.set(rect, "R'aG'aB'aA u8", bytes(b))
    buf.flush()


def write_layer(image, surf, name, position, alpha):
    w, h = surf.get_width(), surf.get_height()
    kind = Gimp.ImageType.RGBA_IMAGE if alpha else Gimp.ImageType.RGB_IMAGE
    layer = Gimp.Layer.new(image, name, w, h, kind, 100.0, Gimp.LayerMode.NORMAL)
    image.insert_layer(layer, None, position)
    layer.set_offsets(0, 0)
    _fill_buffer(layer.get_buffer(), surf, alpha)
    layer.update(0, 0, w, h)
    return layer


def update_layer_in_place(image, layer, surf):
    """Remplace le contenu d'un calque en gardant masque, filtres, opacité et place dans la pile."""
    w, h = surf.get_width(), surf.get_height()
    layer.resize(w, h, 0, 0)
    layer.set_offsets(0, 0)
    saved = None
    if not Gimp.Selection.is_empty(image):
        saved = Gimp.Selection.save(image)
        Gimp.Selection.none(image)
    try:
        _fill_buffer(layer.get_shadow_buffer(), surf, layer.has_alpha())
        layer.merge_shadow(True)
        layer.update(0, 0, w, h)
    finally:
        if saved is not None:
            image.select_item(Gimp.ChannelOps.REPLACE, saved)
            image.remove_channel(saved)


def top_layers(image):
    try:
        return list(image.get_layers())
    except Exception:
        return list(image.list_layers())


# --------------------------------------------------------------------------
# Réglages gardés dans l'image
# --------------------------------------------------------------------------
def _attach(obj, nom, data):
    flags = getattr(Gimp, "PARASITE_PERSISTENT", 1) | getattr(Gimp, "PARASITE_UNDOABLE", 2)
    try:
        par = Gimp.Parasite.new(nom, flags, data)
    except TypeError:
        par = Gimp.Parasite.new(nom, flags, list(data))
    obj.attach_parasite(par)


def _read(obj, nom):
    try:
        par = obj.get_parasite(nom)
        return None if par is None else bytes(bytearray(par.get_data()))
    except Exception:
        return None


def write_params(image, p, visage):
    # ASCII pur : certaines versions de GIMP refusent les octets > 127 dans un parasite.
    _attach(image, PARASITE, json.dumps(public(p), ensure_ascii=True).encode("ascii"))
    if visage is not None and p["visage"] != "dessin":
        f = io.BytesIO()
        core.reduire(visage, core.PHOTO_MAX).write_to_png(f)
        _attach(image, PARASITE_VISAGE, base64.b64encode(f.getvalue()))


def write_fond(image, p, fond):
    """Garde la photo d'arrière-plan : JPEG, ou PNG si elle a des zones transparentes."""
    if fond is None or p["fond"] == "dessin":
        return
    s = core.reduire(fond, core.FOND_GARDE)
    s.flush()
    data = None
    if min(bytes(s.get_data())[3::4]) == 255:
        try:
            w, h = s.get_width(), s.get_height()
            data4, rvb = bytes(s.get_data()), bytearray(w * h * 3)      # certains GTK refusent un JPEG avec alpha
            rvb[0::3], rvb[1::3], rvb[2::3] = data4[2::4], data4[1::4], data4[0::4]
            pb = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(rvb)), GdkPixbuf.Colorspace.RGB, False, 8,
                                                 w, h, w * 3)
            ok, data = pb.save_to_bufferv("jpeg", ["quality"], ["92"])
            data = bytes(data) if ok else None
        except Exception:                               # GTK sans JPEG : le PNG convient toujours
            log_error("photo d'arrière-plan en JPEG")
    if not data:
        f = io.BytesIO()
        s.write_to_png(f)
        data = f.getvalue()
    _attach(image, PARASITE_FOND, base64.b64encode(data))


def read_fond(image):
    v = _read(image, PARASITE_FOND)
    if not v:
        return None
    try:
        lecteur = GdkPixbuf.PixbufLoader()
        lecteur.write(base64.b64decode(v))
        lecteur.close()
        return surface_de(lecteur.get_pixbuf())
    except Exception:
        log_error("lecture de l'arrière-plan gardé dans la carte")
        return None


def read_params(image):
    """(réglages, photo) d'une carte créée par le greffon ; (None, None) pour une autre image."""
    d = _read(image, PARASITE)
    if d is None:
        return None, None
    try:
        p = json.loads(d.decode("utf-8"))
        if not isinstance(p, dict):
            return None, None
    except ValueError:
        return None, None
    photo = None
    v = _read(image, PARASITE_VISAGE)
    if v:
        try:
            photo = cairo.ImageSurface.create_from_png(io.BytesIO(base64.b64decode(v)))
        except Exception:
            log_error("lecture du visage gardé dans la carte")
    return p, photo


# --------------------------------------------------------------------------
# Polices et contours des mots, par le moteur texte de GIMP (voir Fontwork)
# --------------------------------------------------------------------------
_SUFFIXES = ("", " Regular", " Roman", " Book", " Medium", " Normal")
_FONTS = {}
_BASE = {}
TAILLE_CONTOUR = 200.0                          # px : taille à laquelle GIMP trace les lettres


def trouver_police(noms):
    """Première police installée de la liste. GIMP 3 nomme « Georgia » ou « Georgia Regular »."""
    for nom in noms:
        for suffixe in _SUFFIXES if nom else ():
            cle = nom + suffixe
            if cle not in _FONTS:
                try:
                    _FONTS[cle] = Gimp.Font.get_by_name(cle)
                except Exception:
                    _FONTS[cle] = None
            if _FONTS[cle] is not None:
                return cle
    font = Gimp.context_get_font()
    _FONTS[font.get_name()] = font
    return font.get_name()


def _unite():
    try:
        return Gimp.Unit.pixel()
    except Exception:
        return Gimp.Unit.PIXEL


def _tracer_mot(mot, police):
    """Tracé brut du mot (ancres GIMP) et largeur du calque texte, à TAILLE_CONTOUR."""
    img = Gimp.Image.new(16, 16, Gimp.ImageBaseType.RGB)
    try:
        img.undo_disable()
        tl = Gimp.TextLayer.new(img, mot, _FONTS[trouver_police([police])], TAILLE_CONTOUR, _unite())
        img.insert_layer(tl, None, 0)
        traces = []
        if mot.strip(" \u00a0"):
            path = Gimp.Path.new_from_text_layer(img, tl)
            for sid in path.get_strokes():
                r = path.stroke_get_points(sid)
                traces.append((list(r[1]), bool(r[2])))
        return traces, tl.get_width()
    finally:
        img.delete()


def contour_mot_gimp(mot, police):
    """Même contrat que core.contour_mot_cairo : (segments, avance), ligne de base à y = 0."""
    k = core.CORPS_REF / TAILLE_CONTOUR
    if police not in _BASE:                     # la lettre H est posée sur la ligne de base
        ys = [v for pts, _f in _tracer_mot("H", police)[0] for v in pts[3::6]]
        _BASE[police] = max(ys) if ys else TAILLE_CONTOUR * 0.93
    base = _BASE[police]
    traces, large = _tracer_mot(mot, police)
    seg = []
    for pts, ferme in traces:
        # points GIMP : (poignée entrée, ancre, poignée sortie) pour chaque ancre
        pts = [(v - (base if i % 2 else 0)) * k for i, v in enumerate(pts)]
        a = [pts[i:i + 6] for i in range(0, len(pts) - 5, 6)]
        if len(a) < 2:
            continue
        seg.append((cairo.PATH_MOVE_TO, (a[0][2], a[0][3])))
        for u, v in zip(a, a[1:] + ([a[0]] if ferme else [])):
            seg.append((cairo.PATH_CURVE_TO, (u[4], u[5], v[0], v[1], v[2], v[3])))
        if ferme:
            seg.append((cairo.PATH_CLOSE_PATH, ()))
    return seg, large * k


core.contour_mot = contour_mot_gimp


def polices_de(p):
    if p["ecriture"] == "perso":
        t, m = [p["police_titre"]], [p["police_texte"]]
    else:
        t, m = core.POLICES[p["ecriture"]]
    return dict(titre=trouver_police(t), texte=trouver_police(m),
                chiffres=trouver_police(core.POLICES_CHIFFRES))


# --------------------------------------------------------------------------
# Photo du visage
# --------------------------------------------------------------------------
def surface_de(pb):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
    c = cairo.Context(surf)
    Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
    c.paint()
    surf.flush()
    return surf


def charger_photo(chemin, cote=None):
    """Photo d'un fichier. Les formats que GTK ne connaît pas (XCF…) passent par GIMP."""
    cote = cote or core.PHOTO_MAX * 2
    if not chemin or not os.path.isfile(chemin):
        raise ValueError(_("Photo introuvable : choisissez de nouveau le fichier « %s ».") % os.path.basename(chemin or ""))
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file(chemin)
        return core.reduire(surface_de(pb.apply_embedded_orientation() or pb), cote)
    except GLib.Error:
        pass
    img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(chemin))
    if img is None:
        raise ValueError(_("GIMP n'a pas pu lire cette photo : essayez un fichier PNG ou JPEG."))
    try:
        layer = img.merge_visible_layers(Gimp.MergeType.CLIP_TO_IMAGE)
        return core.reduire(read_surface(layer), cote)
    finally:
        img.delete()


def _image_entiere(image):
    """Ce que l'on voit de l'image, tous calques réunis. L'original n'est pas touché."""
    copie = image.duplicate()
    try:
        return core.reduire(read_surface(copie.merge_visible_layers(Gimp.MergeType.CLIP_TO_IMAGE)), core.FOND_MAX)
    finally:
        copie.delete()


def calques_ouverts(image):
    """
    Ce qui peut servir d'arrière-plan : [(libellé, fonction de lecture, calque)]. L'image d'où le greffon
    est lancé vient en premier. Les calques d'une carte faite par le greffon ne sont pas proposés.
    """
    try:
        images = list(Gimp.get_images())
    except Exception:
        images = [image] if image is not None else []
    if image is not None:
        images = [image] + [im for im in images if im.get_id() != image.get_id()]
    out = []

    def ajouter(calques, prefixe):
        for l in calques:
            if carte and l.get_name().startswith(PREFIXE):
                continue
            out.append((prefixe + l.get_name(), lambda l=l: core.reduire(read_surface(l), core.FOND_MAX), l))
            if l.is_group():
                ajouter(l.get_children(), prefixe + l.get_name() + " ▸ ")
    for im in images:
        carte = _read(im, PARASITE) is not None
        prefixe = im.get_name() + " ▸ " if len(images) > 1 else ""
        calques = top_layers(im)
        if len(calques) > 1 and not carte:
            out.append((prefixe + _("toute l'image"), lambda im=im: _image_entiere(im), None))
        ajouter(calques, prefixe)
    return out


# --------------------------------------------------------------------------
# Création de la carte dans GIMP
# --------------------------------------------------------------------------
def nom_image(i, delai):
    # « (80ms) (replace) » : convention lue par l'export GIF et WebP animé de GIMP
    return "%s%02d (%dms) (replace)" % (PREFIXE, i + 1, delai)


def fond_pret(p, fond, W, H):
    """Photo d'arrière-plan recadrée et floutée à la taille de la carte, ou None pour le décor dessiné."""
    return None if fond is None or p["fond"] == "dessin" else core.preparer_fond(fond, p, W, H)


def poser_images(image, p, visage, position=0, pas=None, fond=None):
    """Dessine les images de la carte dans `image`, à partir de `position`. `pas` : avancement."""
    W, H = core.taille_carte(p)
    polices = polices_de(p)
    page = core.mise_en_page(p, polices, W, H)
    images = core.deroule(p, page)
    fond = fond_pret(p, fond, W, H)
    crees = []
    if not p["animee"]:
        t = images[0][0]
        for nom, decor in ((CALQUE_DECOR, True), (CALQUE_TEXTE, False)):
            s = core.dessiner(p, polices, t, W, H, visage, page, decor=decor, texte=not decor, tout_le_texte=True,
                              fond=fond)
            crees.append(write_layer(image, s, nom, position, not decor))
        return crees
    for i, (t, ms) in enumerate(images):
        s = core.dessiner(p, polices, t, W, H, visage, page, fond=fond)
        crees.append(write_layer(image, s, nom_image(i, ms), position, False))
        if pas:
            pas(i, len(images), s)
    return crees


def nouvelle_image(p, visage, pas=None, fond=None):
    W, H = core.taille_carte(p)
    image = Gimp.Image.new(W, H, Gimp.ImageBaseType.RGB)
    try:
        image.undo_disable()
        poser_images(image, p, visage, 0, pas, fond)
    except BaseException:
        image.delete()
        raise
    return image


def calques_de_carte(image):
    return [l for l in top_layers(image) if l.get_name().startswith(PREFIXE)]


def mettre_a_jour(image, p, visage, pas=None, fond=None):
    """
    Refait une carte déjà ouverte, en une seule étape d'annulation. Les calques ajoutés par
    l'utilisateur restent ; ceux d'une carte fixe gardent masque, filtres et opacité.
    """
    W, H = core.taille_carte(p)
    anciens = calques_de_carte(image)
    noms = {l.get_name(): l for l in anciens}
    if (image.get_width(), image.get_height()) != (W, H):
        image.resize(W, H, 0, 0)
    if not p["animee"] and CALQUE_DECOR in noms and CALQUE_TEXTE in noms:
        polices = polices_de(p)
        page = core.mise_en_page(p, polices, W, H)
        t = core.deroule(p, page)[0][0]
        fond = fond_pret(p, fond, W, H)
        for nom, decor in ((CALQUE_DECOR, True), (CALQUE_TEXTE, False)):
            s = core.dessiner(p, polices, t, W, H, visage, page, decor=decor, texte=not decor, tout_le_texte=True,
                              fond=fond)
            update_layer_in_place(image, noms[nom], s)
        return
    position = min([image.get_item_position(l) for l in anciens] or [0])
    crees = []
    try:
        poser_images_dans(image, p, visage, position, pas, crees, fond)
    except BaseException:
        for l in crees:
            image.remove_layer(l)
        raise
    for l in anciens:
        image.remove_layer(l)


def poser_images_dans(image, p, visage, position, pas, crees, fond=None):
    """Comme poser_images, en notant au fur et à mesure les calques créés (pour tout retirer)."""
    def suivi(i, n, s):
        crees[:] = calques_recents(image, position, i + 1)
        if pas:
            pas(i, n, s)
    crees[:] = poser_images(image, p, visage, position, suivi, fond)


def calques_recents(image, position, n):
    return top_layers(image)[position:position + n]


# --------------------------------------------------------------------------
# Enregistrement en GIF, WebP, JPEG ou PNG par les exports de GIMP
# --------------------------------------------------------------------------
def run_export_proc(name, image, path, **props):
    """Lance un export de GIMP ; une propriété inconnue de cette version est ignorée."""
    proc = Gimp.get_pdb().lookup_procedure(name)
    if proc is None:
        raise RuntimeError(_("l'export « %s » manque dans cette installation de GIMP.") % name)
    config = proc.create_config()
    config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
    config.set_property("image", image)
    config.set_property("file", Gio.File.new_for_path(path))
    for key, value in props.items():
        key = key.replace("_", "-")
        try:
            if config.find_property(key) is not None:
                config.set_property(key, value)
        except Exception:
            log_error("réglage %s de %s" % (key, name))
    r = proc.run(config)
    if r.index(0) != Gimp.PDBStatusType.SUCCESS:
        raise RuntimeError(_("GIMP n'a pas pu enregistrer « %s ». Vérifiez que le dossier existe et que "
                           "le fichier n'est pas ouvert ailleurs.") % os.path.basename(path))


def alleger_gif(image):
    """Ne garde dans chaque image que ce qui change (Filtres ▸ Animation ▸ Optimiser pour le GIF)."""
    proc = Gimp.get_pdb().lookup_procedure("plug-in-animationoptimize")
    if proc is None:
        return None
    config = proc.create_config()
    config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
    config.set_property("image", image)
    config.set_core_object_array("drawables", top_layers(image)[:1])
    r = proc.run(config)
    return r.index(1) if r.index(0) == Gimp.PDBStatusType.SUCCESS else None


def enregistrer(p, visage, chemin, pas=None, etape=None, fond=None):
    """Crée la carte et l'enregistre. Rien ne reste ouvert dans GIMP, l'ancien fichier n'est
    remplacé que si le nouveau est complet."""
    dire = etape or (lambda texte: None)
    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    racine, ext = os.path.splitext(chemin)
    tmp = core.nom_libre(racine + ".en-cours" + ext)
    a_fermer = []
    try:
        if p["animee"]:
            image = nouvelle_image(p, visage, pas, fond)
            a_fermer.append(image)
            if p["fichier_anime"] == "webp":
                dire(_("Enregistrement en WebP par GIMP : cela peut prendre une minute…"))
                run_export_proc("file-webp-export", image, tmp, animation=True, animation_loop=True,
                                quality=QUALITE_WEBP, minimize_size=False, include_thumbnail=False)
            else:
                dire(_("Choix des 255 couleurs du GIF…"))
                # avec une photo, l'allègement est automatique : la trame, fixe, ne gêne pas (11 Mo -> 1 Mo)
                photo = fond is not None and p["fond"] != "dessin"
                tramage = Gimp.ConvertDitherType.NONE if p["gif_leger"] and not photo else Gimp.ConvertDitherType.FIXED
                image.convert_indexed(tramage, Gimp.ConvertPaletteType.GENERATE, 255, False, False, "")
                if p["gif_leger"] or photo:
                    dire(_("Allègement du GIF : cela peut prendre une minute…"))
                    legere = alleger_gif(image)
                    if legere is not None:
                        a_fermer.append(legere)
                        image = legere
                dire(_("Enregistrement en GIF…"))
                run_export_proc("file-gif-export", image, tmp, as_animation=True, loop=True)
        else:
            image = nouvelle_image(p, visage, fond=fond)
            a_fermer.append(image)
            image.flatten()
            if p["cote_fixe"] == 1240:                  # impression : 300 points par pouce
                image.set_resolution(300.0, 300.0)
            dire(_("Enregistrement…"))
            if p["fichier_fixe"] == "png":
                run_export_proc("file-png-export", image, tmp, include_thumbnail=False)
            else:
                run_export_proc("file-jpeg-export", image, tmp, quality=QUALITE_JPEG, include_thumbnail=False)
        if not os.path.isfile(tmp) or not os.path.getsize(tmp):
            raise RuntimeError(_("le fichier n'a pas été écrit. Choisissez un autre dossier."))
        if p["animee"]:                                 # l'export de GIMP ne connaît que « sans fin »
            with open(tmp, "rb") as f:
                data = f.read()
            with open(tmp, "wb") as f:
                f.write((core.boucles_gif if p["fichier_anime"] == "gif" else core.boucles_webp)(data, p["boucles"]))
        os.replace(tmp, chemin)
    finally:
        for im in a_fermer:
            try:
                im.delete()
            except Exception:
                log_error("fermeture de l'image de travail")
        if os.path.exists(tmp):
            os.remove(tmp)


# --------------------------------------------------------------------------
# Fenêtre d'avancement
# --------------------------------------------------------------------------
class Progression:
    def __init__(self, titre, parent=None):
        self.cancelled = False
        self.surf = None
        self.t0 = time.time()
        self.win = Gtk.Window(title=titre)
        if parent is not None:
            self.win.set_transient_for(parent)
        self.win.set_modal(True)
        self.win.set_position(Gtk.WindowPosition.CENTER)
        self.win.set_deletable(False)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        self.win.add(box)
        self.area = Gtk.DrawingArea(halign=Gtk.Align.CENTER)
        self.area.set_size_request(320, 200)
        self.area.connect("draw", self._on_draw)
        box.pack_start(self.area, False, False, 0)
        self.label = Gtk.Label(label=_("Préparation…"), xalign=0)
        box.pack_start(self.label, False, False, 0)
        self.bar = Gtk.ProgressBar(show_text=True)
        box.pack_start(self.bar, False, False, 0)
        self.btn = Gtk.Button(label=_("_Annuler"), use_underline=True, halign=Gtk.Align.END)
        self.btn.connect("clicked", self._on_cancel)
        box.pack_start(self.btn, False, False, 0)
        self.win.show_all()
        self.pump()

    def _on_cancel(self, *_a):
        self.cancelled = True
        self.label.set_text(_("Annulation…"))

    def _on_draw(self, area, cr):
        if self.surf is None:
            return
        aw, ah = area.get_allocated_width(), area.get_allocated_height()
        w, h = self.surf.get_width(), self.surf.get_height()
        k = min(aw / float(w), ah / float(h))
        cr.translate((aw - w * k) / 2, (ah - h * k) / 2)
        cr.scale(k, k)
        cr.set_source_surface(self.surf, 0, 0)
        cr.paint()

    def pump(self):
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)

    def pas(self, i, n, surf):
        """Appelée après chaque image dessinée. Lève Annule si demandé."""
        self.surf = surf
        self.bar.set_fraction((i + 1) / float(n))
        self.bar.set_text("%d %%" % round(100.0 * (i + 1) / n))
        self.label.set_text(_("Dessin de l'image %d sur %d") % (i + 1, n))
        self.area.queue_draw()
        self.pump()
        if self.cancelled:
            raise Annule()

    def etape(self, texte):
        """Étape faite d'un bloc par GIMP : elle ne peut pas être interrompue."""
        self.label.set_text(texte)
        self.btn.set_sensitive(False)
        self.bar.set_text(_("en cours…"))
        for _i in range(3):
            self.pump()
            time.sleep(0.02)

    def close(self):
        self.win.destroy()
        self.pump()


# --------------------------------------------------------------------------
# Fenêtre principale
# --------------------------------------------------------------------------
def rgba_to_gdk(h):
    g = Gdk.RGBA()
    g.red, g.green, g.blue = scenes.hexa(h)
    g.alpha = 1.0
    return g


def gdk_to_hexa(g):
    return "#%02x%02x%02x" % tuple(int(round(255 * v)) for v in (g.red, g.green, g.blue))


class Dialogue:
    PREVIEW = 470                               # px : côté de la zone d'aperçu
    DELAI_MS = 180                              # attente après le dernier réglage avant de recalculer
    VIGNETTE = (124, 98)
    COEUR = 34                                  # px : largeur de la colonne des cœurs
    RETRAIT = 26                                # px : retrait des réglages sous le titre de leur groupe
    ENREGISTRER, OUVRIR = 101, 102

    def __init__(self, params, collection, calque=None, nom_calque="", photo=None, carte=None, dossier="",
                 calques=(), calque_choisi=0, fond=None):
        """
        calque : fonction qui lit le calque sélectionné ; photo : visage gardé dans une carte.
        calques : [(libellé, lecture)] proposés pour l'arrière-plan ; fond : photo gardée dans une carte.
        """
        self.p = core.normalize(params)
        self.collection = collection
        self.lire_calque = calque
        self.nom_calque = nom_calque
        self.carte = carte                      # nom de l'image à mettre à jour, ou None
        self.dossier = dossier
        self.brutes = {}                        # photo d'origine, par source
        if photo is not None and self.p["visage"] != "dessin":
            self.brutes[self.p["visage"]] = photo
        elif self.p["visage"] == "calque" and calque is None:
            self.p["visage"] = "dessin"
        self.calques = [c[:2] for c in calques]
        self.i_calque = calque_choisi if calque_choisi < len(self.calques) else 0
        self.fonds = {}                         # photos d'arrière-plan lues, par source
        if fond is not None and self.p["fond"] == "calque":
            self.calques.insert(0, (_("Photo gardée dans la carte"), lambda: fond))
            self.i_calque = 0
        elif fond is not None and self.p["fond"] == "fichier":
            self.fonds["fichier"] = fond
        if self.p["fond"] == "calque" and not self.calques:
            self.p["fond"] = "dessin"
        self.fond = self.cle_fond = None        # photo prête, à la taille de l'aperçu
        self.jeu = (False, False)               # la photo dépasse-t-elle en largeur, en hauteur ?
        self.visage = None                      # photo prête à poser
        self.cle_visage = None
        self.widgets, self.rows = {}, {}
        self.loading = False
        self.page = None
        self.images = []
        self.polices = None
        self.timer = self.play_timer = None
        self.frame = 0
        self.playing = True
        self.voeux_montres = []
        self.dernier_fichier = None
        self.titres, self.notes = {}, {}        # titres de groupe et notes, montrés seulement s'ils servent
        self.plus = False                       # « Plus de réglages » déplié
        self.vignettes_timer = None

        GimpUi.init(PROC)
        self.dlg = GimpUi.Dialog(title="%s %s" % (NOM, VERSION), role=PROC)
        self.dlg.add_button(_("_Fermer"), Gtk.ResponseType.CANCEL)
        self.dlg.add_button(_("_Mettre à jour la carte ouverte") if carte else _("_Ouvrir dans GIMP"), self.OUVRIR)
        b = self.dlg.add_button(_("_Enregistrer la carte…"), self.ENREGISTRER)
        b.get_style_context().add_class("suggested-action")
        self.dlg.set_default_response(self.ENREGISTRER)
        self._build()

    # ------------------------------------------------------------ fenêtre
    def _build(self):
        zone = self.dlg.get_content_area()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, margin=10)
        zone.pack_start(box, True, True, 0)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.pack_start(left, True, True, 0)

        if self.carte:
            lab = Gtk.Label(xalign=0)
            lab.set_line_wrap(True)
            lab.set_markup(_("<b>Modification de la carte ouverte :</b> ") + GLib.markup_escape_text(self.carte))
            left.pack_start(lab, False, False, 0)

        frame = Gtk.Frame()
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(self.PREVIEW, self.PREVIEW)
        self.area.connect("draw", self._on_draw)
        frame.add(self.area)
        left.pack_start(frame, True, True, 0)

        hb = Gtk.Box(spacing=6)
        self.play_btn = Gtk.Button(label=_("⏸ Pause"))
        self.play_btn.set_tooltip_text(_("Arrêter ou relancer l'aperçu animé"))
        self.play_btn.connect("clicked", self._on_play)
        hb.pack_start(self.play_btn, False, False, 0)
        self.frame_label = Gtk.Label(xalign=0)
        hb.pack_start(self.frame_label, True, True, 0)
        raz = Gtk.Button(label=_("Réinitialiser"))
        raz.set_tooltip_text(_("Revenir aux réglages d'origine, en gardant votre texte et la photo choisie"))
        raz.connect("clicked", self._on_reset)
        hb.pack_start(raz, False, False, 0)
        surprise = Gtk.Button(label=_("🎲 Surprends-moi"))
        surprise.set_tooltip_text(_("Tirer au hasard une histoire, un titre et un vœu, dans la catégorie "
                                  "et le ton choisis à l'onglet Vœu"))
        surprise.connect("clicked", self._on_surprise)
        hb.pack_start(surprise, False, False, 0)
        left.pack_start(hb, False, False, 0)

        hb = Gtk.Box(spacing=6)
        self.status = Gtk.Label(xalign=0, yalign=0)
        self.status.set_line_wrap(True)
        self.status.set_max_width_chars(60)
        hb.pack_start(self.status, True, True, 0)
        self.voir_btn = Gtk.Button(label=_("Ouvrir le dossier"), valign=Gtk.Align.START, no_show_all=True)
        self.voir_btn.connect("clicked", lambda _b: open_folder(self.dernier_fichier))
        hb.pack_start(self.voir_btn, False, False, 0)
        self.copier_btn = Gtk.Button(label=_("Copier le message"), valign=Gtk.Align.START, no_show_all=True)
        self.copier_btn.set_tooltip_text(
            _("Copier un petit texte à coller avec la carte, dans WhatsApp ou un courriel") +
            (_(" : il contient le lien cliquable vers la vidéo.") if core.LIEN else "."))
        self.copier_btn.connect("clicked", self._on_copier)
        hb.pack_start(self.copier_btn, False, False, 0)
        left.pack_start(hb, False, False, 0)

        self.onglets = Gtk.Notebook()
        self.onglets.set_size_request(600, 600)
        box.pack_start(self.onglets, False, False, 0)
        self._onglet_histoire()
        self._onglet_fond()
        self._onglet_voeu()
        self._onglet_personnage()
        self._onglet_format()
        self._version(zone)

        self.dlg.show_all()
        self._update_visibility()
        self._refresh()

    def _version(self, zone):
        """Le numéro de version, en bas à gauche de la fenêtre."""
        lab = Gtk.Label(xalign=0, selectable=True, can_focus=False, margin_start=10)
        mention = GLib.markup_escape_text(_(AUTEUR))
        if core.LIEN:
            mention = '<a href="%s" title="%s">%s ▸ %s</a>' % (
                GLib.markup_escape_text(core.LIEN), GLib.markup_escape_text(_("Voir la vidéo de présentation")),
                mention, GLib.markup_escape_text(_("la vidéo")))
        lab.set_markup("<small>%s\n%s</small>" % (
            GLib.markup_escape_text("%s, version %s" % (NOM, VERSION)), mention))
        lab.connect("activate-link", lambda _l, adresse: ouvrir_lien(adresse, self.dlg) or True)
        lab.set_tooltip_text(_("Vœux fournis : collection %s\nDossier de cette version : %s\nVos vœux personnels : %s") % (
            self.collection.version, DOSSIER, chemin_perso()))
        self.l_version = lab
        try:
            barre = self.dlg.get_action_area()
            barre.pack_start(lab, False, False, 0)
            barre.set_child_secondary(lab, True)            # secondaire : à gauche des boutons
            barre.set_child_non_homogeneous(lab, True)
        except Exception:
            zone.pack_end(lab, False, False, 0)

    def _page(self, titre, defile=True):
        g = Gtk.Grid(column_spacing=8, row_spacing=8, margin=10)
        g.row = 0
        if defile:
            sw = Gtk.ScrolledWindow()
            sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            sw.add(g)
        self.onglets.append_page(sw if defile else g, Gtk.Label(label=titre))
        return g

    # ----------------------------------------------------------- onglets
    def _onglet_histoire(self):
        g = self._page(_("Histoire"), False)
        hb = Gtk.Box(spacing=0)
        hb.get_style_context().add_class("linked")
        self._bascule(hb, "animee", [(True, _("Carte animée")), (False, _("Carte fixe"))])
        g.attach(hb, 0, g.row, 2, 1)
        g.row += 1
        self.galerie = Gtk.FlowBox(homogeneous=True, min_children_per_line=4, max_children_per_line=6,
                                   valign=Gtk.Align.START, selection_mode=Gtk.SelectionMode.BROWSE)
        self.vignettes = []
        for s in scenes.SCENES:
            vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin=2)
            im = Gtk.Image()
            im.set_size_request(*self.VIGNETTE)
            self.vignettes.append(im)
            vb.pack_start(im, False, False, 0)
            lab = Gtk.Label()
            lab.set_markup("<small>%s</small>" % GLib.markup_escape_text(_(s[1])))
            vb.pack_start(lab, False, False, 0)
            vb.set_tooltip_text(_(s[2]) + "\n" + (_("On peut y mettre un visage.") if s[3] else _("Sans personnage.")))
            self.galerie.add(vb)
        self.galerie.connect("selected-children-changed", self._on_scene)
        self.widgets["scene"] = ("galerie", self.galerie)
        sw = Gtk.ScrolledWindow(hexpand=True, vexpand=True)
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(self.galerie)
        self.defile_galerie = sw
        g.attach(sw, 0, g.row, 2, 1)
        g.row += 1
        self._combo(g, _("Style de dessin"), "style", styles.STYLES,
                    _("Toutes les histoires existent dans tous les styles. Le visage en photo reste une photo."))
        self._combo(g, _("Couleurs"), "palette", [("auto", _("Conseillées pour cette histoire"))] +
                    [(x[0], x[1]) for x in scenes.PALETTES], _("Couleurs du décor et du texte."))
        self._choisir_scene()
        self._dessiner_vignettes()

    def _dessiner_vignettes(self):
        """Vignettes de la galerie, dessinées une à une pour ne pas bloquer la fenêtre."""
        if self.vignettes_timer:
            GLib.source_remove(self.vignettes_timer)
        polices = dict(chiffres=trouver_police(core.POLICES_CHIFFRES))
        an, style, palette = core.annee_de(self.p), self.p["style"], self.p["palette"]
        reste = list(range(len(scenes.SCENES)))

        def une():
            i = reste.pop(0)
            try:
                surf = core.vignette(scenes.SCENES[i][0], self.VIGNETTE[0], self.VIGNETTE[1], polices, an, style, palette)
                self.vignettes[i].set_from_pixbuf(Gdk.pixbuf_get_from_surface(surf, 0, 0, *self.VIGNETTE))
            except Exception:
                log_error("vignette")
            if not reste:
                self.vignettes_timer = None
            return bool(reste)
        self.vignettes_timer = GLib.idle_add(une)

    def _filtre_images(self, bouton):
        f = Gtk.FileFilter()
        f.set_name("Images")
        for ext in ("png", "jpg", "jpeg", "webp", "xcf", "tif", "tiff", "bmp"):
            f.add_pattern("*." + ext)
            f.add_pattern("*." + ext.upper())
        bouton.add_filter(f)

    def _onglet_fond(self):
        g = self._page(_("Arrière-plan"))
        self._title(g, _("Que voit-on derrière l'histoire ?"))
        groupe = None
        self.radios_fond = {}
        for cle, libelle in core.FONDS:
            r = Gtk.RadioButton.new_with_label_from_widget(groupe, _(libelle))
            r.set_margin_start(self.RETRAIT)
            groupe = groupe or r
            r.set_active(self.p["fond"] == cle)
            r.connect("toggled", lambda w, k=cle: w.get_active() and self._set("fond", k))
            self.radios_fond[cle] = r
            g.attach(r, 0, g.row, 2, 1)
            g.row += 1
        self.radios_fond["calque"].set_sensitive(bool(self.calques))
        self.radios_fond["calque"].set_tooltip_text(
            _("Tous les calques des images ouvertes dans GIMP sont proposés.") if self.calques else
            _("Ouvrez une photo dans GIMP, puis relancez le greffon."))
        self.widgets["fond"] = ("radios", self.radios_fond)
        self.choix_calque = Gtk.ComboBoxText()
        for i, (nom, _lire) in enumerate(self.calques):
            self.choix_calque.append(str(i), nom if len(nom) <= 60 else nom[:28] + "…" + nom[-31:])
        if self.calques:
            self.choix_calque.set_active_id(str(self.i_calque))
        self.choix_calque.connect("changed", self._on_calque_fond)
        self._row(g, _("Calque"), self.choix_calque, "_calque", 2)
        self.choix_fond = Gtk.FileChooserButton(title=_("Photo d'arrière-plan"), action=Gtk.FileChooserAction.OPEN)
        self._filtre_images(self.choix_fond)
        if self.p["fond_fichier"] and os.path.isfile(self.p["fond_fichier"]):
            self.choix_fond.set_filename(self.p["fond_fichier"])
        self.choix_fond.connect("file-set", self._on_fichier_fond)
        self.widgets["fond_fichier"] = ("fichier", self.choix_fond)
        self._row(g, "Photo", self.choix_fond, "fond_fichier", 2)
        self.notes["fond_gif"] = self._note(
            g, _("Un GIF n'a que 255 couleurs : la photo y perd un peu en finesse, et l'enregistrement est plus "
                 "long. Le WebP (onglet « Format et texte ») la rend mieux."))
        self.notes["fond_droits"] = self._note(
            g, _("Prenez une photo à vous, ou dont l'auteur autorise l'utilisation."))
        self._title(g, _("Cadrer la photo"), "cadrer")
        self._slider(g, _("Agrandir (%)"), "fond_zoom", 1, tip=_("100 : la photo couvre juste la carte."))
        self._slider(g, _("Gauche ou droite (%)"), "fond_x", 1, tip=_("Partie de la photo que l'on voit."))
        self._slider(g, _("Haut ou bas (%)"), "fond_y", 1, tip=_("Partie de la photo que l'on voit."))
        self._title(g, _("Faire ressortir le texte et l'histoire"), "ressortir")
        self._slider(g, _("Voile de couleur (%)"), "fond_voile", 1,
                     tip=_("De la couleur du ciel dessiné, plus dense sous le texte. 0 : la photo telle quelle."))
        self._slider(g, _("Flou (%)"), "fond_flou", 1, tip=_("0 : la photo est nette."))
        self._check(g, _("Garder le sol et le décor dessinés"), "fond_decor",
                    _("Sol, collines, étoiles, ville… restent devant la photo. Décochée : la photo se voit en entier."))

    def _onglet_voeu(self):
        g = self._page(_("Vœu"), False)
        col = self.collection
        if len(col.fetes) > 1:                  # une autre fête ajoutée au fichier de vœux
            self._combo(g, "Occasion", "fete", [(f["id"], f["nom"]) for f in col.fetes])
        else:
            self.p["fete"] = col.fetes[0]["id"]
            self.widgets["fete"] = ("cache", None)
        hb = Gtk.Box(spacing=8)
        self._entry(hb, "prenom", _("Facultatif. Le prénom ouvre le message : « Marie, … ». "
                    "Il se place aussi où vous écrivez {prenom}."))
        hb.pack_start(Gtk.Label(label=_("Signé")), False, False, 0)
        self._entry(hb, "signature", _("Votre prénom, « Toute l'équipe »… en bas de la carte. Facultatif."))
        self._row(g, _("Pour (prénom)"), hb)
        self.titre = Gtk.ComboBoxText.new_with_entry()
        self.titre.set_tooltip_text(_("Choisissez un titre ou écrivez le vôtre. L'année suivra toute seule l'an prochain."))
        self.titre.get_child().set_text(self._clair(self.p["titre"]))
        self.titre.connect("changed", lambda w: self._set(
            "titre", core.annees_en_repere(w.get_child().get_text(), self.p)))
        self.widgets["titre"] = ("titre", self.titre)
        hb = Gtk.Box(spacing=8)
        hb.pack_start(self.titre, True, True, 0)
        cb = Gtk.ComboBoxText()
        for k, lab in core.LANGUES:
            cb.append(k, lab)
        cb.set_active_id(self.p["langue"])
        cb.set_tooltip_text(_("Langue des vœux et de la carte"))
        cb.connect("changed", lambda w: self._set("langue", w.get_active_id()))
        self.widgets["langue"] = ("combo", cb)
        hb.pack_start(cb, False, False, 0)
        self._row(g, _("Titre"), hb, "titre")

        self.box_cat = Gtk.Box(spacing=0)
        self.box_cat.get_style_context().add_class("linked")
        g.attach(self.box_cat, 0, g.row, 2, 1)
        g.row += 1
        hb = Gtk.Box(spacing=0)
        hb.get_style_context().add_class("linked")
        self.box_ton = hb
        g.attach(hb, 0, g.row, 2, 1)
        g.row += 1
        hb = Gtk.Box(spacing=6)
        self.favoris_btn = Gtk.ToggleButton()
        self.favoris_btn.set_tooltip_text(_("Ne montrer que vos favoris. Pour en ajouter un, cliquez sur le cœur "
                                          "au début de sa ligne."))
        self.favoris_btn.connect("toggled", lambda _w: self._lister())
        hb.pack_start(self.favoris_btn, False, False, 0)
        cb = Gtk.ComboBoxText()
        for k, lab in core.ADRESSES:
            cb.append(k or "-", _(lab))
        cb.set_active_id(self.p["adresse"] or "-")
        cb.set_tooltip_text(_("Ne montrer que les vœux qui tutoient ou qui vouvoient (et ceux qui vont aux deux)."))
        cb.connect("changed", lambda w: self._set("adresse", w.get_active_id().strip("-")))
        self.widgets["adresse"] = ("adresse", cb)
        self.rows["adresse"] = (cb,)
        hb.pack_start(cb, False, False, 0)
        self.recherche = Gtk.SearchEntry(hexpand=True)
        self.recherche.set_placeholder_text(_("Chercher un mot : santé, neige, café…"))
        self.recherche.connect("search-changed", lambda _w: self._lister())
        hb.pack_start(self.recherche, True, True, 0)
        g.attach(hb, 0, g.row, 2, 1)
        g.row += 1

        self.modele_voeux = Gtk.ListStore(str, str)            # cœur, texte
        self.liste = Gtk.TreeView(model=self.modele_voeux, headers_visible=False)
        self.liste.set_enable_search(False)
        self.rendu = Gtk.CellRendererText(wrap_width=420, wrap_mode=2, ypad=4, xpad=4)      # 2 : au mot
        coeur = Gtk.CellRendererText(xpad=6, yalign=0.5, scale=1.25, foreground="#e0567a")
        self.col_coeur = Gtk.TreeViewColumn("♥", coeur, text=0)
        self.col_coeur.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
        self.col_coeur.set_fixed_width(self.COEUR)
        self.liste.append_column(self.col_coeur)
        self.liste.append_column(Gtk.TreeViewColumn(_("Vœu"), self.rendu, text=1))
        self.liste.connect("button-press-event", self._on_clic_liste)
        self.liste.get_selection().connect("changed", self._on_voeu)
        sw = Gtk.ScrolledWindow(vexpand=True, hexpand=True, shadow_type=Gtk.ShadowType.IN)
        # EXTERNAL : la liste prend la largeur de la fenêtre au lieu de l'élargir
        sw.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.AUTOMATIC)
        sw.add(self.liste)
        sw.connect("size-allocate", self._ajuster_liste)
        self.cadre_liste = sw
        g.attach(sw, 0, g.row, 2, 1)
        g.row += 1
        hb = Gtk.Box(spacing=6)
        self.compteur = Gtk.Label(xalign=0, ellipsize=3)
        hb.pack_start(self.compteur, True, True, 0)
        self.retirer_btn = Gtk.Button(label=_("Retirer de mes vœux"))
        self.retirer_btn.set_tooltip_text(_("Enlever de votre fichier personnel le vœu ★ choisi dans la liste"))
        self.retirer_btn.connect("clicked", self._on_retirer)
        self.rows["_retirer"] = (self.retirer_btn,)
        hb.pack_start(self.retirer_btn, False, False, 0)
        self.dossier_btn = Gtk.Button(label=_("Ouvrir le dossier de mes vœux"))
        self.dossier_btn.set_tooltip_text(
            _("Le dossier qui contient vos vœux personnels, vos favoris et vos cartes :") + "\n" + dossier_perso())
        self.dossier_btn.connect("clicked", self._on_dossier)
        hb.pack_start(self.dossier_btn, False, False, 0)
        g.attach(hb, 0, g.row, 2, 1)
        g.row += 1

        hb = Gtk.Box(spacing=6)
        lab = Gtk.Label(xalign=0)
        lab.set_markup(_("<b>Message de la carte</b> <small>— modifiable</small>"))
        hb.pack_start(lab, True, True, 0)
        self.ajouter_btn = Gtk.Button(label=_("★ Garder ce message dans mes vœux"))
        self.ajouter_btn.set_tooltip_text(
            _("Vous avez écrit ou modifié le message ? Gardez-le pour le retrouver dans la liste, marqué ★, "
              "dans la catégorie et le ton choisis.\nIl est écrit dans un fichier à vous, hors de GIMP : aucune mise "
              "à jour ne l'efface."))
        self.ajouter_btn.connect("clicked", self._on_ajouter)
        hb.pack_start(self.ajouter_btn, False, False, 0)
        g.attach(hb, 0, g.row, 2, 1)
        g.row += 1
        tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD, left_margin=6, right_margin=6, top_margin=4)
        tv.get_buffer().set_text(self._clair(self.p["message"]))
        tv.get_buffer().connect("changed", lambda b: self._set(
            "message", core.annees_en_repere(b.get_text(b.get_start_iter(), b.get_end_iter(), False), self.p)))
        self.widgets["message"] = ("texte", tv)
        sw = Gtk.ScrolledWindow(shadow_type=Gtk.ShadowType.IN)
        sw.set_size_request(-1, 66)
        sw.add(tv)
        g.attach(sw, 0, g.row, 2, 1)
        g.row += 1
        self._remplir_fete()

    def _onglet_personnage(self):
        g = self._page(_("Personnage"))
        self._title(g, _("Quelle tête sur les épaules ?"))
        groupe = None
        self.radios = {}
        for cle, libelle in core.VISAGES:
            libelle = _(libelle)
            if cle == "calque" and self.nom_calque:
                libelle += _(" : « %s »") % (self.nom_calque[:28] + ("…" if len(self.nom_calque) > 28 else ""))
            r = Gtk.RadioButton.new_with_label_from_widget(groupe, libelle)
            r.set_margin_start(self.RETRAIT)
            groupe = groupe or r
            r.set_active(self.p["visage"] == cle)
            r.connect("toggled", lambda w, k=cle: w.get_active() and self._set_visage(k))
            self.radios[cle] = r
            g.attach(r, 0, g.row, 2, 1)
            g.row += 1
        self.radios["calque"].set_sensitive(self.lire_calque is not None or "calque" in self.brutes)
        self.radios["calque"].set_tooltip_text(
            _("Détourez une tête dans GIMP, sélectionnez son calque, puis lancez le greffon.")
            if self.lire_calque is None else _("Le calque qui était sélectionné au lancement du greffon."))
        self.widgets["visage"] = ("radios", self.radios)
        self.choix_photo = Gtk.FileChooserButton(title=_("Photo du visage"), action=Gtk.FileChooserAction.OPEN)
        self._filtre_images(self.choix_photo)
        if self.p["visage_fichier"] and os.path.isfile(self.p["visage_fichier"]):
            self.choix_photo.set_filename(self.p["visage_fichier"])
        self.choix_photo.connect("file-set", self._on_fichier)
        self.widgets["visage_fichier"] = ("fichier", self.choix_photo)
        self._row(g, "Photo", self.choix_photo, "visage_fichier", 2)
        self.notes["photo"] = self._note(
            g, _("Le mieux : une tête déjà détourée (PNG à fond transparent). Sinon, le greffon découpe "
               "un ovale dans la photo. Demandez son accord à la personne avant de diffuser la carte."))
        # trois groupes : la case ouvre les réglages ; décochée, elle les cache et la carte s'en passe
        self._check(g, _("Découper un ovale dans la photo"), "ovale",
                    _("À cocher si la photo a encore son fond : placez l'ovale sur le visage."), True)
        self.vue_ovale = Gtk.DrawingArea(halign=Gtk.Align.START, margin_start=self.RETRAIT)
        self.vue_ovale.set_size_request(230, 160)
        self.vue_ovale.connect("draw", self._on_draw_ovale)
        g.attach(self.vue_ovale, 0, g.row, 2, 1)
        g.row += 1
        self._slider(g, _("Gauche ou droite (%)"), "ovale_x", 1)
        self._slider(g, _("Haut ou bas (%)"), "ovale_y", 1)
        self._slider(g, _("Largeur de l'ovale (%)"), "ovale_taille", 1, tip=_("En % de la largeur de la photo."))
        self._check(g, _("Ajuster la photo sur le corps"), "ajuster",
                    _("Taille, rotation et position de la tête. Décochée : placement automatique."), True)
        self._slider(g, _("Taille (%)"), "visage_taille", 1, tip=_("100 : à la taille de la tête dessinée."))
        self._slider(g, _("Rotation (°)"), "visage_angle", 1, tip=_("Positif : dans le sens des aiguilles d'une montre."))
        self._slider(g, _("Vers la droite (%)"), "visage_x", 1, tip=_("Déplacement, en % de la hauteur de la tête."))
        self._slider(g, _("Vers le bas (%)"), "visage_y", 1, tip=_("Déplacement, en % de la hauteur de la tête."))
        self._check(g, _("Allure du personnage"), "allure",
                    _("Chapeau, peau, cheveux, tenue. Décochée : l'allure d'origine."), True)
        self._check(g, _("Chapeau de fête"), "chapeau", _("Chapeau pointu, sur la tête dessinée comme sur la photo."))
        self._color(g, _("Couleur de peau"), "peau")
        self._color(g, _("Couleur des cheveux"), "cheveux")
        self._color(g, _("Couleur de la tenue"), "tenue")
        self.notes["sans"] = self._note(g, _("Cette histoire n'a pas de personnage à habiller."))

    def _onglet_format(self):
        g = self._page(_("Format et texte"))
        self._title(g, _("Format de la carte"))
        self._combo(g, _("Forme"), "format", [(f[0], f[1]) for f in core.FORMATS])
        self._title(g, _("Carte animée"), "animee")
        self._combo(g, _("Type de fichier"), "fichier_anime", core.FICHIERS_ANIMES)
        self._combo(g, _("Taille"), "cote", core.COTES, _("Petit côté de la carte, en pixels."))
        self._combo(g, _("Lecture"), "boucles", core.BOUCLES,
                    _("Combien de fois l'histoire se joue avant de s'arrêter sur la dernière image.\n"
                    "Certaines messageries rejouent quand même les cartes sans fin."))
        self._slider(g, _("Durée (secondes)"), "duree", 0.5, 1,
                     _("Durée de l'histoire. Une pause s'ajoute à la fin, assez longue pour lire le message."))
        self._title(g, _("Carte fixe"), "fixe")
        self._combo(g, _("Type de fichier"), "fichier_fixe", core.FICHIERS_FIXES)
        self._combo(g, _("Taille"), "cote_fixe", core.COTES_FIXES, _("Petit côté de la carte, en pixels."))
        self._title(g, _("Texte"))
        self._combo(g, _("Écriture"), "ecriture", core.ECRITURES,
                    _("Le greffon prend les plus belles polices présentes sur cet ordinateur."))
        self._font(g, _("Police du titre"), "police_titre")
        self._font(g, _("Police du message"), "police_texte")
        # réglages dont on peut se passer : repliés
        self.plus_btn = Gtk.Button(halign=Gtk.Align.START, relief=Gtk.ReliefStyle.NONE, margin_top=6)
        self.plus_lab = Gtk.Label()
        self.plus_btn.add(self.plus_lab)
        self.plus_btn.connect("clicked", self._on_plus)
        g.attach(self.plus_btn, 0, g.row, 2, 1)
        g.row += 1
        self._slider(g, _("Taille du texte (%)"), "taille_texte", 1,
                     tip=_("100 : taille conseillée. Un texte trop long est réduit pour tenir dans la carte."))
        self._combo(g, _("Fluidité"), "delai", core.DELAIS, _("Plus d'images par seconde : plus fluide, fichier plus lourd."))
        self._check(g, _("GIF plus léger (nettement plus long à créer)"), "gif_leger",
                    _("Ne garde dans chaque image que ce qui change, et simplifie les dégradés."))
        self._check(g, _("Écrire « Réalisé dans GIMP 3 » en bas de la carte"), "mention",
                    _("Une petite ligne discrète, dans la langue de la carte."))
        self._check(g, _("Choisir l'année automatiquement"), "annee_auto",
                    _("L'année qui vient à partir de juillet, l'année en cours avant."))
        self._slider(g, _("Année souhaitée"), "annee", 1)

    def _on_plus(self, _btn):
        self.plus = not self.plus
        self._update_visibility()

    # ------------------------------------------------------ constructeurs
    def _row(self, g, label, widget, key=None, cran=None):
        """Une ligne « libellé, réglage », en retrait sous son titre quand l'onglet a des titres."""
        cran = (1 if getattr(g, "groupes", False) else 0) if cran is None else cran
        lab = Gtk.Label(label=label, xalign=0, margin_start=self.RETRAIT * cran)
        g.attach(lab, 0, g.row, 1, 1)
        widget.set_hexpand(True)
        g.attach(widget, 1, g.row, 1, 1)
        if key:
            self.rows[key] = (lab, widget)
        g.row += 1

    def _on_copier(self, _btn):
        presse = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        presse.set_text(core.message_a_envoyer(self.p), -1)
        presse.store()                                  # reste disponible une fois la fenêtre fermée
        self._dire(_("✔ Message copié. Collez-le (Ctrl+V) avec la carte, dans WhatsApp ou un courriel."))

    def _title(self, g, text, nom=None):
        g.groupes = True
        lab = Gtk.Label(xalign=0, margin_top=8 if g.row else 0)
        lab.set_markup("<b>" + GLib.markup_escape_text(text) + "</b>")
        g.attach(lab, 0, g.row, 2, 1)
        g.row += 1
        if nom:
            self.titres[nom] = lab

    def _note(self, g, text):
        lab = Gtk.Label(xalign=0, margin_start=self.RETRAIT)
        lab.set_markup("<small>" + GLib.markup_escape_text(text) + "</small>")
        lab.set_line_wrap(True)
        lab.set_max_width_chars(56)
        g.attach(lab, 0, g.row, 2, 1)
        g.row += 1
        return lab

    def _bascule(self, box, key, choix):
        """Rangée de boutons collés, un seul enfoncé."""
        boutons = {}
        groupe = None
        for valeur, libelle in choix:
            b = Gtk.RadioButton.new_with_label_from_widget(groupe, libelle)
            groupe = groupe or b
            b.set_mode(False)                           # aspect de bouton, sans la pastille
            b.set_active(self.p[key] == valeur)
            b.connect("toggled", lambda w, v=valeur: w.get_active() and self._set(key, v))
            box.pack_start(b, True, True, 0)
            boutons[valeur] = b
        self.widgets[key] = ("bascule", boutons)
        self.rows[key] = (box,)

    def _slider(self, g, label, key, step, digits=0, tip=None):
        lo, hi = core.BORNES[key]
        adj = Gtk.Adjustment(value=self.p[key], lower=lo, upper=hi, step_increment=step, page_increment=step * 10)
        hb = Gtk.Box(spacing=4)
        sc = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj, digits=digits,
                       draw_value=False, hexpand=True)
        sp = Gtk.SpinButton(adjustment=adj, digits=digits, width_chars=6)
        if key != "annee":                              # un curseur n'a pas de sens pour une année
            hb.pack_start(sc, True, True, 0)
        hb.pack_start(sp, False, False, 0)
        if tip:
            hb.set_tooltip_text(tip)
        entier = isinstance(core.DEFAULTS[key], int)
        adj.connect("value-changed", lambda a: self._set(
            key, int(round(a.get_value())) if entier else round(a.get_value(), 2)))
        self.widgets[key] = ("adj", adj)
        self._row(g, label, hb, key)

    def _combo(self, g, label, key, choices, tip=None):
        cb = Gtk.ComboBoxText()
        nombre = isinstance(core.DEFAULTS[key], int)
        for k, lab in choices:
            cb.append(str(k), _(lab))
        cb.set_active_id(str(self.p[key]))
        if tip:
            cb.set_tooltip_text(tip)
        cb.connect("changed", lambda w: w.get_active_id() and self._set(
            key, int(w.get_active_id()) if nombre else w.get_active_id()))
        self.widgets[key] = ("combo", cb)
        self._row(g, label, cb, key)

    def _check(self, g, label, key, tip=None, groupe=False):
        """Case à cocher. `groupe` : elle ouvre les réglages placés dessous, comme un titre."""
        cb = Gtk.CheckButton()
        lab = Gtk.Label(xalign=0)
        texte = GLib.markup_escape_text(label)
        lab.set_markup("<b>%s</b>" % texte if groupe else texte)
        cb.add(lab)
        cb.set_active(bool(self.p[key]))
        if groupe:
            cb.set_margin_top(8)
        else:
            cb.set_margin_start(self.RETRAIT)
        if tip:
            cb.set_tooltip_text(tip)
        cb.connect("toggled", lambda w: self._set(key, w.get_active()))
        self.widgets[key] = ("check", cb)
        g.attach(cb, 0, g.row, 2, 1)
        self.rows[key] = (cb,)
        g.row += 1

    def _entry(self, g, key, tip):
        e = Gtk.Entry(text=self.p[key], width_chars=8)
        e.set_tooltip_text(tip)
        e.connect("changed", lambda w: self._set(key, w.get_text()))
        self.widgets[key] = ("entry", e)
        g.pack_start(e, True, True, 0)

    def _color(self, g, label, key):
        b = Gtk.ColorButton.new_with_rgba(rgba_to_gdk(self.p[key]))
        b.connect("color-set", lambda w: self._set(key, gdk_to_hexa(w.get_rgba())))
        self.widgets[key] = ("color", b)
        self._row(g, label, b, key)

    def _font(self, g, label, key):
        nom = trouver_police([self.p[key]] if self.p[key] else
                             core.POLICES["elegante"][0 if key == "police_titre" else 1])
        self.p[key] = nom
        try:
            fb = GimpUi.FontChooser.new(label, None, _FONTS[nom])
        except Exception:
            fb = GimpUi.FontChooser(title=label, resource=_FONTS[nom])
        fb.connect("resource-set", lambda w, *a: self._on_font(key, w, *a))
        self.widgets[key] = ("font", fb)
        self._row(g, label, fb, key)

    def _on_font(self, key, w, *a):
        try:
            font = a[0] if a and hasattr(a[0], "get_name") else w.get_resource()
            _FONTS[font.get_name()] = font
            self._set(key, font.get_name())
        except Exception:
            log_error("choix de la police")

    # ------------------------------------------------------------ réglages
    def _set(self, key, value):
        if self.loading or self.p[key] == value:
            return
        self.p[key] = value
        if key == "fete":
            self._remplir_fete()
        elif key == "langue":
            self._changer_langue()
            return
        elif key in ("style", "palette"):
            self._dessiner_vignettes()
        elif key in ("categorie", "ton", "adresse"):
            self._lister()
        elif key == "animee":
            self.frame = 0
        elif key in ("annee", "annee_auto"):
            self._sync_widgets()                        # l'année est écrite dans le titre et le message
            return
        self._update_visibility()
        self._changed()

    def _update_visibility(self):
        """Ne montre que les réglages qui servent, pour que la fenêtre reste simple."""
        p = self.p
        anime, photo = p["animee"], p["visage"] != "dessin"
        cle = p["scene"]
        corps = scenes.scene(cle)[3]                    # l'histoire a un personnage
        habille = corps and cle not in ("neige", "fusee")
        visage_peint = corps and not photo and cle != "neige"
        allure = p["allure"] and corps and cle != "neige"
        vu = {"visage_fichier": p["visage"] == "fichier",
              "chapeau": allure and habille and cle not in ("ballon", "train", "galette"),
              "peau": allure and (habille or visage_peint), "cheveux": allure and visage_peint,
              "tenue": allure and habille,
              "cote": anime, "duree": anime, "fichier_anime": anime, "boucles": anime,
              "cote_fixe": not anime, "fichier_fixe": not anime,
              "delai": anime and self.plus, "gif_leger": anime and self.plus and p["fichier_anime"] == "gif" and p["fond"] == "dessin",
              "taille_texte": self.plus, "mention": self.plus, "annee_auto": self.plus,
              "annee": self.plus and not p["annee_auto"],
              "adresse": p["langue"] == "fr"}
        derriere = p["fond"] != "dessin"
        vu.update(_calque=p["fond"] == "calque", fond_fichier=p["fond"] == "fichier", fond_zoom=derriere,
                  fond_x=derriere and self.jeu[0], fond_y=derriere and self.jeu[1], fond_voile=derriere,
                  fond_flou=derriere, fond_decor=derriere)
        vu.update({k: photo and p["ovale"] for k in ("ovale_x", "ovale_y", "ovale_taille")})
        vu.update({k: photo and p["ajuster"] and corps for k in core.GROUPES["ajuster"]})
        vu.update({k: p["ecriture"] == "perso" for k in ("police_titre", "police_texte")})
        choisi = self._voeu_choisi()
        vu["_retirer"] = bool(choisi and choisi["perso"])
        for k, etat in vu.items():
            for w in self.rows[k]:
                w.set_visible(bool(etat))
        self.titres["animee"].set_visible(anime)
        self.titres["fixe"].set_visible(not anime)
        self.titres["cadrer"].set_visible(derriere)
        self.titres["ressortir"].set_visible(derriere)
        self.notes["fond_gif"].set_visible(derriere and anime and p["fichier_anime"] == "gif")
        self.notes["fond_droits"].set_visible(p["fond"] == "fichier")
        self.notes["photo"].set_visible(photo)
        self.notes["sans"].set_visible(not corps or cle == "neige" and not photo)
        self.vue_ovale.set_visible(photo and p["ovale"])
        # avec le personnage dessiné, les deux groupes de la photo sont décochés et grisés
        garde, self.loading = self.loading, True
        for k in ("ovale", "ajuster"):
            self.widgets[k][1].set_active(photo and p[k])
            self.widgets[k][1].set_sensitive(photo and (k == "ovale" or corps))
        self.loading = garde
        self.widgets["allure"][1].set_sensitive(corps and cle != "neige")
        self.plus_lab.set_markup("<b>%s  %s</b>" % ("▾" if self.plus else "▸", GLib.markup_escape_text(
            _("Moins de réglages") if self.plus else _("Plus de réglages"))))
        self.play_btn.set_sensitive(anime)
        self.ajouter_btn.set_sensitive(bool(p["message"].strip()))

    def _changer_langue(self):
        """Autre langue : on change de collection, sans toucher à ce que l'utilisateur a écrit."""
        p = self.p
        ancienne = self.collection
        titres = ancienne.fete(p["fete"])["titres"]
        rang = [v["texte"] for v in ancienne.voeux]
        self.collection = charger_voeux(p["langue"])
        if p["fete"] not in [f["id"] for f in self.collection.fetes]:
            p["fete"] = self.collection.fetes[0]["id"]
        if p["titre"] in titres:
            p["titre"] = self.collection.fete(p["fete"])["titres"][0]
        if p["message"] in rang:
            v = ancienne.voeux[rang.index(p["message"])]
            proches = self.collection.chercher(p["fete"], v["categorie"], v["ton"]) or self.collection.voeux
            p["message"] = proches[0]["texte"]
        self._remplir_fete()
        self._sync_widgets()

    def _sync_widgets(self):
        self.loading = True
        try:
            for key, (kind, w) in self.widgets.items():
                v = self.p[key]
                if kind == "adj":
                    w.set_value(v)
                elif kind == "combo":
                    w.set_active_id(str(v))
                elif kind == "adresse":
                    w.set_active_id(v or "-")
                elif kind == "check":
                    w.set_active(bool(v))
                elif kind == "color":
                    w.set_rgba(rgba_to_gdk(v))
                elif kind == "entry":
                    if w.get_text() != v:
                        w.set_text(v)
                elif kind == "titre":
                    w.get_child().set_text(self._clair(v))
                elif kind == "texte":
                    w.get_buffer().set_text(self._clair(v))
                elif kind in ("bascule", "radios") and v in w:
                    w[v].set_active(True)
                elif kind == "galerie":
                    self._choisir_scene()
                elif kind == "font" and v in _FONTS:
                    try:
                        w.set_resource(_FONTS[v])
                    except Exception:
                        log_error("affichage de la police")
        finally:
            self.loading = False
        self._lister()
        self._update_visibility()
        self._changed()

    # ------------------------------------------------------- événements
    def _clair(self, texte):
        return core.annees_en_clair(texte, self.p)

    def _ajuster_liste(self, _cadre, place):
        """Les vœux se coupent à la largeur visible : sinon la liste glisse et cache les cœurs."""
        large = max(200, place.width - self.COEUR - 26)          # 26 px : bords et barre de défilement
        if self.rendu.get_property("wrap-width") != large:
            self.rendu.set_property("wrap-width", large)
            GLib.idle_add(self._recaler_liste)

    def _recaler_liste(self):
        self.liste.columns_autosize()
        glissiere = self.cadre_liste.get_hadjustment()
        if glissiere is not None:                       # la fenêtre vient peut-être de se fermer
            glissiere.set_value(0)
        return False

    def _choisir_scene(self):
        i = [x[0] for x in scenes.SCENES].index(self.p["scene"])
        self.galerie.select_child(self.galerie.get_child_at_index(i))

    def _on_scene(self, vue):
        choix = vue.get_selected_children()
        if choix and not self.loading:
            cle = scenes.SCENES[choix[0].get_index()][0]
            if cle != self.p["scene"]:
                self.frame = 0
                self._set("scene", cle)

    def _remplir_fete(self):
        """Catégories et titres de la fête choisie : ils viennent du fichier de vœux."""
        fete = self.collection.fete(self.p["fete"])
        if self.p["categorie"] not in [c[0] for c in fete["categories"]]:
            self.p["categorie"] = ""
        for w in self.box_cat.get_children():
            self.box_cat.remove(w)
        self._bascule(self.box_cat, "categorie", [("", _("Toutes"))] + fete["categories"])
        self.box_cat.show_all()
        if self.p["ton"] not in [t[0] for t in self.collection.tons]:
            self.p["ton"] = ""
        for w in self.box_ton.get_children():
            self.box_ton.remove(w)
        self._bascule(self.box_ton, "ton", [("", _("Tous les tons"))] + self.collection.tons)
        self.box_ton.show_all()
        garde, self.loading = self._clair(self.p["titre"]), True
        self.titre.remove_all()
        for t in fete["titres"]:
            self.titre.append_text(self._clair(t))
        self.titre.get_child().set_text(garde)
        self.loading = False
        self._lister()

    def _lister(self):
        p = self.p
        self.voeux_montres = self.collection.chercher(
            p["fete"], p["categorie"], p["ton"], p["adresse"] if p["langue"] == "fr" else "",
            self.recherche.get_text(), self.favoris_btn.get_active())
        garde, self.loading = self.loading, True
        self.modele_voeux.clear()
        for v in self.voeux_montres:
            self.modele_voeux.append(["♥" if self.collection.est_favori(v) else "♡",
                                      ("★ " if v["perso"] else "") + core.remplir(v["texte"], p)])
        for i, v in enumerate(self.voeux_montres):
            if v["texte"] == p["message"]:
                self.liste.get_selection().select_path(Gtk.TreePath.new_from_indices([i]))
                self.liste.scroll_to_cell(Gtk.TreePath.new_from_indices([i]), None, False, 0, 0)
                break
        self.loading = garde
        n = len(self.voeux_montres)
        if n:
            self.compteur.set_text(_("%d vœux") % n if n > 1 else _("1 vœu"))
        elif self.favoris_btn.get_active():
            self.compteur.set_text(_("Aucun favori ici : cliquez sur le cœur d'un vœu"))
        else:
            self.compteur.set_text(_("Aucun vœu : élargissez les choix"))
        tous = len([v for v in self.collection.voeux if v["fete"] == p["fete"] and self.collection.est_favori(v)])
        self.favoris_btn.set_label(_("♥ Favoris (%d)") % tous)

    def _on_clic_liste(self, vue, evenement):
        """Un clic sur le cœur marque le favori ; ailleurs sur la ligne, il choisit le vœu."""
        ici = vue.get_path_at_pos(int(evenement.x), int(evenement.y)) if evenement.button == 1 else None
        if not ici or ici[1] is not self.col_coeur:
            return False
        if evenement.type == Gdk.EventType.BUTTON_PRESS:
            self._basculer_favori(ici[0].get_indices()[0])
        return True

    # ---- le dossier personnel : jamais créé sans prévenir
    def _demander_dossier(self):
        """Annonce le dossier qui va être créé. Vrai si l'utilisateur est d'accord."""
        d = Gtk.MessageDialog(transient_for=self.dlg, modal=True, message_type=Gtk.MessageType.INFO,
                              buttons=Gtk.ButtonsType.NONE,
                              text=_("Le greffon va créer un dossier « Cartes de vœux » dans vos documents"))
        d.format_secondary_text(
            _("Il rangera vos cartes, vos favoris et vos vœux personnels, à l'abri des mises à jour de GIMP et du "
              "greffon. Ce message ne s'affiche qu'une fois.") + "\n\n" + dossier_perso())
        d.add_button(_("_Pas maintenant"), Gtk.ResponseType.CANCEL)
        d.add_button(_("_Créer le dossier"), Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        ok = d.run() == Gtk.ResponseType.OK
        d.destroy()
        return ok

    def _dossier_pret(self):
        """Vrai si le dossier personnel existe, ou vient d'être créé avec l'accord de l'utilisateur."""
        dossier = dossier_perso()
        if os.path.isdir(dossier):
            return True
        if not self._demander_dossier():
            self._dire(_("Dossier non créé. Sans lui, vos favoris et vos vœux personnels ne sont pas gardés."))
            return False
        try:
            os.makedirs(dossier, exist_ok=True)
            self._dire(_("Dossier créé : %s") % dossier)
            return True
        except OSError as e:
            log_error("création du dossier personnel")
            self._dire(_("⚠ Dossier non créé : %s") % e)
            return False

    def _on_dossier(self, _btn):
        if self._dossier_pret():
            try:
                ouvrir_dossier(dossier_perso())
            except OSError as e:
                self._dire("⚠ %s" % e)

    def _basculer_favori(self, i):
        v = self.voeux_montres[i]
        if not self._dossier_pret():
            return
        try:
            oui = core.basculer_favori(chemin_perso(), v["fete"], v["texte"])
        except Exception as e:
            log_error("favori")
            self._dire(_("⚠ Favori non enregistré : %s") % e)
            return
        cle = (v["fete"], v["texte"])
        (self.collection.favoris.add if oui else self.collection.favoris.discard)(cle)
        if self.favoris_btn.get_active():
            self._lister()
        else:                                           # la liste ne bouge pas sous la souris
            self.modele_voeux[i][0] = "♥" if oui else "♡"
            tous = len([w for w in self.collection.voeux if w["fete"] == v["fete"] and self.collection.est_favori(w)])
            self.favoris_btn.set_label(_("♥ Favoris (%d)") % tous)
        self._dire(_("♥ Ajouté à vos favoris.") if oui else _("Retiré de vos favoris."))

    def _voeu_choisi(self):
        _m, it = self.liste.get_selection().get_selected()
        if it is None:
            return None
        i = self.modele_voeux.get_path(it).get_indices()[0]
        return self.voeux_montres[i] if i < len(self.voeux_montres) else None

    def _on_voeu(self, _sel):
        if self.loading:
            return
        v = self._voeu_choisi()
        if v:
            self.widgets["message"][1].get_buffer().set_text(self._clair(v["texte"]))
            self._update_visibility()

    def _recharger_voeux(self):
        self.collection = charger_voeux(self.p["langue"])
        self._remplir_fete()
        self._update_visibility()

    def _on_ajouter(self, _btn):
        p = self.p
        texte = " ".join(p["message"].split())
        if any(v["texte"] == texte and v["fete"] == p["fete"] for v in self.collection.voeux):
            self._dire(_("Ce vœu est déjà dans la collection : modifiez-le d'abord dans « Message de la carte »."))
            return
        if not self._dossier_pret():
            return
        try:
            nouveau = core.ajouter_voeu(chemin_perso(), p["fete"], p["categorie"], p["ton"], p["message"],
                                         p["langue"])
            self._recharger_voeux()
            cat = dict(self.collection.fete(p["fete"])["categories"]).get(p["categorie"] or "divers", _("Divers"))
            self._dire(_("★ Vœu ajouté dans la catégorie %s. Il est gardé dans %s.") % (cat, chemin_perso())
                       if nouveau else _("Ce vœu est déjà dans votre fichier personnel."))
        except Exception as e:
            log_error("ajout d'un vœu")
            self._dire(_("⚠ Vœu non ajouté : %s") % e)

    def _on_retirer(self, _btn):
        v = self._voeu_choisi()
        if not v or not v["perso"]:
            return
        try:
            core.supprimer_voeu(chemin_perso(), v["fete"], v["texte"])
            self._recharger_voeux()
            self._dire(_("Vœu retiré de votre fichier personnel."))
        except Exception as e:
            log_error("retrait d'un vœu")
            self._dire(_("⚠ Vœu non retiré : %s") % e)

    def _on_surprise(self, _btn):
        self.p = core.surprise(self.p, self.collection)
        self.frame = 0
        self.playing = True
        self._sync_widgets()

    def _on_reset(self, _btn):
        garde = ("fete", "langue", "titre", "prenom", "message", "signature", "visage", "visage_fichier",
                 "ovale", "fond", "fond_fichier", "police_titre", "police_texte")
        self.p = core.normalize({k: self.p[k] for k in garde})
        self.recherche.set_text("")
        self.favoris_btn.set_active(False)
        self.frame = 0
        self._dessiner_vignettes()
        self._sync_widgets()

    # ------------------------------------------------------ arrière-plan
    def _on_calque_fond(self, w):
        if w.get_active_id():
            self.i_calque = int(w.get_active_id())
            self._changed()

    def _on_fichier_fond(self, w):
        self.p["fond_fichier"] = w.get_filename() or ""
        self.fonds.pop("fichier", None)
        self._changed()

    def fond_brut(self):
        """Photo d'arrière-plan choisie, lue une seule fois ; None pour le décor dessiné."""
        src = self.p["fond"]
        if src == "dessin" or (src == "fichier" and not self.p["fond_fichier"] and "fichier" not in self.fonds):
            return None
        cle = src if src == "fichier" else self.i_calque
        if cle not in self.fonds:
            self.fonds[cle] = (charger_photo(self.p["fond_fichier"], core.FOND_MAX) if src == "fichier"
                               else self.calques[cle][1]())
        return self.fonds[cle]

    def _preparer_fond(self, k):
        """Photo recadrée à la taille de l'aperçu, recalculée seulement si le cadrage change."""
        brut = self.fond_brut()
        if brut is None:
            self.fond = self.cle_fond = None
            return None
        p, (w, h) = self.p, self.size
        cle = (id(brut), p["fond_zoom"], p["fond_x"], p["fond_y"], p["fond_flou"], w, h, k)
        if cle != self.cle_fond:
            self.fond = core.preparer_fond(brut, p, max(1, int(round(w * k))), max(1, int(round(h * k))))
            self.cle_fond = cle
        return self.fond

    # ------------------------------------------------------------ visage
    def _brute(self):
        """Photo d'origine de la source choisie, lue une seule fois."""
        src = self.p["visage"]
        if src == "dessin":
            return None
        if src not in self.brutes:
            if src == "calque":
                if self.lire_calque is None:
                    raise ValueError(_("Aucun calque n'était sélectionné : choisissez une photo sur l'ordinateur."))
                self.brutes[src] = self.lire_calque()
            else:
                self.brutes[src] = charger_photo(self.p["visage_fichier"])
        return self.brutes[src]

    def _set_visage(self, cle):
        if self.loading or cle == self.p["visage"]:
            return
        self.p["visage"] = cle
        self._nouvelle_photo()

    def _on_fichier(self, w):
        self.p["visage_fichier"] = w.get_filename() or ""
        self.brutes.pop("fichier", None)
        self._nouvelle_photo()

    def _nouvelle_photo(self):
        """Photo avec fond : l'ovale se coche tout seul. Photo détourée : il se décoche."""
        if self.p["visage"] == "calque" or (self.p["visage"] == "fichier" and self.p["visage_fichier"]):
            try:
                self.p["ovale"] = not core.est_detouree(self._brute())
            except Exception:
                log_error("lecture de la photo")
        self._sync_widgets()

    def preparer_visage(self):
        """Visage prêt à poser, recalculé seulement si la photo ou l'ovale ont changé."""
        p = self.p
        if p["visage"] == "dessin" or (p["visage"] == "fichier" and not p["visage_fichier"]
                                       and "fichier" not in self.brutes):
            self.visage = self.cle_visage = None
            return None
        brute = self._brute()
        cle = (id(brute), p["ovale"]) + ((p["ovale_x"], p["ovale_y"], p["ovale_taille"]) if p["ovale"] else ())
        if cle != self.cle_visage:
            self.visage = core.preparer_visage(brute, p)
            self.cle_visage = cle
            if self.visage is None:
                raise ValueError(_("La photo du visage est vide : choisissez un calque ou un fichier où l'on voit la tête."))
        return self.visage

    def _on_draw_ovale(self, area, cr):
        """Petite photo avec l'ovale découpé dessiné dessus."""
        try:
            s = self._brute()
        except Exception:
            return
        if s is None:
            return
        aw, ah = area.get_allocated_width(), area.get_allocated_height()
        w, h = s.get_width(), s.get_height()
        k = min(aw / float(w), ah / float(h))
        cr.translate((aw - w * k) / 2, (ah - h * k) / 2)
        cr.scale(k, k)
        cr.set_source_surface(s, 0, 0)
        cr.paint()
        rx = w * self.p["ovale_taille"] / 200.0
        cr.rectangle(0, 0, w, h)
        scenes.ovale(cr, w * self.p["ovale_x"] / 100.0, h * self.p["ovale_y"] / 100.0, rx, rx * 1.3)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.set_source_rgba(0, 0, 0, 0.55)
        cr.fill()
        scenes.ovale(cr, w * self.p["ovale_x"] / 100.0, h * self.p["ovale_y"] / 100.0, rx, rx * 1.3)
        cr.set_source_rgb(1, 0.85, 0.3)
        cr.set_line_width(2 / k)
        cr.stroke()

    # ------------------------------------------------------------- aperçu
    def _dire(self, texte):
        self.status.set_text(texte)

    def _changed(self):
        if self.timer:
            GLib.source_remove(self.timer)
        self.timer = GLib.timeout_add(self.DELAI_MS, self._refresh)
        self.voir_btn.hide()
        self.copier_btn.hide()

    def _refresh(self):
        self.timer = None
        try:
            self.polices = polices_de(self.p)
            self.size = core.taille_carte(self.p)
            self.page = core.mise_en_page(self.p, self.polices, *self.size)
            self.images = core.deroule(self.p, self.page)
            self.preparer_visage()
            brut = self.fond_brut()
            if brut is not None:                        # ne montrer que les curseurs qui ont un effet
                _k, dx, dy = core.jeu_du_cadrage(brut, self.p, *self.size)
                if self.jeu != (dx >= 1, dy >= 1):
                    self.jeu = (dx >= 1, dy >= 1)
                    self._update_visibility()
            self._dire(self._resume())
        except Exception as e:
            log_error("aperçu")
            self.visage = self.cle_visage = None
            self._dire("⚠ %s" % (e if isinstance(e, ValueError) else "%s : %s" % (type(e).__name__, e)))
        self.vue_ovale.queue_draw()
        self._start_play()
        self.area.queue_draw()
        return False

    def _resume(self):
        p = self.p
        w, h = self.size
        if p["animee"]:
            total = sum(ms for _t, ms in self.images) / 1000.0
            txt = _("%d × %d pixels, %d images. L'histoire dure %s\u00a0s, puis reste affichée %s\u00a0s pour la lecture.") % (
                w, h, len(self.images), nombre(p["duree"], "%g"), nombre(total - p["duree"]))
            if p["boucles"]:
                txt = _("%d × %d pixels, %d images. L'histoire dure %s\u00a0s.") % (w, h, len(self.images), nombre(p["duree"], "%g"))
                lecture = dict(core.BOUCLES)[p["boucles"]]
                txt += " " + _(lecture) + "."
        else:
            txt = _("%d × %d pixels, carte fixe.") % (w, h)
        if self.page["trop_long"]:
            txt += _("\n⚠ Le message est très long : raccourcissez-le pour qu'il reste lisible.")
        if not p["message"].strip() and not p["titre"].strip():
            txt += _("\n⚠ La carte n'a pas de texte : choisissez un vœu à l'onglet Vœu.")
        if p["fond"] == "fichier" and not p["fond_fichier"] and "fichier" not in self.fonds:
            txt += _("\n⚠ Choisissez une photo à l'onglet Arrière-plan.")
        if p["visage"] == "fichier" and not p["visage_fichier"] and "fichier" not in self.brutes:
            txt += _("\n⚠ Choisissez une photo à l'onglet Personnage.")
        elif p["visage"] != "dessin" and not scenes.scene(p["scene"])[3]:
            txt += _("\nCette histoire n'a pas de personnage : la photo n'y apparaît pas.")
        if core.LIEN_ALERTE:
            txt += "\n⚠ " + _(core.LIEN_ALERTE)
        if self.collection.alerte:
            txt += "\n⚠ " + self.collection.alerte
        return txt

    def _start_play(self):
        if self.play_timer:
            GLib.source_remove(self.play_timer)
            self.play_timer = None
        if self.playing and self.p["animee"] and self.images:
            self.frame %= len(self.images)
            self.play_timer = GLib.timeout_add(self.images[self.frame][1], self._tick)
        self.play_btn.set_label(_("⏸ Pause") if self.playing else _("▶ Lecture"))

    def _tick(self):
        self.play_timer = None
        self.frame = (self.frame + 1) % len(self.images)
        self.area.queue_draw()
        self._start_play()
        return False

    def _on_play(self, _btn):
        self.playing = not self.playing
        self._start_play()

    def _on_draw(self, area, cr):
        aw, ah = area.get_allocated_width(), area.get_allocated_height()
        if not self.images or self.page is None:
            return
        w, h = self.size
        k = min((aw - 8) / float(w), (ah - 8) / float(h))
        i = self.frame % len(self.images)
        try:
            surf = core.dessiner(self.p, self.polices, self.images[i][0], w, h, self.visage, self.page,
                                 tout_le_texte=not self.p["animee"], echelle=k, fond=self._preparer_fond(k))
        except Exception as e:
            log_error("dessin de l'aperçu")
            self._dire(_("⚠ Aperçu impossible — %s : %s") % (type(e).__name__, e))
            return
        cr.set_source_surface(surf, (aw - surf.get_width()) // 2, (ah - surf.get_height()) // 2)
        cr.paint()
        self.frame_label.set_text(_("Image %d / %d") % (i + 1, len(self.images)) if self.p["animee"] else _("Carte fixe"))

    # ------------------------------------------------------- enregistrer
    def _choisir_fichier(self):
        ext = core.extension(self.p)
        dossier = self.dossier if self.dossier and os.path.isdir(self.dossier) else dossier_perso()
        if dossier == dossier_perso() and not self._dossier_pret():
            dossier = os.path.dirname(dossier)          # refusé : proposer Documents, sans rien créer
        d = Gtk.FileChooserDialog(title=_("Enregistrer la carte"), transient_for=self.dlg,
                                  action=Gtk.FileChooserAction.SAVE)
        d.add_button(_("_Annuler"), Gtk.ResponseType.CANCEL)
        d.add_button(_("_Enregistrer"), Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        d.set_do_overwrite_confirmation(True)
        f = Gtk.FileFilter()                            # le fichier des vœux personnels est dans ce dossier :
        f.set_name(_("Cartes") + " (GIF, WebP, JPEG, PNG)")      # ne pas le montrer, pour ne pas l'écraser
        for e in ("gif", "webp", "jpg", "jpeg", "png"):
            f.add_pattern("*." + e)
            f.add_pattern("*." + e.upper())
        d.add_filter(f)
        d.set_current_folder(dossier)
        d.set_current_name(os.path.basename(core.nom_libre(os.path.join(dossier, core.nom_fichier(self.p, ext)))))
        ok = d.run() == Gtk.ResponseType.OK
        chemin = d.get_filename() if ok else None
        d.destroy()
        if not chemin:
            return None
        if not chemin.lower().endswith((ext, ".jpeg") if ext == ".jpg" else ext):
            chemin = core.nom_libre(chemin + ext)       # extension ajoutée : ne rien écraser sans demander
        return chemin

    def _enregistrer(self):
        chemin = self._choisir_fichier()
        if not chemin:
            return
        self._pause_minuteurs()
        suivi = Progression(NOM + _(" — création"), self.dlg)
        try:
            enregistrer(core.normalize(self.p), self.visage, chemin, suivi.pas, suivi.etape, self.fond_brut())
            self.dossier = os.path.dirname(chemin)
            self.dernier_fichier = chemin
            message = _("✔ Carte enregistrée : %s (%s).") % (os.path.basename(chemin), poids(chemin))
        except Annule:
            chemin, message = None, _("Création annulée : rien n'a été enregistré.")
        except Exception as e:
            log_error("enregistrement de la carte")
            chemin, message = None, _("⚠ Carte non enregistrée : %s") % e
        finally:
            suivi.close()
        self._dire(message)
        if chemin:
            self.voir_btn.show()
            self.copier_btn.show()
        self.dlg.present()                              # sinon la fenêtre de GIMP peut passer devant
        self._start_play()

    def _pause_minuteurs(self):
        if self.timer:                                  # un réglage vient de changer : l'appliquer d'abord
            GLib.source_remove(self.timer)
            self._refresh()
        if self.play_timer:
            GLib.source_remove(self.play_timer)
            self.play_timer = None

    def _fermer(self):
        self._pause_minuteurs()
        if self.vignettes_timer:
            GLib.source_remove(self.vignettes_timer)
            self.vignettes_timer = None
        self.dlg.destroy()

    def run(self):
        """Vrai si l'utilisateur veut la carte dans GIMP. Enregistrer laisse la fenêtre ouverte."""
        while True:
            resp = self.dlg.run()
            if resp == self.ENREGISTRER:
                self._enregistrer()
                continue
            self._fermer()
            return resp == self.OUVRIR


# --------------------------------------------------------------------------
# Greffon
# --------------------------------------------------------------------------
class CartesDeVoeux(Gimp.PlugIn):
    def do_query_procedures(self):
        return [PROC]

    def do_set_i18n(self, name):
        return False

    def do_create_procedure(self, name):
        i18n.choisir()
        proc = Gimp.ImageProcedure.new(self, name, Gimp.PDBProcType.PLUGIN, self.run, None)
        proc.set_image_types("*")
        proc.set_sensitivity_mask(Gimp.ProcedureSensitivityMask.ALWAYS)      # même sans image ouverte
        proc.set_menu_label(_("Cartes de _vœux…"))
        proc.add_menu_path("<Image>/File/Create")
        proc.set_documentation(
            _("Cartes de vœux animées ou fixes"),
            _("Petites histoires du Nouvel An, avec des vœux classés par catégorie et par ton, et le visage "
            "d'un proche si on le souhaite. Enregistre en GIF, WebP, JPEG ou PNG. Version %s.") % VERSION, name)
        proc.set_attribution("Miguel", "Miguel", "2026")
        rw = GObject.ParamFlags.READWRITE
        proc.add_string_argument("settings", _("_Réglages"), _("Réglages au format JSON (vide : derniers réglages)"), "", rw)
        proc.add_string_argument("output", _("_Fichier"), _("Fichier à créer, sans la fenêtre : .gif, .webp, .jpg ou .png"),
                                 "", rw)
        return proc

    def run(self, procedure, run_mode, image, drawables, config, run_data):
        i18n.choisir()

        def fail(msg):
            return procedure.new_return_values(Gimp.PDBStatusType.EXECUTION_ERROR, GLib.Error(NOM + " : " + msg))

        def fini(statut=Gimp.PDBStatusType.SUCCESS):
            return procedure.new_return_values(statut, GLib.Error())

        versions = [VERSION, core.VERSION, scenes.VERSION, styles.VERSION, i18n.VERSION]
        if len(set(versions)) > 1:       # dossier recopié à moitié
            return fail(_("le dossier du greffon mélange les versions %s. Supprimez tout le dossier "
                        "cartes-de-voeux, recopiez le nouveau, puis relancez GIMP.")
                        % ", ".join(versions))
        derniers = load_json(LAST_FILE, {})
        if run_mode != Gimp.RunMode.INTERACTIVE:
            return self._sans_fenetre(config, derniers, fail, fini)

        carte, photo = read_params(image) if image is not None else (None, None)
        params = carte if carte is not None else dict(derniers, **({"prenom": ""} if derniers else {}))
        if "langue" not in params:                      # première fois : la langue de GIMP ; cartes 1.0 et 1.1 : français
            params["langue"] = "fr" if params else i18n.langue()
        params["langue"] = core.normalize(params)["langue"]
        try:
            collection = charger_voeux(params["langue"])
            if not collection.fetes or not collection.voeux:
                raise ValueError("aucun vœu")
        except Exception:
            log_error("lecture des vœux")
            return fail(_("le fichier voeux.json manque ou est abîmé. Recopiez tout le dossier cartes-de-voeux."))
        params.setdefault("message", next(v["texte"] for v in collection.voeux if not v["perso"]))
        params.setdefault("titre", collection.fetes[0]["titres"][0])
        calque, nom_calque = None, ""
        if image is not None and carte is None:
            try:
                sel = list(image.get_selected_layers())
            except Exception:
                sel = list(drawables or [])
            if len(sel) == 1:
                nom_calque = sel[0].get_name()
                calque = (lambda l: lambda: core.reduire(read_surface(l), core.PHOTO_MAX * 2))(sel[0])
        calques, choisi = calques_ouverts(image), 0
        if carte is None:                               # le calque sélectionné, sauf s'il sert déjà de visage
            rangs = [i for i, c in enumerate(calques) if c[2] is not None and nom_calque and
                     c[2].get_id() == sel[0].get_id()]
            choisi = rangs[0] if rangs else 0
        dlg = Dialogue(params, collection, calque, nom_calque, photo,
                       image.get_name() if carte is not None else None, derniers.get("dossier", ""),
                       calques, choisi, read_fond(image) if carte is not None else None)
        ouvrir = dlg.run()
        p, visage = core.normalize(public(dlg.p)), dlg.visage
        save_json(LAST_FILE, dict(p, prenom="", visage="dessin" if p["visage"] == "calque" else p["visage"],
                                  fond="dessin" if p["fond"] == "calque" else p["fond"],
                                  dossier=dlg.dossier))
        if not ouvrir:
            return fini(Gimp.PDBStatusType.CANCEL if dlg.dernier_fichier is None else Gimp.PDBStatusType.SUCCESS)

        suivi = Progression(NOM + _(" — création"))
        groupe = False
        try:
            # la photo d'origine et le placement de l'ovale sont gardés, pour pouvoir les reprendre
            brute, fond = dlg.brutes.get(p["visage"]), dlg.fond_brut()
            if carte is not None:
                image.undo_group_start()
                groupe = True
                mettre_a_jour(image, p, visage, suivi.pas, fond)
                write_params(image, p, brute)
                write_fond(image, p, fond)
            else:
                image = nouvelle_image(p, visage, suivi.pas, fond)
                write_params(image, p, brute)
                write_fond(image, p, fond)
                image.undo_enable()
                Gimp.Display.new(image)
        except Annule:
            return fini(Gimp.PDBStatusType.CANCEL)
        except Exception as e:
            log_error("création de la carte")
            return fail(_("%s: %s. Détail dans %s, dossier de profil de GIMP.") % (type(e).__name__, e, LOG_FILE))
        finally:
            if groupe:
                image.undo_group_end()
            suivi.close()
            Gimp.displays_flush()
        return fini()

    def _sans_fenetre(self, config, derniers, fail, fini):
        """Appel depuis un script : réglages en JSON, et le fichier à créer."""
        try:
            reglages = dict(derniers)
            extra = config.get_property("settings")
            if extra:
                extra = json.loads(extra)
                if not isinstance(extra, dict):
                    raise ValueError(_("un objet JSON est attendu"))
                reglages.update(extra)
        except Exception as e:
            log_error("lecture des arguments")
            return fail(_("réglages illisibles (%s).") % e)
        chemin = config.get_property("output") or ""
        ext = os.path.splitext(chemin)[1].lower().replace(".jpeg", ".jpg")
        if ext in (".gif", ".webp"):
            reglages.update(animee=True, fichier_anime=ext[1:])
        elif ext in (".jpg", ".png"):
            reglages.update(animee=False, fichier_fixe=ext[1:])
        else:
            return fail(_("indiquez dans « output » un fichier .gif, .webp, .jpg ou .png."))
        p = core.normalize(public(reglages))
        try:
            Gimp.fonts_refresh()                        # en mode console, les polices ne sont pas prêtes
        except Exception:
            pass
        try:
            visage = None
            if p["visage"] == "fichier":
                visage = core.preparer_visage(charger_photo(p["visage_fichier"]), p)
            fond = charger_photo(p["fond_fichier"], core.FOND_MAX) if p["fond"] == "fichier" else None
            enregistrer(p, visage, chemin, fond=fond)
        except Exception as e:
            log_error("enregistrement sans fenêtre")
            return fail(str(e))
        return fini()


Gimp.main(CartesDeVoeux.__gtype__, sys.argv)
