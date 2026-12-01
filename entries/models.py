from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime
from zoneinfo import ZoneInfo 

# now_nairobi = datetime.now(tz=ZoneInfo('Africa/Nairobi'))

# Entries model
class Entry(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    tags = models.ManyToManyField('Tag', blank=True)
    title = models.CharField(max_length=100)
    content = models.TextField()
    is_private = models.BooleanField(default=False)
    circle = models.ForeignKey('circles.Circle', on_delete=models.SET_NULL, null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    media_url = models.URLField(max_length=200, null=True, blank=True)
    visibility = models.CharField(max_length=20, choices=[('private', 'Private'), ('circle', 'Circle')], default='public')
    media_type = models.CharField(max_length=50, choices=[('group', 'Circle'), ('private', 'Private')], default='text')  # e.g., 'image', 'video', 'audio'


    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']

# Tag model
class Tag(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    
# EntryReminder model
class EntryReminder(models.Model):
    users = models.ForeignKey(Entry, on_delete=models.CASCADE)
    remind_at = models.DateTimeField()
    message = models.TextField()

    def __str__(self):
        return self.message

class Reaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE)
    reaction_type = models.CharField(max_length=10)  
    choices=[('like', '👍'), ('love', '❤️'), ('laugh', '😂'), ('wow', '😮'), ('sad', '😢'), ('angry', '😡')],
    reacted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'entry'], name='one_reaction_per_user_entry')
        ]

class Comment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE)
    content = models.TextField()
    commented_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['commented_at']

