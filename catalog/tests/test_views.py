from django.test import TestCase

# Create your tests here.


from catalog.models import Author
from django.urls import reverse


class AuthorListViewTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        # Create authors for pagination tests
        number_of_authors = 13
        for author_id in range(number_of_authors):
            Author.objects.create(first_name=f'Dominique {author_id}',
                                  last_name='Surname {0}'.format(author_id))

    def test_view_url_exists_at_desired_location(self):
        response = self.client.get('/catalog/authors/')
        self.assertEqual(response.status_code, 200)

    def test_view_url_accessible_by_name(self):
        response = self.client.get(reverse('authors'))
        self.assertEqual(response.status_code, 200)

    def test_view_uses_correct_template(self):
        response = self.client.get(reverse('authors'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/author_list.html')

    def test_pagination_is_ten(self):
        response = self.client.get(reverse('authors'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue('is_paginated' in response.context)
        self.assertTrue(response.context['is_paginated'] is True)
        self.assertEqual(len(response.context['author_list']), 10)

    def test_lists_all_authors(self):
        # Get second page and confirm it has (exactly) the remaining 3 items
        response = self.client.get(reverse('authors'), query_params={'page': 2})
        self.assertEqual(response.status_code, 200)
        self.assertTrue('is_paginated' in response.context)
        self.assertTrue(response.context['is_paginated'] is True)
        self.assertEqual(len(response.context['author_list']), 3)


import datetime

from catalog.models import BookInstance, Book, Genre, Language

# Get user model from settings
from django.contrib.auth import get_user_model
User = get_user_model()


class LoanedBookInstancesByUserListViewTest(TestCase):

    def setUp(self):
        # Create two users
        test_user1 = User.objects.create_user(
            username='testuser1', password='1X<ISRUkw+tuK')
        test_user2 = User.objects.create_user(
            username='testuser2', password='2HJ1vRV0Z&3iD')

        test_user1.save()
        test_user2.save()

        # Create a book
        test_author = Author.objects.create(
            first_name='Dominique', last_name='Rousseau')
        test_genre = Genre.objects.create(name='Fantasy')
        test_language = Language.objects.create(name='English')
        test_book = Book.objects.create(
            title='Book Title',
            summary='My book summary',
            isbn='ABCDEFG',
            author=test_author,
            language=test_language,
        )
        # Create genre as a post-step
        genre_objects_for_book = Genre.objects.all()
        test_book.genre.set(genre_objects_for_book)  # Direct assignment of many-to-many types not allowed.
        test_book.save()

        # Create 30 BookInstance objects
        number_of_book_copies = 30
        for book_copy in range(number_of_book_copies):
            return_date = datetime.date.today() + datetime.timedelta(days=book_copy % 5)
            if book_copy % 2:
                the_borrower = test_user1
            else:
                the_borrower = test_user2
            status = BookInstance.LoanStatus.MAINTENANCE
            BookInstance.objects.create(book=test_book, imprint='Unlikely Imprint, 2016', due_back=return_date,
                                        borrower=the_borrower, status=status)

    def test_redirect_if_not_logged_in(self):
        response = self.client.get(reverse('my-borrowed'))
        self.assertRedirects(
            response, '/accounts/login/?next=/catalog/mybooks/')

    def test_logged_in_uses_correct_template(self):
        login = self.client.login(
            username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.get(reverse('my-borrowed'))

        # Check our user is logged in
        self.assertEqual(str(response.context['user']), 'testuser1')
        # Check that we got a response "success"
        self.assertEqual(response.status_code, 200)

        # Check we used correct template
        self.assertTemplateUsed(
            response, 'catalog/bookinstance_list_borrowed_user.html')

    def test_only_borrowed_books_in_list(self):
        login = self.client.login(
            username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.get(reverse('my-borrowed'))

        # Check our user is logged in
        self.assertEqual(str(response.context['user']), 'testuser1')
        # Check that we got a response "success"
        self.assertEqual(response.status_code, 200)

        # Check that initially we don't have any books in list (none on loan)
        self.assertTrue('bookinstance_list' in response.context)
        self.assertEqual(len(response.context['bookinstance_list']), 0)

        # Now change all books to be on loan
        get_ten_books = BookInstance.objects.all()[:10]

        for copy in get_ten_books:
            copy.status = BookInstance.LoanStatus.ON_LOAN
            copy.save()

        # Check that now we have borrowed books in the list
        response = self.client.get(reverse('my-borrowed'))
        # Check our user is logged in
        self.assertEqual(str(response.context['user']), 'testuser1')
        # Check that we got a response "success"
        self.assertEqual(response.status_code, 200)

        self.assertTrue('bookinstance_list' in response.context)

        # Confirm all books belong to testuser1 and are on loan
        for book_item in response.context['bookinstance_list']:
            self.assertEqual(response.context['user'], book_item.borrower)
            self.assertEqual(book_item.status, BookInstance.LoanStatus.ON_LOAN)

    def test_pages_paginated_to_ten(self):

        # Change all books to be on loan.
        # This should make 15 test user ones.
        for copy in BookInstance.objects.all():
            copy.status = BookInstance.LoanStatus.ON_LOAN
            copy.save()

        login = self.client.login(
            username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.get(reverse('my-borrowed'))

        # Check our user is logged in
        self.assertEqual(str(response.context['user']), 'testuser1')
        # Check that we got a response "success"
        self.assertEqual(response.status_code, 200)

        # Confirm that only 10 items are displayed due to pagination
        # (if pagination not enabled, there would be 15 returned)
        self.assertEqual(len(response.context['bookinstance_list']), 10)

    def test_pages_ordered_by_due_date(self):

        # Change all books to be on loan
        for copy in BookInstance.objects.all():
            copy.status = BookInstance.LoanStatus.ON_LOAN
            copy.save()

        login = self.client.login(
            username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.get(reverse('my-borrowed'))

        # Check our user is logged in
        self.assertEqual(str(response.context['user']), 'testuser1')
        # Check that we got a response "success"
        self.assertEqual(response.status_code, 200)

        # Confirm that of the items, only 10 are displayed due to pagination.
        self.assertEqual(len(response.context['bookinstance_list']), 10)

        last_date = 0
        for copy in response.context['bookinstance_list']:
            if last_date == 0:
                last_date = copy.due_back
            else:
                self.assertTrue(last_date <= copy.due_back)
                last_date = copy.due_back


from django.contrib.auth.models import Permission  # Required to grant the permission needed to set a book as returned.


class RenewBookInstancesViewTest(TestCase):

    def setUp(self):
        # Create a user
        test_user1 = User.objects.create_user(
            username='testuser1', password='1X<ISRUkw+tuK')
        test_user1.save()

        test_user2 = User.objects.create_user(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        test_user2.save()
        permission = Permission.objects.get(name='Set book as returned')
        test_user2.user_permissions.add(permission)
        test_user2.save()

        # Create a book
        test_author = Author.objects.create(
            first_name='Dominique', last_name='Rousseau')
        test_genre = Genre.objects.create(name='Fantasy')
        test_language = Language.objects.create(name='English')
        test_book = Book.objects.create(title='Book Title', summary='My book summary',
                                        isbn='ABCDEFG', author=test_author, language=test_language,)
        # Create genre as a post-step
        genre_objects_for_book = Genre.objects.all()
        test_book.genre.set(genre_objects_for_book)  # Direct assignment of many-to-many types not allowed.
        test_book.save()

        # Create a BookInstance object for test_user1
        return_date = datetime.date.today() + datetime.timedelta(days=5)
        self.test_bookinstance1 = BookInstance.objects.create(book=test_book,
                                                              imprint='Unlikely Imprint, 2016', due_back=return_date,
                                                              borrower=test_user1, status=BookInstance.LoanStatus.ON_LOAN)

        # Create a BookInstance object for test_user2
        return_date = datetime.date.today() + datetime.timedelta(days=5)
        self.test_bookinstance2 = BookInstance.objects.create(book=test_book, imprint='Unlikely Imprint, 2016',
                                                              due_back=return_date, borrower=test_user2, status=BookInstance.LoanStatus.ON_LOAN)

    def test_redirect_if_not_logged_in(self):
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}))
        # Manually check redirect (Can't use assertRedirect, because the redirect URL is unpredictable)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('/accounts/login/'))

    def test_forbidden_if_logged_in_but_not_correct_permission(self):
        login = self.client.login(
            username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}))
        self.assertEqual(response.status_code, 403)

    def test_logged_in_with_permission_borrowed_book(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance2.pk}))

        # Check that it lets us login - this is our book and we have the right permissions.
        self.assertEqual(response.status_code, 200)

    def test_logged_in_with_permission_another_users_borrowed_book(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}))

        # Check that it lets us login. We're a librarian, so we can view any users book
        self.assertEqual(response.status_code, 200)

    def test_uses_correct_template(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}))
        self.assertEqual(response.status_code, 200)

        # Check we used correct template
        self.assertTemplateUsed(response, 'catalog/book_renew_librarian.html')

    def test_form_renewal_date_initially_has_date_three_weeks_in_future(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}))
        self.assertEqual(response.status_code, 200)

        date_3_weeks_in_future = datetime.date.today() + datetime.timedelta(weeks=3)
        self.assertEqual(
            response.context['form'].initial['renewal_date'], date_3_weeks_in_future)

    def test_form_invalid_renewal_date_past(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')

        date_in_past = datetime.date.today() - datetime.timedelta(weeks=1)
        response = self.client.post(reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}),
                                    {'renewal_date': date_in_past})
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'renewal_date', 'Invalid date - renewal in past')

    def test_form_invalid_renewal_date_future(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')

        invalid_date_in_future = datetime.date.today() + datetime.timedelta(weeks=5)
        response = self.client.post(reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}),
                                    {'renewal_date': invalid_date_in_future})
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'renewal_date', 'Invalid date - renewal more than 4 weeks ahead')

    def test_redirects_to_all_borrowed_book_list_on_success(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        valid_date_in_future = datetime.date.today() + datetime.timedelta(weeks=2)
        response = self.client.post(reverse('renew-book-librarian', kwargs={'pk': self.test_bookinstance1.pk}),
                                    {'renewal_date': valid_date_in_future})
        self.assertRedirects(response, reverse('all-borrowed'))
        self.test_bookinstance1.refresh_from_db()
        self.assertEqual(self.test_bookinstance1.due_back, valid_date_in_future)

    def test_HTTP404_for_invalid_book_if_logged_in(self):
        import uuid
        test_uid = uuid.uuid4()  # unlikely UID to match our bookinstance!
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(
            reverse('renew-book-librarian', kwargs={'pk': test_uid}))
        self.assertEqual(response.status_code, 404)

from django.contrib.contenttypes.models import ContentType
class AuthorCreateViewTest(TestCase):
    """Test case for the AuthorCreate view (Created as Challenge)."""

    def setUp(self):
        # Create a user
        test_user1 = User.objects.create_user(
            username='testuser1', password='1X<ISRUkw+tuK')
        test_user2 = User.objects.create_user(
            username='testuser2', password='2HJ1vRV0Z&3iD')

        test_user1.save()
        test_user2.save()

        content_typeBook = ContentType.objects.get_for_model(Book)

        permAddBook = Permission.objects.get(
            codename="add_book",
            content_type=content_typeBook,
        )

        content_typeAuthor = ContentType.objects.get_for_model(Author)
        permAddAuthor = Permission.objects.get(
            codename="add_author",
            content_type=content_typeAuthor,
        )


        test_user2.user_permissions.add(permAddBook, permAddAuthor)
        test_user2.save()

        # Create a book
        test_author = Author.objects.create(
            first_name='Dominique', last_name='Rousseau')

    def test_redirect_if_not_logged_in(self):
        response = self.client.get(reverse('author-create'))
        self.assertRedirects(
            response, '/accounts/login/?next=/catalog/author/create/')

    def test_forbidden_if_logged_in_but_not_correct_permission(self):
        login = self.client.login(
            username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.get(reverse('author-create'))
        self.assertEqual(response.status_code, 403)

    def test_logged_in_with_permission(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(reverse('author-create'))
        self.assertEqual(response.status_code, 200)

    def test_uses_correct_template(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(reverse('author-create'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/author_form.html')

    def test_form_date_of_death_initially_set_to_expected_date(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.get(reverse('author-create'))
        self.assertEqual(response.status_code, 200)

        expected_initial_date = datetime.date(2023, 11, 11)
        response_date = response.context['form'].initial['date_of_death']
        self.assertEqual(response_date, expected_initial_date)

    def test_redirects_to_detail_view_on_success(self):
        login = self.client.login(
            username='testuser2', password='2HJ1vRV0Z&3iD')
        response = self.client.post(reverse('author-create'),
                                    {'first_name': 'Christian Name', 'last_name': 'Surname'})
        # Manually check redirect because we don't know what author was created
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('/catalog/author/'))


class AuthorDeleteViewTest(TestCase):
    """Test case for the AuthorDelete view."""

    def setUp(self):
        test_user = User.objects.create_user(
            username='testuser1', password='1X<ISRUkw+tuK')
        permDeleteAuthor = Permission.objects.get(
            codename='delete_author',
            content_type=ContentType.objects.get_for_model(Author),
        )
        test_user.user_permissions.add(permDeleteAuthor)

        self.author_with_book = Author.objects.create(
            first_name='John', last_name='Smith')
        Book.objects.create(title='Book Title', summary='My book summary',
                            isbn='ABCDEFG', author=self.author_with_book)
        self.author_without_book = Author.objects.create(
            first_name='Jane', last_name='Doe')

    def test_deletes_author_without_books(self):
        self.client.login(username='testuser1', password='1X<ISRUkw+tuK')
        response = self.client.post(
            reverse('author-delete', kwargs={'pk': self.author_without_book.pk}))
        self.assertRedirects(response, reverse('authors'))
        self.assertFalse(Author.objects.filter(pk=self.author_without_book.pk).exists())

    def test_does_not_delete_author_with_books(self):
        self.client.login(username='testuser1', password='1X<ISRUkw+tuK')
        url = reverse('author-delete', kwargs={'pk': self.author_with_book.pk})
        response = self.client.post(url)
        self.assertRedirects(response, url)
        self.assertTrue(Author.objects.filter(pk=self.author_with_book.pk).exists())


class ContentSecurityPolicyTest(TestCase):
    """Test that pages are served with the Content Security Policy header."""

    def test_csp_header_is_set(self):
        response = self.client.get(reverse('index'))
        self.assertEqual(
            response.headers['Content-Security-Policy'],
            "default-src 'self'; style-src 'self' https://cdn.jsdelivr.net")


class BookPublicBrowsingTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.author = Author.objects.create(
            first_name='Public',
            last_name='BookAuthor'
        )
        cls.genre = Genre.objects.create(name='Public Book Genre')
        cls.language = Language.objects.create(name='Public Book Language')

        cls.book = Book.objects.create(
            title='Public Browsing Test Book',
            author=cls.author,
            summary='A book created for public browsing tests.',
            isbn='9781234567890',
            language=cls.language,
        )
        cls.book.genre.add(cls.genre)

    def test_book_list_is_public_and_uses_correct_template(self):
        response = self.client.get(reverse('books'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/book_list.html')
        self.assertContains(response, self.book.title)

    def test_book_detail_is_public_and_uses_correct_template(self):
        response = self.client.get(
            reverse('book-detail', kwargs={'pk': self.book.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/book_detail.html')
        self.assertContains(response, self.book.title)


class GenrePublicBrowsingTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.genre = Genre.objects.create(name='Public Browsing Genre')

    def test_genre_list_is_public_and_uses_correct_template(self):
        response = self.client.get(reverse('genres'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/genre_list.html')
        self.assertContains(response, self.genre.name)

    def test_genre_detail_is_public_and_uses_correct_template(self):
        response = self.client.get(
            reverse('genre-detail', kwargs={'pk': self.genre.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/genre_detail.html')
        self.assertContains(response, self.genre.name)


class LanguagePublicBrowsingTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.language = Language.objects.create(
            name='Public Browsing Language'
        )

    def test_language_list_is_public_and_uses_correct_template(self):
        response = self.client.get(reverse('languages'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/language_list.html')
        self.assertContains(response, self.language.name)

    def test_language_detail_is_public_and_uses_correct_template(self):
        response = self.client.get(
            reverse('language-detail', kwargs={'pk': self.language.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/language_detail.html')
        self.assertContains(response, self.language.name)


class BookInstancePublicBrowsingTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        author = Author.objects.create(
            first_name='Instance',
            last_name='TestAuthor'
        )
        genre = Genre.objects.create(name='Instance Test Genre')
        language = Language.objects.create(name='Instance Test Language')

        book = Book.objects.create(
            title='Public BookInstance Test Book',
            author=author,
            summary='A book created for BookInstance browsing tests.',
            isbn='9780987654321',
            language=language,
        )
        book.genre.add(genre)

        cls.book_instance = BookInstance.objects.create(
            book=book,
            imprint='Public Browsing Test Imprint',
            status=BookInstance.LoanStatus.AVAILABLE,
        )

    def test_bookinstance_list_is_public_and_uses_correct_template(self):
        response = self.client.get(reverse('bookinstances'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, 'catalog/bookinstance_list.html'
        )
        self.assertContains(response, 'Public BookInstance Test Book')

    def test_bookinstance_detail_is_public_and_uses_correct_template(self):
        response = self.client.get(
            reverse(
                'bookinstance-detail',
                kwargs={'pk': self.book_instance.pk}
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, 'catalog/bookinstance_detail.html'
        )
        self.assertContains(response, 'Public BookInstance Test Book')


class BookCRUDViewTest(TestCase):
    """Test Book create, update, and delete permissions and behavior."""

    def setUp(self):
        self.author = Author.objects.create(
            first_name='Test',
            last_name='Author',
        )
        self.genre = Genre.objects.create(
            name='Book CRUD Test Genre'
        )
        self.language = Language.objects.create(
            name='Book CRUD Test Language'
        )

        self.book = Book.objects.create(
            title='Original Test Book',
            author=self.author,
            summary='Original summary',
            isbn='9781234567890',
            language=self.language,
        )
        self.book.genre.add(self.genre)

        book_content_type = ContentType.objects.get_for_model(Book)

        self.add_user = User.objects.create_user(
            username='book_add_user',
            password='TestPassword123!',
        )
        self.change_user = User.objects.create_user(
            username='book_change_user',
            password='TestPassword123!',
        )
        self.delete_user = User.objects.create_user(
            username='book_delete_user',
            password='TestPassword123!',
        )

        add_permission = Permission.objects.get(
            codename='add_book',
            content_type=book_content_type,
        )
        change_permission = Permission.objects.get(
            codename='change_book',
            content_type=book_content_type,
        )
        delete_permission = Permission.objects.get(
            codename='delete_book',
            content_type=book_content_type,
        )

        self.add_user.user_permissions.add(add_permission)
        self.change_user.user_permissions.add(change_permission)
        self.delete_user.user_permissions.add(delete_permission)

        self.update_url = reverse(
            'book-update',
            kwargs={'pk': self.book.pk},
        )
        self.delete_url = reverse(
            'book-delete',
            kwargs={'pk': self.book.pk},
        )

    def test_anonymous_user_is_redirected_from_create_view(self):
        response = self.client.get(reverse('book-create'))

        self.assertRedirects(
            response,
            '/accounts/login/?next=/catalog/book/create/',
        )

    def test_user_without_add_permission_is_forbidden(self):
        User.objects.create_user(
            username='book_no_permission',
            password='TestPassword123!',
        )
        self.client.login(
            username='book_no_permission',
            password='TestPassword123!',
        )

        response = self.client.get(reverse('book-create'))
        self.assertEqual(response.status_code, 403)

    def test_authorized_user_can_create_book(self):
        self.client.login(
            username='book_add_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            reverse('book-create'),
            {
                'title': 'New Test Book',
                'author': self.author.pk,
                'summary': 'New book summary',
                'isbn': '9781234567891',
                'genre': [self.genre.pk],
                'language': self.language.pk,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Book.objects.filter(
                title='New Test Book',
                isbn='9781234567891',
            ).exists()
        )

    def test_authorized_user_can_update_book(self):
        self.client.login(
            username='book_change_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            self.update_url,
            {
                'title': 'Updated Test Book',
                'author': self.author.pk,
                'summary': 'Updated summary',
                'isbn': '9781234567890',
                'genre': [self.genre.pk],
                'language': self.language.pk,
            },
        )

        self.book.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.book.title, 'Updated Test Book')
        self.assertEqual(self.book.summary, 'Updated summary')

    def test_anonymous_user_is_redirected_from_update_view(self):
        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_delete_book_without_copies(self):
        self.client.login(
            username='book_delete_user',
            password='TestPassword123!',
        )

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, reverse('books'))
        self.assertFalse(
            Book.objects.filter(pk=self.book.pk).exists()
        )

    def test_book_with_related_bookinstance_cannot_be_deleted(self):
        BookInstance.objects.create(
            book=self.book,
            imprint='Test imprint',
            status=BookInstance.LoanStatus.AVAILABLE,
        )

        self.client.login(
            username='book_delete_user',
            password='TestPassword123!',
        )

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, self.delete_url)
        self.assertTrue(
            Book.objects.filter(pk=self.book.pk).exists()
        )

    def test_anonymous_user_is_redirected_from_delete_view(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)


class GenreCRUDViewTest(TestCase):
    """Test Genre create, update, and delete permissions and behavior."""

    def setUp(self):
        self.genre = Genre.objects.create(
            name='Original CRUD Test Genre'
        )

        content_type = ContentType.objects.get_for_model(Genre)

        self.add_user = User.objects.create_user(
            username='genre_add_user',
            password='TestPassword123!',
        )
        self.change_user = User.objects.create_user(
            username='genre_change_user',
            password='TestPassword123!',
        )
        self.delete_user = User.objects.create_user(
            username='genre_delete_user',
            password='TestPassword123!',
        )

        add_permission = Permission.objects.get(
            codename='add_genre',
            content_type=content_type,
        )
        change_permission = Permission.objects.get(
            codename='change_genre',
            content_type=content_type,
        )
        delete_permission = Permission.objects.get(
            codename='delete_genre',
            content_type=content_type,
        )

        self.add_user.user_permissions.add(add_permission)
        self.change_user.user_permissions.add(change_permission)
        self.delete_user.user_permissions.add(delete_permission)

        self.update_url = reverse(
            'genre-update',
            kwargs={'pk': self.genre.pk},
        )
        self.delete_url = reverse(
            'genre-delete',
            kwargs={'pk': self.genre.pk},
        )

    def test_anonymous_user_is_redirected_from_create_view(self):
        response = self.client.get(reverse('genre-create'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_user_without_add_permission_is_forbidden(self):
        User.objects.create_user(
            username='genre_no_permission',
            password='TestPassword123!',
        )
        self.client.login(
            username='genre_no_permission',
            password='TestPassword123!',
        )

        response = self.client.get(reverse('genre-create'))

        self.assertEqual(response.status_code, 403)

    def test_authorized_user_can_create_genre(self):
        self.client.login(
            username='genre_add_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            reverse('genre-create'),
            {'name': 'New CRUD Test Genre'},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Genre.objects.filter(
                name='New CRUD Test Genre'
            ).exists()
        )

    def test_anonymous_user_is_redirected_from_update_view(self):
        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_update_genre(self):
        self.client.login(
            username='genre_change_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            self.update_url,
            {'name': 'Updated CRUD Test Genre'},
        )

        self.genre.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.genre.name,
            'Updated CRUD Test Genre',
        )

    def test_anonymous_user_is_redirected_from_delete_view(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_delete_genre(self):
        self.client.login(
            username='genre_delete_user',
            password='TestPassword123!',
        )

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('genres'))
        self.assertFalse(
            Genre.objects.filter(pk=self.genre.pk).exists()
        )

class LanguageCRUDViewTest(TestCase):
    """Test Language create, update, and delete permissions and behavior."""

    def setUp(self):
        self.language = Language.objects.create(
            name='Original CRUD Test Language'
        )

        content_type = ContentType.objects.get_for_model(Language)

        self.add_user = User.objects.create_user(
            username='language_add_user',
            password='TestPassword123!',
        )
        self.change_user = User.objects.create_user(
            username='language_change_user',
            password='TestPassword123!',
        )
        self.delete_user = User.objects.create_user(
            username='language_delete_user',
            password='TestPassword123!',
        )

        add_permission = Permission.objects.get(
            codename='add_language',
            content_type=content_type,
        )
        change_permission = Permission.objects.get(
            codename='change_language',
            content_type=content_type,
        )
        delete_permission = Permission.objects.get(
            codename='delete_language',
            content_type=content_type,
        )

        self.add_user.user_permissions.add(add_permission)
        self.change_user.user_permissions.add(change_permission)
        self.delete_user.user_permissions.add(delete_permission)

        self.update_url = reverse(
            'language-update',
            kwargs={'pk': self.language.pk},
        )
        self.delete_url = reverse(
            'language-delete',
            kwargs={'pk': self.language.pk},
        )

    def test_anonymous_user_is_redirected_from_create_view(self):
        response = self.client.get(reverse('language-create'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_user_without_add_permission_is_forbidden(self):
        User.objects.create_user(
            username='language_no_permission',
            password='TestPassword123!',
        )
        self.client.login(
            username='language_no_permission',
            password='TestPassword123!',
        )

        response = self.client.get(reverse('language-create'))

        self.assertEqual(response.status_code, 403)

    def test_authorized_user_can_create_language(self):
        self.client.login(
            username='language_add_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            reverse('language-create'),
            {'name': 'New CRUD Test Language'},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Language.objects.filter(
                name='New CRUD Test Language'
            ).exists()
        )

    def test_anonymous_user_is_redirected_from_update_view(self):
        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_update_language(self):
        self.client.login(
            username='language_change_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            self.update_url,
            {'name': 'Updated CRUD Test Language'},
        )

        self.language.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.language.name,
            'Updated CRUD Test Language',
        )

    def test_anonymous_user_is_redirected_from_delete_view(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_delete_language(self):
        self.client.login(
            username='language_delete_user',
            password='TestPassword123!',
        )

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('languages'))
        self.assertFalse(
            Language.objects.filter(pk=self.language.pk).exists()
        )

class BookInstanceCRUDViewTest(TestCase):
    """Test BookInstance create, update, and delete permissions and behavior."""

    def setUp(self):
        self.genre = Genre.objects.create(
            name='BookInstance CRUD Test Genre'
        )
        self.language = Language.objects.create(
            name='BookInstance CRUD Test Language'
        )
        self.author = Author.objects.create(
            first_name='BookInstance',
            last_name='CRUD Author',
        )
        self.book = Book.objects.create(
            title='BookInstance CRUD Test Book',
            author=self.author,
            summary='Book used for BookInstance CRUD tests.',
            isbn='9781111111111',
            language=self.language,
        )
        self.book.genre.add(self.genre)

        self.borrower = User.objects.create_user(
            username='bookinstance_borrower',
            password='TestPassword123!',
        )

        self.bookinstance = BookInstance.objects.create(
            book=self.book,
            imprint='Original CRUD Imprint',
            status='a',
        )

        content_type = ContentType.objects.get_for_model(BookInstance)

        self.add_user = User.objects.create_user(
            username='bookinstance_add_user',
            password='TestPassword123!',
        )
        self.change_user = User.objects.create_user(
            username='bookinstance_change_user',
            password='TestPassword123!',
        )
        self.delete_user = User.objects.create_user(
            username='bookinstance_delete_user',
            password='TestPassword123!',
        )

        add_permission = Permission.objects.get(
            codename='add_bookinstance',
            content_type=content_type,
        )
        change_permission = Permission.objects.get(
            codename='change_bookinstance',
            content_type=content_type,
        )
        delete_permission = Permission.objects.get(
            codename='delete_bookinstance',
            content_type=content_type,
        )

        self.add_user.user_permissions.add(add_permission)
        self.change_user.user_permissions.add(change_permission)
        self.delete_user.user_permissions.add(delete_permission)

        self.update_url = reverse(
            'bookinstance-update',
            kwargs={'pk': self.bookinstance.pk},
        )
        self.delete_url = reverse(
            'bookinstance-delete',
            kwargs={'pk': self.bookinstance.pk},
        )

    def test_anonymous_user_is_redirected_from_create_view(self):
        response = self.client.get(reverse('bookinstance-create'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_user_without_add_permission_is_forbidden(self):
        User.objects.create_user(
            username='bookinstance_no_permission',
            password='TestPassword123!',
        )
        self.client.login(
            username='bookinstance_no_permission',
            password='TestPassword123!',
        )

        response = self.client.get(reverse('bookinstance-create'))

        self.assertEqual(response.status_code, 403)

    def test_authorized_user_can_create_bookinstance(self):
        self.client.login(
            username='bookinstance_add_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            reverse('bookinstance-create'),
            {
                'book': self.book.pk,
                'imprint': 'New CRUD Imprint',
                'due_back': '',
                'borrower': '',
                'status': 'a',
            },
        )

        self.assertEqual(response.status_code, 302)

        created_instance = BookInstance.objects.get(
            imprint='New CRUD Imprint'
        )
        self.assertEqual(created_instance.book, self.book)
        self.assertEqual(created_instance.status, 'a')

    def test_anonymous_user_is_redirected_from_update_view(self):
        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_update_bookinstance(self):
        self.client.login(
            username='bookinstance_change_user',
            password='TestPassword123!',
        )

        response = self.client.post(
            self.update_url,
            {
                'imprint': 'Updated CRUD Imprint',
                'due_back': '',
                'borrower': '',
                'status': 'm',
            },
        )

        self.bookinstance.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.bookinstance.imprint,
            'Updated CRUD Imprint',
        )
        self.assertEqual(self.bookinstance.status, 'm')

    def test_anonymous_user_is_redirected_from_delete_view(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_authorized_user_can_delete_bookinstance(self):
        self.client.login(
            username='bookinstance_delete_user',
            password='TestPassword123!',
        )

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('bookinstances'))
        self.assertFalse(
            BookInstance.objects.filter(
                pk=self.bookinstance.pk
            ).exists()
        )

class AllBorrowedViewPermissionTest(TestCase):
    """EP-03 US-05.1 / US-05.2: all borrowed books permission checks."""

    def setUp(self):
        self.user_without_permission = User.objects.create_user(
            username='all_borrowed_no_perm',
            password='TestPassword123!',
        )
        self.user_with_permission = User.objects.create_user(
            username='all_borrowed_with_perm',
            password='TestPassword123!',
        )

        permission = Permission.objects.get(
            codename='can_mark_returned',
            content_type=ContentType.objects.get_for_model(BookInstance),
        )
        self.user_with_permission.user_permissions.add(permission)

    def test_all_borrowed_view_returns_403_without_permission_us_05_1(self):
        self.client.login(
            username='all_borrowed_no_perm',
            password='TestPassword123!',
        )

        response = self.client.get(reverse('all-borrowed'))

        self.assertEqual(response.status_code, 403)

    def test_all_borrowed_view_returns_200_with_permission_us_05_2(self):
        self.client.login(
            username='all_borrowed_with_perm',
            password='TestPassword123!',
        )

        response = self.client.get(reverse('all-borrowed'))

        self.assertEqual(response.status_code, 200)
