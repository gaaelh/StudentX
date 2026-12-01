from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [

    path('', views.home, name='home'),

    path(
        'dashboard/',
        views.dashboard,
        name='dashboard'
    ),

    path(
        'student-home/',
        views.student_home,
        name='student_home'
    ),

    path(
    'campus-feed/',
    views.campus_feed,
    name='campus_feed'
),

    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='core/login.html'
        ),
        name='login'
    ),

    path(
        'register/',
        views.register,
        name='register'
    ),

    path(
        'logout/',
        auth_views.LogoutView.as_view(next_page='home'),
        name='logout'
    ),

    path(
        'post/<int:post_id>/delete/',
        views.delete_post,
        name='delete_post'
    ),

    path(
        'post/<int:post_id>/like/',
        views.like_post,
        name='like_post'
    ),

    path(
        'post/<int:post_id>/comment/',
        views.add_comment,
        name='add_comment'
    ),

    path(
        'post/<int:post_id>/report/',
        views.report_post,
        name='report_post'
    ),

    path(
        'comment/<int:comment_id>/delete/',
        views.delete_comment,
        name='delete_comment'
    ),

    path(
        'comment/<int:comment_id>/report/',
        views.report_comment,
        name='report_comment'
    ),

    path(
        'profile/',
        views.my_profile,
        name='my_profile'
    ),

    path(
        'profile/<str:username>/',
        views.user_profile,
        name='user_profile'
    ),

    path(
        'marketplace/',
        views.marketplace,
        name='marketplace'
    ),

    path(
        'listing/<int:listing_id>/delete/',
        views.delete_listing,
        name='delete_listing'
    ),

    path(
        'listing/<int:listing_id>/sold/',
        views.mark_sold,
        name='mark_sold'
    ),

    path(
        'messages/',
        views.inbox,
        name='inbox'
    ),

    path(
        'messages/<str:username>/',
        views.conversation,
        name='conversation'
    ),

    path(
        'search/',
        views.search,
        name='search'
    ),

    path(
        'settings/',
        views.account_settings,
        name='account_settings'
    ),
]