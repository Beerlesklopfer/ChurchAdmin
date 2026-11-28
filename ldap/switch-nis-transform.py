#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hilfsprogramm zu switch-nis-to-rfc2307bis.sh: baut aus einer Konfigurations-LDIF (slapcat -n 0) eine neue,
in der das Schema "nis" durch "rfc2307bis" ersetzt ist.

Aufruf: switch-nis-transform.py <config-vor.ldif> <rfc2307bis.ldif> <config-neu.ldif>

Besonderheit TLS: In manchen Installationen steht olcTLSCipherSuite zweimal, im globalen Eintrag "cn=config" (oft ein
GnuTLS-Text wie "SECURE256:+SECURE128:...") und im Eintrag "olcDatabase={0}config". slapd liest den zweiten Eintrag
nach dem globalen und ueberschreibt ihn: DER WERT AUS {0}config IST DER WIRKSAME. Ein GnuTLS-Text ist mit einem
OpenSSL-slapd (Debian) ungueltig und fuehrt zu "TLS init def ctx failed ... no cipher match". slapadd lehnt das
Attribut in {0}config aber ab. Deshalb wird der wirksame Wert in den globalen Eintrag uebernommen und aus {0}config
entfernt; das Verhalten bleibt gleich.
"""
import re
import sys


def unfold(text):
    out = []
    for line in text.split("\n"):
        if line.startswith(" ") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out


def entries(lines):
    cur, res = [], []
    for line in lines:
        if line.strip() == "":
            if cur:
                res.append(cur)
                cur = []
        elif not line.startswith("#"):
            cur.append(line)
    if cur:
        res.append(cur)
    return res


def transform(live, bis_entry):
    eff = None
    for e in live:
        if e[0] == "dn: olcDatabase={0}config,cn=config":
            eff = next((line for line in e if line.startswith("olcTLSCipherSuite:")), None)
    out, done = [], False
    for e in live:
        m = re.match(r"dn: cn=\{(\d+)\}nis,cn=schema,cn=config$", e[0])
        if m:
            n = m.group(1)
            out.append(["dn: cn={%s}rfc2307bis,cn=schema,cn=config" % n, "objectClass: olcSchemaConfig", "cn: {%s}rfc2307bis" % n]
                       + [line for line in bis_entry[1:] if not re.match(r"(dn|cn|objectClass):", line)])
            done = True
        elif e[0] == "dn: olcDatabase={0}config,cn=config":
            out.append([line for line in e if not line.startswith("olcTLSCipherSuite:")])
        elif e[0] == "dn: cn=config" and eff:
            out.append([line for line in e if not line.startswith("olcTLSCipherSuite:")] + [eff])
        else:
            out.append(e)
    if not done:
        raise SystemExit("kein nis-Eintrag gefunden")
    return out


def main():
    src, bis, dst = sys.argv[1:4]
    live = entries(unfold(open(src, encoding="utf-8").read()))
    b = entries(unfold(open(bis, encoding="utf-8").read()))
    if len(b) != 1:
        raise SystemExit("rfc2307bis.ldif muss genau einen Eintrag enthalten")
    out = transform(live, b[0])
    open(dst, "w", encoding="utf-8").write("\n\n".join("\n".join(e) for e in out) + "\n")


if __name__ == "__main__":
    main()
