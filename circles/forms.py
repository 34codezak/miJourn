from django import forms 
from .models import Circle

class CircleForm(forms.Form):
    class Meta:
        model = Circle
        fields = ['name', 'description']

class AddMemberForm(forms.Form):
    username = forms.CharField(max_length=150, label='Username', required=True)