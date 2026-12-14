# TikTok-Video-Werkstatt

Antworten immer auf Deutsch. Es gibt zwei Formate:
- **Doku** (Standard, wenn nichts gesagt wird): düster-filmisch, „mind-blowing“ Themen → `studio/DOKU.md`
- **Klötzchen** (absurde Straftat → Polizei → Gefängnis) → `studio/STYLE.md`

Wenn der Nutzer ein neues Video will:
1. `bash studio/setup.sh` (Blender-Modul, Schriften, Python-Pakete).
2. Passende Stil-Bibel lesen. Thema: krass, fesselnd, gern aktuell (kurz per Websuche prüfen, Fakten stimmen lassen).
3. Story anlegen: Doku → `studio/videos/<slug>/story.py` nach `studio/videos/filter/story.py`;
   Klötzchen → nach `studio/videos/waage/story.py`.
4. Standbilder prüfen und Fehler fixen, bevor final gerendert wird:
   Doku: `cd studio && python3 doku/make_doku.py <slug> --still --preview`
   Klötzchen: `cd studio && python3 make_video.py <slug> --still --preview && python3 tests/sheet.py <slug>`
5. Final rendern im Hintergrund (Doku ≈30 min, Klötzchen ≈50 min) → MP4 an den Nutzer schicken.
Stimme: ElevenLabs **Dean (eleven_v3)**, klingt menschlich – Schlüssel als Secret in der Umgebung. Keine Hintergrundmusik (legt der Nutzer selbst drunter). Fertige Videos nicht ins Repo committen, wenn > 50 MB.
