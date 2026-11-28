# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Legt die erfundene Demo-Gemeinde an: LDAP-Benutzer, Familien, Gruppen und die Django-Einstellungen.

Alle Personen sind frei erfunden. Jedes Demo-Konto hat das Passwort "demo".
Aufruf (im Demo-Container, slapd laeuft): /venv/bin/python demo/seed_demo.py
"""
import base64
import hashlib
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "main.settings")

import django  # noqa: E402

django.setup()

import ldap  # noqa: E402
import ldap.modlist  # noqa: E402
from django.conf import settings  # noqa: E402

from authapp.models import AppSettings, PermissionMapping  # noqa: E402

BASE_DN = settings.LDAP_BASE_DN
USERS = f"ou=Users,{BASE_DN}"
GROUPS = f"ou=Groups,{BASE_DN}"
DOMAIN = settings.CHURCH_DOMAIN
PASSWORD = "demo"

# cn, Vorname, Nachname, familyRole, Eltern-cn, Geburtsdatum, Telefon, Mobil, Anschrift
PEOPLE = [
    ("miriam.sommer", "Miriam", "Sommer", "head", None, "19790412", "05231 40 11 20", "0151 2345 6701", "Lindenweg 4, 12345 Musterstadt"),
    ("jonas.sommer", "Jonas", "Sommer", "spouse", "miriam.sommer", "19770903", "", "0151 2345 6702", ""),
    ("lea.sommer", "Lea", "Sommer", "child", "miriam.sommer", "20110218", "", "", ""),
    ("ben.sommer", "Ben", "Sommer", "child", "miriam.sommer", "20140705", "", "", ""),
    ("thomas.becker", "Thomas", "Becker", "head", None, "19680121", "05231 40 22 31", "0160 9876 5401", "Am Mühlbach 17, 12345 Musterstadt"),
    ("anna.becker", "Anna", "Becker", "spouse", "thomas.becker", "19700614", "", "0160 9876 5402", ""),
    ("paul.becker", "Paul", "Becker", "child", "thomas.becker", "20030329", "", "0160 9876 5403", ""),
    ("emma.becker", "Emma", "Becker", "child", "thomas.becker", "20071111", "", "", ""),
    ("daniel.wagner", "Daniel", "Wagner", "head", None, "19850807", "", "0171 5550 1201", "Gartenstraße 9, 12345 Musterstadt"),
    ("sarah.wagner", "Sarah", "Wagner", "spouse", "daniel.wagner", "19870130", "", "0171 5550 1202", ""),
    ("noah.wagner", "Noah", "Wagner", "child", "daniel.wagner", "20190422", "", "", ""),
    ("markus.schneider", "Markus", "Schneider", "head", None, "19740516", "05231 40 33 45", "0152 1112 2301", "Kirchplatz 2, 12345 Musterstadt"),
    ("julia.schneider", "Julia", "Schneider", "spouse", "markus.schneider", "19760927", "", "0152 1112 2302", ""),
    ("walter.schneider", "Walter", "Schneider", "dependent", "markus.schneider", "19460302", "05231 40 33 45", "", ""),
    ("sabine.hoffmann", "Sabine", "Hoffmann", "head", None, "19621008", "05231 40 44 50", "0157 3330 4401", "Birkenallee 23, 12345 Musterstadt"),
    ("elisabeth.krueger", "Elisabeth", "Krüger", "head", None, "19410119", "05231 40 55 12", "", "Rosenstraße 5, 12345 Musterstadt"),
    ("samuel.okafor", "Samuel", "Okafor", "head", None, "19920612", "", "0176 4440 5501", "Bahnhofstraße 41, 12345 Musterstadt"),
    ("grace.okafor", "Grace", "Okafor", "spouse", "samuel.okafor", "19940225", "", "0176 4440 5502", ""),
    ("piotr.nowak", "Piotr", "Nowak", "head", None, "19800731", "", "0162 7770 6601", "Feldweg 12, 12345 Musterstadt"),
    ("katarzyna.nowak", "Katarzyna", "Nowak", "spouse", "piotr.nowak", "19821204", "", "0162 7770 6602", ""),
    ("zofia.nowak", "Zofia", "Nowak", "child", "piotr.nowak", "20120909", "", "", ""),
]

# Funktion in der Gemeinde (LDAP-Attribut title, Spalte "Rolle")
TITLES = {
    "miriam.sommer": "Pastorin",
    "thomas.becker": "Ältester",
    "markus.schneider": "Ältester",
    "anna.becker": "Diakonin",
    "samuel.okafor": "Diakon",
    "sabine.hoffmann": "Gemeindesekretärin",
    "daniel.wagner": "Technik",
}

# Private Weiterleitungsadressen (mailExtension / mailRoutingAddress)
PRIVATE_MAIL = {
    "thomas.becker": "thomas.becker@example.net",
    "sabine.hoffmann": "sabine.hoffmann@example.org",
}

MEMBERS = ["miriam.sommer", "jonas.sommer", "thomas.becker", "anna.becker", "paul.becker", "daniel.wagner",
           "sarah.wagner", "markus.schneider", "julia.schneider", "sabine.hoffmann", "elisabeth.krueger",
           "samuel.okafor", "grace.okafor"]

# (Gruppenname, Eltern-Gruppe relativ zu ou=Groups oder None, Beschreibung, Mitglieder)
GROUP_TREE = [
    ("Mitglieder", None, "Alle Gemeindemitglieder", MEMBERS),
    ("Mitarbeiter", "cn=Mitglieder", "Mitarbeitende in Diensten", ["daniel.wagner", "sarah.wagner", "paul.becker", "samuel.okafor", "anna.becker"]),
    ("Technik und Infrastruktur", "cn=Mitarbeiter,cn=Mitglieder", "Technik, Server, Ton und Licht", ["daniel.wagner"]),
    ("Lobpreis", "cn=Mitarbeiter,cn=Mitglieder", "Musik im Gottesdienst", ["paul.becker", "samuel.okafor", "grace.okafor"]),
    ("Kindergottesdienst", "cn=Mitarbeiter,cn=Mitglieder", "Kinderprogramm am Sonntag", ["sarah.wagner", "julia.schneider"]),
    ("Besucher", None, "Regelmäßige Gäste", ["piotr.nowak", "katarzyna.nowak"]),
    ("Angehörige", None, "Angehörige ohne Mitgliedschaft", ["walter.schneider", "lea.sommer", "ben.sommer", "emma.becker", "noah.wagner", "zofia.nowak"]),
    ("Leitung", None, "Gemeindeleitung", ["miriam.sommer", "thomas.becker", "markus.schneider"]),
    ("Pastor", None, "Gemeinde-Funktion: Pastor", ["miriam.sommer"]),
    ("Älteste", None, "Gemeinde-Funktion: Älteste", ["thomas.becker", "markus.schneider"]),
    ("Diakone", None, "Gemeinde-Funktion: Diakone", ["anna.becker", "samuel.okafor"]),
    ("Sekretariat", None, "Gemeinde-Funktion: Sekretariat", ["sabine.hoffmann"]),
    ("Hauskreis Nord", None, "Hauskreis donnerstags, 19:30 Uhr", ["julia.schneider", "elisabeth.krueger", "grace.okafor", "jonas.sommer"]),
    ("Jugend", None, "Jugendkreis freitags", ["paul.becker", "emma.becker"]),
]


def ssha(password):
    salt = os.urandom(8)
    digest = hashlib.sha1(password.encode() + salt).digest()
    return b"{SSHA}" + base64.b64encode(digest + salt)


def enc(value):
    if isinstance(value, list):
        return [v.encode() for v in value]
    return [value.encode()]


def add(conn, dn, attrs):
    conn.add_s(dn, ldap.modlist.addModlist({k: enc(v) for k, v in attrs.items()}))


def user_dn(cn):
    for p in PEOPLE:
        if p[0] == cn:
            return f"cn={cn},cn={p[4]},{USERS}" if p[4] else f"cn={cn},{USERS}"
    raise KeyError(cn)


def seed_ldap():
    conn = ldap.initialize(settings.AUTH_LDAP_SERVER_URI)
    conn.simple_bind_s(settings.AUTH_LDAP_BIND_DN, settings.AUTH_LDAP_BIND_PASSWORD)

    for ou in ("Users", "Groups"):
        add(conn, f"ou={ou},{BASE_DN}", {"objectClass": ["top", "organizationalUnit"], "ou": ou})

    for uid_number, (cn, given, sn, role, parent, birth, phone, mobile, address) in enumerate(PEOPLE, start=10001):
        attrs = {
            "objectClass": ["top", "person", "organizationalPerson", "inetOrgPerson", "posixAccount", "postModernalPerson"],
            "cn": cn, "uid": cn, "givenName": given, "sn": sn, "displayName": f"{given} {sn}",
            "mail": f"{cn}@{DOMAIN}", "uidNumber": str(uid_number), "gidNumber": "30000",
            "homeDirectory": f"/home/{DOMAIN}/{cn}", "loginShell": "/bin/false",
            "birthDate": f"{birth}000000Z", "familyRole": role, "accountDisabled": "FALSE",
        }
        for key, val in (("telephoneNumber", phone), ("mobile", mobile), ("postalAddress", address),
                         ("title", TITLES.get(cn, ""))):
            if val:
                attrs[key] = val
        if cn in PRIVATE_MAIL:
            attrs["objectClass"].append("mailExtension")
            attrs["mailRoutingAddress"] = PRIVATE_MAIL[cn]
            attrs["mailRoutingEnabled"] = "TRUE"
        attrs = {k: enc(v) for k, v in attrs.items()}
        attrs["userPassword"] = [ssha(PASSWORD)]
        conn.add_s(user_dn(cn), ldap.modlist.addModlist(attrs))

    for name, parent, desc, members in GROUP_TREE:
        dn = f"cn={name},{parent + ',' if parent else ''}{GROUPS}"
        attrs = {
            "objectClass": enc(["top", "groupOfNames", "nextCloudGroup"]),
            "cn": enc(name), "description": enc(desc),
            "member": enc([user_dn(m) for m in members] or ["cn=nobody"]),
        }
        conn.add_s(dn, ldap.modlist.addModlist(attrs))

    conn.unbind_s()
    print(f"LDAP: {len(PEOPLE)} Personen, {len(GROUP_TREE)} Gruppen angelegt")


def seed_django():
    church = {
        "church_name": "Freie Gemeinde Musterstadt",
        "church_domain": DOMAIN,
        "church_address": "Kirchplatz 1, 12345 Musterstadt",
        "church_email": f"info@{DOMAIN}",
        "church_phone": "05231 40 00 00",
        "church_contact_person": "Miriam Sommer",
        "privacy_contact_person": "Sabine Hoffmann",
        "church_register": "VR 0000, Amtsgericht Musterstadt (Demo)",
        "church_tax_id": "000/000/0000, Finanzamt Musterstadt (Demo)",
    }
    for key, value in church.items():
        AppSettings.objects.update_or_create(key=key, defaults={"value": value, "category": "general"})

    everything = [p for p, _ in PermissionMapping.PERMISSION_CHOICES]
    mapping = {
        "Mitglieder": ["view_members", "export_members"],
        "Leitung": everything,
        "Pastor": everything,
        "Älteste": ["manage_notes", "send_massmail", "view_members", "export_members"],
        "Sekretariat": ["manage_users", "manage_families", "manage_registrations", "edit_members",
                        "view_members", "export_members", "send_massmail"],
        "Technik und Infrastruktur": everything,
    }
    for group, perms in mapping.items():
        for perm in perms:
            PermissionMapping.objects.get_or_create(permission=perm, group_name=group, defaults={"is_active": True})
    print("Django: Gemeinde-Einstellungen und Berechtigungen angelegt")


if __name__ == "__main__":
    seed_ldap()
    seed_django()
