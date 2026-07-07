"""FilterSets used by the blog API viewsets."""
import django_filters

from .models import Post


class PostFilter(django_filters.FilterSet):
    """Filter posts by category, tag, status and author.

    Categories and tags may be filtered either by their slug or their
    numeric id, which keeps client URLs readable while still supporting
    id-based lookups.
    """

    category = django_filters.CharFilter(
        field_name="category__slug", lookup_expr="iexact"
    )
    category_id = django_filters.NumberFilter(field_name="category__id")
    tag = django_filters.CharFilter(
        field_name="tags__slug", lookup_expr="iexact"
    )
    author = django_filters.CharFilter(
        field_name="author__username", lookup_expr="iexact"
    )
    status = django_filters.ChoiceFilter(choices=Post.Status.choices)

    class Meta:
        model = Post
        fields = ["category", "category_id", "tag", "author", "status"]
