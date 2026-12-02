from django.contrib import admin

from .models import (
    Profile,
    Post,
    Comment,
    Report,
    Listing,
    Message,
    ActivityLog,
    Announcement,
)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):

    list_display = ['user', 'university', 'major']
    search_fields = ['user__username', 'university', 'major']


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):

    list_display = ['author', 'content', 'created_at']
    search_fields = ['author__username', 'content']
    list_filter = ['created_at']


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):

    list_display = ['author', 'post', 'content', 'created_at']
    search_fields = ['author__username', 'content']


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):

    list_display = [
        'reporter',
        'reason',
        'status',
        'post',
        'comment',
        'created_at'
    ]

    list_filter = ['status', 'reason', 'created_at']

    search_fields = [
        'reporter__username',
        'details'
    ]

    actions = ['mark_reviewed', 'mark_dismissed']

    @admin.action(description='Mark reports as reviewed')
    def mark_reviewed(self, request, queryset):
        queryset.update(status='reviewed')

    @admin.action(description='Dismiss selected reports')
    def mark_dismissed(self, request, queryset):
        queryset.update(status='dismissed')


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):

    list_display = [
        'title',
        'seller',
        'price',
        'category',
        'sold'
    ]

    list_filter = ['category', 'sold']
    search_fields = ['title', 'seller__username']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):

    list_display = ['user', 'action', 'created_at']
    list_filter = ['action', 'created_at']
    readonly_fields = ['user', 'action', 'fingerprint', 'created_at']

    def has_add_permission(self, request):
        return False

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):

    list_display = [
        'title',
        'author',
        'created_at',
        'published'
    ]

    list_filter = ['published', 'created_at']
    search_fields = ['title', 'content']
    readonly_fields = ['author', 'created_at']

    def save_model(self, request, obj, form, change):

        if not change:
            obj.author = request.user

        super().save_model(request, obj, form, change)