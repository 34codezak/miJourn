from django import forms 
from .models import Circle, Post

class CircleForm(forms.ModelForm):
    class Meta:
        model = Circle
        fields = ['name', 'description']

class AddMemberForm(forms.Form):
    username = forms.CharField(max_length=150, label='Username', required=True)

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['content', 'is_private', 'expires_at', 'media_url'] # to add: 