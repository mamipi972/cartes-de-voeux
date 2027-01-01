![Cartes de vœux, greffon pour GIMP 3](captures/apercu-github.png)

# Cartes de vœux — des cartes animées pour la nouvelle année, dans GIMP 3

*English version: [README.md](README.md)*

**Version 1.4 — 30 décembre 2026.** Le numéro se lit en bas à gauche de la
fenêtre du greffon, et dans son titre.

Un personnage saute de 2026 à 2027, un chat fait éclater la boule du sapin, deux
amis trinquent… Choisissez une histoire, un vœu, ajoutez un prénom, et
enregistrez la carte en **GIF** animé ou en **JPEG**. Vous pouvez même poser la
tête d'un proche sur les épaules du personnage, et **votre photo en
arrière-plan**.

**Sans IA, sans connexion, sans rien à installer d'autre** : on copie un dossier,
et c'est tout.

| | |
|:---:|:---:|
| ![Le grand saut](captures/exemple-saut.gif) | ![La boîte à surprise](captures/exemple-cadeau.gif) |
| **Le grand saut** | **La boîte à surprise**, avec une photo |
| ![Le bonhomme de neige](captures/exemple-neige.gif) | ![Les lanternes](captures/exemple-lanternes.gif) |
| **Le bonhomme de neige** | **Les lanternes** |
| ![La galette sur une photo](captures/exemple-photo-cafe.gif) | ![La montgolfière sur une photo](captures/exemple-photo-chat.gif) |
| **La galette des rois**, sur une photo | **La montgolfière**, sur une photo |

*Cartes enregistrées par le greffon dans GIMP 3.2. Le visage « en photo » est ici
un dessin. Photos d'arrière-plan : Rachel Michetti (café) et Stefan van der Walt
(chat), CC0.*

**Aller à :** [Installation](#installation) · [Utilisation](#utilisation) ·
[Photo en arrière-plan](#onglet-arrière-plan) ·
[Vos vœux et vos favoris](#vos-vœux-personnels-et-vos-favoris) ·
[Limites](#remarques-et-limites) · [Versions](#versions)

## Votre première carte

1. Dans GIMP : **Fichier ▸ Créer ▸ Cartes de vœux…**
2. Cliquez sur une histoire, puis sur un vœu, et écrivez un prénom.
3. **Enregistrer la carte…** Elle est prête à envoyer.

Pas d'idée ? Le bouton **Surprends-moi** tire une histoire et un vœu au hasard.

![La fenêtre du greffon](captures/fenetre-histoire.png)

## Ce qu'il propose

- **18 histoires**, dont 13 avec un personnage qui peut porter un visage.
- **7 styles de dessin** pour chacune.
- **300 vœux en français et 150 en anglais**, classés par catégorie (Famille,
  Travail, Amis, Connaissances, Divers) et par ton (Sérieux, Drôle, Poétique).
- **Vos favoris et vos propres vœux**, dans un fichier à vous qu'aucune mise à
  jour n'efface.
- **Votre photo en arrière-plan**, prise dans un calque ouvert dans GIMP ou dans un
  fichier, avec un voile qui garde le texte lisible.
- **Un visage en photo**, détouré ou découpé en ovale, qui suit le corps.
- **L'année se met à jour toute seule**, dans les textes et dans les dessins.
- **Une fenêtre simple** : seuls les réglages utiles à votre carte s'affichent.
- **En français ou en anglais**, selon la langue de GIMP.

### Les 18 histoires

![Les dix-huit histoires](captures/histoires-fr.jpg)

### Les 7 styles de dessin

![Les sept styles de dessin](captures/styles-fr.jpg)

## Installation

1. Téléchargez le fichier `cartes-de-voeux-….zip` de la
   [dernière version](../../releases/latest), décompressez-le, puis copiez **tout
   le dossier `cartes-de-voeux`** dans le dossier des greffons :
   - **Windows** : `%APPDATA%\GIMP\3.0\plug-ins\` — rien d'autre à faire ;
   - **macOS** : `~/Library/Application Support/GIMP/3.0/plug-ins/`, puis

     ```bash
     chmod +x ~/Library/Application\ Support/GIMP/3.0/plug-ins/cartes-de-voeux/cartes-de-voeux.py
     ```

   - **Linux** : `~/.config/GIMP/3.0/plug-ins/`, puis

     ```bash
     chmod +x ~/.config/GIMP/3.0/plug-ins/cartes-de-voeux/cartes-de-voeux.py
     ```

2. Avec GIMP 3.2, remplacez `3.0` par `3.2`. Le chemin exact se lit dans
   **Édition ▸ Préférences ▸ Dossiers ▸ Greffons**.
3. Le dossier doit s'appeler **`cartes-de-voeux`**. Avec le bouton « Download
   ZIP » de GitHub il s'appelle `cartes-de-voeux-main` : renommez-le.
4. Redémarrez GIMP. Le greffon est dans **Fichier ▸ Créer ▸ Cartes de vœux…**

**Mise à jour** : supprimez l'ancien dossier `cartes-de-voeux`, puis copiez le
nouveau. Vos vœux personnels ne sont pas dans ce dossier : ils restent.

**Le greffon n'apparaît pas ?** Vérifiez que GIMP est en version 3.0 ou plus,
le nom du dossier, puis, sous Linux et macOS, le droit d'exécution. Lancez
ensuite GIMP depuis un terminal avec `gimp --verbose` pour lire l'erreur.

## Utilisation

1. **Fichier ▸ Créer ▸ Cartes de vœux…** Aucune image n'a besoin d'être ouverte.
2. **Histoire** : choisissez carte animée ou carte fixe, puis une histoire.
3. **Vœu** : choisissez une catégorie et un ton, puis cliquez sur un vœu. Il se
   place dans « Message de la carte », où vous pouvez le modifier.
4. **Enregistrer la carte…** La fenêtre reste ouverte : changez le prénom et
   enregistrez la suivante.
5. **Copier le message** (après l'enregistrement) : collez ce texte avec la carte,
   dans WhatsApp ou un courriel.

![L'onglet Vœu](captures/fenetre-voeu.png)

### Onglet Histoire

| Histoire | Ce qui s'y passe | Visage possible |
|---|---|---|
| Le grand saut | Il saute de l'ancienne année à la nouvelle | oui |
| 3, 2, 1… | Compte à rebours, puis feux d'artifice | oui |
| La boîte à surprise | Une boîte s'agite, il en jaillit | oui |
| La piste de danse | Il danse sous la boule à facettes | oui |
| Vers les étoiles | La fusée décolle, visage au hublot | oui |
| On trinque | Deux amis lèvent leur verre | oui |
| Le bonhomme de neige | Il se construit boule après boule, puis salue | oui |
| La montgolfière | Il s'envole au-dessus des collines | oui |
| La descente en luge | Il file sur la neige jusqu'à l'arche de la nouvelle année | oui |
| Le tour de magie | L'année sort du chapeau, suivie d'un lapin | oui |
| Le petit train | Il entre en gare, un chiffre par wagon | oui |
| La galette des rois | Il trouve la fève et reçoit la couronne | oui |
| La boule à neige | On la secoue, la neige tourbillonne autour de lui | oui |
| Feux d'artifice | Le ciel de minuit au-dessus de la ville | non |
| Le bouchon saute | La bouteille s'ouvre dans une pluie d'étoiles | non |
| Les lanternes | Des lanternes montent au-dessus du lac | non |
| Les douze coups | Les aiguilles se rejoignent à minuit | non |
| Le chat et la boule | Il joue avec la boule du sapin… qui finit par éclater | non |

**Style de dessin** : l'un des sept styles ; les vignettes de la galerie changent
aussitôt. Un visage en photo reste une photo.

**Couleurs** : celles conseillées pour l'histoire, ou l'une des six palettes.

### Onglet Arrière-plan

![L'onglet Arrière-plan](captures/fenetre-arriere-plan.png)

L'histoire se joue devant votre photo. Trois choix :

- **Décor dessiné de l'histoire** : comme dans la galerie.
- **Calque ouvert dans GIMP** : la liste propose les calques de toutes les images
  ouvertes, groupes compris, et « toute l'image » quand elle a plusieurs calques.
  Votre image n'est pas modifiée.
- **Photo sur l'ordinateur** : un fichier PNG, JPEG, WebP, TIFF, XCF…

| Réglage | Rôle |
|---|---|
| Agrandir | 100 : la photo couvre juste la carte ; jusqu'à 400 |
| Gauche ou droite, Haut ou bas | La partie de la photo que l'on voit. Seul le curseur qui a un effet s'affiche |
| Voile de couleur | De la couleur du ciel dessiné, plus dense sous le texte, pour qu'il reste lisible |
| Flou | Rend la photo plus douce derrière l'histoire |
| Garder le sol et le décor dessinés | Sol, collines, étoiles, ville… restent devant la photo |

La couleur du voile suit les **Couleurs** de l'onglet Histoire. La photo reste une
photo dans tous les styles de dessin ; « Jeu vidéo rétro » la dessine en gros pixels.

Prenez une photo à vous, ou dont l'auteur autorise l'utilisation, et demandez leur
accord aux personnes que l'on y reconnaît.

### Onglet Vœu

| Réglage | Rôle |
|---|---|
| Pour (prénom) | Ouvre le message : « Marie, … ». Il se place aussi où vous écrivez `{prenom}` |
| Signé | Votre signature, en bas de la carte |
| Titre | Un titre de la liste, ou le vôtre |
| Français / English | Langue des vœux et de la carte, quelle que soit celle de la fenêtre |
| Catégorie, ton | Filtrent la liste |
| ♡ devant un vœu | Un clic l'ajoute à vos favoris (♥), un autre l'en retire |
| ♥ Favoris | Ne montre que vos favoris |
| Tu ou vous | Ne garde que les vœux qui tutoient, ou qui vouvoient |
| Chercher un mot | Filtre la liste ; les accents ne comptent pas |
| Ouvrir le dossier de mes vœux | Ouvre le dossier qui contient votre fichier de vœux et vos cartes |
| ★ Garder ce message dans mes vœux | Vous avez écrit ou modifié le message : il rejoint la liste, marqué ★, pour resservir |
| Retirer de mes vœux | Apparaît quand un vœu ★ est choisi : l'enlève de votre fichier |

### Onglet Personnage

![L'onglet Personnage](captures/fenetre-personnage.png)

Trois possibilités : le personnage dessiné, **le calque sélectionné dans GIMP**
au lancement du greffon, ou une photo de l'ordinateur. **Le mieux est une tête
déjà détourée** (fond transparent) ; le bas de la photo se pose sur le cou, et
la tête suit ensuite le corps à chaque image.

Trois cases ouvrent chacune leurs réglages. Décochée, une case les cache, et la
carte s'en passe ; vos valeurs reviennent si vous la recochez.

| Case | Ce qu'elle ouvre |
|---|---|
| Découper un ovale dans la photo | Aperçu de la photo et place de l'ovale. Se coche toute seule si la photo a son fond |
| Ajuster la photo sur le corps | Taille, rotation, déplacement de la tête |
| Allure du personnage | Chapeau, couleurs de la peau, des cheveux et de la tenue |

Avec le personnage dessiné, les deux premières sont grisées. Demandez son accord
à la personne avant de diffuser une carte avec son visage.

### Onglet Format et texte

L'onglet ne montre que ce qui concerne la carte choisie, animée ou fixe.

| Réglage | Rôle |
|---|---|
| Forme | Carré 1:1, vertical 9:16, paysage 16:9, carte postale A6 |
| Type de fichier | GIF ou WebP pour une carte animée, JPEG ou PNG pour une carte fixe |
| Taille | Petit côté de la carte, en pixels |
| Lecture | Sans fin avec une pause pour lire (d'origine), ou 1, 2 ou 3 fois puis arrêt sur la dernière image |
| Durée | De 3 à 12 secondes ; une pause s'ajoute à la fin, le temps de lire |
| Écriture | Manuscrite, élégante, moderne, ou vos propres polices |

**Plus de réglages** déplie le reste :

| Réglage | Rôle |
|---|---|
| Taille du texte | Un texte trop long est réduit pour tenir dans la carte |
| Fluidité | De 8 à 17 images par seconde |
| GIF plus léger | Fichier plus petit, création nettement plus longue |
| Écrire « Réalisé dans GIMP 3 » | Petite ligne en bas de la carte ; décochez pour l'enlever |
| Choisir l'année automatiquement | Voir ci-dessous |

### L'année

Elle suit la date de l'ordinateur, sans mise à jour du greffon : **de juillet à
décembre, c'est l'année qui vient ; de janvier à juin, l'année en cours**. En
décembre 2027, les cartes souhaiteront donc 2028. Pour une autre année, décochez
la case et écrivez-la.

## Le lien vers la vidéo

Une image GIF ou JPEG **ne peut pas contenir de lien cliquable**. La carte porte
seulement « Réalisé dans GIMP 3 ». Le lien, lui, se trouve :

- **dans le message à coller** (bouton « Copier le message », après
  l'enregistrement) ;
- **en bas à gauche de la fenêtre**, sur « Greffon GIMP par Miguel ».

L'adresse est dans un seul fichier, `lien-video.txt`, dans le dossier du
greffon : collez-la sur la dernière ligne, enregistrez, relancez le greffon.
Une adresse YouTube est raccourcie toute seule (`youtu.be/…`). Tant que le
fichier n'en contient pas, tout s'affiche sans lien.

## Vos vœux personnels et vos favoris

Ils sont dans `Documents/Cartes de vœux/mes-voeux.json`, **en dehors de GIMP et
du greffon**. Ni une mise à jour du greffon, ni une nouvelle version de GIMP n'y
touche. À chaque changement, l'état précédent est gardé dans
`mes-voeux.json.bak`.

- **♡ (favori)** marque un vœu de la liste pour le retrouver vite.
- **★ Garder ce message dans mes vœux** ajoute à la liste un texte **que vous
  avez écrit ou modifié**.

**Le greffon ne crée jamais ce dossier sans prévenir.** La première fois qu'il en
a besoin, il vous montre l'emplacement et vous demande votre accord. Si vous
refusez, rien n'est créé, et vous pouvez quand même enregistrer votre carte où
vous voulez. Le bouton **Ouvrir le dossier de mes vœux**, dans l'onglet Vœu, y
mène directement.

**Changer d'ordinateur** : copiez `mes-voeux.json` dans le même dossier de l'autre
ordinateur. Il remplace celui qui s'y trouve ; les deux ne se mélangent pas.

Si vous modifiez ce fichier à la main et qu'il devient illisible, le greffon le
dit, continue avec les vœux fournis, et n'écrit pas par-dessus.

L'année y est notée `{annee}` : un vœu gardé cette année reste juste l'an
prochain. Repères utilisables : `{annee}`, `{annee_passee}`,
`{annee_suivante}`, `{prenom}`, `{signature}`.

### Ajouter une fête ou une catégorie

Rien à programmer : une fête est un bloc de plus dans un fichier de vœux
(`voeux.json` et `voeux-en.json` pour les collections fournies, `mes-voeux.json` pour la vôtre). Un
choix **Fête** apparaît alors dans l'onglet Vœu.

```json
{
 "fetes": [
  {
   "id": "anniversaire",
   "nom": "Anniversaire",
   "titres": ["Joyeux anniversaire !", "Joyeux anniversaire, {prenom} !"],
   "categories": [{"id": "amis", "nom": "Amis"}],
   "voeux": [{"categorie": "amis", "ton": "drole", "texte": "Un an de plus, mais toujours en rodage !"}]
  }
 ]
}
```

Les histoires dessinées restent, pour l'instant, celles du Nouvel An.

## Ouvrir la carte dans GIMP et la reprendre

**Ouvrir dans GIMP** crée une nouvelle image ; votre image de départ n'est
jamais modifiée.

- Carte animée : un calque par image, « Carte 01 (80ms) (replace) »… Elle se
  joue avec **Filtres ▸ Animation ▸ Lecture** et s'exporte avec **Fichier ▸
  Exporter sous…**
- Carte fixe : deux calques, « Carte : décor » et « Carte : texte ».

Relancez le greffon sur cette image pour **changer les réglages** : la carte est
mise à jour en une seule étape d'annulation. Les calques que vous avez ajoutés
restent ; sur une carte fixe, masques, filtres et opacité aussi. Enregistrez en
`.xcf` pour garder cette possibilité. Les réglages, le visage et la photo
d'arrière-plan sont gardés dans l'image : pensez-y avant de donner le fichier `.xcf`.

## Utilisation en script

```python
import json
proc = Gimp.get_pdb().lookup_procedure("plug-in-cartes-de-voeux")
cfg = proc.create_config()
cfg.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
cfg.set_property("settings", json.dumps({"scene": "toast", "prenom": "Marie", "message": "Belle année à toi !"}))
cfg.set_property("output", "/chemin/carte.gif")
proc.run(cfg)
```

Pour une photo en arrière-plan : `"fond": "fichier"` et `"fond_fichier": "/chemin/photo.jpg"`.

L'extension choisit le type : `.gif`, `.webp`, `.jpg` ou `.png`. Les noms des
réglages sont dans `DEFAULTS`, au début de `cartes_de_voeux_core.py`.

## Envoyer la carte : à savoir

Une carte animée n'arrive pas toujours animée : cela dépend de l'application.
Envoyez-la d'abord à vous-même pour vérifier.

- **MMS : à éviter pour une carte animée.** La limite est souvent de 600 Ko,
  alors qu'une carte animée peut peser près de 4 Mo. Choisissez une **carte
  fixe** en JPEG, et vérifiez son poids.
- **WhatsApp** : envoyez plutôt la carte depuis le téléphone. Depuis
  l'ordinateur, elle peut arriver en image fixe.
- **Courriel** : certains logiciels n'affichent que la première image.
- **Si l'animation se fige**, le vœu peut ne pas apparaître, car il s'écrit
  pendant l'histoire. En cas de doute, envoyez une carte fixe.

## Remarques et limites

- Les vœux anglais sont une collection à part, plus courte : pas une traduction.
- Certaines messageries rejouent les GIF sans fin, même avec 1, 2 ou 3 lectures.
- Les styles « crayons », « craie » et « néon » imposent leur fond ; la palette n'y
  change que les couleurs vives.
- Le greffon ne détoure pas une tête à votre place : il découpe un ovale. Pour
  un détourage précis, utilisez les outils de GIMP, puis « Calque sélectionné ».
- Le GIF est limité à 256 couleurs : les dégradés et les photos y sont un peu
  moins fins que dans l'aperçu.
- Avec une photo en arrière-plan, le GIF est allégé d'office (environ 1 Mo au lieu
  de 11 dans nos essais), ce qui rend l'enregistrement plus long.
- La photo d'arrière-plan est fixe : seule l'histoire bouge.
- Certaines histoires gardent un élément indispensable devant la photo : la neige
  de la luge, les rails du train, la table de la galette.
- Une fois les images dessinées, l'enregistrement est fait d'un bloc par GIMP et
  ne peut plus être annulé. Le WebP et le « GIF plus léger » prennent plusieurs
  dizaines de secondes.
- Les polices dépendent de l'ordinateur : la même carte peut avoir une écriture
  différente ailleurs. Le fichier enregistré, lui, ne change pas.
- En cas de problème, joignez à votre signalement le fichier
  `cartes-de-voeux-erreurs.log` du dossier de profil de GIMP.
- Pour repartir de zéro : bouton **Réinitialiser**, ou supprimez
  `cartes-de-voeux-last.json` dans ce même dossier.

## Organisation du code et tests

```
cartes-de-voeux.py            le greffon : fenêtre, calques, enregistrement
cartes_de_voeux_core.py       réglages, vœux, mise en page, rendu — sans GIMP
cartes_de_voeux_scenes.py     les dix-huit histoires dessinées — sans GIMP
cartes_de_voeux_styles.py     les sept styles de dessin — sans GIMP
cartes_de_voeux_i18n.py       les textes de la fenêtre en anglais
voeux.json, voeux-en.json     les vœux fournis, en français et en anglais
lien-video.txt                l'adresse de la vidéo de présentation
tests/                        tests sans GIMP, et un essai dans un vrai GIMP
```

```bash
xvfb-run -a python3 -m unittest discover -s tests -t tests
```

### État de vérification

Constat établi le **30 décembre 2026** pour la version **1.4** :

- **GIMP 3.2.2 et 3.0.4 sous Linux** (Ubuntu, processeur ARM), par Claude : les
  63 contrôles de `tests/essai_dans_gimp.py` passent sur les deux (création, mise
  à jour, photo lue dans un calque et gardée dans la carte, 18 GIF, 7 styles, 0 à
  3 lectures en GIF et en WebP). Dans GIMP 3.2.2, l'onglet Arrière-plan a été
  essayé à la souris : choix du calque, flou, décor, ouverture dans GIMP, reprise
  de la carte, enregistrement en GIF.
- **Hors de GIMP**, par Claude : 75 tests passent, avec une doublure de l'API.
- **Windows** : Miguel a utilisé des versions précédentes, et le dossier personnel
  s'est bien créé dans ses documents. La version 1.4 reste à confirmer.
- **macOS** : jamais essayé. L'ouverture de la vidéo dans le navigateur n'a été
  essayée nulle part.

## Versions

- **1.4 — 30 décembre 2026** : votre photo en arrière-plan, prise dans un calque
  ou un fichier, avec cadrage, voile, flou et décor facultatif.
- **1.3 — 30 décembre 2026** : bouton « Ouvrir le dossier de mes vœux » ; le
  greffon demande votre accord avant de créer ce dossier ; « Ajouter à mes vœux »
  devient « Garder ce message dans mes vœux », à côté du message.
- **1.2 — 30 décembre 2026** : 6 nouvelles histoires et 7 styles de dessin ;
  fenêtre et vœux en anglais ; favoris ; 1, 2, 3 lectures ou sans fin ; fenêtre
  simplifiée ; « Réalisé dans GIMP 3 » sur les cartes ; les deux verres du toast
  sont bien distincts.
- **1.1 — 30 décembre 2026** : mention « Greffon GIMP par Miguel » sur les
  cartes, message à coller avec le lien vers la vidéo, lien dans la fenêtre.
- **1.0 — 30 décembre 2026** : première version. 12 histoires, 300 vœux, vœux
  personnels, visage en photo, GIF, WebP, JPEG et PNG.

## Licence

Copyright © 2026 Miguel

Ce programme est un logiciel libre ; vous pouvez le redistribuer et/ou le
modifier selon les termes de la Licence publique générale GNU (GNU GPL)
publiée par la Free Software Foundation, soit la version 3 de la licence,
soit (à votre choix) toute version ultérieure. C'est la même licence que
GIMP. Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS
AUCUNE GARANTIE, sans même la garantie implicite de QUALITÉ MARCHANDE ou
d'ADÉQUATION À UN USAGE PARTICULIER. Le texte complet de la licence (en
anglais, seule version officielle) se trouve dans le fichier `LICENSE`.

SPDX-License-Identifier: `GPL-3.0-or-later`
