from django.db import models

from user.models import User

# DB model to handle the circle data
class Circle(models.Model):
    name = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owner_circles')
    description = models.TextField()
    members = models.ManyToManyField(
        User, through='CircleMembership',
        through_fields=('circle', "user"),
        related_name='circles'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    MAX_MEMBERS = 3

    def add_member(self, user):
        if self.members.count() >= self.MAX_MEMBERS:
            raise ValueError("Circle is full and cannot accept more members.")
        CircleMembership.objects.create(circle=self, user=user)

    def __str__(self):
        return self.name

class CircleMembership(models.Model):
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['circle', 'user'], name='unique_circle_user')
        ]
