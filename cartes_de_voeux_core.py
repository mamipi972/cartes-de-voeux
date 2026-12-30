# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
"""
Moteur du greffon « Cartes de vœux » pour GIMP 3.

Indépendant de GIMP : bibliothèque standard et pycairo seulement. Il contient les réglages,
la collection de vœux (fournie + personnelle), la mise en page et le rendu d'un instant.
Les histoires dessinées sont dans cartes_de_voeux_scenes.py.

Essai hors de GIMP :
    python3 cartes_de_voeux_core.py saut carre sortie.png [seconde]
"""
import datetime
import json
import math
import os
import random
import re
import sys
import unicodedata

import cairo

import cartes_de_voeux_scenes as sc
from cartes_de_voeux_i18n import tr as _
import cartes_de_voeux_styles as styles

VERSION = "1.4"
MENTIONS = {"fr": "Réalisé dans GIMP 3", "en": "Made with GIMP 3"}      # en bas de la carte, selon sa langue
FICHIER_LIEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lien-video.txt")

# --------------------------------------------------------------------------
# Réglages : une valeur d'origine par clé ; son type sert de référence
# --------------------------------------------------------------------------
DEFAULTS = {
    "scene": "saut",
    "animee": True,                    # animée (GIF, WebP) ou fixe (JPEG, PNG)
    "fete": "nouvel-an",
    "langue": "fr",                    # langue des vœux et de la carte ; celle de la fenêtre suit GIMP
    "categorie": "",                   # vide : toutes
    "ton": "",                         # vide : tous
    "adresse": "",                     # vide : peu importe ; tu ; vous
    "titre": "Bonne année {annee} !",
    "prenom": "",
    "message": "",
    "signature": "",
    "annee_auto": True,
    "annee": 2027,
    "style": "aplat",                  # style de dessin : voir cartes_de_voeux_styles.py
    "palette": "auto",                 # auto : la palette conseillée pour l'histoire
    "fond": "dessin",                  # arrière-plan : dessin, calque, fichier
    "fond_fichier": "",
    "fond_zoom": 100,                  # % ; 100 : la photo couvre juste la carte
    "fond_x": 50,                      # 0 : bord gauche de la photo ; 100 : bord droit
    "fond_y": 50,                      # 0 : haut de la photo ; 100 : bas
    "fond_flou": 0,                    # % ; 100 : flou de 5 % du petit côté de la carte
    "fond_voile": 50,                  # % ; voile de la couleur du ciel, plus dense sous le texte
    "fond_decor": False,               # garder aussi le sol et le décor dessinés
    "ecriture": "manuscrite",
    "police_titre": "",
    "police_texte": "",
    "taille_texte": 100,               # % de la taille calculée
    "visage": "dessin",                # dessin, calque, fichier
    "visage_fichier": "",
    "ajuster": False,                  # décoché : les quatre réglages suivants sont ignorés
    "visage_taille": 100,              # %
    "visage_angle": 0,                 # degrés
    "visage_x": 0,                     # % de la hauteur de la tête
    "visage_y": 0,
    "ovale": False,                    # découper un ovale dans une photo non détourée
    "ovale_x": 50,                     # % de la largeur de la photo
    "ovale_y": 40,                     # % de la hauteur de la photo
    "ovale_taille": 45,                # largeur de l'ovale, % de la largeur de la photo
    "allure": False,                   # décoché : chapeau et couleurs d'origine
    "chapeau": True,
    "peau": "#f3c9a5",
    "cheveux": "#5b3a29",
    "tenue": "#e4572e",
    "format": "carre",
    "cote": 540,                       # petit côté d'une carte animée, en pixels
    "cote_fixe": 1080,                 # petit côté d'une carte fixe, en pixels
    "duree": 6.0,                      # secondes d'animation, sans la pause de lecture
    "delai": 80,                       # ms par image
    "fichier_anime": "gif",
    "fichier_fixe": "jpg",
    "mention": True,                   # « Réalisé dans GIMP 3 » en bas de la carte
    "boucles": 0,                      # 0 : sans fin ; 1, 2 ou 3 lectures puis arrêt sur la dernière image
    "gif_leger": False,                # GIF plus petit, mais nettement plus long à créer
}

# Bornes : la fenêtre et normalize() les lisent ici
BORNES = {
    "annee": (1900, 2999), "taille_texte": (50, 150), "visage_taille": (40, 250),
    "visage_angle": (-180, 180), "visage_x": (-60, 60), "visage_y": (-60, 60),
    "ovale_x": (0, 100), "ovale_y": (0, 100), "ovale_taille": (5, 100), "duree": (3.0, 12.0),
    "fond_zoom": (100, 400), "fond_x": (0, 100), "fond_y": (0, 100), "fond_flou": (0, 100), "fond_voile": (0, 100),
}

# Une case décochée remet ces réglages à leur valeur d'origine dans la carte, sans les oublier
GROUPES = {"ajuster": ("visage_taille", "visage_angle", "visage_x", "visage_y"),
           "allure": ("chapeau", "peau", "cheveux", "tenue")}

FORMATS = [("carre", "Carré (1:1) — Instagram, WhatsApp", 1.0),
           ("vertical", "Vertical (9:16) — stories, téléphone", 9 / 16.0),
           ("paysage", "Paysage (16:9) — courriel, ordinateur", 16 / 9.0),
           ("carte", "Carte postale (A6 couchée) — à imprimer", 148 / 105.0)]
COTES = [(360, "Petite (360 px) — fichier léger"), (480, "Moyenne (480 px)"),
         (540, "Grande (540 px)"), (720, "Très grande (720 px) — fichier lourd")]
COTES_FIXES = [(720, "Petite (720 px)"), (1080, "Grande (1080 px) — écran"),
               (1240, "Impression A6 (1240 px, 300 points par pouce)"), (2160, "Très grande (2160 px)")]
DELAIS = [(120, "Légère (8 images par seconde)"), (100, "Moyenne (10 images par seconde)"),
          (80, "Fluide (12 images par seconde)"), (60, "Très fluide (17 images par seconde)")]
FICHIERS_ANIMES = [("gif", "GIF — s'ouvre partout"), ("webp", "WebP — plus léger, plus long à créer")]
BOUCLES = [(0, "Sans fin, avec une pause pour lire"), (1, "Une fois, puis arrêt"),
           (2, "Deux fois, puis arrêt"), (3, "Trois fois, puis arrêt")]
LANGUES = [("fr", "Français"), ("en", "English")]
FICHIERS_FIXES = [("jpg", "JPEG"), ("png", "PNG — sans perte")]
ADRESSES = [("", "Tu ou vous : peu importe"), ("tu", "On se tutoie"), ("vous", "On se vouvoie / plusieurs")]
VISAGES = [("dessin", "Personnage dessiné"), ("calque", "Calque sélectionné dans GIMP"),
           ("fichier", "Photo sur l'ordinateur")]
FONDS = [("dessin", "Décor dessiné de l'histoire"), ("calque", "Calque ouvert dans GIMP"),
         ("fichier", "Photo sur l'ordinateur")]
ECRITURES = [("manuscrite", "Manuscrite"), ("elegante", "Élégante"), ("moderne", "Moderne"),
             ("perso", "Mes polices…")]

# Polices essayées dans l'ordre : Windows, macOS, Linux. La première installée est prise.
POLICES = {
    "manuscrite": (["Segoe Script Bold", "Segoe Script", "Snell Roundhand Bold", "Snell Roundhand",
                    "Brush Script MT Italic", "Brush Script MT", "Z003 Medium Italic", "Z003 Italic", "Z003",
                    "URW Chancery L Medium Italic", "Georgia Bold Italic", "DejaVu Serif Bold Italic"],
                   ["Georgia", "Liberation Serif", "DejaVu Serif Book", "DejaVu Serif", "Serif"]),
    "elegante": (["Georgia Bold Italic", "Didot Bold", "P052 Bold Italic", "Liberation Serif Bold Italic",
                  "DejaVu Serif Bold Italic", "Serif Bold Italic"],
                 ["Georgia Italic", "Didot Italic", "P052 Italic", "Liberation Serif Italic",
                  "DejaVu Serif Italic", "Serif Italic"]),
    "moderne": (["Segoe UI Black", "Arial Black", "Avenir Next Heavy", "Comfortaa Bold", "Liberation Sans Bold",
                 "DejaVu Sans Bold", "Sans-serif Bold"],
                ["Segoe UI Semibold", "Avenir Next Medium", "Comfortaa Medium", "Liberation Sans", "DejaVu Sans Book",
                 "DejaVu Sans", "Sans-serif"]),
}
POLICES_CHIFFRES = ["Segoe UI Black", "Arial Black", "Avenir Next Heavy", "Liberation Sans Bold",
                    "DejaVu Sans Bold", "Sans-serif Bold"]

PHOTO_MAX = 512                        # px : grand côté de la photo du visage, une fois préparée
FOND_MAX = 2400                        # px : grand côté de la photo d'arrière-plan gardée en mémoire
FOND_GARDE = 1600                      # px : grand côté de celle gardée dans une carte ouverte dans GIMP
FLOU_MAX = 0.05                        # rayon du flou à 100 %, en part du petit côté de la carte
MOTS_PAR_SECONDE = 3.0                 # vitesse de lecture supposée, pour la pause finale
PAUSE_MIN, PAUSE_MAX = 1.5, 12.0       # secondes : pause sur la dernière image
MENTION_CORPS, MENTION_MINI = 0.026, 11.0      # taille de la mention : part du petit côté, et minimum en px
CORPS_REF = 100.0                      # taille à laquelle les contours des mots sont gardés


class FichierIllisible(Exception):
    """Un fichier de vœux existe mais n'est pas lisible : on n'y touche pas."""


def _nombre(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _proche(v, choix):
    return min(choix, key=lambda c: abs(c - v))


def normalize(p):
    """Complète un dictionnaire de réglages et ramène chaque valeur dans ses bornes."""
    out = dict(DEFAULTS)
    p = dict(p or {})
    # réglages d'une version 1.0 ou 1.1 : les cases « Ajuster » et « Allure » n'existaient pas
    for case, cles in GROUPES.items():
        if case not in p:
            p[case] = any(k in p and p[k] != DEFAULTS[k] for k in cles)
    for k, v in p.items():
        if k.startswith("_"):
            out[k] = v                                   # données privées du greffon
        elif k in DEFAULTS:
            ref = DEFAULTS[k]
            if _nombre(ref) and _nombre(v) and math.isfinite(v):
                out[k] = float(v) if isinstance(ref, float) else int(round(v))
            elif type(ref) is type(v):
                out[k] = v                               # un mauvais type est ignoré
    for k, (lo, hi) in BORNES.items():
        out[k] = min(hi, max(lo, out[k]))
    for k, choix in (("scene", [s[0] for s in sc.SCENES]), ("format", [f[0] for f in FORMATS]),
                     ("palette", ["auto"] + [x[0] for x in sc.PALETTES]),
                     ("style", [x[0] for x in styles.STYLES]), ("langue", [l[0] for l in LANGUES]),
                     ("boucles", [b[0] for b in BOUCLES]), ("adresse", [a[0] for a in ADRESSES]),
                     ("visage", [v[0] for v in VISAGES]), ("fond", [f[0] for f in FONDS]), ("ecriture", [e[0] for e in ECRITURES]),
                     ("fichier_anime", [f[0] for f in FICHIERS_ANIMES]),
                     ("fichier_fixe", [f[0] for f in FICHIERS_FIXES])):
        if out[k] not in choix:
            out[k] = DEFAULTS[k]
    out["cote"] = _proche(out["cote"], [c[0] for c in COTES])
    out["cote_fixe"] = _proche(out["cote_fixe"], [c[0] for c in COTES_FIXES])
    out["delai"] = _proche(out["delai"], [d[0] for d in DELAIS])
    for k in ("peau", "cheveux", "tenue"):
        if not re.match(r"^#[0-9a-fA-F]{6}$", out[k]):
            out[k] = DEFAULTS[k]
    return out


# --------------------------------------------------------------------------
# Année, prénom : ce qui se remplit tout seul dans les textes
# --------------------------------------------------------------------------
def annee_des_voeux(jour=None):
    """L'année à souhaiter : celle qui vient à partir de juillet, celle en cours avant."""
    jour = jour or datetime.date.today()
    return jour.year + 1 if jour.month >= 7 else jour.year


def annee_de(p, jour=None):
    return annee_des_voeux(jour) if p["annee_auto"] else int(p["annee"])


def remplir(texte, p, jour=None):
    """Remplace {annee}, {annee_passee}, {annee_suivante}, {prenom} et {signature}."""
    an = annee_de(p, jour)
    prenom, signature = p["prenom"].strip(), p["signature"].strip()
    if not prenom:                                       # « Bonne année, {prenom} ! » -> « Bonne année ! »
        debut = texte.lstrip().startswith("{prenom}")
        texte = re.sub(r"[ ,\u00a0]*\{prenom\}", "", texte)
        if debut:
            texte = re.sub(r"^[\s,]+", "", texte)
            texte = texte[:1].upper() + texte[1:]
    for cle, val in (("{annee_passee}", an - 1), ("{annee_suivante}", an + 1), ("{annee}", an),
                     ("{prenom}", prenom), ("{signature}", signature)):
        texte = texte.replace(cle, str(val))
    return texte


def annees_en_clair(texte, p, jour=None):
    """{annee} -> 2027 : ce que l'utilisateur lit et modifie dans la fenêtre."""
    an = annee_de(p, jour)
    return (texte.replace("{annee_passee}", str(an - 1)).replace("{annee_suivante}", str(an + 1))
            .replace("{annee}", str(an)))


def annees_en_repere(texte, p, jour=None):
    """2027 -> {annee} : un vœu gardé cette année restera juste l'an prochain."""
    an = annee_de(p, jour)
    for n, cle in ((an - 1, "{annee_passee}"), (an + 1, "{annee_suivante}"), (an, "{annee}")):
        texte = re.sub(r"(?<!\d)%d(?!\d)" % n, cle, texte)
    return texte


def textes(p, jour=None):
    """(titre, salutation, message, signature) tels qu'ils seront écrits."""
    prenom = p["prenom"].strip()
    deja = "{prenom}" in p["titre"] or "{prenom}" in p["message"]
    salut = prenom + "," if prenom and not deja and p["message"].strip() else ""
    message = remplir(p["message"], p, jour).strip()
    signature = "" if "{signature}" in p["message"] else p["signature"].strip()
    return remplir(p["titre"], p, jour).strip(), salut, message, signature


# --------------------------------------------------------------------------
# Mention de l'auteur et lien vers la vidéo
# --------------------------------------------------------------------------
_YOUTUBE = re.compile(r"^https?://(?:www\.|m\.)?(?:youtu\.be/|youtube\.com/(?:watch\?(?:[^#\s]*&)?v=|shorts/|live/|embed/))"
                      r"([\w-]{11})(?![\w-])")


def lire_lien(chemin=FICHIER_LIEN):
    """
    (adresse, alerte) d'après lien-video.txt. Une adresse YouTube est ramenée à sa forme courte,
    sans les paramètres de suivi. Pas d'adresse : ("", "").
    """
    try:
        with open(chemin, encoding="utf-8-sig") as f:
            lignes = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    except (OSError, UnicodeDecodeError):
        return "", ""
    if not lignes:
        return "", ""
    adresse = lignes[-1]
    m = _YOUTUBE.match(adresse)
    if m:
        return "https://youtu.be/" + m.group(1), ""
    if re.match(r"^https://[^\s<>\"]+\.[^\s<>\"]+$", adresse):
        return adresse, ""
    return "", "L'adresse écrite dans lien-video.txt n'est pas reconnue : elle doit commencer par https://"


LIEN, LIEN_ALERTE = lire_lien()


def message_a_envoyer(p, jour=None):
    """Texte à coller avec la carte : lui seul peut porter un lien cliquable, pas une image."""
    titre = remplir(p["titre"], p, jour).strip()
    if p["langue"] == "en":
        credit = "Card made with “Cartes de vœux”, a GIMP plug-in by Miguel" + (": " + LIEN if LIEN else ".")
    else:
        credit = "Carte créée avec « Cartes de vœux », greffon GIMP par Miguel" + (" : " + LIEN if LIEN else ".")
    return (titre + "\n\n" if titre else "") + credit


# --------------------------------------------------------------------------
# Vœux : la collection fournie, et le fichier personnel qui n'est jamais écrasé
# --------------------------------------------------------------------------
_TU = re.compile(r"\b(tu|te|toi|ton|ta|tes|tien|tienne|tiens|tiennes)\b|\bt['’]", re.I)
_VOUS = re.compile(r"\b(vous|votre|vos|vôtre|vôtres|portez|ouvrez|gardez|prenez|recevez)\b", re.I)


def adresse_de(texte):
    """« tu », « vous » ou « » (convient dans les deux cas), d'après les mots du vœu."""
    if _TU.search(texte):
        return "tu"
    return "vous" if _VOUS.search(texte) else ""


def _lire_json(chemin):
    try:
        with open(chemin, encoding="utf-8-sig") as f:
            d = json.load(f)
    except ValueError as e:
        raise FichierIllisible("%s : %s" % (os.path.basename(chemin), e))
    if not isinstance(d, dict):
        raise FichierIllisible("%s : le fichier doit commencer par une accolade." % os.path.basename(chemin))
    return d


class Collection:
    """Tous les vœux disponibles : ceux du greffon et ceux de l'utilisateur, fusionnés."""

    def __init__(self, officiel, perso=None, langue="fr"):
        self.chemin_perso = perso
        self.langue = langue
        self.favoris = set()                             # (fête, texte) des vœux marqués ♥
        self.alerte = ""                                 # à montrer : fichier personnel illisible
        d = _lire_json(officiel)
        self.version = str(d.get("version", "?"))
        self.tons = [(t["id"], t["nom"]) for t in d.get("tons", [])]
        self.fetes, self.voeux = [], []                  # voeux : dictionnaires, perso en plus
        self._ajouter(d, False)
        if perso and os.path.exists(perso):
            try:
                self._ajouter(_lire_json(perso), True)
            except (FichierIllisible, OSError) as e:
                self.alerte = _("Votre fichier de vœux personnels est illisible ; il n'a pas été touché. "
                                "Corrigez-le ou renommez-le. Détail : %s") % e
        garnies = {v["fete"] for v in self.voeux}        # pas de fête vide dans cette langue
        self.fetes = [f for f in self.fetes if f["id"] in garnies]

    def _ajouter(self, d, perso):
        for t in d.get("tons", []) if perso else []:
            if isinstance(t, dict) and t.get("id") and t["id"] not in [x[0] for x in self.tons]:
                self.tons.append((t["id"], t.get("nom", t["id"])))
        for f in d.get("favoris", []) if perso and isinstance(d.get("favoris"), list) else []:
            if isinstance(f, dict) and isinstance(f.get("texte"), str):
                self.favoris.add((f.get("fete"), f["texte"]))
        for f in d.get("fetes", []):
            if not isinstance(f, dict) or not f.get("id"):
                continue
            fete = next((x for x in self.fetes if x["id"] == f["id"]), None)
            if fete is None:
                fete = dict(id=f["id"], nom=f.get("nom", f["id"]), titres=[], categories=[])
                self.fetes.append(fete)
            fete["titres"] += [t for t in f.get("titres", []) if isinstance(t, str) and t not in fete["titres"]]
            for c in f.get("categories", []):
                if isinstance(c, dict) and c.get("id") and c["id"] not in [x[0] for x in fete["categories"]]:
                    fete["categories"].append((c["id"], c.get("nom", c["id"])))
            for v in f.get("voeux", []):
                if not isinstance(v, dict) or not isinstance(v.get("texte"), str) or not v["texte"].strip():
                    continue
                if perso and v.get("langue", "fr") != self.langue:
                    continue
                cat, ton = str(v.get("categorie", "divers")), str(v.get("ton", ""))
                if cat not in [x[0] for x in fete["categories"]]:
                    fete["categories"].append((cat, cat.capitalize()))
                self.voeux.append(dict(fete=f["id"], categorie=cat, ton=ton, texte=v["texte"].strip(),
                                       adresse=adresse_de(v["texte"]), perso=perso))

    def fete(self, cle):
        return next((f for f in self.fetes if f["id"] == cle), self.fetes[0])

    def est_favori(self, v):
        return (v["fete"], v["texte"]) in self.favoris

    def chercher(self, fete, categorie="", ton="", adresse="", mots="", favoris=False):
        """Vœux qui répondent à tous les filtres ; les vœux personnels d'abord."""
        cherches = [sans_accent(m) for m in mots.split()]
        out = []
        for v in self.voeux:
            if (v["fete"] == fete and (not categorie or v["categorie"] == categorie)
                    and (not ton or v["ton"] == ton) and (not favoris or self.est_favori(v))
                    and (not adresse or v["adresse"] in ("", adresse))):
                if cherches:
                    s = sans_accent(v["texte"])
                    if not all(m in s for m in cherches):
                        continue
                out.append(v)
        return sorted(out, key=lambda v: not v["perso"])


def sans_accent(s):
    s = s.lower().replace("œ", "oe").replace("æ", "ae").replace("’", "'")
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def _ecrire_perso(chemin, d):
    """Écrit à côté puis remplace d'un coup, en gardant l'état précédent dans un .bak."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    if os.path.exists(chemin):
        with open(chemin, "rb") as a, open(chemin + ".bak", "wb") as b:
            b.write(a.read())
    os.replace(tmp, chemin)


def _ouvrir_perso(chemin):
    """Contenu du fichier personnel, ou un contenu neuf. Illisible : on lève, on n'écrase pas."""
    if os.path.exists(chemin):
        return _lire_json(chemin)
    return {"lisezmoi": "Vos vœux personnels et vos favoris pour le greffon Cartes de vœux. Aucune mise à "
                        "jour du greffon ou de GIMP ne touche à ce fichier.", "format": 1}


def basculer_favori(chemin, fete, texte):
    """Marque un vœu comme favori, ou l'enlève des favoris. Renvoie le nouvel état."""
    d = _ouvrir_perso(chemin)
    liste = d.setdefault("favoris", [])
    if not isinstance(liste, list):
        raise FichierIllisible("%s : « favoris » doit être une liste." % os.path.basename(chemin))
    reste = [f for f in liste if not (isinstance(f, dict) and (f.get("fete"), f.get("texte")) == (fete, texte))]
    ajoute = len(reste) == len(liste)
    d["favoris"] = reste + ([{"fete": fete, "texte": texte}] if ajoute else [])
    _ecrire_perso(chemin, d)
    return ajoute


def ajouter_voeu(chemin, fete, categorie, ton, texte, langue="fr"):
    """Ajoute un vœu au fichier personnel. False s'il y était déjà."""
    texte = " ".join(texte.split())
    if not texte:
        raise ValueError(_("Le message est vide : écrivez d'abord votre vœu."))
    d = _ouvrir_perso(chemin)
    fetes = d.setdefault("fetes", [])
    if not isinstance(fetes, list):
        raise FichierIllisible("%s : « fetes » doit être une liste." % os.path.basename(chemin))
    bloc = next((f for f in fetes if isinstance(f, dict) and f.get("id") == fete), None)
    if bloc is None:
        bloc = {"id": fete, "voeux": []}
        fetes.append(bloc)
    voeux = bloc.setdefault("voeux", [])
    if any(isinstance(v, dict) and v.get("texte") == texte for v in voeux):
        return False
    voeu = {"categorie": categorie or "divers", "ton": ton, "texte": texte}
    if langue != "fr":
        voeu["langue"] = langue
    voeux.append(voeu)
    _ecrire_perso(chemin, d)
    return True


def supprimer_voeu(chemin, fete, texte):
    d = _lire_json(chemin)
    n = 0
    for f in d.get("fetes", []):
        if isinstance(f, dict) and f.get("id") == fete:
            avant = f.get("voeux", [])
            f["voeux"] = [v for v in avant
                          if not (isinstance(v, dict) and str(v.get("texte", "")).strip() == texte)]
            n += len(avant) - len(f["voeux"])
    if n:
        if isinstance(d.get("favoris"), list):           # un vœu effacé n'est plus un favori
            d["favoris"] = [f for f in d["favoris"] if not (isinstance(f, dict) and f.get("texte") == texte)]
        _ecrire_perso(chemin, d)
    return n > 0


def surprise(p, collection, tirage=random):
    """Une histoire, un titre et un vœu au hasard, dans la catégorie et le ton choisis."""
    q = dict(p)
    q["scene"] = tirage.choice([s[0] for s in sc.SCENES if s[0] != p["scene"]])
    voeux = collection.chercher(p["fete"], p["categorie"], p["ton"], p["adresse"])
    autres = [v for v in voeux if v["texte"] != p["message"]] or voeux
    if autres:
        q["message"] = tirage.choice(autres)["texte"]
    titres = [t for t in collection.fete(p["fete"])["titres"] if p["prenom"].strip() or "{prenom}" not in t]
    if titres:
        q["titre"] = tirage.choice(titres)
    return q


# --------------------------------------------------------------------------
# Contours des mots. Le greffon remplace `contour_mot` par le moteur texte de GIMP
# (PangoCairo est absent de GIMP 3 sous Windows) ; ici, une version cairo pour les essais.
# --------------------------------------------------------------------------
def contour_mot_cairo(mot, police):
    """(tracé à la taille CORPS_REF, ligne de base à y = 0 ; avance horizontale)."""
    # surface sans bords : sur une image d'un pixel, cairo coupe la fin des mots très longs
    c = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
    famille = re.sub(r"\b(Bold|Italic|Medium|Book|Black|Semibold|Heavy)\b", "", police).strip() or "Sans"
    c.select_font_face(famille,
                       cairo.FONT_SLANT_ITALIC if "Italic" in police else cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if re.search("Bold|Black|Heavy", police) else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(CORPS_REF)
    c.text_path(mot)
    return list(c.copy_path()), c.text_extents(mot)[4]


contour_mot = contour_mot_cairo
_MOTS = {}


def mot_de(mot, police):
    cle = (contour_mot, mot, police)
    if cle not in _MOTS:
        if len(_MOTS) > 3000:
            _MOTS.clear()
        _MOTS[cle] = contour_mot(mot, police)
    return _MOTS[cle]


def espace_de(police):
    return max(CORPS_REF * 0.12, mot_de("n n", police)[1] - mot_de("nn", police)[1])


def tracer(c, segments):
    for genre, pts in segments:
        if genre == cairo.PATH_MOVE_TO:
            c.move_to(*pts)
        elif genre == cairo.PATH_LINE_TO:
            c.line_to(*pts)
        elif genre == cairo.PATH_CURVE_TO:
            c.curve_to(*pts)
        else:
            c.close_path()


def insecables(s):
    """Espaces à ne pas couper : devant ! ? : ; » et après «."""
    s = re.sub(r"[ \u00a0]+([!?:;»%])", "\u00a0\\1", s)
    return re.sub(r"«[ \u00a0]+", "«\u00a0", s)


def couper(texte, police, corps, large):
    """Lignes de mots [(mot, x, avance)] tenant dans `large`, pour un corps donné."""
    k = corps / CORPS_REF
    esp = espace_de(police) * k
    lignes = []
    for para in texte.split("\n"):
        ligne, x = [], 0.0
        for mot in insecables(para).split(" "):
            if not mot:
                continue
            av = mot_de(mot, police)[1] * k
            if ligne and x + esp + av > large:
                lignes.append((ligne, x))
                ligne, x = [], 0.0
            if ligne:
                x += esp
            ligne.append((mot, x, av))
            x += av
        lignes.append((ligne, x))
    return [l for l in lignes if l[0]]


# --------------------------------------------------------------------------
# Composition : où va le texte, où va l'action
# --------------------------------------------------------------------------
def taille_carte(p):
    """(largeur, hauteur) en pixels, toujours paires."""
    ratio = next(f[2] for f in FORMATS if f[0] == p["format"])
    cote = p["cote"] if p["animee"] else p["cote_fixe"]
    w, h = (cote * ratio, cote) if ratio >= 1 else (cote, cote / ratio)
    return int(round(w / 2.0)) * 2, int(round(h / 2.0)) * 2


def composition(W, H):
    """Zone du texte (x, y, l, h) et cadre de l'action (centre x, sol y, unité, W, H)."""
    if W / float(H) > 1.2:
        texte = (0.045 * W, 0.08 * H, 0.45 * W, 0.80 * H)
        cadre = (0.75 * W, 0.90 * H, min(0.0052 * W, 0.0080 * H), W, H)
    elif W / float(H) < 0.8:
        texte = (0.07 * W, 0.075 * H, 0.86 * W, 0.355 * H)
        cadre = (0.5 * W, 0.90 * H, min(0.0092 * W, 0.0046 * H), W, H)
    else:
        texte = (0.05 * W, 0.035 * H, 0.90 * W, 0.415 * H)
        cadre = (0.5 * W, 0.93 * H, 0.0047 * H, W, H)
    return texte, cadre


def mise_en_page(p, polices, W, H, jour=None):
    """
    Place chaque mot. Renvoie {mots, corps, trop_long}. Chaque mot : (rôle, rang, mot, police, corps,
    x, ligne de base). La plus grande taille qui tient dans la zone est retenue.
    """
    (zx, zy, zl, zh), _cadre = composition(W, H)
    titre, salut, message, signature = textes(p, jour)
    voulu = p["taille_texte"] / 100.0
    petit = min(W, H)
    corps = petit * 0.062 * voulu
    mini = petit * 0.030
    while True:
        blocs = []
        haut = 0.0
        ok = True
        if titre:
            ct = corps * (1.95 if message else 2.6)
            while ct > mini:
                l = couper(titre, polices["titre"], ct, zl)
                # deux lignes : pas de mot seul sur la première (« Bonne / année 2027 ! »)
                joli = len(l) == 1 or l[0][1] >= 0.75 * l[-1][1] or ct < corps * 1.3
                if len(l) <= 2 and joli and max(x[1] for x in l) <= zl:
                    break
                ct *= 0.94
            blocs.append(("titre", l, polices["titre"], ct, ct * 1.12))
            haut += len(l) * ct * 1.12
        if message:
            corps_txt = ([("salut", salut)] if salut else []) + [("message", message)]
            for role, s in corps_txt:
                l = couper(s, polices["texte"], corps, zl)
                ok = ok and max(x[1] for x in l) <= zl
                blocs.append((role, l, polices["texte"], corps, corps * 1.30))
                haut += len(l) * corps * 1.30
            haut += corps * 0.45
        if signature:
            l = couper(signature, polices["titre"], corps * 1.15, zl)
            blocs.append(("signature", l, polices["titre"], corps * 1.15, corps * 1.45))
            haut += len(l) * corps * 1.45 + corps * 0.35
        if (ok and haut <= zh) or corps <= mini:
            break
        corps = max(mini, corps * 0.96)
    y = zy + max(0.0, (zh - haut) / 2.0)
    mots, rang = [], 0
    precedent = None
    for role, lignes, police, cc, pas in blocs:
        if role in ("salut", "message") and precedent == "titre":
            y += corps * 0.45
        if role == "signature":
            y += corps * 0.35
        for ligne, large in lignes:
            x0 = zx + (zl - large) / 2.0
            if role == "signature":
                x0 = zx + zl - large - corps * 0.6 if W / float(H) <= 1.2 else x0
            for mot, x, av in ligne:
                mots.append((role, rang, mot, police, cc, x0 + x, y + cc * 0.88, av))
                rang += 1
            y += pas
        precedent = role
    return {"mots": mots, "corps": corps, "trop_long": haut > zh * 1.02,
            "nb_mots": len((message + " " + salut).split())}


# --------------------------------------------------------------------------
# Déroulé : quand chaque mot arrive, combien d'images, quelle pause
# --------------------------------------------------------------------------
def calendrier(page, evenement):
    """Instant d'arrivée de chaque mot (temps de l'histoire, 0 à DUREE_ECRITE)."""
    nb = max(1, sum(1 for m in page["mots"] if m[0] in ("salut", "message")))
    debut = evenement + 0.55
    pas = min(0.09, max(0.0, (sc.DUREE_ECRITE - 0.9 - debut)) / nb)
    out, i, nt = [], 0, 0
    fin = debut + nb * pas
    for role, _r, *_reste in page["mots"]:
        if role == "titre":
            out.append(evenement + 0.10 * nt)
            nt += 1
        elif role == "signature":
            out.append(fin + 0.15)
        else:
            out.append(debut + pas * i)
            i += 1
    return out


def deroule(p, page):
    """Liste des (temps de l'histoire, durée d'affichage en ms) ; la dernière image reste affichée."""
    if not p["animee"]:
        return [(sc.scene(p["scene"])[6], 0)]
    n = max(2, int(round(p["duree"] * 1000.0 / p["delai"])))
    vitesse = sc.DUREE_ECRITE / p["duree"]
    arrivee = max(calendrier(page, sc.scene(p["scene"])[5]) or [0.0]) / vitesse
    deja_lu = max(0.0, p["duree"] - arrivee)
    pause = min(PAUSE_MAX, max(PAUSE_MIN, 1.0 + page["nb_mots"] / MOTS_PAR_SECONDE - deja_lu))
    images = [(i * p["delai"] / 1000.0 * vitesse, p["delai"]) for i in range(n)]
    images[-1] = (images[-1][0], int(round(pause * 100)) * 10)
    return images


# --------------------------------------------------------------------------
# Visage : une photo prête à être posée sur le cou
# --------------------------------------------------------------------------
def reduire(surf, cote):
    w, h = surf.get_width(), surf.get_height()
    k = min(1.0, cote / float(max(w, h)))
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, int(round(w * k))), max(1, int(round(h * k))))
    c = cairo.Context(out)
    c.scale(out.get_width() / float(w), out.get_height() / float(h))
    c.set_source_surface(surf, 0, 0)
    c.get_source().set_filter(cairo.FILTER_BEST)
    c.paint()
    out.flush()
    return out


def _bornes_visibles(surf):
    """Rectangle des pixels visibles (alpha > 0), ou None."""
    surf.flush()
    w, h, pas = surf.get_width(), surf.get_height(), surf.get_stride()
    data = bytes(surf.get_data())
    lignes = [data[y * pas + 3:y * pas + w * 4:4] for y in range(h)]
    pleines = [y for y, l in enumerate(lignes) if max(l) > 24]
    if not pleines:
        return None
    y0, y1 = pleines[0], pleines[-1]
    x0 = x1 = None
    for x in range(w):
        if max(l[x] for l in lignes[y0:y1 + 1]) > 24:
            x0 = x if x0 is None else x0
            x1 = x
    return x0, y0, x1 + 1, y1 + 1


def est_detouree(surf):
    """Vrai si la photo a des zones transparentes (elle est donc déjà détourée)."""
    s = reduire(surf, 96)
    alpha = bytes(s.get_data())[3::4]
    return sum(1 for a in alpha if a < 40) > len(alpha) * 0.03


def preparer_visage(surf, p):
    """
    Photo réduite et recadrée au plus juste. Si « ovale » est coché, un ovale au bord doux est
    d'abord découpé. None si la photo est entièrement transparente.
    """
    s = reduire(surf, PHOTO_MAX * 2)
    w, h = s.get_width(), s.get_height()
    if p["ovale"]:
        rx = max(4.0, w * p["ovale_taille"] / 200.0)
        ry = rx * 1.30
        cx, cy = w * p["ovale_x"] / 100.0, h * p["ovale_y"] / 100.0
        out = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, int(2 * rx)), max(1, int(2 * ry)))
        c = cairo.Context(out)
        c.save()
        c.translate(rx, ry)
        c.scale(rx, ry)
        g = cairo.RadialGradient(0, 0, 0.955, 0, 0, 0.995)
        g.add_color_stop_rgba(0, 0, 0, 0, 1)
        g.add_color_stop_rgba(1, 0, 0, 0, 0)
        c.restore()
        c.set_source_surface(s, rx - cx, ry - cy)
        m = cairo.Matrix(1 / rx, 0, 0, 1 / ry, -1, -1)
        g.set_matrix(m)
        c.mask(g)
        out.flush()
        s = out
    s = reduire(s, PHOTO_MAX)
    b = _bornes_visibles(s)
    if b is None:
        return None
    x0, y0, x1, y1 = b
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, x1 - x0, y1 - y0)
    c = cairo.Context(out)
    c.set_source_surface(s, -x0, -y0)
    c.paint()
    out.flush()
    return out


# --------------------------------------------------------------------------
# Arrière-plan : une photo recadrée aux proportions de la carte
# --------------------------------------------------------------------------
def jeu_du_cadrage(surf, p, W, H):
    """(échelle, pixels à répartir à gauche et à droite, pixels à répartir en haut et en bas)."""
    w, h = surf.get_width(), surf.get_height()
    k = max(W / float(w), H / float(h)) * p["fond_zoom"] / 100.0
    return k, w * k - W, h * k - H


def _a_la_taille(surf, w, h):
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(out)
    c.scale(w / float(surf.get_width()), h / float(surf.get_height()))
    c.set_source_surface(surf, 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.get_source().set_extend(cairo.EXTEND_PAD)
    c.paint()
    out.flush()
    return out


def flouter(surf, rayon):
    """Flou doux sans NumPy : la photo est réduite par étapes, puis agrandie par étapes."""
    if rayon < 0.5:
        return surf
    w, h = surf.get_width(), surf.get_height()
    tailles = [(w, h)]
    reste = max(1.0, rayon)
    while reste > 1.0:
        k = min(2.0, reste)
        reste /= k
        tailles.append((max(2, int(round(tailles[-1][0] / k))), max(2, int(round(tailles[-1][1] / k)))))
    s = surf
    for t in tailles[1:] + tailles[-2::-1]:
        s = _a_la_taille(s, *t)
    return s


def preparer_fond(surf, p, W, H):
    """Photo recadrée et floutée, de W × H pixels. Les zones transparentes laissent voir le ciel dessiné."""
    k, dx, dy = jeu_du_cadrage(surf, p, W, H)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(out)
    c.translate(-dx * p["fond_x"] / 100.0, -dy * p["fond_y"] / 100.0)
    c.scale(k, k)
    c.set_source_surface(surf, 0, 0)
    c.get_source().set_filter(cairo.FILTER_BEST if k < 1 else cairo.FILTER_GOOD)
    c.get_source().set_extend(cairo.EXTEND_PAD)
    c.paint()
    out.flush()
    return flouter(out, p["fond_flou"] / 100.0 * FLOU_MAX * min(W, H))


# --------------------------------------------------------------------------
# Rendu
# --------------------------------------------------------------------------
def palette_de(p):
    cle = p["palette"] if p["palette"] != "auto" else sc.scene(p["scene"])[4]
    return styles.palette_style(next(x[2] for x in sc.PALETTES if x[0] == cle), p["style"])


def reglages_utiles(p):
    """Réglages avec les groupes décochés remis à leur valeur d'origine."""
    return dict(p, **{k: DEFAULTS[k] for case, cles in GROUPES.items() if not p[case] for k in cles})


def peindre_histoire(surf, p, polices, t, cadre, zone, photo, annee, fond=None):
    """Dessine l'action et son décor sur toute la surface, dans le style choisi."""
    p = reglages_utiles(p)
    W, H = cadre[3], cadre[4]
    pal = palette_de(p)
    cible, bloc = surf, 1.0
    if p["style"] == "pixel":                            # petit dessin, agrandi sans adoucir
        lw, lh = surf.get_width(), surf.get_height()
        bloc = max(1.0, min(lw, lh) / float(styles.PIXELS_PETIT_COTE))
        cible = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(math.ceil(lw / bloc)), int(math.ceil(lh / bloc)))
    kx, ky = surf.get_width() / bloc / float(W), surf.get_height() / bloc / float(H)
    c = styles.contexte(cible, p["style"], cadre[2] * kx, t, pal)

    def ecrire(ctx, mot, x, y, corps):                   # chiffres des histoires, centrés
        seg, av = mot_de(mot, polices["chiffres"])
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(corps / CORPS_REF, corps / CORPS_REF)
        ctx.translate(-av / 2.0, 0)
        tracer(ctx, seg)
        ctx.restore()
        if p["style"] in ("craie", "neon"):              # chiffres pleins : lisibles, sans contour
            teinte = styles._hexa(pal["texte"])
            ctx.set_source_rgb(*teinte)
        elif p["style"] == "crayon":
            ctx.set_source_rgb(0.23, 0.19, 0.27)
        cairo.Context.fill(ctx)

    c.scale(kx, ky)
    c.translate(cadre[0], cadre[1])
    c.scale(cadre[2], cadre[2])
    perso = dict(peau=p["peau"], cheveux=p["cheveux"], tenue=p["tenue"], chapeau=p["chapeau"],
                 photo=photo if p["visage"] != "dessin" else None, photo_taille=p["visage_taille"],
                 photo_angle=p["visage_angle"], photo_x=p["visage_x"], photo_y=p["visage_y"])
    sc.scene(p["scene"])[7](sc.Plateau(c, cadre, t, pal, perso, annee, ecrire, zone,
                                         fond, p["fond_voile"] / 100.0, p["fond_decor"]))
    if cible is not surf:
        cible.flush()
        g = cairo.Context(surf)
        g.scale(bloc, bloc)
        g.set_source_surface(cible, 0, 0)
        g.get_source().set_filter(cairo.FILTER_NEAREST)
        g.get_source().set_extend(cairo.EXTEND_PAD)
        g.paint()


def dessiner(p, polices, t, W, H, photo=None, page=None, decor=True, texte=True, tout_le_texte=False,
             jour=None, echelle=1.0, fond=None):
    """
    Dessine l'instant t (temps de l'histoire) d'une carte de W × H pixels, en ARGB32.
    decor / texte : pour obtenir séparément les deux calques d'une carte fixe.
    fond : photo d'arrière-plan passée par preparer_fond, ou None pour le décor dessiné.
    echelle : l'aperçu garde la mise en page de la carte finale et ne réduit que le dessin.
    """
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, int(round(W * echelle))), max(1, int(round(H * echelle))))
    if decor:
        zone, cadre = composition(W, H)
        zone = ((zone[0] - cadre[0]) / cadre[2], (zone[1] - cadre[1]) / cadre[2],
                (zone[0] + zone[2] - cadre[0]) / cadre[2], (zone[1] + zone[3] - cadre[1]) / cadre[2])
        peindre_histoire(surf, p, polices, t, cadre, zone, photo, annee_de(p, jour), fond)
    if texte:
        c = cairo.Context(surf)
        c.scale(surf.get_width() / float(W), surf.get_height() / float(H))
        pal = palette_de(p)
        page = page or mise_en_page(p, polices, W, H, jour)
        ecrire_texte(c, page, pal, 1e9 if tout_le_texte else t, sc.scene(p["scene"])[5],
                     0.50 if fond is None else 0.80)
        if p["mention"]:
            ecrire_mention(c, pal, polices["chiffres"], W, H, MENTIONS[p["langue"]])
    surf.flush()
    return surf


def ecrire_mention(c, pal, police, W, H, mention):
    """Mention discrète, centrée tout en bas, la même sur toutes les images."""
    mots = mention.split(" ")
    esp = espace_de(police)
    large = sum(mot_de(m, police)[1] for m in mots) + esp * (len(mots) - 1)
    k = min(max(MENTION_MINI, MENTION_CORPS * min(W, H)) / CORPS_REF, 0.90 * W / large)
    c.save()
    c.translate((W - large * k) / 2.0, H - 0.64 * CORPS_REF * k)
    c.scale(k, k)
    # bandeau arrondi : la mention se lit aussi bien sur la neige que sur la ville
    sc.rouler(c, -CORPS_REF * 0.55, -CORPS_REF * 1.02, large + CORPS_REF * 1.10, CORPS_REF * 1.36, CORPS_REF * 0.6)
    c.set_source_rgba(*(sc.hexa(pal["haut"]) + (0.62,)))
    c.fill()
    x = 0.0
    for m in mots:
        seg, av = mot_de(m, police)
        c.save()
        c.translate(x, 0)
        tracer(c, seg)
        c.restore()
        x += av + esp
    c.set_source_rgba(*(sc.hexa(pal["texte"]) + (0.92,)))
    c.fill()
    c.restore()


def ecrire_texte(c, page, pal, t, evenement, force_halo=0.50):
    quand = calendrier(page, evenement)
    halo, encre = sc.hexa(pal["haut"]), sc.hexa(pal["texte"])
    accent = sc.hexa(pal.get("titre", pal["accent"]))
    visibles = []
    for (role, _r, mot, police, corps, x, y, av), debut in zip(page["mots"], quand):
        k = sc.avance(t, debut, 0.45 if role == "titre" else 0.30)
        if k > 0:
            visibles.append((role, mot, police, corps, x, y, av, k))

    def poser(corps, x, y, av, k, role):
        if role == "titre":
            z = 0.6 + 0.4 * sc.rebond(k)
            c.translate(x + av / 2.0, y - corps * 0.3)
            c.scale(z, z)
            c.translate(-av / 2.0, corps * 0.3)
        else:
            c.translate(x, y + (1 - sc.doux(k)) * corps * 0.45)
        c.scale(corps / CORPS_REF, corps / CORPS_REF)

    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for passe in (0, 1):                                 # tous les halos dessous, puis toutes les lettres
        for role, mot, police, corps, x, y, av, k in visibles:
            c.save()
            poser(corps, x, y, av, k, role)
            tracer(c, mot_de(mot, police)[0])
            if passe == 0:
                c.set_source_rgba(*(halo + (force_halo * k,)))
                c.set_line_width(CORPS_REF * 0.15)
                c.stroke()
            else:
                c.set_source_rgba(*((accent if role in ("titre", "signature") else encre) + (sc.doux(k),)))
                c.fill()
            c.restore()


def vignette(cle, W, H, polices, annee, style="aplat", palette="auto"):
    """Petite image d'une histoire pour la galerie : l'action seule, sans texte."""
    p = normalize(dict(scene=cle, style=style, palette=palette))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cadre = (W / 2.0, H * 0.93, H * 0.0082, W, H)
    peindre_histoire(surf, p, polices, sc.scene(cle)[6], cadre, None, None, annee)
    surf.flush()
    return surf


# --------------------------------------------------------------------------
# Fichiers produits
# --------------------------------------------------------------------------
def nom_fichier(p, extension, jour=None):
    """« Carte de voeux 2027 - Marie.gif » : sans caractère refusé par Windows."""
    prenom = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", p["prenom"]).strip(" .")
    prenom = " ".join(prenom.split())[:60]
    return ("Greeting card" if p["langue"] == "en" else "Carte de voeux") + " %d%s%s" % (
        annee_de(p, jour), " - " + prenom if prenom else "", extension)


def nom_libre(chemin):
    """Premier nom libre : carte.gif, carte (2).gif, carte (3).gif…"""
    racine, ext = os.path.splitext(chemin)
    n = 2
    while os.path.exists(chemin):
        chemin = "%s (%d)%s" % (racine, n, ext)
        n += 1
    return chemin


def polices_par_defaut(ecriture="moderne"):
    """Polices pour les essais hors de GIMP (cairo prend un équivalent si elles manquent)."""
    choix = {"manuscrite": ("Z003 Italic", "DejaVu Serif"), "elegante": ("DejaVu Serif Bold Italic", "DejaVu Serif Italic"),
             "moderne": ("DejaVu Sans Bold", "DejaVu Sans")}.get(ecriture, ("DejaVu Sans Bold", "DejaVu Sans"))
    return dict(titre=choix[0], texte=choix[1], chiffres="DejaVu Sans Bold")


def boucles_gif(data, n):
    """
    Nombre de lectures d'un GIF animé : 0 sans fin, sinon n lectures puis arrêt sur la dernière image.
    Le fichier note le nombre de reprises après la première lecture ; sans cette note, il est lu une fois.
    """
    entete = b"\x21\xff\x0bNETSCAPE2.0\x03\x01"
    i = data.find(entete)
    if i >= 0:
        data = data[:i] + data[i + len(entete) + 3:]
    if n == 1:
        return data
    ou = 13 + (3 << ((data[10] & 7) + 1) if data[10] & 0x80 else 0)      # après la palette globale
    return data[:ou] + entete + bytes([max(0, n - 1), 0, 0]) + data[ou:]


def boucles_webp(data, n):
    """Idem pour un WebP animé, où le fichier note directement le nombre de lectures (0 : sans fin)."""
    i = 12
    while i + 8 <= len(data):
        taille = int.from_bytes(data[i + 4:i + 8], "little")
        if data[i:i + 4] == b"ANIM":
            return data[:i + 12] + bytes([n, 0]) + data[i + 14:]
        i += 8 + taille + (taille & 1)
    return data


def extension(p):
    return "." + (p["fichier_anime"] if p["animee"] else p["fichier_fixe"])


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage : python3 cartes_de_voeux_core.py HISTOIRE FORMAT SORTIE.png [SECONDE]\n"
              "Histoires : %s\nFormats : %s" % (", ".join(s[0] for s in sc.SCENES), ", ".join(f[0] for f in FORMATS)))
        sys.exit(2)
    reglages = normalize(dict(scene=sys.argv[1], format=sys.argv[2], animee=False,
                              message="Que cette nouvelle année nous garde proches, en bonne santé et "
                                      "toujours heureux de nous retrouver."))
    larg, haute = taille_carte(reglages)
    seconde = float(sys.argv[4]) if len(sys.argv) > 4 else sc.scene(reglages["scene"])[6]
    dessiner(reglages, polices_par_defaut(reglages["ecriture"]), seconde, larg, haute,
             tout_le_texte=len(sys.argv) < 5).write_to_png(sys.argv[3])
