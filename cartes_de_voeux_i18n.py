# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Miguel
"""
Langue de la fenêtre du greffon « Cartes de vœux ».

Le français est écrit dans le code ; ce fichier donne l'anglais, texte par texte. La fenêtre suit la
langue de GIMP : français si GIMP est en français, anglais pour toutes les autres langues.
Un test vérifie qu'aucun texte n'a été oublié ici.
"""
import os

VERSION = "1.4"

EN = {
    # fenêtre
    "Greffon GIMP par Miguel": "GIMP plug-in by Miguel",
    "Voir la vidéo de présentation": "Watch the presentation video",
    "la vidéo": "the video",
    "Vœux fournis : collection %s\nDossier de cette version : %s\nVos vœux personnels : %s":
        "Supplied wishes: collection %s\nFolder of this version: %s\nYour own wishes: %s",
    "_Fermer": "_Close",
    "_Annuler": "_Cancel",
    "_Enregistrer": "_Save",
    "_Mettre à jour la carte ouverte": "_Update the open card",
    "_Ouvrir dans GIMP": "_Open in GIMP",
    "_Enregistrer la carte…": "_Save the card…",
    "<b>Modification de la carte ouverte :</b> ": "<b>Editing the open card:</b> ",
    "⏸ Pause": "⏸ Pause",
    "▶ Lecture": "▶ Play",
    "Arrêter ou relancer l'aperçu animé": "Stop or restart the animated preview",
    "Réinitialiser": "Reset",
    "Revenir aux réglages d'origine, en gardant votre texte et la photo choisie":
        "Go back to the original settings, keeping your text and the chosen photo",
    "🎲 Surprends-moi": "🎲 Surprise me",
    "Tirer au hasard une histoire, un titre et un vœu, dans la catégorie et le ton choisis à l'onglet Vœu":
        "Pick a random story, title and wish, within the category and tone chosen in the Wish tab",
    "Ouvrir le dossier": "Open the folder",
    "Copier le message": "Copy the message",
    "Copier un petit texte à coller avec la carte, dans WhatsApp ou un courriel":
        "Copy a short text to paste along with the card, in WhatsApp or an e-mail",
    " : il contient le lien cliquable vers la vidéo.": ": it holds the clickable link to the video.",
    "✔ Message copié. Collez-le (Ctrl+V) avec la carte, dans WhatsApp ou un courriel.":
        "✔ Message copied. Paste it (Ctrl+V) along with the card, in WhatsApp or an e-mail.",
    # histoire
    "Histoire": "Story",
    "Carte animée": "Animated card",
    "Carte fixe": "Still card",
    "On peut y mettre un visage.": "It can wear a face from a photo.",
    "Sans personnage.": "No character.",
    "Style de dessin": "Drawing style",
    "Toutes les histoires existent dans tous les styles. Le visage en photo reste une photo.":
        "Every story exists in every style. A face from a photo stays a photo.",
    "Couleurs": "Colours",
    "Conseillées pour cette histoire": "Suggested for this story",
    "Couleurs du décor et du texte.": "Colours of the scenery and the text.",
    "Couleurs unies": "Flat colours",
    "Bande dessinée": "Comic strip",
    "Papier découpé": "Cut paper",
    "Crayons de couleur": "Coloured pencils",
    "Craie sur ardoise": "Chalk on slate",
    "Néon": "Neon",
    "Jeu vidéo rétro": "Retro video game",
    "Nuit dorée": "Golden night",
    "Noir et or": "Black and gold",
    "Émeraude": "Emerald",
    "Fête": "Party",
    "Givre": "Frost",
    "Aurore": "Dawn",
    "Le grand saut": "The big leap",
    "Il saute de l'ancienne année à la nouvelle.": "He leaps from the old year to the new one.",
    "3, 2, 1…": "3, 2, 1…",
    "Compte à rebours, puis feux d'artifice.": "Countdown, then fireworks.",
    "La boîte à surprise": "The surprise box",
    "Une boîte s'agite, il en jaillit.": "A box shakes and he pops out.",
    "La piste de danse": "The dance floor",
    "Il danse sous la boule à facettes.": "He dances under the mirror ball.",
    "Vers les étoiles": "To the stars",
    "La fusée décolle, visage au hublot.": "The rocket lifts off, face at the porthole.",
    "On trinque": "Cheers!",
    "Deux amis lèvent leur verre.": "Two friends raise their glasses.",
    "Le bonhomme de neige": "The snowman",
    "Il se construit boule après boule, puis salue.": "It builds itself, ball after ball, then waves.",
    "La montgolfière": "The balloon",
    "Il s'envole au-dessus des collines.": "He floats above the hills.",
    "La descente en luge": "The sledge ride",
    "Il file sur la neige jusqu'à l'arche de la nouvelle année.":
        "He speeds over the snow to the arch of the new year.",
    "Le tour de magie": "The magic trick",
    "L'année sort du chapeau, suivie d'un lapin.": "The year comes out of the hat, followed by a rabbit.",
    "Le petit train": "The little train",
    "Il entre en gare, un chiffre par wagon.": "It pulls into the station, one digit per wagon.",
    "La galette des rois": "The kings' cake",
    "Il trouve la fève et reçoit la couronne.": "He finds the lucky charm and gets the crown.",
    "La boule à neige": "The snow globe",
    "On la secoue, la neige tourbillonne autour de lui.": "It is shaken and the snow swirls around him.",
    "Feux d'artifice": "Fireworks",
    "Le ciel de minuit au-dessus de la ville.": "The midnight sky over the city.",
    "Le bouchon saute": "Pop the cork",
    "La bouteille s'ouvre dans une pluie d'étoiles.": "The bottle opens in a shower of stars.",
    "Les lanternes": "The lanterns",
    "Des lanternes montent au-dessus du lac.": "Lanterns rise above the lake.",
    "Les douze coups": "Midnight strikes",
    "Les aiguilles se rejoignent à minuit.": "The clock hands meet at midnight.",
    "Le chat et la boule": "The cat and the bauble",
    "Il joue avec la boule du sapin… qui finit par éclater.": "It plays with the bauble… which ends up bursting.",
    # vœu
    "Vœu": "Wish",
    "Pour (prénom)": "To (first name)",
    "Facultatif. Le prénom ouvre le message : « Marie, … ». Il se place aussi où vous écrivez {prenom}.":
        "Optional. The first name opens the message: “Mary, …”. It also goes wherever you write {prenom}.",
    "Signé": "Signed",
    "Votre prénom, « Toute l'équipe »… en bas de la carte. Facultatif.":
        "Your first name, “The whole team”… at the bottom of the card. Optional.",
    "Titre": "Title",
    "Choisissez un titre ou écrivez le vôtre. L'année suivra toute seule l'an prochain.":
        "Choose a title or write your own. The year will update itself next year.",
    "Langue des vœux et de la carte": "Language of the wishes and of the card",
    "Toutes": "All",
    "Tous les tons": "All tones",
    "Tu ou vous : peu importe": "Informal or formal",
    "On se tutoie": "Informal",
    "On se vouvoie / plusieurs": "Formal / several people",
    "Ne montrer que les vœux qui tutoient ou qui vouvoient (et ceux qui vont aux deux).":
        "Only show the informal or the formal French wishes (and those that suit both).",
    "Ne montrer que vos favoris. Pour en ajouter un, cliquez sur le cœur au début de sa ligne.":
        "Only show your favourites. To add one, click the heart at the start of its line.",
    "Chercher un mot : santé, neige, café…": "Find a word: health, snow, coffee…",
    "♥ Favoris (%d)": "♥ Favourites (%d)",
    "♥ Ajouté à vos favoris.": "♥ Added to your favourites.",
    "Retiré de vos favoris.": "Removed from your favourites.",
    "⚠ Favori non enregistré : %s": "⚠ Favourite not saved: %s",
    "Aucun favori ici : cliquez sur le cœur d'un vœu": "No favourite here: click the heart of a wish",
    "%d vœux": "%d wishes",
    "1 vœu": "1 wish",
    "Aucun vœu : élargissez les choix": "No wish: widen your choices",
    "Retirer de mes vœux": "Remove from my wishes",
    "Enlever de votre fichier personnel le vœu ★ choisi dans la liste":
        "Remove the ★ wish selected in the list from your personal file",
    "★ Garder ce message dans mes vœux": "★ Keep this message in my wishes",
    "Vous avez écrit ou modifié le message ? Gardez-le pour le retrouver dans la liste, marqué ★, dans la "
    "catégorie et le ton choisis.\nIl est écrit dans un fichier à vous, hors de GIMP : aucune mise à jour ne "
    "l'efface.":
        "Did you write or edit the message? Keep it to find it again in the list, marked ★, in the chosen category "
        "and tone.\nIt is written in a file of yours, outside GIMP: no update erases it.",
    "<b>Message de la carte</b> <small>— modifiable</small>": "<b>Message on the card</b> <small>— editable</small>",
    "Ouvrir le dossier de mes vœux": "Open the folder of my wishes",
    "Le dossier qui contient vos vœux personnels, vos favoris et vos cartes :":
        "The folder that holds your own wishes, your favourites and your cards:",
    "Le greffon va créer un dossier « Cartes de vœux » dans vos documents":
        "The plug-in is about to create a “Cartes de vœux” folder in your documents",
    "Il rangera vos cartes, vos favoris et vos vœux personnels, à l'abri des mises à jour de GIMP et du greffon. "
    "Ce message ne s'affiche qu'une fois.":
        "It will hold your cards, your favourites and your own wishes, safe from updates of GIMP and of the "
        "plug-in. This message only shows once.",
    "_Pas maintenant": "_Not now",
    "_Créer le dossier": "_Create the folder",
    "Dossier non créé. Sans lui, vos favoris et vos vœux personnels ne sont pas gardés.":
        "Folder not created. Without it, your favourites and your own wishes are not kept.",
    "Dossier créé : %s": "Folder created: %s",
    "⚠ Dossier non créé : %s": "⚠ Folder not created: %s",
    "Ce vœu est déjà dans la collection : modifiez-le d'abord dans « Message de la carte ».":
        "This wish is already in the collection: edit it first in “Message on the card”.",
    "Divers": "Others",
    "★ Vœu ajouté dans la catégorie %s. Il est gardé dans %s.": "★ Wish added to the category %s. It is kept in %s.",
    "Ce vœu est déjà dans votre fichier personnel.": "This wish is already in your personal file.",
    "⚠ Vœu non ajouté : %s": "⚠ Wish not added: %s",
    "Vœu retiré de votre fichier personnel.": "Wish removed from your personal file.",
    "⚠ Vœu non retiré : %s": "⚠ Wish not removed: %s",
    # personnage
    "Personnage": "Character",
    "Quelle tête sur les épaules ?": "Whose head on the shoulders?",
    "Personnage dessiné": "Drawn character",
    "Calque sélectionné dans GIMP": "Layer selected in GIMP",
    " : « %s »": ": “%s”",
    "Photo sur l'ordinateur": "Photo on the computer",
    "Détourez une tête dans GIMP, sélectionnez son calque, puis lancez le greffon.":
        "Cut out a head in GIMP, select its layer, then start the plug-in.",
    "Le calque qui était sélectionné au lancement du greffon.": "The layer that was selected when the plug-in started.",
    "Photo du visage": "Photo of the face",
    "Le mieux : une tête déjà détourée (PNG à fond transparent). Sinon, le greffon découpe un ovale dans la "
    "photo. Demandez son accord à la personne avant de diffuser la carte.":
        "Best: a head that is already cut out (PNG with a transparent background). Otherwise the plug-in crops an "
        "oval. Ask the person before you share the card.",
    "Découper un ovale dans la photo": "Crop an oval in the photo",
    "À cocher si la photo a encore son fond : placez l'ovale sur le visage.":
        "Tick this if the photo still has its background: place the oval over the face.",
    "Gauche ou droite (%)": "Left or right (%)",
    "Haut ou bas (%)": "Up or down (%)",
    "Largeur de l'ovale (%)": "Width of the oval (%)",
    "En % de la largeur de la photo.": "In % of the width of the photo.",
    "Ajuster la photo sur le corps": "Adjust the photo on the body",
    "Taille, rotation et position de la tête. Décochée : placement automatique.":
        "Size, rotation and position of the head. Unticked: automatic placement.",
    "Taille (%)": "Size (%)",
    "100 : à la taille de la tête dessinée.": "100: the size of the drawn head.",
    "Rotation (°)": "Rotation (°)",
    "Positif : dans le sens des aiguilles d'une montre.": "Positive: clockwise.",
    "Vers la droite (%)": "To the right (%)",
    "Vers le bas (%)": "Down (%)",
    "Déplacement, en % de la hauteur de la tête.": "Shift, in % of the height of the head.",
    "Allure du personnage": "Look of the character",
    "Chapeau, peau, cheveux, tenue. Décochée : l'allure d'origine.":
        "Hat, skin, hair, outfit. Unticked: the original look.",
    "Chapeau de fête": "Party hat",
    "Chapeau pointu, sur la tête dessinée comme sur la photo.": "Pointed hat, on the drawn head as well as on the photo.",
    "Couleur de peau": "Skin colour",
    "Couleur des cheveux": "Hair colour",
    "Couleur de la tenue": "Outfit colour",
    "Cette histoire n'a pas de personnage à habiller.": "This story has no character to dress up.",
    # format et texte
    "Format et texte": "Format and text",
    "Format de la carte": "Card format",
    "Forme": "Shape",
    "Carré (1:1) — Instagram, WhatsApp": "Square (1:1) — Instagram, WhatsApp",
    "Vertical (9:16) — stories, téléphone": "Vertical (9:16) — stories, phone",
    "Paysage (16:9) — courriel, ordinateur": "Landscape (16:9) — e-mail, computer",
    "Carte postale (A6 couchée) — à imprimer": "Postcard (A6 landscape) — to print",
    "Type de fichier": "File type",
    "GIF — s'ouvre partout": "GIF — opens everywhere",
    "WebP — plus léger, plus long à créer": "WebP — lighter, longer to create",
    "JPEG": "JPEG",
    "PNG — sans perte": "PNG — lossless",
    "Taille": "Size",
    "Petit côté de la carte, en pixels.": "Short side of the card, in pixels.",
    "Petite (360 px) — fichier léger": "Small (360 px) — light file",
    "Moyenne (480 px)": "Medium (480 px)",
    "Grande (540 px)": "Large (540 px)",
    "Très grande (720 px) — fichier lourd": "Very large (720 px) — heavy file",
    "Petite (720 px)": "Small (720 px)",
    "Grande (1080 px) — écran": "Large (1080 px) — screen",
    "Impression A6 (1240 px, 300 points par pouce)": "A6 print (1240 px, 300 dots per inch)",
    "Très grande (2160 px)": "Very large (2160 px)",
    "Lecture": "Playback",
    "Sans fin, avec une pause pour lire": "Endless, with a pause to read",
    "Une fois, puis arrêt": "Once, then stop",
    "Deux fois, puis arrêt": "Twice, then stop",
    "Trois fois, puis arrêt": "Three times, then stop",
    "Combien de fois l'histoire se joue avant de s'arrêter sur la dernière image.\n"
    "Certaines messageries rejouent quand même les cartes sans fin.":
        "How many times the story plays before it stops on the last frame.\n"
        "Some messaging apps loop the cards endlessly all the same.",
    "Durée (secondes)": "Duration (seconds)",
    "Durée de l'histoire. Une pause s'ajoute à la fin, assez longue pour lire le message.":
        "Length of the story. A pause is added at the end, long enough to read the message.",
    "Texte": "Text",
    "Écriture": "Lettering",
    "Manuscrite": "Handwritten",
    "Élégante": "Elegant",
    "Moderne": "Modern",
    "Mes polices…": "My fonts…",
    "Le greffon prend les plus belles polices présentes sur cet ordinateur.":
        "The plug-in uses the nicest fonts found on this computer.",
    "Police du titre": "Title font",
    "Police du message": "Message font",
    "Plus de réglages": "More settings",
    "Moins de réglages": "Fewer settings",
    "Taille du texte (%)": "Text size (%)",
    "100 : taille conseillée. Un texte trop long est réduit pour tenir dans la carte.":
        "100: suggested size. A text that is too long is reduced to fit the card.",
    "Fluidité": "Smoothness",
    "Légère (8 images par seconde)": "Low (8 frames per second)",
    "Moyenne (10 images par seconde)": "Medium (10 frames per second)",
    "Fluide (12 images par seconde)": "Smooth (12 frames per second)",
    "Très fluide (17 images par seconde)": "Very smooth (17 frames per second)",
    "Plus d'images par seconde : plus fluide, fichier plus lourd.": "More frames per second: smoother, heavier file.",
    "GIF plus léger (nettement plus long à créer)": "Lighter GIF (much longer to create)",
    "Ne garde dans chaque image que ce qui change, et simplifie les dégradés.":
        "Keeps only what changes in each frame, and simplifies the gradients.",
    "Écrire « Réalisé dans GIMP 3 » en bas de la carte": "Write “Made with GIMP 3” at the bottom of the card",
    "Une petite ligne discrète, dans la langue de la carte.": "A small discreet line, in the language of the card.",
    "Choisir l'année automatiquement": "Choose the year automatically",
    "L'année qui vient à partir de juillet, l'année en cours avant.":
        "The coming year from July on, the current year before.",
    "Année souhaitée": "Year",
    # ligne d'état
    "%d × %d pixels, %d images. L'histoire dure %s\u00a0s, puis reste affichée %s\u00a0s pour la lecture.":
        "%d × %d pixels, %d frames. The story lasts %s\u00a0s, then stays %s\u00a0s on screen to be read.",
    "%d × %d pixels, %d images. L'histoire dure %s\u00a0s.": "%d × %d pixels, %d frames. The story lasts %s\u00a0s.",
    "%d × %d pixels, carte fixe.": "%d × %d pixels, still card.",
    "\n⚠ Le message est très long : raccourcissez-le pour qu'il reste lisible.":
        "\n⚠ The message is very long: shorten it to keep it readable.",
    "\n⚠ La carte n'a pas de texte : choisissez un vœu à l'onglet Vœu.":
        "\n⚠ The card has no text: choose a wish in the Wish tab.",
    "\n⚠ Choisissez une photo à l'onglet Personnage.": "\n⚠ Choose a photo in the Character tab.",
    "\nCette histoire n'a pas de personnage : la photo n'y apparaît pas.":
        "\nThis story has no character: the photo does not appear in it.",
    "⚠ Aperçu impossible — %s : %s": "⚠ No preview — %s: %s",
    "Image %d / %d": "Frame %d / %d",
    # enregistrement
    "Enregistrer la carte": "Save the card",
    "Cartes": "Cards",
    " — création": " — creating",
    "Préparation…": "Getting ready…",
    "Annulation…": "Cancelling…",
    "en cours…": "in progress…",
    "Dessin de l'image %d sur %d": "Drawing frame %d of %d",
    "Enregistrement en WebP par GIMP : cela peut prendre une minute…": "GIMP is saving the WebP: this may take a minute…",
    "Choix des 255 couleurs du GIF…": "Choosing the 255 colours of the GIF…",
    "Allègement du GIF : cela peut prendre une minute…": "Making the GIF lighter: this may take a minute…",
    "Enregistrement en GIF…": "Saving the GIF…",
    "Enregistrement…": "Saving…",
    "✔ Carte enregistrée : %s (%s).": "✔ Card saved: %s (%s).",
    "Création annulée : rien n'a été enregistré.": "Cancelled: nothing was saved.",
    "⚠ Carte non enregistrée : %s": "⚠ Card not saved: %s",
    "Mo": "MB",
    "ko": "kB",
    # erreurs
    # onglet Arrière-plan
    "Arrière-plan": "Background",
    "Que voit-on derrière l'histoire ?": "What is behind the story?",
    "Décor dessiné de l'histoire": "The drawn scenery of the story",
    "Calque ouvert dans GIMP": "A layer open in GIMP",
    "Tous les calques des images ouvertes dans GIMP sont proposés.": "Every layer of the images open in GIMP is listed.",
    "Ouvrez une photo dans GIMP, puis relancez le greffon.": "Open a photo in GIMP, then start the plug-in again.",
    "toute l'image": "the whole image",
    "Calque": "Layer",
    "Photo gardée dans la carte": "Photo kept in the card",
    "Photo d'arrière-plan": "Background photo",
    "Un GIF n'a que 255 couleurs : la photo y perd un peu en finesse, et l'enregistrement est plus long. Le "
    "WebP (onglet « Format et texte ») la rend mieux.":
        "A GIF only has 255 colours: the photo loses a little detail, and saving takes longer. WebP (“Format and "
        "text” tab) renders it better.",
    "Prenez une photo à vous, ou dont l'auteur autorise l'utilisation.":
        "Use a photo of your own, or one whose author allows it.",
    "Cadrer la photo": "Frame the photo",
    "Agrandir (%)": "Enlarge (%)",
    "100 : la photo couvre juste la carte.": "100: the photo just covers the card.",
    "Partie de la photo que l'on voit.": "The part of the photo that is shown.",
    "Faire ressortir le texte et l'histoire": "Bring out the text and the story",
    "Voile de couleur (%)": "Colour veil (%)",
    "De la couleur du ciel dessiné, plus dense sous le texte. 0 : la photo telle quelle.":
        "In the colour of the drawn sky, denser under the text. 0: the photo as it is.",
    "Flou (%)": "Blur (%)",
    "0 : la photo est nette.": "0: the photo is sharp.",
    "Garder le sol et le décor dessinés": "Keep the drawn ground and scenery",
    "Sol, collines, étoiles, ville… restent devant la photo. Décochée : la photo se voit en entier.":
        "Ground, hills, stars, city… stay in front of the photo. Unticked: the whole photo is visible.",
    "\n⚠ Choisissez une photo à l'onglet Arrière-plan.": "\n⚠ Choose a photo in the Background tab.",
    "Photo introuvable : choisissez de nouveau le fichier « %s ».": "Photo not found: choose the file “%s” again.",
    "GIMP n'a pas pu lire cette photo : essayez un fichier PNG ou JPEG.": "GIMP could not read this photo: try a PNG or JPEG file.",
    "l'export « %s » manque dans cette installation de GIMP.": "the export “%s” is missing from this copy of GIMP.",
    "GIMP n'a pas pu enregistrer « %s ». Vérifiez que le dossier existe et que le fichier n'est pas ouvert ailleurs.":
        "GIMP could not save “%s”. Check that the folder exists and that the file is not open elsewhere.",
    "le fichier n'a pas été écrit. Choisissez un autre dossier.": "the file was not written. Choose another folder.",
    "Aucun calque n'était sélectionné : choisissez une photo sur l'ordinateur.":
        "No layer was selected: choose a photo on the computer.",
    "La photo du visage est vide : choisissez un calque ou un fichier où l'on voit la tête.":
        "The photo of the face is empty: choose a layer or a file that shows the head.",
    "le dossier du greffon mélange les versions %s. Supprimez tout le dossier cartes-de-voeux, recopiez le "
    "nouveau, puis relancez GIMP.":
        "the plug-in folder mixes versions %s. Delete the whole cartes-de-voeux folder, copy the new one, then "
        "restart GIMP.",
    "le fichier voeux.json manque ou est abîmé. Recopiez tout le dossier cartes-de-voeux.":
        "a file of supplied wishes is missing or damaged. Copy the whole cartes-de-voeux folder again.",
    "%s: %s. Détail dans %s, dossier de profil de GIMP.": "%s: %s. Details in %s, in the GIMP profile folder.",
    "un objet JSON est attendu": "a JSON object is expected",
    "réglages illisibles (%s).": "unreadable settings (%s).",
    "indiquez dans « output » un fichier .gif, .webp, .jpg ou .png.": "give a .gif, .webp, .jpg or .png file in “output”.",
    "Le message est vide : écrivez d'abord votre vœu.": "The message is empty: write your wish first.",
    "Votre fichier de vœux personnels est illisible ; il n'a pas été touché. Corrigez-le ou renommez-le. Détail : %s":
        "Your file of personal wishes is unreadable; it was left untouched. Fix it or rename it. Details: %s",
    "L'adresse écrite dans lien-video.txt n'est pas reconnue : elle doit commencer par https://":
        "The address in lien-video.txt is not recognised: it must start with https://",
    # menu
    "Cartes de _vœux…": "Greeting _cards…",
    "Cartes de vœux animées ou fixes": "Animated or still greeting cards",
    "Petites histoires du Nouvel An, avec des vœux classés par catégorie et par ton, et le visage d'un proche si "
    "on le souhaite. Enregistre en GIF, WebP, JPEG ou PNG. Version %s.":
        "Little New Year stories, with wishes sorted by category and tone, and a friend's face if you like. Saves "
        "as GIF, WebP, JPEG or PNG. Version %s.",
    "_Réglages": "_Settings",
    "Réglages au format JSON (vide : derniers réglages)": "Settings in JSON format (empty: last settings)",
    "_Fichier": "_File",
    "Fichier à créer, sans la fenêtre : .gif, .webp, .jpg ou .png":
        "File to create, without the window: .gif, .webp, .jpg or .png",
}

_langue = "fr"


def langue_du_systeme():
    """« fr » ou « en », d'après la langue dans laquelle GIMP s'affiche."""
    try:
        from gi.repository import GLib
        noms = GLib.get_language_names()
    except Exception:
        noms = [os.environ.get(k, "") for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")]
    noms = [n for n in noms if n]
    return "fr" if noms and noms[0].lower().startswith("fr") else "en"


def choisir(code=None):
    global _langue
    _langue = code or langue_du_systeme()


def langue():
    return _langue


def tr(texte):
    """Texte de la fenêtre dans la langue choisie. Un oubli se voit en français, il ne plante pas."""
    return texte if _langue == "fr" else EN.get(texte, texte)
