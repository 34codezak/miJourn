from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView

from .forms import AddMemberForm, CircleForm, PostForm
from .models import Circle, Comment, Reaction, Post
from .permissions import can_view_post, is_circle_member


User = get_user_model()


# ─── Circle Views ────────────────────────────────────────────────────────────

class CircleCreateView(LoginRequiredMixin, CreateView):
    model = Circle
    form_class = CircleForm
    template_name = "circles/create_circle.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        self.object.add_member(self.request.user)
        return response


class CircleDetailView(LoginRequiredMixin, DetailView):
    model = Circle
    template_name = "circles/detail.html"

    def get_object(self, queryset=None):
        circle = super().get_object(queryset)
        if not is_circle_member(self.request.user, circle):
            raise HttpResponseForbidden
        return circle

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["feed"] = (
            Post.objects.filter(circle=self.object, visibility="group")
            .exclude(expires_at__lt=timezone.now())
            .select_related("user")
        )
        ctx["add_member_form"] = AddMemberForm()
        return ctx


class CircleListView(LoginRequiredMixin, ListView):
    template_name = "circles/circle_list.html"
    context_object_name = "circles"

    def get_queryset(self):
        return Circle.objects.filter(
            Q(owner=self.request.user) | Q(members=self.request.user)
        ).distinct()


@login_required
def add_member(request, pk):
    circle = get_object_or_404(Circle, pk=pk)
    if not is_circle_member(request.user, circle):
        return HttpResponseForbidden()

    form = AddMemberForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"]
        new_member = User.objects.filter(username=username).first()

        if new_member is None or is_circle_member(new_member, circle):
            form.add_error("username", "User not found or already a member.")
        else:
            try:
                circle.add_member(new_member)
            except ValueError:
                form.add_error("username", "Circle is full (max 3).")

    if request.method == "POST":
        return redirect("circles:detail", pk=circle.pk)
    return render(request, "circles/add_member.html", {"form": form, "circle": circle})


# ─── Post Views ──────────────────────────────────────────────────────────────

@login_required
def post_list(request, circle_pk):
    circle = get_object_or_404(Circle, pk=circle_pk)
    if not is_circle_member(request.user, circle):
        raise Http404

    posts = (
        Post.objects.filter(
            Q(is_private=False) | Q(author=request.user),
            circle=circle,
        )
        .select_related("author")
    )
    return render(request, "circles/post_list.html", {"posts": posts, "circle": circle})


@login_required
def post_create(request, circle_pk):
    circle = get_object_or_404(Circle, pk=circle_pk)
    if not is_circle_member(request.user, circle):
        raise Http404

    if request.method == "POST":
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.circle = circle
            post.author = request.user
            post.save()
            return redirect("circles:post_detail", circle_pk=circle_pk, pk=post.pk)
    else:
        form = PostForm()

    return render(request, "circles/create_post.html", {"form": form, "circle": circle})


@login_required
def post_detail(request, circle_pk, pk):
    circle = get_object_or_404(Circle, pk=circle_pk)
    if not is_circle_member(request.user, circle):
        raise Http404

    post = get_object_or_404(
        Post.objects.select_related("author").filter(
            Q(is_private=False) | Q(author=request.user),
            circle=circle,
        ),
        pk=pk,
    )
    return render(request, "circles/post_detail.html", {"post": post, "circle": circle})


# ─── Interaction Views ───────────────────────────────────────────────────────

@login_required
def toggle_reaction(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if not can_view_post(request.user, post):
        return HttpResponseForbidden()

    if request.method == "POST":
        reaction_type = request.POST.get("reaction_type", "like")
        reaction, created = Reaction.objects.get_or_create(
            user=request.user,
            post=post,
            defaults={"reaction_type": reaction_type},
        )
        if not created and reaction.reaction_type == reaction_type:
            reaction.delete()

    return redirect("entry_entries:detail", pk=post.pk)


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if not can_view_post(request.user, post):
        return HttpResponseForbidden()

    if request.method == "POST":
        content = request.POST.get("content")
        if content:
            Comment.objects.create(user=request.user, entry=post, content=content)

    return redirect("entry_entries:detail", pk=post.pk)

