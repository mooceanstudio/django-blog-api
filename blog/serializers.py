"""Serializers translating blog models to and from JSON."""
from rest_framework import serializers

from accounts.serializers import UserSerializer

from .models import Category, Comment, Post, Tag


class CategorySerializer(serializers.ModelSerializer):
    post_count = serializers.IntegerField(source="posts.count", read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "post_count")
        read_only_fields = ("slug", "post_count")


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name", "slug")
        read_only_fields = ("slug",)


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "post", "author", "body", "created_at", "updated_at")
        read_only_fields = ("author", "created_at", "updated_at")


class PostSerializer(serializers.ModelSerializer):
    """Read representation of a post with nested related objects."""

    author = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comment_count = serializers.IntegerField(
        source="comments.count", read_only=True
    )

    class Meta:
        model = Post
        fields = (
            "id",
            "title",
            "slug",
            "body",
            "author",
            "category",
            "tags",
            "status",
            "comment_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("slug", "author", "created_at", "updated_at")


class PostWriteSerializer(serializers.ModelSerializer):
    """Write representation accepting primary keys for related objects."""

    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), required=False, allow_null=True
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), many=True, required=False
    )

    class Meta:
        model = Post
        fields = ("id", "title", "body", "category", "tags", "status")

    def to_representation(self, instance):
        """Return the rich read representation after a write."""
        return PostSerializer(instance, context=self.context).data
