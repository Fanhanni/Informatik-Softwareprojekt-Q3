# Informatik-Softwareprojekt-Q3
# Beschreibung
Dies ist ein Softwareprojekt, was python und django verwendet.
Dieses Projekt erstellt eine Online Casino Website, auf der einzelne User sich anmelden und dann auf verschiedene beliebte Casinospiele virtuelles Geld einsetzen können.

# Linksammlung
Roulette simulator: https://www.roulettesimulator.net/de/   
Überblick zu beliebten Casinospielen: https://www.winstar.com/blog/top-10-most-popular-games-at-the-casino/ 
Software Beispiel auf Github: https://github.com/GizzZmo/Cassanova 
Cheat Sheet für Git commands: file:///H:/Downloads/SWTM-2088_Atlassian-Git-Cheatsheet.pdf
Django W3 Schools: https://www.w3schools.com/django/django_intro.php 
Django Youtube tutorial: https://www.youtube.com/watch?v=nGIg40xs9e4 
Django cheat sheet: https://dev.to/ericchapman/my-beloved-django-cheat-sheet-2056


## Admin
For auto creation of admin to work you must migrate
To create an admin, run the following in the terminal:

1. Create a superuser:
```bash
   python manage.py createsuperuser
```
2. Enter the username, email, and password when prompted.
3. Start the server:
```bash
   python manage.py runserver
```
4. Append `/admin/` to the local server link.
5. Log in using your superuser credentials.
# Merge Konflikte beheben (rebasing)
git checkout   
git fetch origin   
git merge origin/main

# Auf Main Branch Mergen
git checkout main
git merge (Branch where changes were committed)
git push

# Benno Befehl to run file:
cd online_casino
python manage.py runserver
(wenn der port belegt ist: python manage.py runserver 7000)

# fix 404 error:
open second terminal and type:
curl -I http://localhost:8000/admin/