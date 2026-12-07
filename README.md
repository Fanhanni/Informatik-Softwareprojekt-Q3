# Online Casino

Softwareprojekt mit Python und Django. Das Projekt ist eine Online-Casino-Website: Nutzer registrieren sich und setzen virtuelles Geld bei verschiedenen beliebten Casinospielen ein.

## Inhalt

- [Setup](#setup)
- [Server starten](#server-starten)
- [Admin-Zugang](#admin-zugang)
- [Git-Workflow](#git-workflow)
- [Troubleshooting](#troubleshooting)
- [Links](#links)

## Setup

```bash
cd online_casino
pip install -r requirements.txt
python manage.py migrate
```

`python manage.py makemigrations` ist nur nötig, wenn ihr Models geändert habt. Die erzeugten Migrationsdateien werden mit committet.

## Server starten

```bash
python manage.py runserver
```

Wenn der Port belegt ist, einen anderen verwenden:

```bash
python manage.py runserver 7000
```

## Admin-Zugang

Vorher müssen die Migrationen ausgeführt sein (`python manage.py migrate`).

1. Superuser anlegen. Benutzername, E-Mail und Passwort werden abgefragt:

   ```bash
   python manage.py createsuperuser
   ```

2. Server starten (siehe oben).
3. `/admin/` an die lokale Server-URL anhängen und mit den Superuser-Daten einloggen.

## Git-Workflow

### Änderungen aus `main` in den eigenen Branch holen (Merge-Konflikte beheben)

```bash
git checkout <dein-branch>
git fetch origin
git merge origin/main
```

Konflikte in den markierten Dateien lösen, dann `git add <datei>` und `git commit`.

### Branch in `main` mergen

```bash
git checkout main
git pull
git merge <branch-mit-den-änderungen>
git push
```

## Troubleshooting

### 404-Fehler

In einem zweiten Terminal prüfen, ob der Server die Admin-Seite ausliefert:

```bash
curl -I http://localhost:8000/admin/
```

### Profile für bestehende User anlegen

Für User, die noch kein Profil haben:

```bash
python manage.py shell
```

Dort ausführen:

```python
from django.contrib.auth.models import User
from pages.models import Profile

for user in User.objects.all():
    Profile.objects.get_or_create(user=user)
```

### Poker zeigt "Game coming soon"

In `urls.py` nachsehen und jede Zeile entfernen, die auf `poker.html` statt auf `poker_lobby.html` oder `poker_table.html` verweist.

## Links

### Python anywhere Link
- https://charlieknuepling.eu.pythonanywhere.com/ 

### Recherche und Vorlagen

- [Roulette-Simulator](https://www.roulettesimulator.net/de/)
- [Überblick: beliebte Casinospiele](https://www.winstar.com/blog/top-10-most-popular-games-at-the-casino/)
- [Software-Beispiel auf GitHub (Cassanova)](https://github.com/GizzZmo/Cassanova)

### Django und Git

- [Django bei W3Schools](https://www.w3schools.com/django/django_intro.php)
- [Django-Tutorial auf YouTube](https://www.youtube.com/watch?v=nGIg40xs9e4)
- [Django Cheat Sheet](https://dev.to/ericchapman/my-beloved-django-cheat-sheet-2056)
- Profil-Datenbank: [Reintech](https://reintech.io/blog/implementing-profiles-in-django-tutorial), [LearnDjango](https://learndjango.com/tutorials/django-userprofile-model)

### Spielregeln (für die Info-Seiten)

- [Slots](https://www.cachecreek.com/how-to-play-slots)
- [Poker](https://upswingpoker.com/poker-rules/)
- [Blackjack](https://www.spielbanken-bayern.de/spielinfos/spielregeln/black-jack)
- [Craps](https://www.potawatomi.com/blog/how-play-craps-in-depth-guide-dice-game)
- [Roulette](https://www.riverwind.com/blog/how-is-roulette-played-a-quick-guide-for-beginners/)
- [Baccarat](https://www.venetianlasvegas.com/resort/casino/table-games/how-to-play-baccarat.html)
