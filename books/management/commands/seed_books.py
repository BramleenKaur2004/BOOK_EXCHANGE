from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from books.models import Book, BorrowRequest
from datetime import date, timedelta


class Command(BaseCommand):
    help = "Seed the database with sample resident users and 16+ academic books to demonstrate search and pagination."

    def add_arguments(self, parser):
        parser.add_argument(
            '--clean',
            action='store_true',
            help='Delete previously seeded books and users before creating new ones.',
        )

    def handle(self, *args, **options):
        if options['clean']:
            self.stdout.write("Cleaning previous seeded sample data...")
            Book.objects.filter(owner__username__in=['alex_researcher', 'sarah_postgrad', 'marcus_phd', 'elena_stats']).delete()
            User.objects.filter(username__in=['alex_researcher', 'sarah_postgrad', 'marcus_phd', 'elena_stats']).delete()
            self.stdout.write(self.style.SUCCESS("Cleaned previous seed data."))

        self.stdout.write("Creating sample resident users...")
        users_data = [
            {
                'username': 'alex_researcher',
                'email': 'alex.turner@residence.ac.uk',
                'first_name': 'Alex',
                'last_name': 'Turner',
                'room': 'Block A - Flat 104',
                'bio': 'PhD candidate in Distributed Computing & Systems Architecture.'
            },
            {
                'username': 'sarah_postgrad',
                'email': 'sarah.chen@residence.ac.uk',
                'first_name': 'Sarah',
                'last_name': 'Chen',
                'room': 'Block B - Flat 302',
                'bio': 'MSc Data Science & Econometrics resident.'
            },
            {
                'username': 'marcus_phd',
                'email': 'marcus.vance@residence.ac.uk',
                'first_name': 'Marcus',
                'last_name': 'Vance',
                'room': 'Tower C - Studio 512',
                'bio': 'Doctoral researcher in Deep Reinforcement Learning.'
            },
            {
                'username': 'elena_stats',
                'email': 'elena.rostova@residence.ac.uk',
                'first_name': 'Elena',
                'last_name': 'Rostova',
                'room': 'North Annex - Room 201',
                'bio': 'MRes in Applied Statistics and Mathematical Modelling.'
            },
        ]

        created_users = {}
        for u_data in users_data:
            user, created = User.objects.get_or_create(
                username=u_data['username'],
                defaults={
                    'email': u_data['email'],
                    'first_name': u_data['first_name'],
                    'last_name': u_data['last_name'],
                }
            )
            if created:
                user.set_password('ExchangePass123!')
                user.save()
            profile = user.profile
            profile.room_number = u_data['room']
            profile.bio = u_data['bio']
            profile.save()
            created_users[u_data['username']] = user

        self.stdout.write(self.style.SUCCESS(f"Initialized {len(created_users)} resident accounts."))

        sample_books = [
            {
                'title': 'Introduction to Algorithms',
                'author': 'Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein',
                'isbn': '9780262033848',
                'edition': 3,
                'copies': 2,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Computer Science (CS-501)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'The standard CLRS textbook for advanced algorithms. Includes personal handwritten summaries of graph algorithms in chapters 22-26.',
                'owner': created_users['alex_researcher'],
            },
            {
                'title': 'Pattern Recognition and Machine Learning',
                'author': 'Christopher M. Bishop',
                'isbn': '9780387310732',
                'edition': 1,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Machine Learning (ML-602)',
                'condition': Book.CONDITION_NEW,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Comprehensive foundation in Bayesian methods and statistical pattern recognition. Like new, no markings.',
                'owner': created_users['marcus_phd'],
            },
            {
                'title': 'Deep Learning',
                'author': 'Ian Goodfellow, Yoshua Bengio, Aaron Courville',
                'isbn': '9780262035613',
                'edition': 1,
                'copies': 2,
                'category': Book.CATEGORY_REFERENCE,
                'subject': 'Artificial Intelligence (AI-701)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_SWAP,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'The MIT Press Deep Learning book. Willing to swap for Probabilistic Graphical Models or Reinforcement Learning (Sutton & Barto).',
                'owner': created_users['marcus_phd'],
            },
            {
                'title': 'The Elements of Statistical Learning',
                'author': 'Trevor Hastie, Robert Tibshirani, Jerome Friedman',
                'isbn': '9780387848570',
                'edition': 2,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Statistics (STAT-510)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Essential graduate statistical learning reference. Clean binding with neatly tabbed sections for kernel methods and boosting.',
                'owner': created_users['elena_stats'],
            },
            {
                'title': 'Designing Data-Intensive Applications',
                'author': 'Martin Kleppmann',
                'isbn': '9781449373320',
                'edition': 1,
                'copies': 3,
                'category': Book.CATEGORY_REFERENCE,
                'subject': 'Distributed Systems (CS-640)',
                'condition': Book.CONDITION_NEW,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'The definitive guide to distributed data architectures, replication, partitioning, and transactions.',
                'owner': created_users['alex_researcher'],
            },
            {
                'title': 'Microeconomic Analysis',
                'author': 'Hal R. Varian',
                'isbn': '0393957357',
                'edition': 3,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Economics (ECON-801)',
                'condition': Book.CONDITION_FAIR,
                'listing_type': Book.TYPE_SWAP,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Third edition of graduate microeconomics. Some highlighting in general equilibrium chapters.',
                'owner': created_users['sarah_postgrad'],
            },
            {
                'title': 'Econometric Analysis of Cross Section and Panel Data',
                'author': 'Jeffrey M. Wooldridge',
                'isbn': '9780262232586',
                'edition': 2,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Econometrics (ECON-820)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_RESERVED,
                'description': 'Advanced econometrics graduate reference. Currently reserved for thesis preparation.',
                'owner': created_users['sarah_postgrad'],
            },
            {
                'title': 'GRE Quantitative Reasoning Practice Guide',
                'author': 'Educational Testing Service (ETS)',
                'isbn': '9781259863509',
                'edition': 2,
                'copies': 1,
                'category': Book.CATEGORY_EXAM_GUIDE,
                'subject': 'General Examination Preparation',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Official ETS guide for GRE quant preparation with genuine practice test questions.',
                'owner': created_users['sarah_postgrad'],
            },
            {
                'title': 'Operating System Concepts',
                'author': 'Abraham Silberschatz, Peter B. Galvin, Greg Gagne',
                'isbn': '9781119800361',
                'edition': 10,
                'copies': 2,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Computer Systems (CS-515)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Dinosaur book 10th edition covering process synchronization, virtual memory, and file systems.',
                'owner': created_users['alex_researcher'],
            },
            {
                'title': 'Reinforcement Learning: An Introduction',
                'author': 'Richard S. Sutton, Andrew G. Barto',
                'isbn': '9780262039246',
                'edition': 2,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Reinforcement Learning (CS-780)',
                'condition': Book.CONDITION_NEW,
                'listing_type': Book.TYPE_SWAP,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Second edition of Sutton & Barto. Looking to swap for Convex Optimization by Boyd & Vandenberghe.',
                'owner': created_users['marcus_phd'],
            },
            {
                'title': 'Convex Optimization',
                'author': 'Stephen Boyd, Lieven Vandenberghe',
                'isbn': '0521833787',
                'edition': 1,
                'copies': 2,
                'category': Book.CATEGORY_REFERENCE,
                'subject': 'Applied Mathematics & Optimization (MATH-610)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Hardcover edition covering duality theory, interior-point methods, and engineering applications.',
                'owner': created_users['elena_stats'],
            },
            {
                'title': 'Linear Algebra Done Right',
                'author': 'Sheldon Axler',
                'isbn': '9783319110790',
                'edition': 3,
                'copies': 2,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Mathematics (MATH-501)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Clean conceptual development of vector spaces and linear operators without premature determinants.',
                'owner': created_users['elena_stats'],
            },
            {
                'title': 'Computer Systems: A Programmer\'s Perspective',
                'author': 'Randal E. Bryant, David R. O\'Hallaron',
                'isbn': '9780134092669',
                'edition': 3,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Computer Architecture (CS-505)',
                'condition': Book.CONDITION_FAIR,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_BORROWED,
                'description': 'CS:APP 3rd global edition. Currently on loan to a peer in Block C.',
                'owner': created_users['alex_researcher'],
            },
            {
                'title': 'Statistical Inference',
                'author': 'George Casella, Roger L. Berger',
                'isbn': '0534243126',
                'edition': 2,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Mathematical Statistics (STAT-601)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Standard Casella & Berger text on estimation, hypothesis testing, and asymptotic theory.',
                'owner': created_users['elena_stats'],
            },
            {
                'title': 'GMAT Official Guide 2024-2025 Bundle',
                'author': 'Graduate Management Admission Council (GMAC)',
                'isbn': '9781394244249',
                'edition': 1,
                'copies': 1,
                'category': Book.CATEGORY_EXAM_GUIDE,
                'subject': 'Graduate Admissions',
                'condition': Book.CONDITION_NEW,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Complete GMAC Focus Edition exam guide with online question bank access details.',
                'owner': created_users['sarah_postgrad'],
            },
            {
                'title': 'Research Methodology: Methods and Techniques',
                'author': 'C. R. Kothari, Gaurav Garg',
                'isbn': '9789386649225',
                'edition': 4,
                'copies': 2,
                'category': Book.CATEGORY_OTHER,
                'subject': 'Postgraduate Research Methods',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Practical handbook on thesis structuring, questionnaire design, and quantitative research ethics.',
                'owner': created_users['marcus_phd'],
            },
            {
                'title': 'Database System Concepts',
                'author': 'Abraham Silberschatz, Henry F. Korth, S. Sudarshan',
                'isbn': '9780078022159',
                'edition': 7,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Databases & Query Processing (CS-520)',
                'condition': Book.CONDITION_GOOD,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Latest 7th edition covering relational calculus, indexing, B-trees, and modern NoSQL architectures.',
                'owner': created_users['alex_researcher'],
            },
            {
                'title': 'Time Series Analysis and Its Applications',
                'author': 'Robert H. Shumway, David S. Stoffer',
                'isbn': '9783319524511',
                'edition': 4,
                'copies': 1,
                'category': Book.CATEGORY_TEXTBOOK,
                'subject': 'Time Series & Forecasting (STAT-650)',
                'condition': Book.CONDITION_NEW,
                'listing_type': Book.TYPE_LEND,
                'availability_status': Book.STATUS_AVAILABLE,
                'description': 'Time series analysis with R examples, spectral analysis, state space models, and GARCH.',
                'owner': created_users['elena_stats'],
            },
        ]

        created_books_count = 0
        for b_data in sample_books:
            b, created = Book.objects.get_or_create(
                title=b_data['title'],
                author=b_data['author'],
                defaults=b_data
            )
            if created:
                created_books_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {created_books_count} academic books (Total in catalog: {Book.objects.count()})."
            )
        )
        self.stdout.write("Use username 'alex_researcher', 'sarah_postgrad', etc. with password 'ExchangePass123!'.")
