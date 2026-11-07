#!/bin/bash
# ChurchAdmin: ersetzt auf Debian/Ubuntu das vorinstallierte LDAP-Schema "nis" durch "rfc2307bis".
#
# Warum: Das Debian-Paket slapd laedt "nis" schon bei der Installation. "nis" und "rfc2307bis" definieren
# dieselben Namen und OIDs (posixAccount, posixGroup, uidNumber, ...). Deshalb scheitert
#   ldapmodify -Y EXTERNAL -H ldapi:/// -f ldap/rfc2307bis.ldif
# auf einem Standard-slapd. rfc2307bis ist noetig fuer Posix-Gruppen mit "member" (DN) statt "memberUid".
#
# Ablauf (offline, ca. 1 Minute): slapd stoppen, Konfiguration und Daten mit slapcat exportieren, in der
# Konfiguration nis durch rfc2307bis ersetzen, beides mit slapadd neu einlesen, slapd starten.
# Vor jedem Schritt wird gesichert; bei einem Fehler wird automatisch auf den alten Stand zurueckgestellt.
# Die Daten (Eintraege, Passwoerter, Gruppen) bleiben unveraendert.
#
#   sudo bash ldap/switch-nis-to-rfc2307bis.sh            # ausfuehren
#   sudo bash ldap/switch-nis-to-rfc2307bis.sh --dry-run  # nur die neue Konfiguration erzeugen und anzeigen
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
SCHEMA_LDIF=${SCHEMA_LDIF:-$HERE/rfc2307bis.ldif}
CONF_DIR=${CONF_DIR:-/etc/ldap/slapd.d}
DB_DIR=${DB_DIR:-/var/lib/ldap}
SERVICE=${SERVICE:-slapd}
LDAP_USER=${LDAP_USER:-openldap}
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1

die() { echo "FEHLER: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || die "bitte als root ausfuehren (sudo)."
[ -f "$SCHEMA_LDIF" ] || die "$SCHEMA_LDIF fehlt."
command -v slapcat >/dev/null && command -v slapadd >/dev/null || die "slapcat/slapadd fehlen (Paket slapd)."
command -v python3 >/dev/null || die "python3 fehlt."

schemas=$(ldapsearch -Y EXTERNAL -H ldapi:/// -LLL -b cn=schema,cn=config -s one dn 2>/dev/null | sed -n 's/^dn: cn={[0-9]*}\(.*\),cn=schema,cn=config$/\1/p' | tr '\n' ' ')
echo "Geladene Schemas: ${schemas:-<keine gelesen>}"
case " $schemas " in
  *" rfc2307bis "*) echo "rfc2307bis ist schon geladen: nichts zu tun."; exit 0;;
esac
case " $schemas " in
  *" nis "*) ;;
  *) echo "Kein nis-Schema geladen: rfc2307bis wird einfach hinzugefuegt."
     [ "$DRY" = 1 ] && exit 0
     ldapadd -Y EXTERNAL -H ldapi:/// -f "$SCHEMA_LDIF"; exit 0;;
esac

I=/root/ldap-schema-switch-$(date +%Y%m%d-%H%M%S)
mkdir -p "$I"; chmod 700 "$I"
SUFFIX=$(ldapsearch -Y EXTERNAL -H ldapi:/// -LLL -b cn=config '(olcSuffix=*)' olcSuffix 2>/dev/null | sed -n 's/^olcSuffix: //p' | head -1)
[ -n "$SUFFIX" ] || die "Suffix der Datenbank nicht gefunden."
echo "Datenbank: $SUFFIX   Sicherung: $I"

# Konfiguration exportieren und umbauen (nur lesen, solange slapd noch laeuft)
slapcat -n 0 > "$I/config-vor.ldif"
python3 - "$I/config-vor.ldif" "$SCHEMA_LDIF" "$I/config-neu.ldif" <<'PY'
import re, sys
src, bis, dst = sys.argv[1:4]
def unfold(t):
    o = []
    for l in t.split("\n"):
        if l.startswith(" ") and o: o[-1] += l[1:]
        else: o.append(l)
    return o
def entries(lines):
    cur, res = [], []
    for l in lines:
        if l.strip() == "":
            if cur: res.append(cur); cur = []
        elif not l.startswith("#"): cur.append(l)
    if cur: res.append(cur)
    return res
live = entries(unfold(open(src, encoding="utf-8").read()))
b = entries(unfold(open(bis, encoding="utf-8").read()))
assert len(b) == 1, "rfc2307bis.ldif muss genau einen Eintrag enthalten"
out, done = [], False
for e in live:
    m = re.match(r"dn: cn=\{(\d+)\}nis,cn=schema,cn=config$", e[0])
    if m:
        n = m.group(1)
        out.append(["dn: cn={%s}rfc2307bis,cn=schema,cn=config" % n, "objectClass: olcSchemaConfig", "cn: {%s}rfc2307bis" % n]
                   + [l for l in b[0][1:] if not re.match(r"(dn|cn|objectClass):", l)])
        done = True
    elif e[0] == "dn: olcDatabase={0}config,cn=config":
        # in manchen Installationen steht hier eine unzulaessige Altlast, die slapadd ablehnt
        out.append([l for l in e if not l.startswith("olcTLSCipherSuite:")])
    else:
        out.append(e)
assert done, "kein nis-Eintrag gefunden"
open(dst, "w", encoding="utf-8").write("\n\n".join("\n".join(e) for e in out) + "\n")
PY
echo "Neue Konfiguration: $I/config-neu.ldif"
if [ "$DRY" = 1 ]; then diff <(grep -E '^dn: cn=\{' "$I/config-vor.ldif") <(grep -E '^dn: cn=\{' "$I/config-neu.ldif") || true; exit 0; fi

restore() {
  echo "!! Fehler: stelle den alten Stand wieder her" >&2
  systemctl stop "$SERVICE" 2>/dev/null || true
  rm -rf "$CONF_DIR" "$DB_DIR"
  [ -d "$I/slapd.d.orig" ] && mv "$I/slapd.d.orig" "$CONF_DIR"
  [ -d "$I/ldap-db.orig" ] && mv "$I/ldap-db.orig" "$DB_DIR"
  systemctl start "$SERVICE" || true
  echo "Alter Stand wiederhergestellt. Sicherung: $I" >&2
}

systemctl stop "$SERVICE"
trap restore ERR
slapcat -b "$SUFFIX" > "$I/data-vor.ldif"
mv "$CONF_DIR" "$I/slapd.d.orig"; mv "$DB_DIR" "$I/ldap-db.orig"
mkdir "$CONF_DIR" "$DB_DIR"
slapadd -n 0 -F "$CONF_DIR" -l "$I/config-neu.ldif"
slapadd -b "$SUFFIX" -F "$CONF_DIR" -l "$I/data-vor.ldif"
slapschema -F "$CONF_DIR" -b "$SUFFIX"
chown -R "$LDAP_USER:$LDAP_USER" "$CONF_DIR" "$DB_DIR"
systemctl start "$SERVICE"
sleep 2
systemctl is-active --quiet "$SERVICE"
ldapsearch -Y EXTERNAL -H ldapi:/// -LLL -b cn=schema,cn=config -s one dn | grep -q rfc2307bis
trap - ERR
echo "Fertig: rfc2307bis ersetzt nis. Eintraege: $(grep -c '^dn:' "$I/data-vor.ldif") vor, $(slapcat -b "$SUFFIX" | grep -c '^dn:') nach dem Import."
echo "Sicherung (Originale) bleibt in $I liegen; nach einigen Tagen loeschen."
