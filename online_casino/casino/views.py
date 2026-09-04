from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse

def online_casino(request):
    return HttpResponse("Hello world!")