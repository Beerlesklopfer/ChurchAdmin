# LDAP absichern - anonymen Zugriff schliessen

Ein LDAP-Server, der anonym antwortet, gibt die komplette Mitgliederliste heraus (Mail, Geburtsdatum, Familienrolle,
Gruppen). Das Debian-Paket `slapd` erlaubt anonymes Lesen in der Standardkonfiguration. Wer Port 636 (oder 389) aus dem
Internet erreichbar macht, wird innerhalb von Stunden von Scannern gefunden (auf einem Produktivserver wurden in einer
Woche 53 anonyme Verbindungen von 45 fremden Adressen gezaehlt; abgerufen wurde dort nur der Root-DSE, aber die Tuer
stand offen).

## 1. Zustand pruefen (aendert nichts)

```bash
sudo bash ldap/apply-acl-hardening.sh --check
# ANONYM: Bind abgelehnt (bind_anon gesperrt)   -> ok
# ANONYM: Bind moeglich, lesbare Eintraege ...  -> OFFEN
```

Von aussen, ohne Passwort (soll **scheitern**):

```bash
ldapsearch -x -H ldaps://ldap.example-church.de -b dc=example-church,dc=de -s base dn
```

Wer hat bisher anonym zugegriffen? (slapd-Protokollstufe 256 "stats" ist Debian-Standard)

```bash
sudo journalctl -u slapd --since "-7d" | grep -c 'BIND dn="" method=128'
sudo journalctl -u slapd --since "-7d" | grep -B1 -A3 'BIND dn=""' | grep -E "ACCEPT|SRCH|RESULT" | head
```

Ein Root-DSE-Abruf (`base="" scope=0`) verraet nur den Basis-DN und die Faehigkeiten des Servers. Eine Suche mit
`scope=2` unter `ou=Users` waere ein Datenabfluss.

## 2. Anwenden

```bash
sudo bash ldap/apply-acl-hardening.sh --dry-run   # zeigt den Block, aendert nichts
sudo bash ldap/apply-acl-hardening.sh             # sichert die alten Regeln, wendet an, prueft anschliessend
```

Wirkt sofort, ohne Neustart. Die alten Regeln liegen in `/root/ldap-acl-vor-<Zeitstempel>.ldif`.

| Regel | Wirkung |
|-------|---------|
| `olcDisallows: bind_anon` | kein anonymer Bind |
| `olcRequires: authc` | jede Operation braucht eine Anmeldung |
| `userPassword` | nur der Eigentuemer (`self`) liest/aendert; Anmeldung ueber Bind bleibt moeglich |
| `loginShell`, `gecos` | Root-DN und Eigentuemer schreiben; angemeldete Konten lesen |
| alle anderen Attribute | **angemeldete Konten lesen alles** (Gemeindeliste, Familienbaum); schreiben nur der Root-DN |

Schreiben, Anlegen und Loeschen aendern sich nicht (Test: 72 Pruefungen, vorher/nachher identisch).

### Warum "angemeldete lesen alles"

ChurchAdmin meldet Mitglieder per LDAP-Bind an und liest danach die Gemeindeliste und den Familienbaum mit dem Bind des
angemeldeten Mitglieds. Eine Beschraenkung auf den eigenen Eintrag oder die eigene Familie (Eintraege unter dem
Haushaltsvorstand) wuerde die Gemeindeliste leeren. Nur der anonyme Zugriff wird geschlossen.

## 3. Weitere Schritte

| Thema | Was tun |
|-------|---------|
| Port 389 | `/etc/default/slapd`: `SLAPD_SERVICES="ldapi:/// ldaps:///"`, `systemctl restart slapd`. Klartext-LDAP nur ueber `localhost`/`ldapi`, nie aus dem Netz |
| Root-DN (`cn=admin`) | starkes Passwort, regelmaessig tauschen; in `.env`, Postfix (`/etc/postfix/ldap/*.cf`), Dovecot und Nextcloud nachziehen |
| Lese-Dienstkonto | fuer Anwendungen, die nur lesen (z. B. ein Wiki oder WordPress): eigenes Konto `cn=reader,ou=Services,<Basis-DN>` ohne Schreibrechte statt `cn=admin`. Mit diesen Regeln liest es als angemeldetes Konto alles, schreiben darf es nicht |
| Firewall | Port 636 nur fuer die Hosts, die ihn brauchen; 389 geschlossen |
| TLS | gueltiges Zertifikat (siehe `architecture.md`), Clients mit `ldaps://` oder StartTLS |
| PAM/`nslcd` | falls Linux-Anmeldung per LDAP genutzt wird: `binddn`/`bindpw` eines Lese-Kontos in `/etc/nslcd.conf`; anonym geht danach nicht mehr |

## 4. Rueckweg

```bash
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f /root/ldap-acl-vor-<Zeitstempel>.ldif
```

## 5. Test

Die Regeln wurden auf einem frischen Debian-`slapd` (Container) und gegen einen Nachbau einer Produktivkonfiguration
mit echten Daten geprueft: anonym 0 lesbare Eintraege; Mitglied sieht alle Personen und fremde Posix-Attribute, aber nur
das eigene Passwort; Mitglied aendert nur sich selbst; Admin legt an, aendert, loescht; `posixGroup` mit `member` geht.
