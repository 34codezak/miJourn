from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, DetailView
from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponseForbidden
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q
from entries.models import Entry

from .models import Circle, CircleMembership, Comment, Reaction
from .forms import CircleForm, AddMemberForm
from .permissions import is_circle_member, can_view_post

User = get_user_model()

class CircleCreateView(LoginRequiredMixin, CreateView):
    model = Circle
    form_class = CircleForm
    template_name = 'circles/circle_form.html'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        # Automatically add the owner as first member of the circle
        self.object.add_member(self.request.user)
        return response

class CircleDetailView(LoginRequiredMixin, DetailView):
    model = Circle
    template_name = 'circles/detail.html'

    def get_object(self, queryset=None):
        circle = super().get_object(queryset)
        if not is_circle_member(self.request.user, circle):
            raise HttpResponseForbidden
        return circle

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from entries.models import Entry
        ctx['feed'] = (
            Entry.objects.filter(circle=self.object, visibility='group')
            .exclude(expires_at__lt=timezone.now())
            .select_related('user')
        )
        ctx['add_member_form'] = AddMemberForm()
        return ctx

def add_member(request, pk):
    circle = get_object_or_404(Circle, pk=pk)
    if not is_circle_member(request.user, circle):
        return HttpResponseForbidden()
    form = AddMemberForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username']
        new_member = User.objects.filter(username=username).first()
        if new_member and not is_circle_member(new_member, circle):
            try:
                circle.add_member(new_member)
            except ValueError:
                form.add_error(username, "Circle is full (max3).")
        else:
            form.add_error('username', "User not found or already a member.")

    return redirect('circles:detail', pk=circle.pk)

def toggle_reaction(request, entry_id):
    entry = get_object_or_404(Entry, id=entry_id)
    if not can_view_post(request.user, entry):
        return HttpResponseForbidden()
    if request.method == 'POST':
        reaction_type = request.POST.get('reaction_type', 'like')
        reaction, created = Reaction.objects.get_or_create(
            user=request.user, entry=entry, 
            defaults={'reaction_type': reaction_type}
        )

        if not created and reaction.reaction_type == reaction_type:
            reaction.delete()  # Remove reaction if it already exists

    return redirect('entry_entries:detail', pk=entry.pk)

def add_comment(request, entry_id):
    entry = get_object_or_404(Entry, pk=entry_id)
    if not can_view_post(request.user, entry):
        return HttpResponseForbidden()
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            Comment.objects.create(user=request.user, entry=entry, content=content)

    return redirect('entry_entries:detail', pk=entry.pk)
