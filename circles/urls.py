from django.urls import path

from . import views

urlpatterns = [
    path('', views.CircleCreateView.as_view(), name='circle-create'),
    path('<int:pk>/', views.CircleDetailView.as_view(), name='detail'),
    path('<int:pk>/add_member/', views.add_member, name='circle-add-member'),
    path('toggle_reaction/<int:entry_id>/', views.toggle_reaction, name='toggle-reaction'),
]