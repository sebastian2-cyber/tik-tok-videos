# TikTok-Video-Werkstatt

Antworten immer auf Deutsch. Formate:
- **VOID** (NEUER Standard, Nutzer-Favorit): minimalistisch-elegant wie @logan.void, Hochformat → `studio/VOID.md`
- **Doku** (alter Stil, nur auf Wunsch): düster-filmisch, „mind-blowing“ Themen → `studio/DOKU.md`
- **Klötzchen** (absurde Straftat → Polizei → Gefängnis) → `studio/STYLE.md`

Wenn der Nutzer ein neues Video will:
1. `bash studio/setup.sh` (Blender-Modul, Schriften, Python-Pakete).
2. Passende Stil-Bibel lesen. Thema: krass, fesselnd, gern aktuell (kurz per Websuche prüfen, Fakten stimmen lassen).
3. Story anlegen: VOID → `studio/videos/<slug>/story.py` nach `studio/videos/doppelgaenger/story.py`; Doku → `studio/videos/<slug>/story.py` nach `studio/videos/filter/story.py`;
   Klötzchen → nach `studio/videos/waage/story.py`.
4. Standbilder prüfen und Fehler fixen, bevor final gerendert wird:
   VOID: `cd studio && python3 void/make_void.py <slug> --still` (→ cache/<slug>/stills.jpg)
   Doku: `cd studio && python3 doku/make_doku.py <slug> --still --preview`
   Klötzchen: `cd studio && python3 make_video.py <slug> --still --preview && python3 tests/sheet.py <slug>`
5. Final rendern im Hintergrund (Doku ≈30–40 min, Klötzchen ≈50 min) → MP4 an den Nutzer schicken.
6. `studio/videos/<slug>/caption.txt` schreiben (Frage + Hashtags + Bildnachweis) und mitschicken.
   Download fürs iPhone: Datei-Karte im Chat klappt beim Nutzer nicht → Video (< 50 MB, crf 28) auf Branch
   `downloads` pushen und Link `https://github.com/sebastian2-cyber/tik-tok-videos/raw/downloads/<Name>.mp4` geben.
Viral-Regeln & Posting-Zeiten: `studio/STRATEGIE.md` (Hook in 1,5 s, 61–85 s Länge, Kommentar-Frage am Ende).
Stimme: ElevenLabs **Dean (eleven_v3)**, klingt menschlich – Schlüssel als Secret in der Umgebung. Keine Hintergrundmusik (legt der Nutzer selbst drunter). Fertige Videos nicht ins Repo committen, wenn > 50 MB.
