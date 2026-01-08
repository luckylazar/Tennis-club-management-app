# Lazar Jevtovic 85/2022

from django.contrib import admin
from django.urls import path, include
from app.views import index, loginView, registerView, forgotPassword, logoutView, league, reservations, tournament, player_statistics
from django.contrib.auth import views as auth_views

urlpatterns = [
        path('', index, name='index'),

        path('login/', loginView, name='login'),

        path('register/', registerView, name='register'),

        path('logout/', logoutView, name='logout'),

        path('forgot-password/', forgotPassword, name='forgot-password'),

        path('league/', league, name='league'),

        path('player_statistics/<int:id>/', player_statistics, name='player_statistics'),

        path('tournament/', tournament, name='tournament'),

        path('reservations/', reservations, name='reservations'),



        path('password_reset/',
                 auth_views.PasswordResetView.as_view(template_name='forgot-password.html'),
                 name='password_reset'),

        path('password_reset/done/',
             auth_views.PasswordResetDoneView.as_view(template_name='password_reset_done.html'),
             name='password_reset_done'),

        path('reset/<uidb64>/<token>/',
             auth_views.PasswordResetConfirmView.as_view(template_name='password_reset_confirm.html'),
             name='password_reset_confirm'),

        path('reset/done/',
             auth_views.PasswordResetCompleteView.as_view(template_name='password_reset_complete.html'),
             name='password_reset_complete'),



]
