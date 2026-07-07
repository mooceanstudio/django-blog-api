"""Tests for post CRUD, permissions, filtering and visibility."""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from blog.models import Category, Post, Tag

User = get_user_model()


class PostTestBase(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            username="author", password="strongPass123!"
        )
        self.other = User.objects.create_user(
            username="other", password="strongPass123!"
        )
        self.category = Category.objects.create(name="Engineering")
        self.tag = Tag.objects.create(name="django")

    def authenticate(self, user):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": "strongPass123!"},
            format="json",
        )
        token = response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def logout(self):
        self.client.credentials()


class PostCrudTests(PostTestBase):
    def test_anonymous_can_list_published_posts(self):
        Post.objects.create(
            title="Public Post",
            body="visible",
            author=self.author,
            status=Post.Status.PUBLISHED,
        )
        response = self.client.get(reverse("post-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_anonymous_cannot_see_drafts(self):
        Post.objects.create(
            title="Secret Draft",
            body="hidden",
            author=self.author,
            status=Post.Status.DRAFT,
        )
        response = self.client.get(reverse("post-list"))
        self.assertEqual(response.data["count"], 0)

    def test_author_sees_own_draft(self):
        Post.objects.create(
            title="My Draft",
            body="hidden",
            author=self.author,
            status=Post.Status.DRAFT,
        )
        self.authenticate(self.author)
        response = self.client.get(reverse("post-list"))
        self.assertEqual(response.data["count"], 1)

    def test_anonymous_cannot_create_post(self):
        response = self.client.post(
            reverse("post-list"),
            {"title": "Nope", "body": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_creates_post_with_slug_and_author(self):
        self.authenticate(self.author)
        payload = {
            "title": "Hello World",
            "body": "First post body.",
            "category": self.category.id,
            "tags": [self.tag.id],
            "status": Post.Status.PUBLISHED,
        }
        response = self.client.post(
            reverse("post-list"), payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["slug"], "hello-world")
        self.assertEqual(response.data["author"]["username"], "author")
        self.assertEqual(response.data["category"]["name"], "Engineering")
        self.assertEqual(len(response.data["tags"]), 1)

    def test_slug_is_unique(self):
        self.authenticate(self.author)
        payload = {"title": "Duplicate", "body": "one"}
        first = self.client.post(reverse("post-list"), payload, format="json")
        second = self.client.post(reverse("post-list"), payload, format="json")
        self.assertEqual(first.data["slug"], "duplicate")
        self.assertEqual(second.data["slug"], "duplicate-2")

    def test_retrieve_post_by_slug(self):
        post = Post.objects.create(
            title="Readable",
            body="body",
            author=self.author,
            status=Post.Status.PUBLISHED,
        )
        response = self.client.get(
            reverse("post-detail", kwargs={"slug": post.slug})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Readable")


class PostPermissionTests(PostTestBase):
    def setUp(self):
        super().setUp()
        self.post = Post.objects.create(
            title="Owned Post",
            body="body",
            author=self.author,
            status=Post.Status.PUBLISHED,
        )

    def test_author_can_update_own_post(self):
        self.authenticate(self.author)
        response = self.client.patch(
            reverse("post-detail", kwargs={"slug": self.post.slug}),
            {"title": "Edited Title"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Edited Title")

    def test_non_author_cannot_update_post(self):
        self.authenticate(self.other)
        response = self.client.patch(
            reverse("post-detail", kwargs={"slug": self.post.slug}),
            {"title": "Hijacked"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_non_author_cannot_delete_post(self):
        self.authenticate(self.other)
        response = self.client.delete(
            reverse("post-detail", kwargs={"slug": self.post.slug})
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_author_can_delete_own_post(self):
        self.authenticate(self.author)
        response = self.client.delete(
            reverse("post-detail", kwargs={"slug": self.post.slug})
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())


class PostFilterTests(PostTestBase):
    def setUp(self):
        super().setUp()
        self.other_category = Category.objects.create(name="Product")
        self.p1 = Post.objects.create(
            title="Django Deep Dive",
            body="framework internals",
            author=self.author,
            category=self.category,
            status=Post.Status.PUBLISHED,
        )
        self.p1.tags.add(self.tag)
        self.p2 = Post.objects.create(
            title="Product Notes",
            body="roadmap thoughts",
            author=self.other,
            category=self.other_category,
            status=Post.Status.PUBLISHED,
        )

    def test_filter_by_category_slug(self):
        response = self.client.get(
            reverse("post-list"), {"category": self.category.slug}
        )
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Django Deep Dive")

    def test_filter_by_tag(self):
        response = self.client.get(
            reverse("post-list"), {"tag": self.tag.slug}
        )
        self.assertEqual(response.data["count"], 1)

    def test_filter_by_author(self):
        response = self.client.get(
            reverse("post-list"), {"author": "other"}
        )
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Product Notes")

    def test_search_matches_title_and_body(self):
        response = self.client.get(
            reverse("post-list"), {"search": "roadmap"}
        )
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Product Notes")

    def test_ordering_by_title(self):
        response = self.client.get(
            reverse("post-list"), {"ordering": "title"}
        )
        titles = [row["title"] for row in response.data["results"]]
        self.assertEqual(titles, sorted(titles))
