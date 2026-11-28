#!/bin/bash
# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Richtet die LDAP-Schemas im Demo-Container ein, genau in der Reihenfolge aus docs/ldap-schemas.md.
set -euo pipefail
L="ldapadd -Q -Y EXTERNAL -H ldapi:///"
M="ldapmodify -Q -Y EXTERNAL -H ldapi:///"

systemctl start slapd

# 0. nis -> rfc2307bis (das Skript aus dem Repository, offline mit slapcat/slapadd)
bash /app/ldap/switch-nis-to-rfc2307bis.sh

# 1.-3. Neue Schemas, postModernalPerson zuletzt (Index {6})
$L -f /app/ldap/postfix.ldif
$L -f /app/ldap/nextcloud.ldif
$L -f /app/ldap/postModernalPerson.ldif

# 4. ChurchAdmin-Erweiterungen (2. Block von familyRole darf scheitern, step2 setzt die Objektklasse)
$M -c -f /app/ldap/schema_extend_familyRole.ldif || true
$M -f /app/ldap/schema_extend_familyRole_step2.ldif
$M -f /app/ldap/schema_extend_accountDisabled.ldif

# memberOf-Overlay: ChurchAdmin liest Gruppenmitgliedschaften auch ueber memberOf
$M <<'EOF'
dn: cn=module{0},cn=config
changetype: modify
add: olcModuleLoad
olcModuleLoad: memberof
EOF
$L <<'EOF'
dn: olcOverlay=memberof,olcDatabase={1}mdb,cn=config
objectClass: olcOverlayConfig
objectClass: olcMemberOf
olcOverlay: memberof
olcMemberOfGroupOC: groupOfNames
olcMemberOfMemberAD: member
olcMemberOfMemberOfAD: memberOf
olcMemberOfRefInt: FALSE
EOF

ldapsearch -Q -Y EXTERNAL -H ldapi:/// -LLL -b cn=schema,cn=config -s one dn | sed -n 's/^dn: //p'
systemctl stop slapd
