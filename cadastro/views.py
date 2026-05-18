from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect

# Create your views here.
from django.template import RequestContext, Template, Context


@login_required
def index(request):
    return redirect("/admin")
