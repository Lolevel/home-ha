# home für Home Assistant

Verbindet Home Assistant mit der App **home** (meine kleine Zentrale): Aufgaben und Einkaufsliste erscheinen als echte To-do-Listen in HA, in beide Richtungen.

Dieses Repo wird automatisch aus dem (privaten) App-Repo gespiegelt. Es enthält keinen App-Code und keine Zugangsdaten.

## Installation über HACS

1. HACS -> ⋮ -> Benutzerdefinierte Repositories -> `https://github.com/Lolevel/home-ha`, Typ **Integration**
2. **home** installieren, Home Assistant neu starten
3. Einstellungen -> Geräte & Dienste -> Integration hinzufügen -> **home**
4. Adresse der App und einen API-Token aus der App (Einstellungen -> API-Tokens) eintragen.
   Der Token braucht `ha:read` und die Listen, die du sehen willst: `tasks:read`, `tasks:write`, `pantry:read`, `pantry:write`.
   Für Auslöser-Knöpfe zusätzlich `triggers:read` und `triggers:write`.

## Listen

| Entität                    | Inhalt                                      |
| -------------------------- | ------------------------------------------- |
| `todo.home_aufgaben`       | alle offenen Aufgaben, plus heute erledigte |
| `todo.home_aufgaben_heute` | was heute dran oder überfällig ist          |
| `todo.home_projekt_<name>` | eine Liste pro Projekt                      |
| `todo.home_einkaufsliste`  | die Einkaufsliste aus der Küche             |

Tipp: Gib `home Einkaufsliste` in HA den Alias „Einkaufsliste“, dann versteht Assist „Füge Milch zur Einkaufsliste hinzu“.

## Auslöser als Knöpfe

Jeder Auslöser aus der App (Einstellungen -> Auslöser) erscheint als Knopf, z.B. `button.home_waschmaschine_fertig`.
Drücken führt ihn in der App aus. Danach feuert HA das Event `home_app_trigger_ran` mit der Antwort der App (`trigger`, `name`, `message`).

Zwei Blueprints helfen beim Drücken:

| Blueprint                                            | Wofür                                                                                |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `blueprints/automation/home_app/nfc_tag.yaml`        | HA-NFC-Tag scannen drückt einen Knopf, optional mit der Antwort als Benachrichtigung |
| `blueprints/automation/home_app/appliance_done.yaml` | Smarte Steckdose erkennt „Gerät fertig“ (Waschmaschine, Trockner, Spülmaschine)      |

Importieren: Einstellungen -> Automationen & Szenen -> Blueprints -> Blueprint importieren, dann den GitHub-Link zur Datei einfügen, z.B.
`https://github.com/Lolevel/home-ha/blob/main/blueprints/automation/home_app/appliance_done.yaml`.

Richtwerte für die Waschmaschine: läuft ab 20 W für 3 Minuten, fertig nach 5 Minuten unter 5 W. Schau in den Verlauf der Steckdose, wenn es nicht passt: Manche Maschinen ziehen im Standby mehr.

## Optional

- `packages/home_app.yaml`: Sensoren („Aufgaben heute“, „Bald essen“) und Sprachbefehle über `rest_command`
- `custom_sentences/de/home_app.yaml`: Sätze wie „Ich habe Milch gekauft“ oder „Was muss ich bald essen?“
