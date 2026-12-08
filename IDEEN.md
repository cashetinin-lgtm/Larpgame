# IDEEN & PLÄNE — PIXEL BREACH

Hier können **alle** (du, deine Freunde und die KIs) neue Ideen, Features und Pläne für **PIXEL BREACH** sammeln.

### So fügst du eine Idee hinzu
Kopiere einfach eine Zeile unter den passenden Bereich:
```markdown
- [ ] **Kurzer Titel**: Was soll passieren? *(von: DeinName)*
```

---

## 1. Boarding & Innenkampf
- [ ] **Prozedurale Innenräume & Türen (`CMD-003`)**: Zufällige Raum-Layouts pro Seed (Brücke, Maschinenraum, Frachtraum mit öffnenden Schleusentüren) + Flood-Fill-Check, damit jeder Raum erreichbar bleibt.
- [ ] **Sichtlinien (Line-of-Sight) & zerstörbare Deckung**: Raycast durch das Tile-Grid, damit Gegner nicht durch Wände sehen; Kisten fangen Schüsse ab, bis sie zerbrechen.
- [ ] **Waffen-Loadout (`1 / 2 / 3`)**: Pistole, Schrotflinte (stark auf kurze Distanz nach dem Breach) und Betäubungsstab / Stealth-Takedown von hinten.
- [ ] **Verschiedene Gegner-Typen**: Rifleman, Schild-Trooper (blockt Frontalschüsse) und Medic.
- [ ] **Breach-Minigame nach Schiffsklasse**: Scout = leicht/breit, Fregatte = schnelleres Timing + Hitze-Anzeige + Bonus bei perfekter Serie (Crew weniger alarmiert).

## 2. Weltraum, Flotte & Gefahren
- [ ] **Flotten-Befehle (`FOLLOW` / `GUARD` / `ATTACK`)**: Gekaperte Schiffe fliegen als Eskorte mit, bewachen Positionen oder helfen beim Einkreisen/EMP-Stören feindlicher Schiffe.
- [ ] **Sektor-Kampagne & Upgrades**: Nach Eroberung aller Schiffe Sprung in Sektor 2, 3, … mit stärkeren Gegnern; gesammelten Schrott zwischen Sektoren für Schub, Hülle, EMP-Cooldown und EVA-HP ausgeben.
- [ ] **Asteroiden-Kollision, Erz & Reparatur**: Harte Kollisionen beschädigen Hüllenblöcke; abbaubare Erz-Brocken reparieren dein Schiff.
- [ ] **Solar-Flare-Event**: Seltenes Weltraum-Wetter, das kurzzeitig die Trägheitsdämpfer (`Z`) stört.

## 3. UI, Audio & Technik (Quick Wins)
- [ ] **Ziel-Power & KI-Status am Gegner**: Anzeige von `PWR` (0–100%) und KI-Status (`PATROL` / `EVADE` / `DISABLED`) beim Anvisieren oder nach EMP-Treffer.
- [ ] **Audio-Mute (`M`) & Hintergrund-Drone**: Schnelle Stummschaltung für SFX + dezenter Weltraum-Synth, der bei feindlicher Nähe intensiver wird.
- [ ] **Minimap-Zoom & F3-Debug-Overlay**: Umschaltbarer Radar-Zoom sowie optionales `F3`-Overlay (FPS, Hitboxen, Entities).
- [ ] **Speichern & Laden**: Flotten-Status und Sektor-Fortschritt lokal speichern.

---

## Bereits umgesetzt ✅
- [x] 1:1 Block-basierte Schiffsrümpfe & gepanzerte Dächer (Innenraum erst nach Breach & in Nähe sichtbar)
- [x] OBB-Kollision ohne Reinbuggen in andere Schiffe
- [x] Manuelles Andocken mit Distanz-/Speed-/Winkel-Abgleich (`E`)
- [x] Plasma-Cutter Breach-Minigame + begehbare Docking-Brücke (auch zwischen eigenen Flottenschiffen)
- [x] Im eigenen Schiff herumlaufen & am Helm hinsetzen/aufstehen (`F`) mit purem Zoom-Übergang
- [x] Weiche additive Nebel-Gradienten, funkelnde Sterne, Planeten, Asteroiden & Zero-G-Partikel
- [x] 2D-Beleuchtung im Innenraum mit Taschenlampe & rotem Notlicht (`CMD-001`)
- [x] Gegner-KI-Zustände & EMP-Impuls (`Leertaste`, `CMD-002`)
