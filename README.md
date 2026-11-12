# Beschreibung

Dies ist ein Softwareprojekt, was python und django verwendet. Dieses Projekt erstellt eine Online Casino Website, auf der einzelne User sich anmelden und dann auf verschiedene beliebte Casinospiele virtuelles Geld einsetzen können.
# Linksammlung

Roulette simulator: https://www.roulettesimulator.net/de/  
Überblick zu beliebten Casinospielen: https://www.winstar.com/blog/top-10-most-popular-games-at-the-casino/   
Software Beispiel auf Github: https://github.com/GizzZmo/Cassanova  
Cheat Sheet für Git commands: file:///H:/Downloads/SWTM-2088_Atlassian-Git-Cheatsheet.pdf  
Django W3 Schools: https://www.w3schools.com/django/django_intro.php  
Django Youtube tutorial: https://www.youtube.com/watch?v=nGIg40xs9e4 Django cheat sheet: https://dev.to/ericchapman/my-beloved-django-cheat-sheet-2056  
Inspo for profile database: https://reintech.io/blog/implementing-profiles-in-django-tutorial , https://learndjango.com/tutorials/django-userprofile-model  

Links for info pages:  
Slot machines: https://www.cachecreek.com/how-to-play-slots   
Poker: https://upswingpoker.com/poker-rules/   
Blackjack: https://www.spielbanken-bayern.de/spielinfos/spielregeln/black-jack  
Craps: https://www.potawatomi.com/blog/how-play-craps-in-depth-guide-dice-game  
Roulette: https://www.riverwind.com/blog/how-is-roulette-played-a-quick-guide-for-beginners/   
Baccarat: https://www.venetianlasvegas.com/resort/casino/table-games/how-to-play-baccarat.html 

# Startup
1. cd online_casino
2. python manage.py makemigrations
3. python manage.py migrate

# Admin

For auto creation of admin to work you must migrate To create an admin, run the following in the terminal:

    Create a superuser:

   python manage.py createsuperuser

    Enter the username, email, and password when prompted.
    Start the server:

   python manage.py runserver

    Append /admin/ to the local server link.
    Log in using your superuser credentials.

# Merge Konflikte beheben (rebasing)

git checkout
git fetch origin
git merge origin/main
# Auf Main Branch Mergen

git checkout main git merge (Branch where changes were committed) git push
# Benno Befehl to run file:

cd online_casino python manage.py runserver (wenn der port belegt ist: python manage.py runserver 7000)
# fix 404 error:

open second terminal and type: curl -I http://localhost:8000/admin/

# How to create Profiles for preexisting Users that don't have a profile yet:
python manage.py shell  

In there run:  
from django.contrib.auth.models import User  
from pages.models import Profile  
for user in User.objects.all():  
...     Profile.objects.get_or_create(user=user) --> note the last line is supposed to be indented because it is in a for loop

# For Poker directing to "Game coming soon"
Check urls.py and delete any line that directs to poker.html instead of poker_lobby.html ot poker_table.html
