from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST
from django.db.models import Q, Count

from .models import Book, BorrowRequest
from .forms import BookForm, BorrowRequestForm


def home_view(request):
    """
    Public landing/showcase page featuring context statistics,
    latest available books, and how-it-works guidance.
    """
    total_books = Book.objects.count()
    available_now = Book.objects.filter(availability_status=Book.STATUS_AVAILABLE).count()
    active_members = User.objects.filter(books__isnull=False).distinct().count()
    recently_added = (
        Book.objects.filter(availability_status=Book.STATUS_AVAILABLE)
        .select_related('owner', 'owner__profile')
        .order_by('-created_at')[:4]
    )

    context = {
        'total_books': total_books,
        'available_now': available_now,
        'active_members': active_members,
        'recently_added': recently_added,
    }
    return render(request, 'books/home.html', context)


def catalog_view(request):
    """
    Paginated book catalog with Q-based search and multi-facet filtering.
    Preserves all query parameters across pagination.
    """
    books_qs = (
        Book.objects.all()
        .select_related('owner', 'owner__profile')
        .order_by('-created_at')
    )

    # Search query
    query = request.GET.get('q', '').strip()
    if query:
        books_qs = books_qs.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query) |
            Q(subject__icontains=query)
        )

    # Filter: Category
    category = request.GET.get('category', '').strip()
    if category:
        books_qs = books_qs.filter(category=category)

    # Filter: Availability Status
    status = request.GET.get('status', '').strip()
    if status:
        books_qs = books_qs.filter(availability_status=status)

    # Filter: Listing Type
    listing_type = request.GET.get('listing_type', '').strip()
    if listing_type:
        books_qs = books_qs.filter(listing_type=listing_type)

    # Pagination: 6 books per page
    paginator = Paginator(books_qs, 6)
    page_param = request.GET.get('page')

    try:
        page_obj = paginator.get_page(page_param)
    except (EmptyPage, PageNotAnInteger):
        page_obj = paginator.get_page(1)

    # Build query string preserving filters (excluding 'page')
    query_params = request.GET.copy()
    if 'page' in query_params:
        query_params.pop('page')
    query_string = f"&{query_params.urlencode()}" if query_params else ""

    context = {
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'query_string': query_string,
        'search_query': query,
        'selected_category': category,
        'selected_status': status,
        'selected_listing_type': listing_type,
        'category_choices': Book.CATEGORY_CHOICES,
        'status_choices': Book.AVAILABILITY_CHOICES,
        'type_choices': Book.LISTING_TYPE_CHOICES,
        'total_results': paginator.count,
    }
    return render(request, 'books/catalog.html', context)


def book_detail_view(request, pk):
    """
    Book detail view showing complete resource information,
    borrow/swap request form for non-owners, or owner controls.
    """
    book = get_object_or_404(
        Book.objects.select_related('owner', 'owner__profile'),
        pk=pk
    )

    request_form = None
    existing_request = None
    is_owner = request.user.is_authenticated and (request.user == book.owner)

    if request.user.is_authenticated and not is_owner:
        existing_request = BorrowRequest.objects.filter(
            book=book,
            requester=request.user,
            status__in=[BorrowRequest.STATUS_PENDING, BorrowRequest.STATUS_ACCEPTED]
        ).first()

        if request.method == 'POST':
            request_form = BorrowRequestForm(request.POST, user=request.user)
            if request_form.is_valid():
                borrow_req = request_form.save(commit=False)
                borrow_req.book = book
                borrow_req.requester = request.user
                try:
                    borrow_req.save()
                    messages.success(
                        request,
                        f"Your request for '{book.title}' has been submitted! The owner will be notified."
                    )
                    return redirect('books:book_detail', pk=book.pk)
                except Exception as e:
                    messages.error(request, str(e))
            else:
                messages.error(request, "Please correct the errors in your request.")
        else:
            request_form = BorrowRequestForm(user=request.user)

    context = {
        'book': book,
        'is_owner': is_owner,
        'request_form': request_form,
        'existing_request': existing_request,
    }
    return render(request, 'books/book_detail.html', context)


@login_required
def book_create_view(request):
    """
    Create a new book listing; owner is automatically assigned to current user.
    """
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save(commit=False)
            book.owner = request.user
            book.save()
            messages.success(request, f"Book '{book.title}' has been listed successfully!")
            return redirect('books:book_detail', pk=book.pk)
        else:
            messages.error(request, "Please check the form for errors.")
    else:
        form = BookForm()

    return render(request, 'books/book_form.html', {'form': form, 'is_create': True})


@login_required
def book_update_view(request, pk):
    """
    Update book details; strictly restricted to the listing owner.
    """
    book = get_object_or_404(Book, pk=pk)

    if book.owner != request.user:
        raise PermissionDenied("You do not have permission to edit this book listing.")

    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f"Listing for '{book.title}' updated successfully.")
            return redirect('books:book_detail', pk=book.pk)
        else:
            messages.error(request, "Please correct the errors in the update form.")
    else:
        form = BookForm(instance=book)

    return render(request, 'books/book_form.html', {'form': form, 'book': book, 'is_create': False})


@login_required
def book_delete_view(request, pk):
    """
    Delete a book listing with confirmation; owner only.
    """
    book = get_object_or_404(Book, pk=pk)

    if book.owner != request.user:
        raise PermissionDenied("You do not have permission to delete this book listing.")

    if request.method == 'POST':
        title = book.title
        book.delete()
        messages.success(request, f"Listing '{title}' was successfully deleted.")
        return redirect('books:my_listings')

    return render(request, 'books/book_confirm_delete.html', {'book': book})


@login_required
def my_listings_view(request):
    """
    Owner dashboard showing all user's listings and incoming borrow requests.
    """
    my_books = (
        Book.objects.filter(owner=request.user)
        .annotate(request_count=Count('borrow_requests'))
        .order_by('-created_at')
    )

    incoming_requests = (
        BorrowRequest.objects.filter(book__owner=request.user)
        .select_related('book', 'requester', 'requester__profile')
        .order_by('-created_at')
    )

    context = {
        'my_books': my_books,
        'incoming_requests': incoming_requests,
    }
    return render(request, 'books/my_listings.html', context)


@login_required
def my_requests_view(request):
    """
    View all active and historical requests made by the current user.
    """
    my_requests = (
        BorrowRequest.objects.filter(requester=request.user)
        .select_related('book', 'book__owner', 'book__owner__profile')
        .order_by('-created_at')
    )
    return render(request, 'books/my_requests.html', {'my_requests': my_requests})


@login_required
@require_POST
def request_action_view(request, pk, action):
    """
    Handle owner responses (accept/decline) or requester cancellation.
    Updates book availability status on acceptance.
    """
    borrow_request = get_object_or_404(
        BorrowRequest.objects.select_related('book', 'book__owner', 'requester'),
        pk=pk
    )

    book = borrow_request.book

    if action in ['accept', 'decline']:
        if book.owner != request.user:
            raise PermissionDenied("Only the book owner can accept or decline requests.")

        if action == 'accept':
            borrow_request.status = BorrowRequest.STATUS_ACCEPTED
            borrow_request.save()

            # Update book availability status
            if book.listing_type == Book.TYPE_SWAP:
                book.availability_status = Book.STATUS_SWAPPED
            else:
                book.availability_status = Book.STATUS_BORROWED
            book.save()

            messages.success(
                request,
                f"Accepted request from {borrow_request.requester.username} for '{book.title}'. Book status marked as {book.get_availability_status_display()}."
            )
        elif action == 'decline':
            borrow_request.status = BorrowRequest.STATUS_DECLINED
            borrow_request.save()
            messages.info(
                request,
                f"Declined request from {borrow_request.requester.username} for '{book.title}'."
            )

        return redirect('books:my_listings')

    elif action == 'cancel':
        if borrow_request.requester != request.user:
            raise PermissionDenied("You can only cancel your own requests.")

        if borrow_request.status != BorrowRequest.STATUS_PENDING:
            messages.error(request, "Only pending requests can be cancelled.")
            return redirect('books:my_requests')

        borrow_request.status = BorrowRequest.STATUS_CANCELLED
        borrow_request.save()
        messages.info(request, f"Cancelled your request for '{book.title}'.")
        return redirect('books:my_requests')

    else:
        messages.error(request, "Invalid action requested.")
        return redirect('books:home')


def custom_403_view(request, exception=None):
    return render(request, '403.html', status=403)


def custom_404_view(request, exception=None):
    return render(request, '404.html', status=404)


def custom_500_view(request):
    return render(request, '500.html', status=500)
