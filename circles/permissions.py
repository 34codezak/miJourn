from django.utils import timezone

from entries.models import Entry

def is_circle_member(user, circle):
    """
    Check if a user is a member of a given circle.
    """
    return circle.members.filter(pk=user.pk).exists()

def can_view_entry(user, entry):
    """Single gate for all entry visibility checks."""
    if entry.expires_at and entry.expires_at < timezone.now():
        return False  # Entry has expired
    if entry.is_private and entry.user != user:
        return False  # Private entry not owned by the user
    if entry.circle and not is_circle_member(user, entry.circle):
        return False  # Entry is in a circle and user is not a member
    return True  # User can view the entry