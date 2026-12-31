# VOID WIDE (NEUER Standard, 16:9)

Vorlage: die vier bekanntesten Videos von @logan.void (Dino-Asteroid, Saturn, „What if we are the aliens?“, Neptun).
Vorlage zum Kopieren: `videos/saturn/story.py` (Geräusch-Hook) und `videos/aliens/story.py` („Was, wenn …“-Hook).

## Warum seine Videos laufen (gemessen)
- **Hook in 1,2–2,2 s**: „What if …“ oder „This is X.“ Danach ein Rätsel, das erst später aufgelöst wird
  (bei den Planeten ≈6 s echtes, unheimliches Geräusch ohne Erklärung → man MUSS bleiben).
- **Alle 5–8 s eine neue unglaubliche Tatsache**, dazu große Zahlen und eine Wende („But here’s the strange part“).
- **„Niemand weiß, warum“** + Schluss, der auf den Zuschauer zeigt („wir“, „du“) oder offen endet → Kommentare.
- 73–88 s, ruhige Stimme (142–156 Wörter/min), **17–22 Bildwechsel**, im Mittel alle 3–4 s, immer weich überblendet.
- Querformat 16:9. Bilder hell genug: 18–28 % des Bildes sind richtig hell (unsere alten Videos: 2–4 % → zu dunkel!).

## Look
- 1920x1080, 30 fps. Staub, VHS-Streifen, Korn.
- **DÜSTER (Nutzer: „Bilder zu hell, nicht mysteriös“, gilt immer):** kleines Motiv im Lichtkegel, Rest fällt ins Schwarze, kalte Tiefen, wenig Farbe,
  ziehender Nebel, Szenen tauchen aus dem Dunkel auf. Macht `void/duester.py` automatisch pro Szene (Bildmittel ≤ 25/255; Vorbild 27–50, unsere alten hellen Fassungen 64–68).
  Nachleuchten, wenn etwas absäuft: `SHOTS[k]["licht"] = dict(x=, y=, r=, rand=, kon=, ziel=, e=, sat=)`. Prüfen: `python3 tests/hell.py <video>`.
  Bildfüllend helle Fotos meiden, lieber freigestellte Motive im Schwarzen. Fertige ältere Videos: `void/nachdunkeln.py <ein> <aus>`.
- **Titel**: Montserrat Light, riesig, versetzte Größen, Wort für Wort mit der Stimme, Schlagschatten,
  ragen in die nächste Szene, gern HINTER Objekten (`c.title()` an der gewünschten Ebene aufrufen).
- **Untertitel**: klein, Roboto Condensed, klein geschrieben, unten mittig.

## Regeln
- Eigene Texte, eigene Grafik, freie Bilder. Nie sein Material oder eine Wort-für-Wort-Übersetzung
  (TikTok bremst „nicht original“, und es ist sein Werk).
- Jede Zahl vor dem Rendern per Websuche prüfen; Hypothesen als Frage erzählen.
- Echte Töne sind der beste Hook (`assets/sound/`: Cassini-Radio, Voyager-2-Staubeinschläge).

## Bauen
1. `cd studio && python3 void/wide.py <slug> --voice` (Stimme + Zeitplan)
2. `python3 tests/hoeren.py small <slug>` (Aussprache) und `python3 tests/edges.py <slug>` (jede Szene an den Rändern)
3. `python3 void/wide.py <slug> --still` → `cache/<slug>/stills.jpg`; einzelne Stellen: `--at 12.5,30`
4. `python3 void/wide.py <slug>` im Hintergrund (≈10 min) → `videos/<slug>/<slug>.mp4` und `<slug>_handy.mp4` (< 50 MB)
5. `python3 tests/abnahme.py <slug>` → Länge, Lautheit, Helligkeit, Stillstand, Kontaktbogen `cache/<slug>/abnahme.jpg`
6. Nur ein paar Sekunden ändern: `python3 void/wide.py <slug> --patch 72,76` (Länge und Ton müssen gleich bleiben)

Bausteine: `void/wide.py` (Klasse `C`: photo, over, fog, glow, stars, line, poly, dots, label, title …) und
`void/rt.py` (Raytracer: `planet` mit Ringen/Wolken/Atmosphäre, `rock` für Asteroiden).
`S.w("wort")` sucht Teilwörter: „in“ trifft auch „einer“ → eindeutige Wörter nehmen.

---

## Schwarzes Loch (`void/loch.py`)
Echte Lichtkrümmung (Schwarzschild), Beispiel: `videos/lochton/story.py` (`bh()`). `loch.karte(name, r=, hoehe=, fov=, roll=, ziel=)` rechnet die Lichtwege
einmal (≈7 s, liegt dann in `cache/loch/`), `loch.bild(karte, t, sky=…)` malt pro Bild nur noch das Gas. Karten vor dem Render einmal vorrechnen.
- Zeit `t` klein halten (0–15): das Gas wickelt sich sonst auf und bekommt Rillen wie eine Schallplatte.
- `innen=` legt ein Bild (z. B. Webb-Galaxien) in den Schatten: „Universum im Loch“.
- Ausschnitt verschieben über `ziel=(0, y, 0)`, nicht über die Bildposition, sonst sieht man die Bildkante.

## Bausteine für Themen ohne Planeten
- `void/extras.py`: `stoss`/`ring` (Druckwelle), `figur`/`staub` (Mensch als Schattenriss, zerfällt), `arme` (schwarze Tentakel), `schnee` (Schwebteilchen), `ringstich` (kreisende Stich-Ringe), `stempel`/`glyph` (Buchstaben im Raum), `text_breit` (Tippen mit Cursor).
- `void/bibliothek.py`: endlose sechseckige Bibliothek als Raytracer (`bild`, `ort`), ein Buch kann leuchten, Figur als Schattenriss. ≈1 s pro Bild.
- Bilder: `assets/dore` (Gustave Doré, gemeinfrei), `assets/meer` (NOAA Ocean Exploration + NASA, gemeinfrei). Nicht nehmen: Bilder von Ocean Exploration Trust/Nautilus und MBARI (nicht gemeinfrei).
- Vorlagen: `videos/gott` (Zahlen, Regler, Stich), `videos/bloop` (echter Ton, Fotos), `videos/babel` (Text, 3D-Raum).
- `void/feuerwerk.py`: Feuerwerk (Kugel, Weide, Ring und Formen: Herz, Sprechblase, Plus), Nachtstadt am Wasser mit Spiegelung, dazu Knall, Knistern, Pfeifen, Sog, Einschlag, Ticken.
- Vorlage `videos/silvester`: harmloser Einstieg → Wende nach 2 s; **Countdown-Uhr** oben läuft bis zum letzten Knall (Grund zum Dranbleiben), stirbt in der Mitte und kommt zurück;
  Like/Kommentar/Folgen als „Drei, zwei, eins“ in die Geschichte gebaut statt drangehängt. `hol.sh` holt die NASA-Bilder.
- Lauter Knall nie genau auf den Wortanfang legen (verschluckt „Blitz“ → „Witz“), sondern aufs Wortende: `S.end("Blitz")`. Mit Whisper gegenhören.
- `SUB_SATZ = True` in der Story trennt Untertitel immer am Satzende; `BLITZ` = wie hell ein Blitz kurz werden darf (Standard 0.22).
- Zeit in Szenen kann beim Überblenden negativ sein: nie `t ** 1.5` ohne `max(0, …)`. `tests/edges.py` findet das, nach JEDER Änderung laufen lassen. `tests/titel.py` meldet zu kurze Titel.

## Musik (Standard, gilt für WIDE und hochkant)
Nach dem Rendern, tauscht nur den Ton, Bild bleibt 1:1 (≈15 s pro Video):
1. In `void/musik.py` bei `CUES` eine Zeile für den Slug anlegen: `start` (bei echtem Planeten-Sound am Anfang erst danach), `still` = 1–2 s Stille
   an der krassesten Stelle („nichts“, „Herzstillstand“), `climax` = Szene des Wendepunkts (Drums setzen ein), sonst läuft sie bis zum Schluss aus.
2. `python3 void/musik.py <slug> videos/<slug>/<slug>_handy.mp4 cache/musik/out/<Name>_Musik.mp4`
3. **Hörbar am Handy?** `python3 tests/handyton.py <slug>`: Musik ab 250 Hz (nur das spielt ein Handy ab) unter der Stimme 10–11 dB, in Pausen ≈3 dB leiser als Dean.
   18 dB waren dem Nutzer „fast gar nicht“ hörbar. Regler: `HANDY`/`BASS` in `void/musik.py`.
4. Prüfen: `python3 tests/musikbild.py cache/musik/bild.png <slug>` (Pegel + Spektrum: Stopps leer? keine senkrechten Striche = Knackser?),
   `python3 tests/baender.py <slug>` (Klangfarbe gegen das Vorbild), `python3 tests/verstehen.py <slug>` (Stimme mit Musik so gut verständlich wie ohne?).
Harte Einschläge: der AAC-Encoder von ffmpeg macht daraus sonst Spitzen über 0 dB (Knackser). Deshalb immer `-aac_pns 0 -aac_tns 0` und die fertige MP4 dekodieren und gegen die WAV messen.
Düster-Effekt (Nutzerwunsch „mysteriös wie beim Typen, dunkel“): Track 11 % langsamer und 2 Halbtöne tiefer, Schicht eine Oktave darunter,
Bandleiern, Höhen gedämpft, großer dunkler Hall, Sub-Dröhnen auf dem Grundton, ferner Wind, tiefe Einschläge an Einsatz und Wendepunkt,
Sättigung (Bass bekommt Obertöne fürs Handy) und eine Geister-Schicht (reibende Halbtöne, ferne fallende Rufe). Nicht zu dumpf filtern: reiner Bass ist am Handy unhörbar.

# VOID hochkant (älter, 9:16)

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
