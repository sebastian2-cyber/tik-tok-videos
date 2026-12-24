# Stil-Bibel 2: „Mind-Blowing Doku“ (dunkel, filmisch) – nach dem Alien-Referenzvideo

## Format
- 16:9, 1920×1080, 25 fps, 60–75 s. Kein Intro: **erster Satz = Hook mitten im Gedanken**
  („Wenn wir Leben auf dem Mars finden, wäre das die schlimmste Nachricht für die Menschheit.“)
- Aufbau: Hook → „Klingt verrückt, aber…“ → Fakten-Kaskade (Zahlen!) → Konzept mit Namen → Wendung →
  Eskalation → realer Beleg (NASA-Foto) → düsterer Schlusssatz mit einem Wort als Bild („IRREN.“ / „NOTHING.“).
- Schnitt bei jedem Satz (alle 2–5 s), nie ein Standbild ohne Bewegung.

## Stimme
- ElevenLabs, Stimme **Dean – warm, friendly, calm** (`ZbrLkeK64iMQ0miuliH4`), Modell **`eleven_v3`**,
  stability 0.5, similarity 0.75, style 0. Vom Nutzer gewählt: klingt wie ein echter Mensch, nicht nach KI.
  (Adam/multilingual_v2 war dem Nutzer zu robotisch – nicht mehr verwenden.) Schlüssel liegt als Netzwerk-Secret in der Cloud-Umgebung (Header `xi-api-key`).
- Zahlen im `say`-Text ausschreiben („dreizehn Komma acht“), im Untertitel als Ziffern.

## Bild
- 3D-Weltraum aus Blender (`doku/space.py`): Erde mit Stadtlichtern/Wolken/Atmosphäre, Mars, Milchstraße,
  Warp-Sterne, Schwarzes Loch, Sonnenaufgang am Erdrand. Echte NASA-Fotos (gemeinfrei) mit Ken-Burns-Zoom.
- Look: entsättigt, angehobene Schwarztöne, Vignette, Filmkorn, Glow + blauer anamorpher Flare.
- Großes Schlagwort pro Shot: `glitch` (Poppins, grau-weiß), `knock` (Bild in den Buchstaben),
  `serif` (Playfair, schmal, für den großen Begriff/Schluss), `hud` (Mono + Interface-Linien für Zahlen).
- Glitch bei jedem Schnitt und beim Erscheinen des Schlagworts (Zeilenversatz, RGB-Split, Scan-Balken).
- Untertitel: Oswald, Gelb (248,204,28), unten mittig, max. 6 Wörter, ohne Schlusspunkt.

## Ton
- **Keine Hintergrundmusik** – die legt der Nutzer selbst in TikTok drunter. Nur Stimme + Effekte:
  Whoosh + Glitch-Sound bei Schnitten, Glitch beim Schlagwort, Boom beim Serif-Wort, Riser vor dem Schluss.
  Lautheit −14 LUFS. (Eigene Drone gibt es noch: `MUSIC = True` in der story.py.)

## Bauen
`python3 studio/doku/make_doku.py <slug> --still --preview` (Standbilder) → `python3 studio/doku/make_doku.py <slug>`
(≈30 min). Vorlage: `studio/videos/filter/story.py`.

Credits für die Videobeschreibung: Planeten-Texturen © Solar System Scope (CC BY 4.0), Fotos: NASA/JPL-Caltech.
