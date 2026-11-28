# ChurchAdmin-Demo

Ein Container mit OpenLDAP und ChurchAdmin, gefüllt mit einer **frei erfundenen** Gemeinde
("Freie Gemeinde Musterstadt"). Zum Ausprobieren, für Screenshots und für die Entwicklung,
**nicht für den Betrieb**: Django-Entwicklungsserver, `DEBUG = True`, feste Passwörter.

## Starten

Fertiges Image aus der GitHub Container Registry:

```bash
podman run --rm -p 8000:8000 ghcr.io/beerlesklopfer/churchadmin-demo:latest
```

Oder selbst bauen (im Wurzelverzeichnis des Repositorys):

```bash
podman build -f demo/Containerfile -t churchadmin-demo .
podman run --rm -p 8000:8000 churchadmin-demo
```

Mit Docker gehen dieselben Befehle mit `docker` statt `podman`. Danach: <http://localhost:8000>

Die Daten liegen im Image. Mit `--rm` beginnt jeder Start wieder beim Ausgangsstand.

## Logins

Alle Demo-Konten haben das Passwort **`demo`**.

| Rolle | Login | Gruppen | Was man sieht |
|-------|-------|---------|---------------|
| Admin | `daniel.wagner` | Technik und Infrastruktur | Superuser: alles, inkl. Django-Admin |
| Pastorin | `miriam.sommer` | Pastor, Leitung | alle Rechte der Berechtigungsmatrix |
| Mitglied | `elisabeth.krueger` | Mitglieder, Hauskreis Nord | eigener Bereich, Gemeindeliste ansehen und exportieren |
| Kind | `lea.sommer` | Angehörige | nur der eigene Bereich, keine Mitgliederdaten |

Weitere Konten (ebenfalls Passwort `demo`): `thomas.becker` (Ältester), `sabine.hoffmann`
(Sekretariat), `samuel.okafor` (Diakon), `piotr.nowak` (Besucher) und deren Familien.
Alle Personen stehen in [`seed_demo.py`](seed_demo.py).

LDAP-Root (nur im Container): `cn=admin,dc=example-church,dc=de` / `demo-admin`.

## Aufbau

| Datei | Zweck |
|-------|-------|
| `Containerfile` | Debian trixie, slapd, Python-venv mit `requirements.txt` |
| `setup-ldap.sh` | Schemas in der Reihenfolge aus [`docs/ldap-schemas.md`](../docs/ldap-schemas.md), inkl. `ldap/switch-nis-to-rfc2307bis.sh`, plus memberOf-Overlay |
| `systemctl-shim.sh` | kleiner `systemctl`-Ersatz, weil der Container kein systemd hat |
| `seed_demo.py` | legt Personen, Familien, Gruppen, Gemeinde-Einstellungen und Berechtigungen an |
| `start.sh` | startet slapd und den Django-Server |

Der Workflow [`.github/workflows/demo-image.yml`](../.github/workflows/demo-image.yml) baut das
Image bei jedem Push auf `main` und legt es unter `ghcr.io/<owner>/churchadmin-demo` ab.

Die Screenshots in [`docs/screenshots/`](../docs/screenshots/) stammen aus dieser Demo.
