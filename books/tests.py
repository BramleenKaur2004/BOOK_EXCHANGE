from datetime import date, timedelta
from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError, PermissionDenied
from django.urls import reverse

from books.models import Book, BorrowRequest
from books.validators import validate_isbn, normalize_isbn, validate_return_date


class BookValidatorTests(TestCase):
    def test_isbn_normalization(self):
        self.assertEqual(normalize_isbn("978-0-262-03384-8"), "9780262033848")
        self.assertEqual(normalize_isbn("0-8044-2957-x"), "080442957X")
        self.assertEqual(normalize_isbn(""), "")

    def test_isbn_valid_10_digit(self):
        # 0471958697: valid check digit
        try:
            validate_isbn("0471958697")
            validate_isbn("0-8044-2957-X")
        except ValidationError:
            self.fail("validate_isbn raised ValidationError on valid ISBN-10.")

    def test_isbn_valid_13_digit(self):
        # 9780306406157: valid check digit
        try:
            validate_isbn("9780306406157")
            validate_isbn("978-0-262-03384-8")
        except ValidationError:
            self.fail("validate_isbn raised ValidationError on valid ISBN-13.")

    def test_isbn_bad_check_digit(self):
        # 0471958698 is invalid check digit for 10
        with self.assertRaises(ValidationError) as ctx:
            validate_isbn("0471958698")
        self.assertIn("Invalid ISBN-10 check digit", str(ctx.exception))

        # 9780306406158 is invalid check digit for 13
        with self.assertRaises(ValidationError) as ctx:
            validate_isbn("9780306406158")
        self.assertIn("Invalid ISBN-13 check digit", str(ctx.exception))

    def test_isbn_bad_length(self):
        with self.assertRaises(ValidationError):
            validate_isbn("123456789")  # 9 chars
        with self.assertRaises(ValidationError):
            validate_isbn("12345678901")  # 11 chars
        with self.assertRaises(ValidationError):
            validate_isbn("12345678901234")  # 14 chars

    def test_return_date_validators(self):
        today = date.today()
        # Today or past should fail
        with self.assertRaises(ValidationError) as ctx:
            validate_return_date(today)
        self.assertIn("must be in the future", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx:
            validate_return_date(today - timedelta(days=1))
        self.assertIn("must be in the future", str(ctx.exception))

        # More than 90 days out should fail
        with self.assertRaises(ValidationError) as ctx:
            validate_return_date(today + timedelta(days=91))
        self.assertIn("cannot be more than 90 days", str(ctx.exception))

        # 1 to 90 days should pass
        try:
            validate_return_date(today + timedelta(days=1))
            validate_return_date(today + timedelta(days=90))
        except ValidationError:
            self.fail("validate_return_date raised ValidationError on valid future date.")


class BookModelBoundsTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="prof_turing", email="turing@residence.edu", password="Password123!")

    def test_valid_book_creation(self):
        book = Book.objects.create(
            title="Introduction to Algorithms",
            author="Thomas H. Cormen",
            isbn="9780262033848",
            edition=3,
            copies=2,
            category=Book.CATEGORY_TEXTBOOK,
            owner=self.owner
        )
        self.assertEqual(book.edition, 3)
        self.assertEqual(book.copies, 2)

    def test_model_bounds_edition(self):
        # Edition < 1 fails
        with self.assertRaises(ValidationError):
            Book.objects.create(
                title="Book Zero Edition",
                author="Author",
                edition=0,
                owner=self.owner
            )
        # Edition > 50 fails
        with self.assertRaises(ValidationError):
            Book.objects.create(
                title="Book Fifty One Edition",
                author="Author",
                edition=51,
                owner=self.owner
            )

    def test_model_bounds_copies(self):
        # Copies < 1 fails
        with self.assertRaises(ValidationError):
            Book.objects.create(
                title="Zero Copies Book",
                author="Author",
                copies=0,
                owner=self.owner
            )
        # Copies > 20 fails
        with self.assertRaises(ValidationError):
            Book.objects.create(
                title="Too Many Copies Book",
                author="Author",
                copies=21,
                owner=self.owner
            )

    def test_whitespace_only_title_or_author_rejected(self):
        with self.assertRaises(ValidationError):
            Book.objects.create(
                title="   ",
                author="Valid Author",
                owner=self.owner
            )
        with self.assertRaises(ValidationError):
            Book.objects.create(
                title="Valid Title",
                author="   \t\n",
                owner=self.owner
            )


class BorrowRequestRulesTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner_user", email="owner@test.edu", password="Pass123!Owner")
        self.requester = User.objects.create_user(username="student_user", email="student@test.edu", password="Pass123!Student")
        self.book = Book.objects.create(
            title="Linear Algebra and Its Applications",
            author="Gilbert Strang",
            edition=4,
            copies=1,
            owner=self.owner
        )

    def test_cannot_request_own_listing(self):
        req = BorrowRequest(
            book=self.book,
            requester=self.owner,
            message="Trying to borrow my own book listing for some reason",
            return_date=date.today() + timedelta(days=14)
        )
        with self.assertRaises(ValidationError) as ctx:
            req.save()
        self.assertIn("cannot submit an exchange or borrow request for your own listing", str(ctx.exception))

    def test_prevent_duplicate_active_requests(self):
        req1 = BorrowRequest.objects.create(
            book=self.book,
            requester=self.requester,
            message="First request for math exam preparation",
            return_date=date.today() + timedelta(days=14)
        )
        self.assertEqual(req1.status, BorrowRequest.STATUS_PENDING)

        # Attempting second active request for same book by same user
        req2 = BorrowRequest(
            book=self.book,
            requester=self.requester,
            message="Second duplicate active request attempting to be made",
            return_date=date.today() + timedelta(days=20)
        )
        with self.assertRaises(ValidationError) as ctx:
            req2.save()
        self.assertIn("already have an active request", str(ctx.exception))

    def test_message_minimum_length(self):
        req = BorrowRequest(
            book=self.book,
            requester=self.requester,
            message="Short",  # < 10 chars
            return_date=date.today() + timedelta(days=10)
        )
        with self.assertRaises(ValidationError):
            req.save()


class BookCRUDAndPermissionViewsTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner1", email="owner1@residence.edu", password="Password123!")
        self.other_user = User.objects.create_user(username="other1", email="other1@residence.edu", password="Password123!")
        self.book = Book.objects.create(
            title="Operating System Concepts",
            author="Silberschatz, Galvin, Gagne",
            edition=10,
            copies=1,
            category=Book.CATEGORY_TEXTBOOK,
            listing_type=Book.TYPE_LEND,
            availability_status=Book.STATUS_AVAILABLE,
            owner=self.owner
        )

    def test_anonymous_redirects_for_create_update_delete(self):
        res_create = self.client.get(reverse('books:book_create'))
        self.assertEqual(res_create.status_code, 302)
        self.assertIn(reverse('accounts:login'), res_create.url)

        res_update = self.client.get(reverse('books:book_update', args=[self.book.pk]))
        self.assertEqual(res_update.status_code, 302)

        res_delete = self.client.get(reverse('books:book_delete', args=[self.book.pk]))
        self.assertEqual(res_delete.status_code, 302)

    def test_owner_can_update_and_delete(self):
        self.client.login(username="owner1", password="Password123!")

        # Update
        res_update = self.client.post(reverse('books:book_update', args=[self.book.pk]), {
            'title': 'Operating System Concepts (Updated)',
            'author': 'Silberschatz, Galvin, Gagne',
            'edition': 10,
            'copies': 2,
            'category': Book.CATEGORY_TEXTBOOK,
            'condition': Book.CONDITION_GOOD,
            'listing_type': Book.TYPE_LEND,
            'availability_status': Book.STATUS_AVAILABLE,
        })
        self.assertEqual(res_update.status_code, 302)
        self.book.refresh_from_db()
        self.assertEqual(self.book.title, 'Operating System Concepts (Updated)')
        self.assertEqual(self.book.copies, 2)

        # Delete
        res_delete = self.client.post(reverse('books:book_delete', args=[self.book.pk]))
        self.assertEqual(res_delete.status_code, 302)
        self.assertFalse(Book.objects.filter(pk=self.book.pk).exists())

    def test_non_owner_forbidden_from_update_and_delete(self):
        self.client.login(username="other1", password="Password123!")

        res_update = self.client.post(reverse('books:book_update', args=[self.book.pk]), {
            'title': 'Hacked Title',
            'author': 'Hacker',
            'edition': 1,
            'copies': 1,
            'category': Book.CATEGORY_TEXTBOOK,
            'condition': Book.CONDITION_GOOD,
            'listing_type': Book.TYPE_LEND,
            'availability_status': Book.STATUS_AVAILABLE,
        })
        self.assertEqual(res_update.status_code, 403)

        res_delete = self.client.post(reverse('books:book_delete', args=[self.book.pk]))
        self.assertEqual(res_delete.status_code, 403)
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    def test_accept_request_updates_book_availability_status(self):
        req = BorrowRequest.objects.create(
            book=self.book,
            requester=self.other_user,
            message="May I borrow this book for the upcoming midterms?",
            return_date=date.today() + timedelta(days=21)
        )

        self.client.login(username="owner1", password="Password123!")
        action_url = reverse('books:request_action', kwargs={'pk': req.pk, 'action': 'accept'})
        res = self.client.post(action_url)
        self.assertEqual(res.status_code, 302)

        req.refresh_from_db()
        self.assertEqual(req.status, BorrowRequest.STATUS_ACCEPTED)

        self.book.refresh_from_db()
        self.assertEqual(self.book.availability_status, Book.STATUS_BORROWED)


class CatalogPaginationAndSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="seed_user", email="seed@residence.edu", password="Password123!")
        # Create 14 books to test 6 per page (pages: 6, 6, 2)
        cls.books = []
        for i in range(1, 15):
            category = Book.CATEGORY_TEXTBOOK if i <= 10 else Book.CATEGORY_REFERENCE
            b = Book.objects.create(
                title=f"Advanced Mathematics Volume {i:02d}",
                author=f"Author {i}",
                isbn="9780262033848" if i % 2 == 0 else "",
                edition=(i % 10) + 1,
                copies=1,
                category=category,
                subject="Calculus & Analysis" if i % 2 == 0 else "Topology",
                listing_type=Book.TYPE_LEND if i % 2 == 0 else Book.TYPE_SWAP,
                availability_status=Book.STATUS_AVAILABLE,
                owner=cls.user
            )
            cls.books.append(b)

    def test_catalog_pagination_first_page(self):
        res = self.client.get(reverse('books:catalog'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.context['page_obj']), 6)
        self.assertEqual(res.context['page_obj'].number, 1)
        self.assertTrue(res.context['page_obj'].has_next())
        self.assertFalse(res.context['page_obj'].has_previous())
        self.assertEqual(res.context['page_obj'].paginator.num_pages, 3)

    def test_catalog_pagination_last_page(self):
        res = self.client.get(reverse('books:catalog') + '?page=3')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.context['page_obj']), 2)  # Remaining 2 out of 14
        self.assertEqual(res.context['page_obj'].number, 3)
        self.assertFalse(res.context['page_obj'].has_next())
        self.assertTrue(res.context['page_obj'].has_previous())

    def test_catalog_out_of_range_page_safe(self):
        # Out-of-range page returns last page safely without 500
        res = self.client.get(reverse('books:catalog') + '?page=9999')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['page_obj'].number, 3)

    def test_catalog_invalid_page_param_safe(self):
        # Invalid non-integer page delivers page 1 safely without 500
        res = self.client.get(reverse('books:catalog') + '?page=not_a_valid_page')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['page_obj'].number, 1)

    def test_search_and_filter_preservation_in_pagination(self):
        # Search for Topology
        res = self.client.get(reverse('books:catalog') + '?q=Topology&category=textbook&page=1')
        self.assertEqual(res.status_code, 200)
        # Query string should preserve search and category
        self.assertIn('q=Topology', res.context['query_string'])
        self.assertIn('category=textbook', res.context['query_string'])
        self.assertNotIn('page=', res.context['query_string'])

    def test_q_based_search_filters_correctly(self):
        res = self.client.get(reverse('books:catalog') + '?q=Volume+05')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['page_obj'].paginator.count, 1)
        self.assertEqual(res.context['page_obj'][0].title, "Advanced Mathematics Volume 05")

