"""Populate the database with representative sample data.

Usage::

    python manage.py seed
    python manage.py seed --flush   # remove existing blog data first
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from blog.models import Category, Comment, Post, Tag

User = get_user_model()


SAMPLE_USERS = [
    {"username": "ada", "email": "ada@example.com", "password": "seedPass123!"},
    {"username": "linus", "email": "linus@example.com", "password": "seedPass123!"},
    {"username": "grace", "email": "grace@example.com", "password": "seedPass123!"},
]

SAMPLE_CATEGORIES = [
    ("Engineering", "Deep dives on building and running software."),
    ("Product", "Notes on product design and strategy."),
    ("Culture", "How teams work, learn and grow together."),
]

SAMPLE_TAGS = ["python", "django", "api", "testing", "architecture", "career"]

SAMPLE_POSTS = [
    {
        "title": "Designing a Clean REST API",
        "body": "A well-shaped REST API is predictable, consistent and easy "
        "to evolve. This post walks through resource naming, status codes "
        "and pagination strategies that scale.",
        "category": "Engineering",
        "tags": ["api", "architecture"],
        "status": Post.Status.PUBLISHED,
    },
    {
        "title": "Testing Django Views with Confidence",
        "body": "Fast, reliable tests are the backbone of a maintainable "
        "codebase. Here is how the APITestCase helpers keep view tests "
        "readable while covering permissions and edge cases.",
        "category": "Engineering",
        "tags": ["django", "testing", "python"],
        "status": Post.Status.PUBLISHED,
    },
    {
        "title": "From Draft to Published: A Content Workflow",
        "body": "Draft posts let authors iterate privately before sharing. "
        "This walkthrough covers the states a post moves through and how "
        "the API enforces visibility.",
        "category": "Product",
        "tags": ["career"],
        "status": Post.Status.DRAFT,
    },
]


class Command(BaseCommand):
    help = "Seed the database with sample users, categories, tags and posts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing blog content before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            Comment.objects.all().delete()
            Post.objects.all().delete()
            Tag.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.WARNING("Existing blog data cleared."))

        users = {}
        for data in SAMPLE_USERS:
            user, created = User.objects.get_or_create(
                username=data["username"],
                defaults={"email": data["email"]},
            )
            if created:
                user.set_password(data["password"])
                user.save()
            users[data["username"]] = user

        categories = {}
        for name, description in SAMPLE_CATEGORIES:
            category, _ = Category.objects.get_or_create(
                name=name, defaults={"description": description}
            )
            categories[name] = category

        tags = {}
        for name in SAMPLE_TAGS:
            tag, _ = Tag.objects.get_or_create(name=name)
            tags[name] = tag

        authors = list(users.values())
        posts = []
        for index, data in enumerate(SAMPLE_POSTS):
            author = authors[index % len(authors)]
            post, created = Post.objects.get_or_create(
                title=data["title"],
                defaults={
                    "body": data["body"],
                    "author": author,
                    "category": categories.get(data["category"]),
                    "status": data["status"],
                },
            )
            if created:
                post.tags.set(tags[name] for name in data["tags"])
            posts.append(post)

        if posts:
            Comment.objects.get_or_create(
                post=posts[0],
                author=users["grace"],
                body="Great overview, the pagination section was especially useful.",
            )
            Comment.objects.get_or_create(
                post=posts[1],
                author=users["ada"],
                body="Adopted this testing pattern on my team and it stuck.",
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Seeding complete: "
                f"{User.objects.count()} users, "
                f"{Category.objects.count()} categories, "
                f"{Tag.objects.count()} tags, "
                f"{Post.objects.count()} posts, "
                f"{Comment.objects.count()} comments."
            )
        )
