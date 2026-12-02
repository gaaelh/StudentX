import hashlib

from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .forms import (
    StudentRegistrationForm,
    PostForm,
    ProfileForm,
    ListingForm,
    AccountForm,
)

from .models import (
    Post,
    Comment,
    Report,
    Profile,
    Listing,
    Message,
    ActivityLog,
    Announcement,
)


def home(request):
    return render(request, 'core/home.html')


def register(request):

    form = StudentRegistrationForm(
        request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():

        user = form.save()

        Profile.objects.get_or_create(user=user)

        login(request, user)

        return redirect('student_home')

    return render(request, 'core/register.html', {
        'form': form
    })


def show_errors(request, form):

    for errors in form.errors.values():
        for error in errors:
            messages.warning(request, error)


def check_activity(user, action, content='', cooldown=0,
                   hourly_limit=10, duplicate=False):

    now = timezone.now()

    logs = ActivityLog.objects.filter(
        user=user,
        action=action
    )

    if cooldown and logs.filter(
        created_at__gte=now - timedelta(seconds=cooldown)
    ).exists():

        return f'Please wait {cooldown} seconds before trying again.'

    if logs.filter(
        created_at__gte=now - timedelta(hours=1)
    ).count() >= hourly_limit:

        return 'You have reached the hourly activity limit.'

    fingerprint = hashlib.sha256(
        ' '.join(content.lower().split()).encode()
    ).hexdigest() if content else ''

    if duplicate and fingerprint and logs.filter(
        fingerprint=fingerprint,
        created_at__gte=now - timedelta(minutes=10)
    ).exists():

        return 'You have already submitted this content recently.'

    ActivityLog.objects.create(
        user=user,
        action=action,
        fingerprint=fingerprint
    )

    return None


@login_required
def dashboard(request):
    return redirect('student_home')


@login_required
def campus_feed(request):

    Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':

        form = PostForm(request.POST, request.FILES)

        if not form.is_valid():

            show_errors(request, form)

            return redirect('campus_feed')

        content = form.cleaned_data.get('content', '')
        image = form.cleaned_data.get('image')

        with transaction.atomic():

            error = check_activity(
                request.user,
                'post',
                content,
                cooldown=30,
                hourly_limit=10,
                duplicate=True
            )

            if error:

                messages.warning(request, error)

                return redirect('campus_feed')

            Post.objects.create(
                author=request.user,
                content=content,
                image=image or ''
            )

        return redirect('campus_feed')

    posts = Post.objects.select_related(
        'author'
    ).prefetch_related(
        'likes',
        'comments__author'
    )[:100]

    listings = Listing.objects.filter(sold=False)[:3]

    unread = Message.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    return render(request, 'core/campus_feed.html', {
        'posts': posts,
        'listings': listings,
        'unread': unread
    })


@login_required
@require_POST
def delete_post(request, post_id):

    post = get_object_or_404(
        Post,
        id=post_id,
        author=request.user
    )

    post.delete()

    return redirect('campus_feed')


@login_required
@require_POST
def like_post(request, post_id):

    post = get_object_or_404(Post, id=post_id)

    if post.likes.filter(id=request.user.id).exists():

        post.likes.remove(request.user)

    else:

        post.likes.add(request.user)

    return redirect('campus_feed')


@login_required
@require_POST
def add_comment(request, post_id):

    post = get_object_or_404(Post, id=post_id)

    content = request.POST.get('content', '').strip()

    if not content or len(content) > 500:

        messages.warning(
            request,
            'Comments must contain 1 to 500 characters.'
        )

        return redirect('campus_feed')

    with transaction.atomic():

        error = check_activity(
            request.user,
            'comment',
            f'{post.id}:{content}',
            cooldown=10,
            hourly_limit=30,
            duplicate=True
        )

        if error:

            messages.warning(request, error)

            return redirect('campus_feed')

        Comment.objects.create(
            post=post,
            author=request.user,
            content=content
        )

    return redirect('campus_feed')


@login_required
@require_POST
def delete_comment(request, comment_id):

    comment = get_object_or_404(
        Comment,
        id=comment_id,
        author=request.user
    )

    comment.delete()

    return redirect('campus_feed')


def create_report(request, target):

    if target.author_id == request.user.id:

        messages.warning(
            request,
            'You cannot report your own content.'
        )

        return redirect('campus_feed')

    reason = request.POST.get('reason', '')
    details = request.POST.get('details', '').strip()

    if reason not in dict(Report.REASON_CHOICES):

        messages.warning(request, 'Invalid report reason.')

        return redirect('campus_feed')

    if len(details) > 500:

        messages.warning(request, 'Report details are too long.')

        return redirect('campus_feed')

    target_data = (
        {'post': target}
        if isinstance(target, Post)
        else {'comment': target}
    )

    with transaction.atomic():

        if Report.objects.filter(
            reporter=request.user,
            **target_data
        ).exists():

            messages.warning(
                request,
                'You already reported this content.'
            )

            return redirect('campus_feed')

        error = check_activity(
            request.user,
            'report',
            hourly_limit=10
        )

        if error:

            messages.warning(request, error)

            return redirect('campus_feed')

        report, created = Report.objects.get_or_create(
            reporter=request.user,
            **target_data,
            defaults={
                'reason': reason,
                'details': details
            }
        )

    if created:

        messages.success(
            request,
            'Your report has been submitted for review.'
        )

    else:

        messages.warning(
            request,
            'You already reported this content.'
        )

    return redirect('campus_feed')


@login_required
@require_POST
def report_post(request, post_id):

    return create_report(
        request,
        get_object_or_404(Post, id=post_id)
    )


@login_required
@require_POST
def report_comment(request, comment_id):

    return create_report(
        request,
        get_object_or_404(Comment, id=comment_id)
    )


@login_required
def my_profile(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':

        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():

            form.save()

            messages.success(request, 'Profile updated.')

            return redirect('my_profile')

    else:

        form = ProfileForm(instance=profile)

    return render(request, 'core/profile.html', {
        'profile': profile,
        'profile_user': request.user,
        'form': form,
        'posts': request.user.posts.all(),
        'is_owner': True
    })


@login_required
def user_profile(request, username):

    profile_user = get_object_or_404(
        User,
        username=username
    )

    if profile_user == request.user:
        return redirect('my_profile')

    profile, created = Profile.objects.get_or_create(
        user=profile_user
    )

    return render(request, 'core/profile.html', {
        'profile': profile,
        'profile_user': profile_user,
        'posts': profile_user.posts.all(),
        'is_owner': False
    })


@login_required
def marketplace(request):

    form = ListingForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():

        with transaction.atomic():

            error = check_activity(
                request.user,
                'listing',
                form.cleaned_data['title'],
                cooldown=30,
                hourly_limit=10,
                duplicate=True
            )

            if error:

                messages.warning(request, error)

                return redirect('marketplace')

            listing = form.save(commit=False)
            listing.seller = request.user
            listing.save()

        messages.success(request, 'Listing published.')

        return redirect('marketplace')

    listings = Listing.objects.select_related('seller')

    category = request.GET.get('category', '')

    if category in dict(Listing.CATEGORY_CHOICES):

        listings = listings.filter(category=category)

    return render(request, 'core/marketplace.html', {
        'listings': listings[:100],
        'form': form,
        'categories': Listing.CATEGORY_CHOICES,
        'selected_category': category
    })


@login_required
@require_POST
def delete_listing(request, listing_id):

    listing = get_object_or_404(
        Listing,
        id=listing_id,
        seller=request.user
    )

    listing.delete()

    return redirect('marketplace')


@login_required
@require_POST
def mark_sold(request, listing_id):

    listing = get_object_or_404(
        Listing,
        id=listing_id,
        seller=request.user
    )

    listing.sold = not listing.sold
    listing.save(update_fields=['sold'])

    return redirect('marketplace')


@login_required
def inbox(request):

    users = User.objects.filter(
        Q(sent_messages__recipient=request.user)
        |
        Q(received_messages__sender=request.user)
    ).exclude(
        id=request.user.id
    ).distinct()

    return render(request, 'core/messages.html', {
        'contacts': users
    })


@login_required
def conversation(request, username):

    recipient = get_object_or_404(
        User,
        username=username
    )

    if recipient == request.user:
        return redirect('inbox')

    if request.method == 'POST':

        content = request.POST.get('content', '').strip()

        if not content or len(content) > 2000:

            messages.warning(
                request,
                'Messages must contain 1 to 2,000 characters.'
            )

        else:

            with transaction.atomic():

                error = check_activity(
                    request.user,
                    'message',
                    cooldown=2,
                    hourly_limit=100
                )

                if error:

                    messages.warning(request, error)

                else:

                    Message.objects.create(
                        sender=request.user,
                        recipient=recipient,
                        content=content
                    )

        return redirect(
            'conversation',
            username=recipient.username
        )

    thread = Message.objects.filter(
        Q(sender=request.user, recipient=recipient)
        |
        Q(sender=recipient, recipient=request.user)
    )

    thread.filter(
        recipient=request.user
    ).update(is_read=True)

    contacts = User.objects.filter(
        Q(sent_messages__recipient=request.user)
        |
        Q(received_messages__sender=request.user)
        |
        Q(id=recipient.id)
    ).exclude(
        id=request.user.id
    ).distinct()

    return render(request, 'core/messages.html', {
        'contacts': contacts,
        'recipient': recipient,
        'thread': thread
    })


@login_required
def search(request):

    query = request.GET.get('q', '').strip()[:100]

    users = User.objects.none()
    posts = Post.objects.none()
    listings = Listing.objects.none()

    if query:

        users = User.objects.filter(
            Q(username__icontains=query)
            |
            Q(first_name__icontains=query)
            |
            Q(last_name__icontains=query)
        )[:30]

        posts = Post.objects.filter(
            content__icontains=query
        )[:30]

        listings = Listing.objects.filter(
            Q(title__icontains=query)
            |
            Q(description__icontains=query),
            sold=False
        )[:30]

    return render(request, 'core/search.html', {
        'query': query,
        'users': users,
        'posts': posts,
        'listings': listings
    })


@login_required
def account_settings(request):

    account_form = AccountForm(instance=request.user)

    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':

        action = request.POST.get('action')

        if action == 'account':

            account_form = AccountForm(
                request.POST,
                instance=request.user
            )

            if account_form.is_valid():

                account_form.save()

                messages.success(
                    request,
                    'Account information updated.'
                )

                return redirect('account_settings')

        elif action == 'password':

            password_form = PasswordChangeForm(
                request.user,
                request.POST
            )

            if password_form.is_valid():

                user = password_form.save()

                update_session_auth_hash(request, user)

                messages.success(
                    request,
                    'Password changed successfully.'
                )

                return redirect('account_settings')

    return render(request, 'core/settings.html', {
        'account_form': account_form,
        'password_form': password_form
    })

@login_required
def student_home(request):

    Profile.objects.get_or_create(user=request.user)

    announcements = Announcement.objects.filter(
        published=True
    )[:5]

    posts = Post.objects.select_related('author').order_by('-pk')[:5]

    listings = Listing.objects.filter(
        sold=False
    ).select_related('seller').order_by('-pk')[:5]

    return render(request, 'core/student_home.html', {
        'announcements': announcements,
        'posts': posts,
        'listings': listings,
    })