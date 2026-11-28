#!/bin/sh
# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Minimaler systemctl-Ersatz fuer den Demo-Container (kein systemd): kennt nur slapd.
for arg in "$@"; do
  case "$arg" in
    -*|slapd|slapd.service) ;;
    *) cmd=${cmd:-$arg} ;;
  esac
done
case "$cmd" in
  start)
    mkdir -p /run/slapd && chown openldap:openldap /run/slapd
    slapd -h "ldap:/// ldapi:///" -u openldap -g openldap -F /etc/ldap/slapd.d
    i=0; until ldapsearch -Y EXTERNAL -H ldapi:/// -LLL -s base -b "" namingContexts >/dev/null 2>&1; do
      i=$((i+1)); [ $i -gt 50 ] && exit 1; sleep 0.2; done ;;
  stop)
    pkill -x slapd || true
    while pgrep -x slapd >/dev/null; do sleep 0.2; done ;;
  is-active)
    pgrep -x slapd >/dev/null ;;
  *) echo "systemctl-shim: '$cmd' nicht unterstuetzt" >&2; exit 1 ;;
esac
