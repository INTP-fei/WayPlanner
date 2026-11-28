from decimal import Decimal, ROUND_HALF_UP
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import User, ScenicSpot, TripPlan, TripItem, TravelNote, Comment, Notification
from .api import trip_member, require_trip_read
from drf_spectacular.utils import extend_schema_field


def check_password(value, user=None):
    try:
        validate_password(value, user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.messages)
    return value


def normalize_answer(value):
    return ''.join(value.split()).casefold()


class UserSerializer(serializers.ModelSerializer):
    def validate_avatar(self, file):
        from pathlib import Path
        from PIL import Image
        if Path(file.name).suffix.lower() not in ['.jpg', '.jpeg', '.png', '.webp'] or file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError('仅支持不超过 5MB 的 JPG/PNG/WebP 图片')
        try:
            image = Image.open(file)
            if image.format not in ['JPEG', 'PNG', 'WEBP'] or image.width * image.height > 25_000_000:
                raise ValueError('invalid image')
            image.verify()
            file.seek(0)
        except Exception:
            raise serializers.ValidationError('无效图片内容')
        return file

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'avatar', 'role', 'is_active', 'security_question']
        read_only_fields = ['id', 'username', 'role', 'is_active', 'security_question']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    security_answer = serializers.CharField(write_only=True, min_length=1)
    security_question = serializers.CharField(min_length=1)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'confirm_password', 'security_question', 'security_answer']

    def validate(self, data):
        if data['password'] != data.pop('confirm_password'):
            raise serializers.ValidationError('两次输入的密码不一致')
        check_password(data['password'], User(username=data['username'], email=data.get('email', '')))
        data['security_answer'] = make_password(normalize_answer(data['security_answer']))
        return data

    def create(self, data):
        return User.objects.create_user(**data)


class SpotSerializer(serializers.ModelSerializer):
    is_favorited = serializers.SerializerMethodField()
    favorites_count = serializers.IntegerField(source='favorited_by.count', read_only=True)

    class Meta:
        model = ScenicSpot
        exclude = ['favorited_by']
        read_only_fields = ['created_at']

    def get_is_favorited(self, obj) -> bool:
        user = self.context['request'].user
        return user.is_authenticated and obj.favorited_by.filter(pk=user.id).exists()


class ItemSerializer(serializers.ModelSerializer):
    spot_name = serializers.CharField(source='spot.name', read_only=True, default='')

    class Meta:
        model = TripItem
        fields = ['id', 'trip', 'day_number', 'sort_order', 'spot', 'spot_name', 'custom_title', 'category', 'estimated_cost', 'note']
        read_only_fields = ['trip']

    def validate(self, data):
        instance = self.instance
        trip = self.context.get('trip') or (instance.trip if instance else None)
        day = data.get('day_number', instance.day_number if instance else 1)
        if trip and day > trip.days:
            raise serializers.ValidationError('行程天数超过路书总天数')
        spot = data.get('spot', instance.spot if instance else None)
        title = data.get('custom_title', instance.custom_title if instance else '')
        if not spot and not title.strip():
            raise serializers.ValidationError('请选择景区或填写事项名称')
        if spot and not title.strip():
            data['custom_title'] = spot.name
        return data


class TripSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    members = serializers.SerializerMethodField()
    items = ItemSerializer(many=True, read_only=True)
    budget = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = TripPlan
        fields = ['id', 'title', 'days', 'owner', 'owner_name', 'is_public', 'created_at', 'updated_at', 'members', 'items', 'budget', 'can_edit']
        read_only_fields = ['owner', 'created_at', 'updated_at']

    @extend_schema_field({'type': 'array', 'items': {'type': 'object', 'properties': {'id': {'type': 'integer'}, 'username': {'type': 'string'}}}})
    def get_members(self, obj):
        return [{'id': u.id, 'username': u.username} for u in [obj.owner, *obj.collaborators.all()]]

    def get_can_edit(self, obj) -> bool:
        return trip_member(self.context['request'].user, obj)

    @extend_schema_field({'type': 'object', 'properties': {'total_cost': {'type': 'string'}, 'per_person_cost': {'type': 'string'}, 'participant_count': {'type': 'integer'}, 'categories': {'type': 'array', 'items': {'type': 'object'}}}})
    def get_budget(self, obj):
        parts = {key: Decimal('0.00') for key, _ in TripItem.CATEGORIES}
        for item in obj.items.all():
            parts[item.category] += item.estimated_cost
        total = sum(parts.values(), Decimal('0.00'))
        people = 1 + obj.collaborators.exclude(pk=obj.owner_id).count()
        return {'total_cost': str(total), 'participant_count': people, 'per_person_cost': str((total / people).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)), 'categories': [{'category': key, 'name': label, 'value': str(parts[key])} for key, label in TripItem.CATEGORIES]}

    def validate(self, data):
        if self.instance and self.instance.items.filter(day_number__gt=data.get('days', self.instance.days)).exists():
            raise serializers.ValidationError('请先调整超出新天数的行程，不能直接缩减天数')
        return data


class NoteSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)
    likes_count = serializers.IntegerField(source='liked_by.count', read_only=True)
    favorites_count = serializers.IntegerField(source='favorited_by.count', read_only=True)
    is_liked = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = TravelNote
        exclude = ['liked_by', 'favorited_by']
        read_only_fields = ['author', 'created_at', 'updated_at']

    def get_is_liked(self, obj) -> bool:
        user = self.context['request'].user
        return user.is_authenticated and obj.liked_by.filter(pk=user.id).exists()

    def get_is_favorited(self, obj) -> bool:
        user = self.context['request'].user
        return user.is_authenticated and obj.favorited_by.filter(pk=user.id).exists()

    def validate_trip(self, trip):
        if trip:
            require_trip_read(self.context['request'].user, trip)
        return trip


class CommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)
    reply_to_name = serializers.CharField(source='reply_to.username', read_only=True, default='')
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'author', 'author_name', 'note', 'spot', 'trip', 'parent', 'reply_to', 'reply_to_name', 'content', 'created_at', 'replies']
        read_only_fields = ['author', 'created_at']

    @extend_schema_field({'type': 'array', 'items': {'type': 'object'}})
    def get_replies(self, obj):
        return CommentSerializer(obj.replies.order_by('created_at', 'id'), many=True, context=self.context).data if obj.parent_id is None else []

    def validate(self, data):
        if sum(data.get(x) is not None for x in ['note', 'spot', 'trip']) != 1:
            raise serializers.ValidationError('评论必须且只能关联一个目标')
        parent = data.get('parent')
        if parent:
            if parent.parent_id:
                raise serializers.ValidationError('回复必须关联顶级评论')
            for field in ['note', 'spot', 'trip']:
                if getattr(parent, field + '_id') != (data[field].id if data.get(field) else None):
                    raise serializers.ValidationError('不能回复其他目标的评论')
            reply_to = data.get('reply_to')
            if reply_to and reply_to.id != parent.author_id and not parent.replies.filter(author=reply_to).exists():
                raise serializers.ValidationError('被回复人不属于该讨论')
        elif data.get('reply_to'):
            raise serializers.ValidationError('回复用户时必须选择主评论')
        return data


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['recipient', 'sender', 'type', 'message', 'target_path', 'created_at']
