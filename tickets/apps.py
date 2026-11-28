# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later

from django.apps import AppConfig


class TicketsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tickets'
    verbose_name = 'Tickets & Bugs'
