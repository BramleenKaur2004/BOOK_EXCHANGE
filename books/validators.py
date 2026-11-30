import re
from datetime import date, timedelta
from django.core.exceptions import ValidationError


def validate_non_whitespace(value):
    """Ensure string is non-empty and not just spaces."""
    if not value or not str(value).strip():
        raise ValidationError("This field cannot be empty or contain only whitespace.")


def normalize_isbn(value):
    """Strip hyphens and whitespace from an ISBN string, converting X to uppercase."""
    if not value:
        return ''
    return re.sub(r'[\s\-]', '', str(value)).upper()


def validate_isbn(value):
    """
    Validate an optional ISBN-10 or ISBN-13 format and check digit.
    If value is empty, validation passes (optional field).
    """
    if not value:
        return

    clean = normalize_isbn(value)

    if len(clean) == 10:
        # Check that first 9 characters are digits and 10th is digit or 'X'
        if not re.match(r'^\d{9}[\dX]$', clean):
            raise ValidationError("ISBN-10 must contain 9 digits followed by a digit or 'X'.")
        # Check digit algorithm for ISBN-10
        total = sum((10 - i) * int(digit) for i, digit in enumerate(clean[:9]))
        check_digit = 10 if clean[9] == 'X' else int(clean[9])
        total += check_digit
        if total % 11 != 0:
            raise ValidationError("Invalid ISBN-10 check digit.")

    elif len(clean) == 13:
        # Check that all 13 characters are digits
        if not re.match(r'^\d{13}$', clean):
            raise ValidationError("ISBN-13 must contain exactly 13 digits.")
        # Check digit algorithm for ISBN-13
        total = sum(int(digit) * (1 if i % 2 == 0 else 3) for i, digit in enumerate(clean[:12]))
        expected_check = (10 - (total % 10)) % 10
        if int(clean[12]) != expected_check:
            raise ValidationError("Invalid ISBN-13 check digit.")

    else:
        raise ValidationError("ISBN must be either 10 or 13 digits long.")


def validate_return_date(value):
    """
    Requested return date must be strictly in the future and at most 90 days out.
    """
    today = date.today()
    if value <= today:
        raise ValidationError("Requested return date must be in the future.")
    max_date = today + timedelta(days=90)
    if value > max_date:
        raise ValidationError("Requested return date cannot be more than 90 days in the future.")
