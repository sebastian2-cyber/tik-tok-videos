# VOID-Stil (Standard ab Video 5)

Vorlage: US-Account @logan.void ("Space should terrify you") + Analyse des eigenen 400k-Videos
(„Wusstest du, dass du theoretisch niemals sterben kannst?“).

## Warum das 400k-Video lief
- Hook sagt etwas Unglaubliches **über den Zuschauer selbst** („du“ + Tod/Unsterblichkeit) – nicht über „das Weltall“.
- Thema mit Diskussions-Potenzial (Quanten-Unsterblichkeit: „stimmt das?“ → Kommentare).
- Hochformat, Text groß lesbar unter dem Bild, 68 s, ruhige Stimme, düstere Schlusspointe.

## Look (1:1 von der Vorlage)
- Hochformat 1080x1920, 25 fps. Hintergrund warm-schwarz (24,18,22), feiner Sternenstaub, Korn, Vignette.
- Bilder entsättigt (sat ~0.1–0.3), weich ins Dunkel maskiert, langsamer Push-in, 0,4 s Überblendungen.
- **Titel**: Montserrat Light, GROSS, extrem gesperrt (0,62 em), weiß, faden aus der Unschärfe ein.
- **Untertitel**: Roboto Condensed Light, klein geschrieben, ohne Satzzeichen, hellgrau, ein Satzteil.
- Dünne animierte Linien-Grafiken (Punkte „DU“, Verzweigungen, Raster), winzige gesperrte Labels.
- Kein Gold, kein Glitch, kein Shake. Leise SFX: tiefer Puls bei Titeln, sanfter Whoosh bei Schnitten.
- Kurze Sätze, Stimme Dean (eleven_v3), TEMPO 1.08, Pausen lassen.

## Bauen
`cd studio && python3 void/make_void.py <slug> --still`  → `cache/<slug>/stills.jpg` prüfen
`python3 void/make_void.py <slug>` → `videos/<slug>/<slug>.mp4` (≈15 min, 2D, kein Blender)
Story nach `videos/doppelgaenger/story.py`: SHOTS mit lines, vis(g,u,t,S), optional title=(TEXT, triggerwort, opts).
Bausteine in `void/gfx.py`: photo, sphere, star, glow, dust, warp, line, circle, dot, label.
