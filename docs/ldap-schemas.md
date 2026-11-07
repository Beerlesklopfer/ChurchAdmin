# LDAP-Schemas fuer ChurchAdmin

## Voraussetzung (Debian/Ubuntu): nis durch rfc2307bis ersetzen

Das Debian-Paket `slapd` laedt das Schema **`nis`** schon bei der Installation. `nis` und `rfc2307bis` definieren
dieselben Namen und OIDs (`posixAccount`, `posixGroup`, `uidNumber`, ...) und koennen **nicht gleichzeitig** geladen
sein. Ein `ldapmodify -f ldap/rfc2307bis.ldif` auf einem Standard-`slapd` scheitert deshalb. `rfc2307bis` wird gebraucht,
damit Posix-Gruppen Mitglieder per DN (`member`) fuehren koennen statt per `memberUid`.

```bash
sudo bash ldap/switch-nis-to-rfc2307bis.sh --dry-run   # zeigt, was geaendert wird
sudo bash ldap/switch-nis-to-rfc2307bis.sh             # ersetzt nis durch rfc2307bis
```

Das Skript arbeitet offline (ca. 1 Minute): `slapd` stoppen, Konfiguration und Daten mit `slapcat` sichern, `nis` in der
Konfiguration durch `rfc2307bis` ersetzen, mit `slapadd` neu einlesen, `slapd` starten. Die Daten bleiben unveraendert
(Eintragsanzahl wird verglichen). Bei einem Fehler stellt es den alten Stand selbst wieder her. Die Sicherung liegt in
`/root/ldap-schema-switch-<Zeitstempel>/`. Ein zweiter Aufruf tut nichts ("rfc2307bis ist schon geladen").

**TLS-Hinweis:** Steht `olcTLSCipherSuite` in der Konfiguration zweimal (global in `cn=config` und in
`olcDatabase={0}config`), gilt der Wert aus `{0}config`; slapd liest ihn zuletzt. Ist der globale Wert ein GnuTLS-Text
(`SECURE256:+SECURE128:...`), startet ein OpenSSL-slapd (Debian) mit ihm nicht (`TLS init def ctx failed ... no cipher
match`). Das Skript uebernimmt deshalb den **wirksamen** Wert in den globalen Eintrag, damit das Verhalten gleich bleibt
(`ldap/switch-nis-transform.py`). Pruefen: `openssl ciphers '<Wert>'` muss eine Liste liefern.

## Installationsreihenfolge

Die Reihenfolge ist wichtig: Die Dateien `schema_extend_*.ldif` sind fest auf `cn={6}postmodernalperson` verdrahtet.
Der Index `{6}` entsteht nur, wenn `postModernalPerson` als **letztes** Schema geladen wird
(`{0}` core, `{1}` cosine, `{2}` rfc2307bis, `{3}` inetorgperson, `{4}` postfix, `{5}` nextcloud, `{6}` postModernalPerson).

```bash
# 0. nis -> rfc2307bis (siehe oben), danach:

# 1.-3. Neue Schemas: ldapadd (die Dateien haben kein changetype)
sudo ldapadd -Y EXTERNAL -H ldapi:/// -f ldap/postfix.ldif            # mailExtension, groupMail, mailDomain
sudo ldapadd -Y EXTERNAL -H ldapi:/// -f ldap/nextcloud.ldif          # nextCloudUser, nextCloudGroup
sudo ldapadd -Y EXTERNAL -H ldapi:/// -f ldap/postModernalPerson.ldif # birthDate, ... (zuletzt!)

# 4. ChurchAdmin-Erweiterungen: ldapmodify (Aenderungen am Schema {6})
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/schema_extend_familyRole.ldif
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/schema_extend_familyRole_step2.ldif
sudo ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/schema_extend_accountDisabled.ldif
```

Hinweis zu `schema_extend_familyRole.ldif`: Der erste Block legt das Attribut an, der zweite Block (Objektklasse
austauschen) kann mit `ldap_modify: No such attribute (16)` enden. Das ist harmlos, `..._step2.ldif` setzt die
Objektklasse anschliessend vollstaendig.

Danach den anonymen Zugriff schliessen: `docs/ldap-security.md`.

## Fehlerbilder

| Meldung | Ursache | Loesung |
|---------|---------|---------|
| `modify operation type is missing` | `ldapmodify` auf einer Schema-Datei ohne `changetype` | `ldapadd` verwenden |
| `ldap_add: Other (80)` / `olcAttributeTypes: Duplicate attributeType: "1.3.6.1.1.1.1.2"` beim Laden von `rfc2307bis` | `nis` ist geladen (gleiche OIDs) | `ldap/switch-nis-to-rfc2307bis.sh` |
| `No such object (32)` bei `schema_extend_*` | `postModernalPerson` ist nicht `{6}` | Reihenfolge wie oben, `postModernalPerson` zuletzt; Index pruefen (unten) |
| `No such attribute (16)` im 2. Block von `schema_extend_familyRole.ldif` | alte Definition der Objektklasse passt nicht | harmlos, `..._step2.ldif` ausfuehren |

## Schema-Uebersicht

| Datei | ObjectClasses | Attribute |
|-------|--------------|-----------|
| `rfc2307bis.ldif` | posixAccount, posixGroup (mit `member`) | uidNumber, gidNumber, homeDirectory, loginShell |
| `postfix.ldif` | mailExtension, groupMail, mailRecipient, mailDomain | mailRoutingAddress, mailAliasAddress, mailQuota, mailGroup, mailDomainName |
| `postModernalPerson.ldif` | postModernalPerson | birthDate, maidName, civilState, sex, Social Media (YouTube, Instagram, etc.) |
| `nextcloud.ldif` | nextCloudUser, nextCloudGroup | nextCloudEnabled, nextCloudQuota |
| `schema_extend_familyRole.ldif` | — | familyRole (head/spouse/child/dependent) |
| `schema_extend_accountDisabled.ldif` | — | accountDisabled (TRUE/FALSE) |

## Pruefung

```bash
# Installierte Schemas anzeigen
sudo ldapsearch -Y EXTERNAL -H ldapi:/// -b "cn=schema,cn=config" "(objectClass=olcSchemaConfig)" cn -LLL

# Bestimmtes Schema pruefen
sudo ldapsearch -Y EXTERNAL -H ldapi:/// -b "cn=schema,cn=config" "(cn=*postfix*)" -LLL

# Reihenfolge/Indizes anzeigen ({6} muss postmodernalperson sein)
sudo ldapsearch -Y EXTERNAL -H ldapi:/// -b "cn=schema,cn=config" -s one dn -LLL
```
