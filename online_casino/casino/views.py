from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse

def online_casino(request):
    return HttpResponse("Hello world!")


from django.shortcuts import render

def blackjack(request):
    return render(request, 'casino/blackjack.html')

def poker(request):
    return render(request, 'casino/poker.html')

def roulette(request):
    return render(request, 'casino/roulette.html')

def baccarat(request):
    return render(request, 'casino/baccarat.html')

def craps(request):
    return render(request, 'casino/craps.html')

def slots_classic(request):
    return render(request, 'casino/slots_classic.html')

def slots_fruit(request):
    return render(request, 'casino/slots_fruit.html')

def slots_jackpot(request):
    return render(request, 'casino/slots_jackpot.html')