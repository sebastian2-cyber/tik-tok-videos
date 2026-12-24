# TikTok-Video-Werkstatt

Antworten immer auf Deutsch. Formate:
- **VOID WIDE** (NEUER Standard, Nutzer-Favorit): wie die Hits von @logan.void, 16:9 quer → `studio/VOID.md`
- **VOID hochkant** (älter, 9:16, nur auf Wunsch) → `studio/VOID.md`, unterer Teil
- **Doku** (alter Stil, nur auf Wunsch): düster-filmisch, „mind-blowing“ Themen → `studio/DOKU.md`
- **Klötzchen** (absurde Straftat → Polizei → Gefängnis) → `studio/STYLE.md`

Wenn der Nutzer ein neues Video will:
1. `bash studio/setup.sh` (Blender-Modul, Schriften, Python-Pakete).
2. Passende Stil-Bibel lesen. Thema: krass, fesselnd, gern aktuell (kurz per Websuche prüfen, Fakten stimmen lassen).
3. Story anlegen: VOID WIDE → `studio/videos/<slug>/story.py` nach `studio/videos/saturn/story.py`; hochkant → nach `studio/videos/doppelgaenger/story.py`; Doku → `studio/videos/<slug>/story.py` nach `studio/videos/filter/story.py`;
   Klötzchen → nach `studio/videos/waage/story.py`.
4. Standbilder prüfen und Fehler fixen, bevor final gerendert wird:
   VOID WIDE: `cd studio && python3 void/wide.py <slug> --voice`, dann `python3 tests/hoeren.py small <slug>`, `python3 tests/edges.py <slug>`,
   `python3 void/wide.py <slug> --still` (→ cache/<slug>/stills.jpg)
   VOID hochkant: `cd studio && python3 void/make_void.py <slug> --still`
   Doku: `cd studio && python3 doku/make_doku.py <slug> --still --preview`
   Klötzchen: `cd studio && python3 make_video.py <slug> --still --preview && python3 tests/sheet.py <slug>`
5. Final rendern im Hintergrund (VOID WIDE ≈10 min, Doku ≈30–40 min, Klötzchen ≈50 min) → MP4 an den Nutzer schicken.
6. `studio/videos/<slug>/caption.txt` schreiben (Frage + Hashtags + Bildnachweis) und mitschicken.
   Download fürs iPhone: Datei-Karte im Chat klappt beim Nutzer nicht → Video (< 50 MB, crf 28) auf Branch
   `downloads` pushen und Link `https://github.com/sebastian2-cyber/tik-tok-videos/raw/downloads/<Name>.mp4` geben.
Viral-Regeln & Posting-Zeiten: `studio/STRATEGIE.md` (Hook in 1,5 s, 61–85 s Länge, Kommentar-Frage am Ende).
Stimme: ElevenLabs **Dean (eleven_v3)**, klingt menschlich – Schlüssel als Secret in der Umgebung.
Bild: **immer düster und mysteriös** (dunkel, Lichtkegel, Nebel), Nutzer fand alles Helle schlecht → `studio/void/duester.py`, Regeln in `studio/VOID.md` („Look“).
Musik: **immer mit düsterer, auf dem Handy deutlich hörbarer Hintergrundmusik** („Crystal of Faded Childhood“, vom Nutzer gewählt, mit Düster-Effekt) → `studio/void/musik.py`, Ablauf in `studio/VOID.md` („Musik“).
Der Roh-Track liegt absichtlich NICHT im öffentlichen Repo: fehlt `studio/cache/musik/crystal.wav`, den Nutzer bitten, den Clip mit dem Sound nochmal zu schicken.
Immer zwei Fassungen auf `downloads`: `<Name>_Musik.mp4` und `<Name>.mp4` (ohne Musik, falls TikTok den Track stummschaltet).
Fertige Videos nicht ins Repo committen, wenn > 50 MB.
