from django.contrib import admin
from .models import Book, BorrowRequest


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'author',
        'category',
        'listing_type',
        'availability_status',
        'copies',
        'owner',
        'created_at'
    )
    list_filter = (
        'category',
        'listing_type',
        'availability_status',
        'condition',
        'created_at'
    )
    search_fields = (
        'title',
        'author',
        'isbn',
        'subject',
        'owner__username',
        'owner__email'
    )
    ordering = ('-created_at',)


@admin.register(BorrowRequest)
class BorrowRequestAdmin(admin.ModelAdmin):
    list_display = (
        'book',
        'requester',
        'status',
        'return_date',
        'created_at'
    )
    list_filter = ('status', 'created_at')
    search_fields = (
        'book__title',
        'requester__username',
        'requester__email',
        'message'
    )
    ordering = ('-created_at',)
