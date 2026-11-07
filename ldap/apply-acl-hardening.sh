#!/bin/bash
# ChurchAdmin: schliesst den anonymen Zugriff auf das LDAP-Verzeichnis (siehe docs/ldap-security.md).
#   sudo bash ldap/apply-acl-hardening.sh --check     # zeigt den Ist-Zustand (anonym lesbar? ja/nein), aendert nichts
#   sudo bash ldap/apply-acl-hardening.sh --dry-run   # zeigt den LDIF-Block, der angewendet wuerde
#   sudo bash ldap/apply-acl-hardening.sh             # sichert die alte Regeln und wendet an (wirkt sofort, kein Neustart)
# Rueckweg: die gesicherte Datei (Pfad steht in der Ausgabe) mit ldapmodify -Y EXTERNAL -H ldapi:/// -f <Datei> einspielen.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TEMPLATE=${TEMPLATE:-$HERE/acl-hardening.ldif.in}
MODE=${1:-apply}
die() { echo "FEHLER: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || die "bitte als root ausfuehren (sudo)."
q() { ldapsearch -Y EXTERNAL -H ldapi:/// -LLL "$@" 2>/dev/null; }

DB_DN=$(q -b cn=config '(&(objectClass=olcDatabaseConfig)(olcSuffix=*))' dn | sed -n 's/^dn: //p' | head -1)
SUFFIX=$(q -b cn=config '(&(objectClass=olcDatabaseConfig)(olcSuffix=*))' olcSuffix | sed -n 's/^olcSuffix: //p' | head -1)
ROOT_DN=$(q -b "$DB_DN" -s base olcRootDN | sed -n 's/^olcRootDN: //p')
[ -n "$DB_DN" ] && [ -n "$SUFFIX" ] && [ -n "$ROOT_DN" ] || die "Datenbank/Suffix/Root-DN nicht lesbar (laeuft slapd, gibt es ldapi:///?)."
echo "Datenbank: $DB_DN   Suffix: $SUFFIX   Root-DN: $ROOT_DN"

check() {
  local URI=${LDAP_URI:-ldapi:///}
  if ldapwhoami -x -H "$URI" >/dev/null 2>&1; then
    local n; n=$(ldapsearch -x -LLL -H "$URI" -b "$SUFFIX" -z 5 '(objectClass=*)' dn 2>/dev/null | grep -c '^dn:' || true)
    echo "ANONYM: Bind moeglich, lesbare Eintraege (max. 5 gezaehlt): $n   -> OFFEN, bitte ohne --check anwenden"
    return 1
  fi
  echo "ANONYM: Bind abgelehnt (bind_anon gesperrt)   -> ok"
}
[ "$MODE" = "--check" ] && { check; exit $?; }

NEW=$(sed -e "s|@DB_DN@|$DB_DN|g" -e "s|@ROOT_DN@|$ROOT_DN|g" "$TEMPLATE")
[ "$MODE" = "--dry-run" ] && { echo "$NEW"; exit 0; }

I=/root/ldap-acl-vor-$(date +%Y%m%d-%H%M%S).ldif
{
  echo "dn: $DB_DN"; echo "changetype: modify"; echo "replace: olcAccess"
  q -b "$DB_DN" -s base olcAccess | sed -e ':a;N;$!ba;s/\n //g' | grep '^olcAccess:'
  q -b "$DB_DN" -s base olcRequires | grep -q '^olcRequires:' && { echo "-"; echo "replace: olcRequires"; q -b "$DB_DN" -s base olcRequires | grep '^olcRequires:'; } || { echo "-"; echo "delete: olcRequires"; }
  echo; echo "dn: cn=config"; echo "changetype: modify"
  if q -b cn=config -s base olcDisallows | grep -q '^olcDisallows:'; then echo "replace: olcDisallows"; q -b cn=config -s base olcDisallows | grep '^olcDisallows:'; else echo "delete: olcDisallows"; fi
} > "$I"; chmod 600 "$I"
echo "Alte Regeln gesichert in: $I"
echo "$NEW" | ldapmodify -Y EXTERNAL -H ldapi:/// >/dev/null
echo "Angewendet."
check || { echo "WARNUNG: anonymer Zugriff ist trotzdem noch moeglich." >&2; exit 1; }
