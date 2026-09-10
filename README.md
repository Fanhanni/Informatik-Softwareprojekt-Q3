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

# Admin:
To create admin type in terminal:
python manage.py create superuser
then define username, email and password 
then run server with
python manage.py runserver
append to link
/admin/ 
log in using your superuser 

# Merge Konflikte beheben (rebasing)
Git checkout \n
git fetch origin \n
git merge origin/main

# Auf Main Branch Mergen
git checkout main
git merge (Branch where changes were committed)
git push

# Benno Befehl to run file:
cd online_casino
python manage.py runserver
(wenn der port belegt ist: python manage.py runserver 7000)
