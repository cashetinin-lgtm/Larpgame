# IDEEN & PLÄNE — PIXEL BREACH

Hier können **alle** (du, deine Freunde und die KIs) neue Ideen, Features und Pläne für **PIXEL BREACH** sammeln.

### So fügst du eine Idee hinzu
Kopiere einfach eine Zeile unter den passenden Bereich:
```markdown
- [ ] **Kurzer Titel**: Was soll passieren? *(von: DeinName)*
```

---

## 1. Boarding & Innenkampf
- [ ] **Breach-Minigame nach Schiffsklasse**: Scout = leicht/breit, Fregatte = schnelleres Timing + Hitze-Anzeige + Bonus bei perfekter Serie (Crew weniger alarmiert).

## 2. Weltraum, Flotte & Gefahren
- [ ] **Asteroiden-Kollision, Erz & Reparatur**: Harte Kollisionen beschädigen Hüllenblöcke; abbaubare Erz-Brocken reparieren dein Schiff.
- [ ] **Solar-Flare-Event**: Seltenes Weltraum-Wetter, das kurzzeitig die Trägheitsdämpfer (`Z`) stört.

## 3. UI, Audio & Technik (Quick Wins)
- [ ] **Hintergrund-Drone**: Dezenter Weltraum-Synth, der bei feindlicher Nähe intensiver wird.
- [ ] **Minimap-Zoom & F3-Debug-Overlay**: Umschaltbarer Radar-Zoom sowie optionales `F3`-Overlay (FPS, Hitboxen, Entities).

## 4. MineEngineer Sandbox-Roadmap (Ausbau)
- [ ] **Meilenstein 1 (`CMD-004`)**: `60 Hz / 10 Hz` Engine, `32×32` Streaming-Chunks & Dark-Space-Industrial-Palette.
- [ ] **Meilenstein 2 (`CMD-005`)**: Modulares `GridEntity` (Masse/Schwerpunkt/Drehmoment) & BFS-Grid-Split.
- [ ] **Meilenstein 3 (`CMD-006`)**: EVA (`12×28`), Planeten-Gravitation/Schichten, Drill/Welder/Grinder & 10 Erze.
- [ ] **Meilenstein 4 (`CMD-007`)**: Förderbänder, Dock-Connectors, Maschinen (`ORE -> INGOTS -> PARTS`), Strom-/O2-Solver.
- [ ] **Meilenstein 5 (`CMD-008`)**: Node-Editor (`P`), Rotoren/Hinges, Auto-Turrets, ORION-Tutorial & vollständiger Grid-Savegame.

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
- [x] **Prozedurale Innenräume & Türen (`CMD-003`)**: Zufällige Raum-Layouts pro Seed + BFS-Erreichbarkeitsprüfung
- [x] **Sichtlinien (Line-of-Sight) & zerstörbare Deckung**: Tile-Grid-Raycast & zerstörbare Kisten (`50 HP`)
- [x] **Waffen-Loadout (`1 / 2 / 3 / R`)**: Pistole, Schrotflinte mit Nachladen (`R`) und Betäubungsstab inkl. Stealth-Takedown von hinten
- [x] **Verschiedene Gegner-Typen**: Rifleman, Schild-Trooper (blockt Frontalschüsse) und Medic (heilt Crew)
- [x] **Flotten-Befehle (`G`: `GUARD` / `FOLLOW` / `ATTACK`)**: Eskorten folgen oder greifen automatisch an
- [x] **Sektor-Kampagne & Schrott-Upgrades**: Sektor 1, 2, 3… mit wachsender Gegneranzahl + Upgrades (`Thrust`, `Suit HP`, `EMP Boost`) für Schrott (`SLV`)
- [x] **Ziel-Power & KI-Status am Gegner**: Anzeige von `PWR` und Status (`PATROL` / `SUSPICIOUS` / `EVADE` / `DISABLED`) im Space-HUD
- [x] **Audio-Mute (`M`)**: Schnelle Stummschaltung für SFX in Weltraum & Innenraum
- [x] **Quick-Save & Quick-Load (`F5` / `F9`)**: Sektor-, Flotten-, Upgrade- und Gegner-Fortschritt in `savegame.json` speichern/laden
