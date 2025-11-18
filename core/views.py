from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q

from django.contrib.auth.models import User
from .models import (
    Profile, Post, Like, Comment, CommentLike, SavedPost,
    Follow, Reaction, Notification, Hashtag, Message
)
from .forms import PostForm, CommentForm, ProfileForm, UserRegistrationForm

# ==================== AUTH ====================

def register_view(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.create(user=user)
            login(request, user)
            messages.success(request, "Account created successfully!")
            return redirect("home")
    else:
        form = UserRegistrationForm()
    return render(request, "core/register.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, "core/login.html")

@login_required
def logout_view(request):
    logout(request)
    return redirect("login")

# ==================== HOME ====================

@login_required
def home_view(request):
    # Get users that current user is following
    following_users = request.user.following.values_list("following", flat=True)
    
    # Get posts from followed users and own posts
    posts = Post.objects.filter(Q(user__in=following_users) | Q(user=request.user))
    
    # Get liked and saved posts
    liked_posts = request.user.likes.values_list("post_id", flat=True)
    saved_posts = request.user.saved_posts.values_list("post_id", flat=True)
    
    # Suggest users to follow
    suggestions = User.objects.exclude(
        Q(id=request.user.id) | Q(id__in=following_users)
    )[:5]
    
    # Handle post creation
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user
            post.save()
            messages.success(request, "Post created successfully!")
            return redirect("home")
    else:
        form = PostForm()
    
    return render(request, "core/home.html", {
        "posts": posts,
        "form": form,
        "liked_posts": liked_posts,
        "saved_posts": saved_posts,
        "suggested_users": suggestions,
    })

# ==================== PROFILE ====================

@login_required
def profile_view(request, username):
    user_profile = get_object_or_404(User, username=username)
    posts = user_profile.posts.all()
    is_following = Follow.objects.filter(follower=request.user, following=user_profile).exists()
    return render(request, "core/profile.html", {
        "user_profile": user_profile,
        "posts": posts,
        "is_following": is_following,
        "followers_count": user_profile.followers.count(),
        "following_count": user_profile.following.count(),
    })

@login_required
def edit_profile_view(request):
    profile = request.user.profile
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            request.user.first_name = request.POST.get("first_name", "")
            request.user.last_name = request.POST.get("last_name", "")
            request.user.email = request.POST.get("email", "")
            request.user.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("profile", username=request.user.username)
    else:
        form = ProfileForm(instance=profile)
    return render(request, "core/edit_profile.html", {"form": form})

# ==================== POSTS ====================

@login_required
def create_post_view(request):
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user
            post.save()
            # Extract and save hashtags
            for word in post.content.split():
                if word.startswith("#"):
                    tag, _ = Hashtag.objects.get_or_create(name=word[1:].lower())
                    tag.posts.add(post)
            messages.success(request, "Post created successfully!")
            return redirect("home")
    else:
        form = PostForm()
    return render(request, "core/create_post.html", {"form": form})

@login_required
def post_detail_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    comments = post.comments.filter(parent=None)
    return render(request, "core/post_detail.html", {
        "post": post,
        "comments": comments,
    })

@login_required
def edit_post_view(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, "Post updated successfully!")
            return redirect("post_detail", post_id=post.id)
    else:
        form = PostForm(instance=post)
    return render(request, "core/edit_post.html", {"form": form, "post": post})

@login_required
def delete_post_view(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    post.delete()
    messages.success(request, "Post deleted successfully!")
    return redirect("profile", username=request.user.username)

@login_required
@require_POST
def like_post_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(user=request.user, post=post)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    return JsonResponse({
        "success": True, 
        "liked": liked,
        "likes_count": post.likes.count()
    })

@login_required
@require_POST
def save_post_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    saved, created = SavedPost.objects.get_or_create(user=request.user, post=post)
    if not created:
        saved.delete()
        is_saved = False
    else:
        is_saved = True
    return JsonResponse({"success": True, "is_saved": is_saved})

@login_required
@require_POST
def add_reaction_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    reaction_type = request.POST.get("reaction_type", "love")
    reaction, created = Reaction.objects.get_or_create(
        user=request.user, 
        post=post,
        defaults={"reaction_type": reaction_type}
    )
    if not created:
        reaction.reaction_type = reaction_type
        reaction.save()
    return JsonResponse({"success": True})

# ==================== COMMENTS ====================

@login_required
@require_POST
def add_comment_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    text = request.POST.get("text")
    if text:
        Comment.objects.create(user=request.user, post=post, text=text)
        messages.success(request, "Comment added!")
    return redirect(request.META.get("HTTP_REFERER", "home"))

@login_required
@require_POST
def like_comment_view(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    like, created = CommentLike.objects.get_or_create(user=request.user, comment=comment)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    return JsonResponse({
        "success": True, 
        "liked": liked,
        "likes_count": comment.comment_likes.count()
    })

@login_required
@require_POST
def delete_comment_view(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    comment.delete()
    return JsonResponse({"success": True})

@login_required
@require_POST
def reply_comment_view(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    text = request.POST.get("text")
    if text:
        Comment.objects.create(
            user=request.user, 
            post=comment.post, 
            text=text, 
            parent=comment
        )
        messages.success(request, "Reply added!")
    return redirect(request.META.get("HTTP_REFERER", "home"))

# ==================== FOLLOW ====================

@login_required
@require_POST
def follow_toggle_view(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        return JsonResponse({"success": False, "error": "Cannot follow yourself"})
    
    existing = Follow.objects.filter(follower=request.user, following=target_user)
    if existing.exists():
        existing.delete()
        is_following = False
    else:
        Follow.objects.create(follower=request.user, following=target_user)
        is_following = True
    
    return JsonResponse({
        "success": True, 
        "is_following": is_following,
        "followers_count": target_user.followers.count()
    })

# ==================== SEARCH / EXPLORE ====================

@login_required
def explore_view(request):
    posts = Post.objects.all()
    return render(request, "core/explore.html", {"posts": posts})

@login_required
def search_view(request):
    query = request.GET.get("q", "")
    users = User.objects.filter(username__icontains=query) if query else []
    posts = Post.objects.filter(content__icontains=query) if query else []
    return render(request, "core/search.html", {
        "users": users, 
        "posts": posts,
        "query": query
    })

@login_required
def hashtag_view(request, hashtag_name):
    hashtag = get_object_or_404(Hashtag, name=hashtag_name)
    posts = hashtag.posts.all()
    return render(request, "core/hashtag.html", {
        "hashtag": hashtag, 
        "posts": posts
    })

# ==================== NOTIFICATIONS ====================

@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(recipient=request.user)
    # Mark all as read
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, "core/notifications.html", {
        "notifications": notifications
    })

# ==================== MESSAGES ====================

@login_required
def message_view(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    messages_list = Message.objects.filter(
        Q(sender=request.user, recipient=other_user) | 
        Q(sender=other_user, recipient=request.user)
    ).order_by('created_at')
    
    # Mark messages as read
    Message.objects.filter(
        sender=other_user, 
        recipient=request.user, 
        is_read=False
    ).update(is_read=True)
    
    if request.method == "POST":
        text = request.POST.get("text")
        if text:
            Message.objects.create(
                sender=request.user,
                recipient=other_user,
                text=text
            )
            return redirect("message", user_id=user_id)
    
    return render(request, "core/messages.html", {
        "messages_list": messages_list,
        "other_user": other_user
    })