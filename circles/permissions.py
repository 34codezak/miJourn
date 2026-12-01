from django.utils import timezone

from circles.models import Post

def is_circle_member(user, circle):
    """
    Check if a user is a member of a given circle.
    """
    return circle.members.filter(pk=user.pk).exists()

def can_view_post(user, post):
    """Single gate for all post visibility checks."""
    if post.expires_at and post.expires_at < timezone.now():
        return False  # Post has expired
    if post.is_private and post.user != user:
        return False  # Private post not owned by the user
    if post.circle and not is_circle_member(user, post.circle):
        return False  # Post is in a circle and user is not a member
    return True  # User can view the post