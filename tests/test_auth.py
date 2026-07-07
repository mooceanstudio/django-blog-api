"""Tests for the registration and JWT authentication flow."""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthFlowTests(APITestCase):
    def test_register_creates_user(self):
        url = reverse("register")
        payload = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "strongPass123!",
            "password_confirm": "strongPass123!",
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="newuser").exists())
        self.assertNotIn("password", response.data)

    def test_register_rejects_mismatched_passwords(self):
        url = reverse("register")
        payload = {
            "username": "mismatch",
            "email": "mismatch@example.com",
            "password": "strongPass123!",
            "password_confirm": "differentPass123!",
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", response.data)

    def test_register_rejects_duplicate_username(self):
        User.objects.create_user(username="taken", password="x123456!")
        url = reverse("register")
        payload = {
            "username": "taken",
            "email": "taken@example.com",
            "password": "strongPass123!",
            "password_confirm": "strongPass123!",
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_obtain_and_use_jwt_token(self):
        User.objects.create_user(
            username="jwtuser", password="strongPass123!"
        )
        token_url = reverse("token_obtain_pair")
        response = self.client.post(
            token_url,
            {"username": "jwtuser", "password": "strongPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        # The access token should authenticate a protected endpoint.
        access = response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        profile = self.client.get(reverse("profile"))
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["username"], "jwtuser")

    def test_profile_requires_authentication(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
