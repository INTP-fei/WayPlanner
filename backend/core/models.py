from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    role = models.CharField(max_length=10, choices=[('admin', '管理员'), ('user', '用户')], default='user')
    security_question = models.CharField(max_length=200, blank=True)
    security_answer = models.CharField(max_length=256, blank=True)


class ScenicSpot(models.Model):
    name = models.CharField(max_length=150)
    province = models.CharField(max_length=30)
    city = models.CharField(max_length=40)
    level = models.CharField(max_length=10, choices=[('5A', '5A'), ('4A', '4A'), ('其他', '其他')], default='其他')
    tags = models.CharField(max_length=200, blank=True)
    rating = models.FloatField(default=0, validators=[MinValueValidator(0), MaxValueValidator(5)])
    reference_price = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    description = models.TextField(blank=True)
    cover_image = models.CharField(max_length=500, blank=True)
    favorited_by = models.ManyToManyField(User, blank=True, related_name='favorite_spots')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['name', 'city'], name='unique_spot_city'), models.CheckConstraint(condition=models.Q(reference_price__gte=0), name='spot_price_positive')]
        ordering = ['-rating', 'id']


class TripPlan(models.Model):
    title = models.CharField(max_length=150)
    days = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(30)])
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_trips')
    collaborators = models.ManyToManyField(User, blank=True, related_name='collaborating_trips')
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-id']
        constraints = [models.CheckConstraint(condition=models.Q(days__gte=1, days__lte=30), name='trip_days_range')]


class TripItem(models.Model):
    CATEGORIES = [('ticket', '门票'), ('transport', '交通'), ('hotel', '住宿'), ('food', '餐饮'), ('other', '其他')]
    trip = models.ForeignKey(TripPlan, on_delete=models.CASCADE, related_name='items')
    day_number = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    sort_order = models.PositiveIntegerField(default=0)
    spot = models.ForeignKey(ScenicSpot, null=True, blank=True, on_delete=models.SET_NULL)
    custom_title = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=15, choices=CATEGORIES, default='other')
    estimated_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['day_number', 'sort_order', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(estimated_cost__gte=0), name='item_cost_positive'), models.CheckConstraint(condition=models.Q(day_number__gte=1), name='item_day_positive')]


class TravelNote(models.Model):
    title = models.CharField(max_length=150)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notes')
    spot = models.ForeignKey(ScenicSpot, null=True, blank=True, on_delete=models.SET_NULL)
    trip = models.ForeignKey(TripPlan, null=True, blank=True, on_delete=models.SET_NULL)
    cover_image = models.CharField(max_length=500, blank=True)
    content = models.TextField()
    visibility = models.CharField(max_length=10, choices=[('public', '公开'), ('private', '私密')], default='public')
    liked_by = models.ManyToManyField(User, blank=True, related_name='liked_notes')
    favorited_by = models.ManyToManyField(User, blank=True, related_name='favorite_notes')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']


class Comment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    note = models.ForeignKey(TravelNote, null=True, blank=True, on_delete=models.CASCADE, related_name='comments')
    spot = models.ForeignKey(ScenicSpot, null=True, blank=True, on_delete=models.CASCADE, related_name='comments')
    trip = models.ForeignKey(TripPlan, null=True, blank=True, on_delete=models.CASCADE, related_name='comments')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies')
    reply_to = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='received_replies')
    content = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [models.CheckConstraint(condition=(models.Q(note__isnull=False, spot__isnull=True, trip__isnull=True) | models.Q(note__isnull=True, spot__isnull=False, trip__isnull=True) | models.Q(note__isnull=True, spot__isnull=True, trip__isnull=False)), name='comment_one_target')]


class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    type = models.CharField(max_length=10, choices=[('comment', '评论'), ('like', '点赞'), ('invite', '邀请'), ('system', '系统')])
    message = models.CharField(max_length=300)
    target_path = models.CharField(max_length=200)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
