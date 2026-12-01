from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from .models import Circle, CircleMembership
from .permissions import can_view_entry, is_circle_member
from entries.models import Entry, Reaction, Comment

User = get_user_model()

class CircleModelTestCase(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='alice', password='pass123')
        self.friend1 = User.objects.create_user(username='bob', password='pass123')
        self.friend2 = User.objects.create_user(username='carol', password='pass123')
        self.outsider = User.objects.create_user(username='dave', password='pass123')

    def test_create_circle_auto_adds_owner(self):
        circle = Circle.objects.create(name='Triad', owner=self.owner)
        circle.add_member(self.owner)
        self.assertIn(self.owner, circle.members.all())

    def test_add_member_success(self):
        circle = Circle.objects.create(name='Triad', owner=self.owner)
        circle.add_member(self.owner)
        circle.add_member(self.friend1)
        self.assertEqual(circle.members.count(), 2)

    def test_add_member_exceeds_max(self):
        circle = Circle.objects.create(name='Triad', owner=self.owner)
        circle.add_member(self.owner)
        circle.add_member(self.friend1)
        circle.add_member(self.friend2)
        with self.assertRaises(ValueError):
            circle.add_member(self.outsider)

    def test_duplicate_member_rejected(self):
        circle = Circle.objects.create(name='Triad', owner=self.owner)
        circle.add_member(self.owner)
        with self.assertRaises(Exception):
            circle.add_member(self.owner)


class CircleVeiwTest(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='alice', password='pass123')
        self.friend = User.objects.create_user(username='bob', password='pass123')
        self.outsider = User.objects.create_user(username='dave', password='pass123')
        self.client = Client()

    def test_create_circle_view_requires_login(self):
        resp = self.client.get('/circles/')
        self.assertEqual(resp.status_code, 302)  # redirect to login

    def test_create_circle_and_auto_member(self):
        self.client.login(username='alice', password='pass123')
        resp = self.client.entry('/circles/', {'name': 'My Circle'})
        self.assertEqual(resp.status_code, 302)
        circle = Circle.objects.get(name='My Circle')
        self.assertTrue(is_circle_member(self.owner, circle))

    def test_non_member_cannot_view_circle(self):
        circle = Circle.objects.create(name='Secret', owner=self.owner)
        circle.add_member(self.owner)
        self.client.login(username='dave', password='pass123')
        resp = self.client.get(f'/circles/{circle.pk}/')
        self.assertEqual(resp.status_code, 403)

    def test_member_can_view_circle(self):
        circle = Circle.objects.create(name='Secret', owner=self.owner)
        circle.add_member(self.owner)
        circle.add_member(self.friend)
        self.client.login(username='bob', password='pass123')
        resp = self.client.get(f'/circles/{circle.pk}/')
        self.assertEqual(resp.status_code, 200)

class CanViewEntryTest(TestCase):
    """Core privacy logic — critical tests in the app."""

    def setUp(self):
        self.owner = User.objects.create_user(username='alice', password='pass123')
        self.friend = User.objects.create_user(username='bob', password='pass123')
        self.outsider = User.objects.create_user(username='dave', password='pass123')
        self.circle = Circle.objects.create(name='C', owner=self.owner)
        self.circle.add_member(self.owner)
        self.circle.add_member(self.friend)

    def test_private_entry_only_author(self):
        entry = Entry.objects.create(
            author=self.owner, content='secret', visibility='private', circle=self.circle
        )
        self.assertTrue(can_view_entry(self.owner, entry))
        self.assertFalse(can_view_entry(self.friend, entry))
        self.assertFalse(can_view_entry(self.outsider, entry))

    def test_group_entry_visible_to_members(self):
        entry = Entry.objects.create(
            author=self.owner, content='hello', visibility='group', circle=self.circle
        )
        self.assertTrue(can_view_entry(self.owner, entry))
        self.assertTrue(can_view_entry(self.friend, entry))
        self.assertFalse(can_view_entry(self.outsider, entry))

    def test_expired_entry_hidden_from_everyone(self):
        entry = Entry.objects.create(
            author=self.owner, content='old', visibility='group',
            circle=self.circle,
            expires_at=timezone.now() - timedelta(hours=1),
        )
        self.assertFalse(can_view_entry(self.owner, entry))
        self.assertFalse(can_view_entry(self.friend, entry))

    def test_no_circle_entry_only_author(self):
        entry = Entry.objects.create(
            author=self.owner, content='solo', visibility='group', circle=None
        )
        self.assertTrue(can_view_entry(self.owner, entry))
        self.assertFalse(can_view_entry(self.friend, entry))

class ReactionTest(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='alice', password='pass123')
        self.friend = User.objects.create_user(username='bob', password='pass123')
        self.circle = Circle.objects.create(name='C', owner=self.owner)
        self.circle.add_member(self.owner)
        self.circle.add_member(self.friend)
        self.entry = Entry.objects.create(
            author=self.owner, content='hi', visibility='group', circle=self.circle
        )
        self.client = Client()

    def test_add_reaction(self):
        self.client.login(username='bob', password='pass123')
        self.client.entry(f'/entries/{self.entry.pk}/react/', {'reaction_type': 'love'})
        self.assertTrue(
            Reaction.objects.filter(user=self.friend, entry=self.entry, reaction_type='love').exists()
        )

    def test_toggle_reaction_off(self):
        self.client.login(username='bob', password='pass123')
        self.client.entry(f'/entries/{self.entry.pk}/react/', {'reaction_type': 'love'})
        self.client.entry(f'/entries/{self.entry.pk}/react/', {'reaction_type': 'love', 'toggle': '1'})
        self.assertFalse(
            Reaction.objects.filter(user=self.friend, entry=self.entry).exists()
        )

    def test_outsider_cannot_react(self):
        outsider = User.objects.create_user(username='dave', password='pass123')
        self.client.login(username='dave', password='pass123')
        resp = self.client.entry(f'/entries/{self.entry.pk}/react/', {'reaction_type': 'like'})
        self.assertEqual(resp.status_code, 403)

class CommentTest(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='alice', password='pass123')
        self.friend = User.objects.create_user(username='bob', password='pass123')
        self.circle = Circle.objects.create(name='C', owner=self.owner)
        self.circle.add_member(self.owner)
        self.circle.add_member(self.friend)
        self.entry = Entry.objects.create(
            author=self.owner, content='hi', visibility='group', circle=self.circle
        )
        self.client = Client()

    def test_add_comment(self):
        self.client.login(username='bob', password='pass123')
        self.client.entry(f'/entries/{self.entry.pk}/comment/', {'text': 'Nice post!'})
        self.assertTrue(
            Comment.objects.filter(author=self.friend, entry=self.entry, text='Nice post!').exists()
        )

    def test_empty_comment_ignored(self):
        self.client.login(username='bob', password='pass123')
        self.client.entry(f'/entries/{self.entry.pk}/comment/', {'text': '   '})
        self.assertEqual(Comment.objects.count(), 0)

    def test_outsider_cannot_comment(self):
        outsider = User.objects.create_user(username='dave', password='pass123')
        self.client.login(username='dave', password='pass123')
        resp = self.client.entry(f'/entries/{self.entry.pk}/comment/', {'text': 'hey'})
        self.assertEqual(resp.status_code, 403)
