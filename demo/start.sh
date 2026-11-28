#!/bin/bash
# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Startet slapd und ChurchAdmin (Django-Entwicklungsserver) im Demo-Container.
set -euo pipefail
systemctl start slapd
echo "ChurchAdmin-Demo: http://localhost:8000  (Anmeldung: daniel.wagner / demo, siehe demo/README.md)"
exec /venv/bin/python /app/main/manage.py runserver 0.0.0.0:8000
