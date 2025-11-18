from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Home & Feed
    path('', views.home_view, name='home'),

    # Profile URLs
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),

    # Post URLs
    path('post/create/', views.create_post_view, name='create_post'),
    path('post/<int:post_id>/', views.post_detail_view, name='post_detail'),
    path('post/<int:post_id>/edit/', views.edit_post_view, name='edit_post'),
    path('post/<int:post_id>/delete/', views.delete_post_view, name='delete_post'),
    path('post/<int:post_id>/like/', views.like_post_view, name='like_post'),
    path('post/<int:post_id>/save/', views.save_post_view, name='save_post'),
    path('post/<int:post_id>/reaction/', views.add_reaction_view, name='add_reaction'),

    # Comment URLs
    path('post/<int:post_id>/comment/', views.add_comment_view, name='add_comment'),
    path('comment/<int:comment_id>/like/', views.like_comment_view, name='like_comment'),
    path('comment/<int:comment_id>/delete/', views.delete_comment_view, name='delete_comment'),
    path('comment/<int:comment_id>/reply/', views.reply_comment_view, name='reply_comment'),

    # Follow URLs
    path('user/<int:user_id>/follow/', views.follow_toggle_view, name='follow_toggle'),

    # Search & Explore
    path('explore/', views.explore_view, name='explore'),
    path('search/', views.search_view, name='search'),
    path('hashtag/<str:hashtag_name>/', views.hashtag_view, name='hashtag'),

    # Notifications
    path('notifications/', views.notifications_view, name='notifications'),

    # Messages
    path('messages/<int:user_id>/', views.message_view, name='message'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)