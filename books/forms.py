from datetime import date, timedelta
from django import forms
from .models import Book, BorrowRequest
from .validators import validate_isbn, validate_non_whitespace, validate_return_date


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            'title',
            'author',
            'isbn',
            'edition',
            'copies',
            'category',
            'subject',
            'condition',
            'listing_type',
            'availability_status',
            'description',
            'cover_image',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g. Introduction to Algorithms',
                'required': True,
                'minlength': 2,
                'maxlength': 255
            }),
            'author': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g. Cormen, Leiserson, Rivest, Stein',
                'required': True,
                'minlength': 2,
                'maxlength': 255
            }),
            'isbn': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g. 978-0262033848 (optional 10 or 13 digits)',
                'pattern': r'^(?:\d[\d\- ]{8}[\dX]|\d[\d\- ]{11}\d)?$'
            }),
            'edition': forms.NumberInput(attrs={
                'class': 'form-input',
                'min': 1,
                'max': 50,
                'required': True
            }),
            'copies': forms.NumberInput(attrs={
                'class': 'form-input',
                'min': 1,
                'max': 20,
                'required': True
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g. Computer Science, CS-301'
            }),
            'condition': forms.Select(attrs={'class': 'form-select'}),
            'listing_type': forms.Select(attrs={'class': 'form-select'}),
            'availability_status': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 4,
                'placeholder': 'Highlight edition notes, condition details, or handover instructions...'
            }),
            'cover_image': forms.FileInput(attrs={
                'class': 'form-file-input',
                'accept': '.jpg,.jpeg,.png,.webp'
            }),
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        validate_non_whitespace(title)
        return title

    def clean_author(self):
        author = self.cleaned_data.get('author', '').strip()
        validate_non_whitespace(author)
        return author

    def clean_edition(self):
        edition = self.cleaned_data.get('edition')
        if edition is None or edition < 1 or edition > 50:
            raise forms.ValidationError("Edition must be an integer between 1 and 50.")
        return edition

    def clean_copies(self):
        copies = self.cleaned_data.get('copies')
        if copies is None or copies < 1 or copies > 20:
            raise forms.ValidationError("Copy count must be an integer between 1 and 20.")
        return copies

    def clean_isbn(self):
        isbn = self.cleaned_data.get('isbn', '').strip()
        if isbn:
            validate_isbn(isbn)
        return isbn


class BorrowRequestForm(forms.ModelForm):
    requester_email = forms.EmailField(
        required=True,
        label="Your Contact Email",
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'resident@university.ac.uk'
        }),
        help_text="The book owner will use this to coordinate exchange or return."
    )

    class Meta:
        model = BorrowRequest
        fields = ['message', 'return_date']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 3,
                'placeholder': 'Share your module name, why you need it, and your preferred handover time/location (at least 10 characters)...',
                'minlength': 10,
                'required': True
            }),
            'return_date': forms.DateInput(attrs={
                'class': 'form-input',
                'type': 'date',
                'required': True
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        today = date.today()
        tomorrow = today + timedelta(days=1)
        max_date = today + timedelta(days=90)
        self.fields['return_date'].widget.attrs.update({
            'min': tomorrow.isoformat(),
            'max': max_date.isoformat()
        })
        if user and user.is_authenticated and not self.initial.get('requester_email'):
            self.fields['requester_email'].initial = user.email

    def clean_message(self):
        msg = self.cleaned_data.get('message', '').strip()
        if len(msg) < 10:
            raise forms.ValidationError("Message must be at least 10 characters long.")
        return msg

    def clean_return_date(self):
        ret_date = self.cleaned_data.get('return_date')
        if ret_date:
            validate_return_date(ret_date)
        return ret_date
