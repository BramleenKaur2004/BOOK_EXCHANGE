from django.urls import path
from . import views

app_name = 'books'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('catalog/', views.catalog_view, name='catalog'),
    path('books/new/', views.book_create_view, name='book_create'),
    path('books/<int:pk>/', views.book_detail_view, name='book_detail'),
    path('books/<int:pk>/edit/', views.book_update_view, name='book_update'),
    path('books/<int:pk>/delete/', views.book_delete_view, name='book_delete'),
    path('my-listings/', views.my_listings_view, name='my_listings'),
    path('my-requests/', views.my_requests_view, name='my_requests'),
    path('requests/<int:pk>/<str:action>/', views.request_action_view, name='request_action'),
]
