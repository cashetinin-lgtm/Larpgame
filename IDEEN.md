# IDEEN & PLÄNE — PIXEL BREACH

Hier können **alle** (du, deine Freunde und die KIs) neue Ideen, Features und Pläne für **PIXEL BREACH** sammeln.

### So fügst du eine Idee hinzu
Kopiere einfach eine Zeile unter den passenden Bereich:
```markdown
- [ ] **Kurzer Titel**: Was soll passieren? *(von: DeinName)*
```

---

## 1. Boarding & Innenkampf
*(Alle geplanten Quick-Wins umgesetzt!)*

## 2. Weltraum, Flotte & Gefahren
*(Alle geplanten Quick-Wins umgesetzt!)*

## 3. UI, Audio & Technik (Quick Wins)
*(Alle geplanten Quick-Wins umgesetzt!)*

## 4. MineEngineer Sandbox-Roadmap (Ausbau)
- [ ] **Meilenstein 3 (`CMD-006`)**: EVA (`12×28`), Planeten-Gravitation/Schichten, Drill/Welder/Grinder & 10 Erze.
- [ ] **Meilenstein 4 (`CMD-007`)**: Förderbänder, Dock-Connectors, Maschinen (`ORE -> INGOTS -> PARTS`), Strom-/O2-Solver.
- [ ] **Meilenstein 5 (`CMD-008`)**: Node-Editor (`P`), Rotoren/Hinges, Auto-Turrets, ORION-Tutorial & vollständiger Grid-Savegame.

## 5. Space-Engineers-Kern (2D)
- [ ] **Ein Grid für alles**: Innenraum = `module_grid`. Selbstgebaute Schiffe sind begehbar, Wände/Türen/Fenster/Böden sind Blöcke, `interior/map.py` wird nur noch Generator für Gegnerschiffe. *(von: Claude)*
- [ ] **Komponenten statt Zauberei**: Blöcke brauchen Teile (Stahlplatte, Motor, Computer). Welder baut Blueprint → Frame → Fertig nur mit Teilen aus dem Inventar, Grinder gibt sie zurück. *(von: Claude)*
- [ ] **Inventar mit Masse**: Cargo-Container, Gewicht beeinflusst Beschleunigung und Drehmoment (passt zu `GridEntity`). *(von: Claude)*
- [ ] **Druck & Atmosphäre pro Raum**: Flood-Fill über geschlossene Räume, Hüllenleck = Luft strömt ab (Partikel + Sog auf Spieler/Kisten), Schleusen, Helm-O2. *(von: Claude)*
- [ ] **Wracks ausschlachten**: Geenterte Schiffe können Block für Block abgebaut werden → Teile für den eigenen Bau. Verbindet Boarding mit Bauen. *(von: Claude)*
- [ ] **Blockschaden statt Gesamt-HP**: Treffer zerstören einzelne Blöcke, Durchschlag, Explosionen (Reaktor!), Brandausbreitung. Danach splittet `split_disconnected()` das Schiff. *(von: Claude)*
- [ ] **Neue Blöcke**: Batterie, Solar, Cargo, Tür, Fenster, Lampe, Landegestell, Dock-Connector, Merge-Block, Raffinerie, Assembler. *(von: Claude)*
- [ ] **Blueprint-Projektor**: Schiff als Hologramm speichern, laden und vom Welder nachbauen lassen. *(von: Claude)*
- [ ] **Waffenblöcke**: Gatling, Raketen, Railgun, Point-Defense gegen Raketen, Auto-Turret (Node-Editor aus `CMD-008`). *(von: Claude)*
- [ ] **Stationen & statische Grids**: Plattformen, die nicht fliegen, mit Docking von Flottenschiffen. *(von: Claude)*
- [ ] **Planeten-Landung**: Orbit-Modus von oben mit Gravitationsbrunnen, Landung wechselt in eine 2D-Seitenansicht (Schwerkraft, Gelände, Erze). *(von: Claude)*
- [ ] **Physik-Chaos als Feature**: Rotor-Arme, Ladung die verrutscht, Kollisionsschaden per Impuls. *(von: Claude)*
- [ ] **Fraktionen & Aufträge**: Sektorkarte, Handelsstationen, Piraten, Eskort- und Bergungsaufträge statt nur Sektorzähler. *(von: Claude)*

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
- [x] **Audio-Mute (`M`) & Hintergrund-Drone**: Schnelle Stummschaltung für SFX + dezenter Weltraum-Synth
- [x] **Quick-Save & Quick-Load (`F5` / `F9`)**: Sektor-, Flotten-, Upgrade- und Gegner-Fortschritt in `savegame.json` speichern/laden
- [x] **Breach-Minigame nach Schiffsklasse**: `scout` / `corvette` / `frigate` Timing + lautloser Cut überrascht Crew
- [x] **Asteroiden-Abbau, Kollision & Solar-Flare-Event**: Abbau-Laser per Linksklick (+Schrott) & periodischer Ionensturm
- [x] **Minimap-Zoom (`V`) & `F3`-Debug-Overlay**: Umschaltbarer Radar-Zoom + Telemetrie-Debug-Anzeige
- [x] **MineEngineer Meilenstein 1 (`CMD-004`)**: Deterministische `60 Hz / 10 Hz`-Loops, Dark-Space-Industrial-Palette & `32×32` Streaming-Chunks (`auto_tile_mask`)
- [x] **MineEngineer Meilenstein 2 (`CMD-005`)**: Modulare Blöcke mit 4 Zuständen (`Blueprint`, `Frame`, `Fertig`, `Risse`), Schwerpunkt/Drehmoment-Physik, Bau-Modus (`B` + `1-4`) & BFS-Grid-Split-Trümmer
