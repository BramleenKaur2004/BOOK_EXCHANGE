from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotFound, HttpResponseServerError
from django.shortcuts import render

def home_view(request):
    return render(request, 'books/home.html', {})

def catalog_view(request):
    return render(request, 'books/catalog.html', {})

def book_detail_view(request, pk):
    return HttpResponse(f"Book {pk}")

def book_create_view(request):
    return HttpResponse("Book Create")

def book_update_view(request, pk):
    return HttpResponse(f"Book Update {pk}")

def book_delete_view(request, pk):
    return HttpResponse(f"Book Delete {pk}")

def my_listings_view(request):
    return HttpResponse("My Listings")

def my_requests_view(request):
    return HttpResponse("My Requests")

def request_action_view(request, pk, action):
    return HttpResponse(f"Request {pk} {action}")

def custom_403_view(request, exception=None):
    return render(request, '403.html', status=403)

def custom_404_view(request, exception=None):
    return render(request, '404.html', status=404)

def custom_500_view(request):
    return render(request, '500.html', status=500)
