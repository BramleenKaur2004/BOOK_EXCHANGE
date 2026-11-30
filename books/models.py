from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator, MinLengthValidator
from django.core.exceptions import ValidationError
from accounts.validators import validate_avatar
from .validators import (
    validate_isbn,
    normalize_isbn,
    validate_non_whitespace,
    validate_return_date
)


class Book(models.Model):
    # Category Choices
    CATEGORY_TEXTBOOK = 'textbook'
    CATEGORY_REFERENCE = 'reference'
    CATEGORY_EXAM_GUIDE = 'exam_guide'
    CATEGORY_OTHER = 'other'

    CATEGORY_CHOICES = [
        (CATEGORY_TEXTBOOK, 'Textbook'),
        (CATEGORY_REFERENCE, 'Reference Manual'),
        (CATEGORY_EXAM_GUIDE, 'Exam Guide'),
        (CATEGORY_OTHER, 'Other Study Material'),
    ]

    # Condition Choices
    CONDITION_NEW = 'new'
    CONDITION_GOOD = 'good'
    CONDITION_FAIR = 'fair'
    CONDITION_WORN = 'worn'

    CONDITION_CHOICES = [
        (CONDITION_NEW, 'Like New'),
        (CONDITION_GOOD, 'Good'),
        (CONDITION_FAIR, 'Fair'),
        (CONDITION_WORN, 'Worn / Heavy Annotations'),
    ]

    # Listing Type Choices
    TYPE_LEND = 'lend'
    TYPE_SWAP = 'swap'

    LISTING_TYPE_CHOICES = [
        (TYPE_LEND, 'Lend'),
        (TYPE_SWAP, 'Swap'),
    ]

    # Availability Status Choices
    STATUS_AVAILABLE = 'available'
    STATUS_RESERVED = 'reserved'
    STATUS_BORROWED = 'borrowed'
    STATUS_SWAPPED = 'swapped'

    AVAILABILITY_CHOICES = [
        (STATUS_AVAILABLE, 'Available'),
        (STATUS_RESERVED, 'Reserved'),
        (STATUS_BORROWED, 'Borrowed'),
        (STATUS_SWAPPED, 'Swapped'),
    ]

    title = models.CharField(
        max_length=255,
        validators=[validate_non_whitespace],
        help_text="Full title of textbook or study material."
    )
    author = models.CharField(
        max_length=255,
        validators=[validate_non_whitespace],
        help_text="Primary author(s) or editor(s)."
    )
    isbn = models.CharField(
        max_length=20,
        blank=True,
        validators=[validate_isbn],
        help_text="Optional 10 or 13-digit ISBN (hyphens will be normalized)."
    )
    edition = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(50)],
        help_text="Edition number between 1 and 50."
    )
    copies = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Number of copies available (1 to 20)."
    )
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_TEXTBOOK
    )
    subject = models.CharField(
        max_length=150,
        blank=True,
        help_text="Academic department, subject, or module code (e.g., CS501, Econometrics)."
    )
    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        default=CONDITION_GOOD
    )
    listing_type = models.CharField(
        max_length=20,
        choices=LISTING_TYPE_CHOICES,
        default=TYPE_LEND
    )
    availability_status = models.CharField(
        max_length=20,
        choices=AVAILABILITY_CHOICES,
        default=STATUS_AVAILABLE
    )
    description = models.TextField(
        blank=True,
        help_text="Additional details: chapters included, notes, preferred return arrangements."
    )
    cover_image = models.ImageField(
        upload_to='book_covers/',
        blank=True,
        null=True,
        validators=[validate_avatar],
        help_text="Book cover or photo of resource (JPG, PNG, WEBP, max 2 MB)."
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='books'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} by {self.author}"

    def clean(self):
        super().clean()
        if self.title:
            self.title = self.title.strip()
            validate_non_whitespace(self.title)
        if self.author:
            self.author = self.author.strip()
            validate_non_whitespace(self.author)
        if self.subject:
            self.subject = self.subject.strip()
        if self.isbn:
            validate_isbn(self.isbn)
            self.isbn = normalize_isbn(self.isbn)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class BorrowRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_DECLINED = 'declined'
    STATUS_CANCELLED = 'cancelled'

    REQUEST_STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_DECLINED, 'Declined'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='borrow_requests'
    )
    requester = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='borrow_requests'
    )
    message = models.TextField(
        validators=[MinLengthValidator(10)],
        help_text="Explain why you need this book, module code, and handover preference (min 10 characters)."
    )
    return_date = models.DateField(
        validators=[validate_return_date],
        help_text="Expected return date (within the next 90 days)."
    )
    status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default=STATUS_PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Request by {self.requester.username} for '{self.book.title}' ({self.status})"

    def clean(self):
        super().clean()
        # Prevent user requesting own listing
        if hasattr(self, 'book') and hasattr(self, 'requester') and self.book and self.requester:
            if self.book.owner == self.requester:
                raise ValidationError("You cannot submit an exchange or borrow request for your own listing.")

            # Prevent duplicate active requests by the same user for the same book
            active_existing = BorrowRequest.objects.filter(
                book=self.book,
                requester=self.requester,
                status__in=[self.STATUS_PENDING, self.STATUS_ACCEPTED]
            )
            if self.pk:
                active_existing = active_existing.exclude(pk=self.pk)

            if active_existing.exists():
                raise ValidationError("You already have an active request for this book.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
