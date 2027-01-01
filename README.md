![Cartes de vœux, a plug-in for GIMP 3](captures/apercu-github.png)

# Cartes de vœux — animated New Year cards, in GIMP 3

*Version française : [LISEZMOI.md](LISEZMOI.md)*

**Version 1.4 — 30 December 2026.** The number is shown at the bottom left of
the plug-in window, and in its title.

A character leaps from 2026 to 2027, a cat bursts the bauble on the tree, two
friends raise their glasses… Pick a story and a wish, add a first name, and save
the card as an animated **GIF** or a **JPEG**. You can even put a friend's head on
the character's shoulders, and **your own photo in the background**.

**No AI, no connection, nothing else to install**: copy one folder and you are
done.

| | |
|:---:|:---:|
| ![The big leap](captures/exemple-saut.gif) | ![The surprise box](captures/exemple-cadeau.gif) |
| **The big leap** | **The surprise box**, with a photo |
| ![The snowman](captures/exemple-neige.gif) | ![The lanterns](captures/exemple-lanternes.gif) |
| **The snowman** | **The lanterns** |
| ![The kings' cake on a photo](captures/exemple-photo-cafe.gif) | ![The balloon on a photo](captures/exemple-photo-chat.gif) |
| **The kings' cake**, on a photo | **The balloon**, on a photo |

*Cards saved by the plug-in in GIMP 3.2. The "photo" of a face is a drawing
here. Background photos: Rachel Michetti (coffee) and Stefan van der Walt (cat),
CC0.*

**Go to:** [Installation](#installation) · [Usage](#usage) ·
[Photo in the background](#background-tab) ·
[Your wishes and favourites](#your-own-wishes-and-favourites) ·
[Limits](#notes-and-limits) · [Versions](#versions)

## Your first card

1. In GIMP: **File ▸ Create ▸ Greeting cards…**
2. Click a story, then a wish, and type a first name.
3. **Save the card…** It is ready to send.

No idea? The **Surprise me** button picks a story and a wish at random.

![The window in English](captures/window-english.png)

**The window follows the language of GIMP**: French if GIMP is in French, English
for every other language.

## What it offers

- **18 stories**, 13 of them with a character that can wear a photo of a face.
- **7 drawing styles** for each one.
- **150 wishes in English and 300 in French**, sorted by category (family, work,
  friends, acquaintances, others) and by tone (sincere, funny, poetic).
- **Your favourites and your own wishes**, in a file of yours that no update ever
  erases.
- **Your photo in the background**, taken from a layer open in GIMP or from a file,
  with a veil that keeps the text readable.
- **A face from a photo**, cut out or cropped to an oval, that follows the body.
- **The year updates itself**, in the texts and in the drawings.
- **A simple window**: only the settings your card needs are shown.

### The 18 stories

![The eighteen stories](captures/histoires-en.jpg)

### The 7 drawing styles

![The seven drawing styles](captures/styles-en.jpg)

## Installation

1. Download the `cartes-de-voeux-….zip` file of the
   [latest version](../../releases/latest), unzip it, then copy **the whole
   `cartes-de-voeux` folder** into the plug-ins folder:
   - **Windows**: `%APPDATA%\GIMP\3.0\plug-ins\` — nothing else to do;
   - **macOS**: `~/Library/Application Support/GIMP/3.0/plug-ins/`, then

     ```bash
     chmod +x ~/Library/Application\ Support/GIMP/3.0/plug-ins/cartes-de-voeux/cartes-de-voeux.py
     ```

   - **Linux**: `~/.config/GIMP/3.0/plug-ins/`, then

     ```bash
     chmod +x ~/.config/GIMP/3.0/plug-ins/cartes-de-voeux/cartes-de-voeux.py
     ```

2. With GIMP 3.2, use `3.2` instead of `3.0`. The exact path is shown in
   **Edit ▸ Preferences ▸ Folders ▸ Plug-ins**.
3. The folder must be named **`cartes-de-voeux`**. GitHub's "Download ZIP"
   button names it `cartes-de-voeux-main`: rename it.
4. Restart GIMP. The plug-in is in **File ▸ Create ▸ Greeting cards…**

**Updating**: delete the old `cartes-de-voeux` folder, then copy the new one.
Your own wishes are not in that folder: they stay.

**The plug-in does not show up?** Check that GIMP is 3.0 or later, the folder
name, then, on Linux and macOS, the execute permission. Then start GIMP from a
terminal with `gimp --verbose` to read the error.

## Usage

1. **File ▸ Create ▸ Greeting cards…** No image needs to be open.
2. **Story**: choose *Animated card* or *Still card*, then a story.
3. **Wish**: choose a category and a tone, then click a wish. It goes to *Message
   on the card*, where you can edit it.
4. **Save the card…** The window stays open: change the name and save the next
   one.
5. **Copy the message** (after saving): paste that text along with the card, in
   WhatsApp or an e-mail.

![The story tab, in French](captures/fenetre-histoire.png)

### Story tab

| Story | What happens | Can wear a face |
|---|---|---|
| The big leap | He leaps from the old year to the new one | yes |
| 3, 2, 1… | Countdown, then fireworks | yes |
| The surprise box | A box shakes and he pops out | yes |
| The dance floor | He dances under the mirror ball | yes |
| To the stars | The rocket lifts off, face at the porthole | yes |
| Cheers! | Two friends raise their glasses | yes |
| The snowman | It builds itself, ball after ball, then waves | yes |
| The balloon | He floats above the hills | yes |
| The sledge ride | He speeds over the snow to the arch of the new year | yes |
| The magic trick | The year comes out of the hat, followed by a rabbit | yes |
| The little train | It pulls into the station, one digit per wagon | yes |
| The kings' cake | He finds the lucky charm and gets the crown | yes |
| The snow globe | It is shaken and the snow swirls around him | yes |
| Fireworks | The midnight sky over the city | no |
| Pop the cork | The bottle opens in a shower of stars | no |
| The lanterns | Lanterns rise above the lake | no |
| Midnight strikes | The clock hands meet at midnight | no |
| The cat and the bauble | It plays with the bauble… which ends up bursting | no |

**Drawing style**: one of the seven styles; the thumbnails change at once. A face
from a photo stays a photo.

**Colours**: those suggested for the story, or one of six palettes.

### Background tab

![The Background tab](captures/window-background.png)

The story plays in front of your photo. Three choices:

- **The drawn scenery of the story**: as in the gallery.
- **A layer open in GIMP**: the list offers the layers of every open image, groups
  included, and "the whole image" when it has several layers. Your image is not
  modified.
- **Photo on the computer**: a PNG, JPEG, WebP, TIFF, XCF… file.

| Setting | Purpose |
|---|---|
| Enlarge | 100: the photo just covers the card; up to 400 |
| Left or right, Up or down | The part of the photo that is shown. Only the slider that has an effect appears |
| Colour veil | In the colour of the drawn sky, denser under the text to keep it readable |
| Blur | Softens the photo behind the story |
| Keep the drawn ground and scenery | Ground, hills, stars, city… stay in front of the photo |

The colour of the veil follows the **Colours** of the Story tab. The photo stays a
photo in every drawing style; "Retro video game" draws it in big pixels.

Use a photo of your own, or one whose author allows it, and ask the people who can
be recognised in it.

### Wish tab

| Setting | Role |
|---|---|
| To (first name) | Opens the message: "Mary, …". Also goes wherever you write `{prenom}` |
| Signed | Your signature, at the bottom of the card |
| Title | One from the list, or your own |
| Français / English | Language of the wishes and of the card, whatever that of the window |
| Category, tone | Filter the list |
| ♡ in front of a wish | One click adds it to your favourites (♥), another removes it |
| ♥ Favourites | Only shows your favourites |
| Informal or formal | French wishes only: *tu* or *vous* |
| Find a word | Filters the list; accents do not matter |
| Open the folder of my wishes | Opens the folder that holds your wishes file and your cards |
| ★ Keep this message in my wishes | You wrote or edited the message: it joins the list, marked ★, to be used again |
| Remove from my wishes | Appears when a ★ wish is selected: removes it from your file |

### Character tab

![The character tab, in French](captures/fenetre-personnage.png)

Three choices: the drawn character, **the layer selected in GIMP** when the
plug-in was started, or a photo from the computer. **A head that is already cut
out works best** (transparent background); the bottom of the picture sits on the
neck, and the head then follows the body in every frame.

Three boxes each open their own settings. Unticked, a box hides them and the card
does without; your values come back when you tick it again.

| Box | What it opens |
|---|---|
| Crop an oval in the photo | Preview of the photo and place of the oval. Ticks itself if the photo has a background |
| Adjust the photo on the body | Size, rotation and shift of the head |
| Look of the character | Hat, colours of the skin, hair and outfit |

With the drawn character, the first two are greyed out. Ask the person before you
share a card with their face.

### Format and text tab

The tab only shows what concerns the chosen card, animated or still.

| Setting | Role |
|---|---|
| Shape | Square 1:1, vertical 9:16, landscape 16:9, A6 postcard |
| File type | GIF or WebP for an animated card, JPEG or PNG for a still one |
| Size | Short side of the card, in pixels |
| Playback | Endless with a pause to read (default), or 1, 2 or 3 times then stop on the last frame |
| Duration | 3 to 12 seconds; a pause is added at the end, long enough to read |
| Lettering | Handwritten, elegant, modern, or your own fonts |

**More settings** unfolds the rest:

| Setting | Role |
|---|---|
| Text size | A text that is too long is reduced to fit the card |
| Smoothness | From 8 to 17 frames per second |
| Lighter GIF | Smaller file, much longer to create |
| Write "Made with GIMP 3" | Small line at the bottom of the card; untick to remove it |
| Choose the year automatically | See below |

### The year

It follows the date of the computer, with no update of the plug-in: **from July to
December it is the coming year; from January to June, the current one**. In
December 2027 the cards will therefore wish a happy 2028. For another year, untick
the box and type it.

## The video link

A GIF or JPEG image **cannot hold a clickable link**. The card only says "Made
with GIMP 3". The link is:

- **in the message to paste** ("Copy the message" button, after saving);
- **at the bottom left of the window**, on "GIMP plug-in by Miguel".

The address lives in a single file, `lien-video.txt`, in the plug-in folder:
paste it on the last line, save, run the plug-in again. A YouTube address is
shortened by itself (`youtu.be/…`). As long as the file holds none, everything is
shown without a link.

## Your own wishes and favourites

They live in `Documents/Cartes de vœux/mes-voeux.json`, **outside GIMP and
outside the plug-in**. Neither a plug-in update nor a new GIMP version touches
it. At each change, the previous state is kept in `mes-voeux.json.bak`.

- **♡ (favourite)** marks a wish of the list so that you find it quickly.
- **★ Keep this message in my wishes** adds to the list a text **that you wrote or
  edited**.

**The plug-in never creates that folder without telling you.** The first time it
needs it, it shows you the location and asks for your agreement. If you decline,
nothing is created, and you can still save your card wherever you like. The
**Open the folder of my wishes** button, in the Wish tab, takes you there.

**Moving to another computer**: copy `mes-voeux.json` to the same folder on the
other computer. It replaces the one already there; the two are not merged.

If you edit that file by hand and it becomes unreadable, the plug-in says so,
goes on with the supplied wishes, and does not write over it.

The year is stored as `{annee}`, so a wish kept this year is still right next
year. Available markers: `{annee}` (year), `{annee_passee}` (previous),
`{annee_suivante}` (next), `{prenom}` (first name), `{signature}`.

### Adding an occasion or a category

No programming: an occasion is one more block in a wishes file (`voeux.json` and
`voeux-en.json` for the supplied collections, `mes-voeux.json` for yours). An **Occasion**
choice then appears in the Wish tab.

```json
{
 "fetes": [
  {
   "id": "birthday",
   "nom": "Birthday",
   "titres": ["Happy birthday!", "Happy birthday, {prenom}!"],
   "categories": [{"id": "amis", "nom": "Friends"}],
   "voeux": [{"categorie": "amis", "ton": "drole", "langue": "en", "texte": "One year older, still being tested!"}]
  }
 ]
}
```

`"langue": "en"` marks an English wish; without it, a personal wish is French.
The drawn stories are, for now, still the New Year ones.

## Opening the card in GIMP and editing it later

**Open in GIMP** creates a new image; the image you started
from is never modified.

- Animated card: one layer per frame, "Carte 01 (80ms) (replace)"… Play it with
  **Filters ▸ Animation ▸ Playback**, export it with **File ▸ Export As…**
- Still card: two layers, "Carte : décor" (scenery) and "Carte : texte" (text).

Run the plug-in again on that image to **change the settings**: the card is
updated in a single undo step. Layers you added stay; on a still card, masks,
filters and opacity stay too. Save as `.xcf` to keep this possibility. The
settings, the face and the background photo are stored in the image: keep that in mind before you
hand over the `.xcf` file.

## Use from a script

```python
import json
proc = Gimp.get_pdb().lookup_procedure("plug-in-cartes-de-voeux")
cfg = proc.create_config()
cfg.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
cfg.set_property("settings", json.dumps({"scene": "toast", "prenom": "Marie", "message": "Happy New Year!"}))
cfg.set_property("output", "/path/card.gif")
proc.run(cfg)
```

For a photo in the background: `"fond": "fichier"` and `"fond_fichier": "/path/photo.jpg"`.

The extension sets the type: `.gif`, `.webp`, `.jpg` or `.png`. The setting
names are in `DEFAULTS`, at the top of `cartes_de_voeux_core.py`.

## Sending the card: good to know

An animated card does not always arrive animated: it depends on the app.
Send it to yourself first to check.

- **MMS: avoid it for animated cards.** The limit is often around 600 KB, while
  an animated card can weigh nearly 4 MB. Choose a **still card** in JPEG, and
  check its size.
- **WhatsApp**: preferably send the card from your phone. From a computer, it
  may arrive as a still picture.
- **E-mail**: some programs only show the first frame.
- **If the animation freezes**, the wish may not appear, because it is written
  during the story. When in doubt, send a still card.

## Notes and limits

- The English wishes are a separate, shorter collection, not a translation.
- Some messaging apps loop GIFs endlessly, even with 1, 2 or 3 plays.
- The pencil, chalk and neon styles bring their own background; the palette only
  changes the bright colours there.
- The plug-in does not cut out a head for you: it crops an oval. For a precise
  cut-out, use GIMP's own tools, then "Layer selected in GIMP".
- A GIF holds 256 colours: gradients and photos are slightly coarser than in the
  preview.
- With a photo in the background the GIF is made lighter automatically (about 1 MB
  instead of 11 in our trials), which makes saving longer.
- The background photo is still: only the story moves.
- Some stories keep an element they need in front of the photo: the snow of the
  sledge ride, the rails of the train, the table of the kings' cake.
- Once the frames are drawn, GIMP saves the file in one go and that step cannot
  be cancelled. WebP and "Lighter GIF" take several tens of seconds.
- Fonts depend on the computer: the same card may look different elsewhere. The
  saved file does not change.
- To report a problem, attach `cartes-de-voeux-erreurs.log` from GIMP's profile
  folder.
- To start afresh: the **Reset** button, or delete
  `cartes-de-voeux-last.json` in that same folder.

## Code layout and tests

```
cartes-de-voeux.py            the plug-in: window, layers, saving
cartes_de_voeux_core.py       settings, wishes, layout, rendering — no GIMP
cartes_de_voeux_scenes.py     the eighteen drawn stories — no GIMP
cartes_de_voeux_styles.py     the seven drawing styles — no GIMP
cartes_de_voeux_i18n.py       the texts of the window in English
voeux.json, voeux-en.json     the supplied wishes, in French and in English
lien-video.txt                the address of the presentation video
tests/                        tests without GIMP, and a trial inside real GIMP
```

```bash
xvfb-run -a python3 -m unittest discover -s tests -t tests
```

### Verification status

As of **30 December 2026**, for version **1.4**:

- **GIMP 3.2.2 and 3.0.4 on Linux** (Ubuntu, ARM processor), by Claude: the 63
  checks in `tests/essai_dans_gimp.py` pass on both (creation, update, photo read
  from a layer and kept in the card, 18 GIFs, 7 styles, 0 to 3 plays in GIF and
  WebP). In GIMP 3.2.2 the Background tab was tried with the mouse: choosing the
  layer, blur, scenery, opening in GIMP, editing the card again, saving as GIF.
- **Outside GIMP**, by Claude: 75 tests pass, with a stand-in for the API.
- **Windows**: Miguel used earlier versions, and the personal folder was created in
  his documents as expected. Version 1.4 is still to be confirmed.
- **macOS**: never tried. Opening the video in a browser has not been tried
  anywhere.

## Versions

- **1.4 — 30 December 2026**: your photo in the background, taken from a layer or a
  file, with framing, veil, blur and optional scenery.
- **1.3 — 30 December 2026**: "Open the folder of my wishes" button; the plug-in
  asks for your agreement before creating that folder; "Add to my wishes" becomes
  "Keep this message in my wishes", next to the message.
- **1.2 — 30 December 2026**: 6 new stories and 7 drawing styles; window and wishes
  in English; favourites; 1, 2, 3 plays or endless; simpler window; "Made with GIMP
  3" on the cards; the two glasses of the toast are now clearly apart.
- **1.1 — 30 December 2026**: "Greffon GIMP par Miguel" credit on the cards,
  message to paste with the video link, link in the window.
- **1.0 — 30 December 2026**: first version. 12 stories, 300 wishes, personal
  wishes, face from a photo, GIF, WebP, JPEG and PNG.

## Licence

Copyright © 2026 Miguel

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. This is the same licence as GIMP. It is distributed in the hope that
it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty
of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. The full text is in the
`LICENSE` file.

SPDX-License-Identifier: `GPL-3.0-or-later`
