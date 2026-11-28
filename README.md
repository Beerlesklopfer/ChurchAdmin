# ChurchAdmin

![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-4.2-green?logo=django&logoColor=white)
![LDAP](https://img.shields.io/badge/LDAP-OpenLDAP-orange?logo=openldap)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.1-purple?logo=bootstrap&logoColor=white)
![License](https://img.shields.io/badge/License-AGPL--3.0-blue)
![Status](https://img.shields.io/badge/Status-Production-brightgreen)

## Was ist ChurchAdmin?

ChurchAdmin ist eine Webanwendung für Gemeinden, die ihre Mitglieder, Familien, Gruppen und Kommunikation an einem Ort verwalten möchten — einfach, sicher und datenschutzkonform.

**Für wen ist es gedacht?**
- Pastoren und Gemeindeleitung, die den Überblick behalten wollen
- Sekretariat und Mitarbeiter, die Mitgliederdaten pflegen
- Gemeindemitglieder, die ihre eigenen Daten verwalten möchten

## Was kann es?

### Mitglieder & Familien
- Mitglieder mit Kontaktdaten, Foto und Gruppenzugehörigkeit verwalten
- Familien als Einheit sehen: Oberhaupt, Ehepartner, Kinder
- Neue Mitglieder können sich selbst registrieren (mit Genehmigung durch die Leitung)
- Jedes Mitglied hat ein eigenes Profil und kann seine Daten selbst pflegen

### Gemeindeliste
- Übersichtliche Liste aller Familien und Mitglieder
- Als PDF exportierbar — praktisch für Hauskreise oder Gebetslisten
- Jedes Mitglied entscheidet selbst, ob es in der Liste erscheint (Datenschutz)

### Rundschreiben & E-Mail
- Gemeindebriefe und Ankündigungen direkt aus der Anwendung versenden
- Vorlagen in Du- und Sie-Form, personalisiert mit Namen
- Empfänger nach Gruppen, Status oder manuell wählbar
- Jede E-Mail enthält einen Abmelde-Link (DSGVO-konform)

### Berechtigungen
- Wer darf was? Übersichtliche Matrix für alle Gruppen
- Rollen wie Pastor, Ältester, Diakon, Sekretariat
- Feingranular: Wer darf Mitglieder sehen, bearbeiten, E-Mails versenden?

### Datenschutz (DSGVO)
- Impressum und Datenschutzerklärung — editierbar, ohne Programmierkenntnisse
- Jedes Mitglied kann seine gespeicherten Daten einsehen und exportieren
- Einwilligungen verwalten: E-Mail-Empfang, Sichtbarkeit in der Gemeindeliste
- Familienoberhaupter verwalten den Datenschutz für ihre Kinder
- Ab 16 Jahren können Jugendliche ihre Einstellungen selbst verwalten
- Recht auf Vergessenwerden: Löschantrag mit einem Klick

### Tickets & Fehlerberichte
- Probleme melden, Wünsche äußern, Aufgaben verteilen
- Jedes Gemeindemitglied kann Tickets erstellen
- Übersichtlich mit Status, Priorität und Kommentaren

### Sicherheit
- Passwort-Zurücksetzung per E-Mail (an die private Adresse)
- Deaktivierte Accounts werden beim Login blockiert
- Bei verdächtigen Login-Versuchen wird die Leitung benachrichtigt
- Automatische Datensicherung (LDAP-Backup mit Schema)

## Für Gemeindemitglieder

Nach der Anmeldung unter `wir.example-church.de` können Sie:

1. **Ihr Profil bearbeiten** — Telefon, Adresse, Foto, Passwort
2. **Ihre Familie sehen** — Familienoberhaupter können Daten der Kinder pflegen
3. **Die Gemeindeliste einsehen** — und als PDF herunterladen
4. **Datenschutz verwalten** — unter "Meine Daten (DSGVO)" im Menü
5. **Probleme melden** — unter "Tools → Tickets & Bugs"

---

## Für Administratoren

### Voraussetzungen

- Linux-Server mit Python 3.11+
- OpenLDAP (slapd) als Benutzerverwaltung
- nginx als Webserver
- Postfix für E-Mail-Versand

### Installation

```bash
git clone https://github.com/Beerlesklopfer/ChurchAdmin.git
cd ChurchAdmin

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python main/manage.py migrate
python main/manage.py seed_templates
python main/manage.py createsuperuser
python main/manage.py runserver
```

### Produktiv-Deployment

```bash
sudo bash deploy.sh
```

Das Script kümmert sich um alles: Dateien synchronisieren, Datenbank aktualisieren, E-Mail-Vorlagen einrichten, Dienst neu starten.

### LDAP-Schema einmalig erweitern

Auf Debian/Ubuntu zuerst `nis` durch `rfc2307bis` ersetzen (`sudo bash ldap/switch-nis-to-rfc2307bis.sh`), dann die
Schemas in der dokumentierten Reihenfolge laden und die Erweiterungen anwenden:

```bash
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/schema_extend_familyRole.ldif
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/schema_extend_familyRole_step2.ldif
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/schema_extend_accountDisabled.ldif
```

Vollständige Reihenfolge und Fehlerbilder: `docs/ldap-schemas.md`.

### LDAP absichern (wichtig)

Ein Standard-`slapd` gibt Verzeichnisdaten anonym heraus. `sudo bash ldap/apply-acl-hardening.sh` schließt den
anonymen Zugriff; angemeldete Mitglieder lesen weiter alles (Gemeindeliste, Familienbaum), Schreibrechte bleiben
unverändert. Details: `docs/ldap-security.md`.

### Einstellungen

Alle Einstellungen sind im Admin-Bereich unter **Anwendungseinstellungen** änderbar — kein Programmieren nötig:

| Einstellung | Beschreibung |
|-------------|-------------|
| Gemeindename | Wird überall angezeigt (Titel, Footer, E-Mails) |
| Anschrift | Für Impressum und Datenschutzerklärung |
| Kontakt-E-Mail | Antwort-Adresse für Gemeinde-Mails |
| Ansprechperson | Verantwortlicher im Sinne der DSGVO |

### Tech Stack

| Was | Womit |
|-----|-------|
| Anwendung | Django 4.2 / Python 3.13 |
| Benutzerverwaltung | OpenLDAP |
| Oberfläche | Bootstrap 5 |
| E-Mail-Editor | TinyMCE 6 |
| PDF-Export | ReportLab |
| Deployment | Gunicorn + nginx + systemd |
| Backup | Bareos LDAP-Plugin |

### Projektstruktur

```
ChurchAdmin/
├── main/          — Projekt-Konfiguration und LDAP-Anbindung
├── authapp/       — Benutzerverwaltung, Login, Berechtigungen
├── mailing/       — Rundschreiben und E-Mail-Vorlagen
├── privacy/       — Datenschutz, Impressum, Einwilligungen
├── tickets/       — Ticket-System und Fehlerberichte
├── templates/     — Alle HTML-Vorlagen
├── static/        — Design, Schriften, Editoren
├── ldap/          — LDAP-Schema-Erweiterungen (LDIF)
├── docs/          — Dokumentation (Architektur, Postfix, Nextcloud, Schemas)
├── tests/         — Tests und Fehlerbehebung
└── deploy.sh      — Installations-Script
```

## Dokumentation

Projektseite mit der gesamten Dokumentation: **<https://churchadmin.bernau.family>** (gebaut mit Hugo aus diesem README und `docs/`, siehe `site/`)
Dieselben Inhalte stehen im [Wiki](https://github.com/Beerlesklopfer/ChurchAdmin/wiki) (automatisch erzeugt mit `scripts/build_wiki.py`). Änderungen bitte immer hier im Repository, nicht im Wiki.

| Dokument | Beschreibung |
|----------|-------------|
| [Architektur](docs/architecture.md) | Gesamtübersicht: ChurchAdmin + LDAP + Postfix + Nextcloud |
| [Postfix](docs/postfix.md) | E-Mail-Konfiguration mit LDAP-Anbindung |
| [Nextcloud](docs/nextcloud.md) | Nextcloud LDAP-Integration |
| [Konfiguration](docs/configuration.md) | .env, AppSettings, LDAP — alles für eine neue Gemeinde |
| [LDAP-Schemas](docs/ldap-schemas.md) | Alle Schemas mit Installationsanleitung |
| [Troubleshooting](tests/TROUBLESHOOTING.md) | Fehlerbehebung und nützliche Befehle |

## Demo ausprobieren

```bash
podman run --rm -p 8000:8000 ghcr.io/beerlesklopfer/churchadmin-demo:latest
```

Dann <http://localhost:8000> öffnen. Alle Konten haben das Passwort `demo`:

| Rolle | Login |
|-------|-------|
| Admin | `daniel.wagner` |
| Pastorin | `miriam.sommer` |
| Mitglied | `elisabeth.krueger` |
| Kind | `lea.sommer` |

Die Gemeinde ist frei erfunden. Details, weitere Konten und Selbstbauen: [demo/README.md](demo/README.md)

## Screenshots

Aus der Demo, angemeldet als Pastorin (Mitgliederbereich: als Mitglied).

| | |
|---|---|
| ![Anmeldung](docs/screenshots/01-anmeldung.png) **Anmeldung** | ![Dashboard](docs/screenshots/03-dashboard.png) **Dashboard** |
| ![Benutzerverwaltung](docs/screenshots/04-benutzer.png) **Benutzerverwaltung** | ![Familien-Baum](docs/screenshots/05-familien.png) **Familien-Baum** |
| ![Gruppen](docs/screenshots/06-gruppen.png) **Gruppen** | ![Berechtigungs-Matrix](docs/screenshots/07-berechtigungen.png) **Berechtigungs-Matrix** |
| ![Startseite](docs/screenshots/02-startseite.png) **Startseite** | ![Mitgliederbereich](docs/screenshots/08-mitgliederbereich.png) **Mitgliederbereich mit Gemeindeliste** |

## Lizenz

Copyright (C) 2026 Jörg Bernau

[AGPL-3.0](LICENSE.md) — Der Quellcode ist frei verfügbar. Wenn Sie ChurchAdmin weiterentwickeln und öffentlich betreiben, müssen die Änderungen ebenfalls veröffentlicht werden.

## Autor

Jörg Bernau — [Joerg@Bernau.family](mailto:Joerg@Bernau.family)

Entwickelt mit Unterstützung von [Claude Code](https://claude.ai/claude-code) (Anthropic).
