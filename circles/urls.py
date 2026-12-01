from django.urls import path

from . import views

app_name = 'circles'

# circles/urls.py
urlpatterns = [
    # circles/urls.py
    path("", views.CircleListView.as_view(), name="circle-list"),
    path("new/", views.CircleCreateView.as_view(), name="circle-create"),
    path("<int:pk>/", views.CircleDetailView.as_view(), name="circle-detail"),
    path("<int:pk>/add_member/", views.add_member, name="circle-add-member"),

    # Posts within a circle
    path("circle/<int:circle_pk>/posts/", views.post_list, name="post-list"),
    path("circle/<int:circle_pk>/posts/new/", views.post_create, name="post-create"),
    path("circle/<int:circle_pk>/posts/<int:pk>/", views.post_detail, name="post-detail"),

    # Actions
    path("post/<int:post_id>/react/", views.toggle_reaction, name="toggle-reaction"),
    path("post/<int:post_id>/comment/", views.add_comment, name="add-comment"),        
]