"""Tests for the comment endpoints and their permissions."""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from blog.models import Comment, Post

User = get_user_model()


class CommentTests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            username="poster", password="strongPass123!"
        )
        self.commenter = User.objects.create_user(
            username="commenter", password="strongPass123!"
        )
        self.post = Post.objects.create(
            title="Discussion",
            body="Let's talk.",
            author=self.author,
            status=Post.Status.PUBLISHED,
        )

    def authenticate(self, user):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": "strongPass123!"},
            format="json",
        )
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )

    def test_authenticated_user_can_comment(self):
        self.authenticate(self.commenter)
        response = self.client.post(
            reverse("comment-list"),
            {"post": self.post.id, "body": "Nice write-up!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["author"]["username"], "commenter")

    def test_anonymous_cannot_comment(self):
        response = self.client.post(
            reverse("comment-list"),
            {"post": self.post.id, "body": "spam"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_only_author_can_delete_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.commenter, body="mine"
        )
        self.authenticate(self.author)
        response = self.client.delete(
            reverse("comment-detail", kwargs={"pk": comment.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_comments_by_post(self):
        Comment.objects.create(
            post=self.post, author=self.commenter, body="hello"
        )
        response = self.client.get(
            reverse("comment-list"), {"post": self.post.id}
        )
        self.assertEqual(response.data["count"], 1)
