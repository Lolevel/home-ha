# home für Home Assistant

Verbindet Home Assistant mit der App **home** (meine kleine Zentrale): Aufgaben und Einkaufsliste erscheinen als echte To-do-Listen in HA, in beide Richtungen.

Dieses Repo wird automatisch aus dem (privaten) App-Repo gespiegelt. Es enthält keinen App-Code und keine Zugangsdaten.

## Installation über HACS

1. HACS -> ⋮ -> Benutzerdefinierte Repositories -> `https://github.com/Lolevel/home-ha`, Typ **Integration**
2. **home** installieren, Home Assistant neu starten
3. Einstellungen -> Geräte & Dienste -> Integration hinzufügen -> **home**
4. Adresse der App und einen API-Token aus der App (Einstellungen -> API-Tokens) eintragen.
   Der Token braucht `ha:read` und die Listen, die du sehen willst: `tasks:read`, `tasks:write`, `pantry:read`, `pantry:write`.

## Listen

| Entität                    | Inhalt                                      |
| -------------------------- | ------------------------------------------- |
| `todo.home_aufgaben`       | alle offenen Aufgaben, plus heute erledigte |
| `todo.home_aufgaben_heute` | was heute dran oder überfällig ist          |
| `todo.home_projekt_<name>` | eine Liste pro Projekt                      |
| `todo.home_einkaufsliste`  | die Einkaufsliste aus der Küche             |

Tipp: Gib `home Einkaufsliste` in HA den Alias „Einkaufsliste“, dann versteht Assist „Füge Milch zur Einkaufsliste hinzu“.

## Optional

- `packages/home_app.yaml`: Sensoren („Aufgaben heute“, „Bald essen“) und Sprachbefehle über `rest_command`
- `custom_sentences/de/home_app.yaml`: Sätze wie „Ich habe Milch gekauft“ oder „Was muss ich bald essen?“
