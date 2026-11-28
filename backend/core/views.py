import io
import uuid
from pathlib import Path
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q, Count, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.encoding import escape_uri_path
from PIL import Image, UnidentifiedImageError
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from rest_framework import viewsets, serializers
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiTypes, OpenApiParameter
from django_filters import rest_framework as filters
from .models import User, ScenicSpot, TripPlan, TripItem, TravelNote, Comment, Notification
from .serializers import UserSerializer, RegisterSerializer, SpotSerializer, TripSerializer, ItemSerializer, NoteSerializer, CommentSerializer, NotificationSerializer, check_password as validate_new_password, normalize_answer
from .api import IsAdminRole, is_admin, trip_member, require_trip_read, require_trip_write, require_note_read
from .services import notify, import_csv
from .parser import parse_guide
from .protocol import LoginInput, RecoverInput, PasswordInput, RefreshInput, UploadInput, CsvInput, InviteInput, ParseInput, ParsedTripInput, ContentDeleteInput


def data_serializer(cls, obj, request, **kwargs):
    return cls(obj, context={'request': request}, **kwargs).data


class EnvelopeModelViewSet(viewsets.ModelViewSet):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def destroy(self, request, *args, **kwargs):
        self.perform_destroy(self.get_object())
        return Response({'deleted': True})


class AuthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request, operation):
        if operation == 'register':
            serializer = RegisterSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({'message': '注册成功，请登录'}, status=201)
        if operation == 'login':
            candidate = User.objects.filter(username=request.data.get('username')).first()
            if candidate and candidate.check_password(request.data.get('password', '')) and not candidate.is_active:
                raise PermissionDenied('该账号已被管理员禁用')
            user = authenticate(username=request.data.get('username'), password=request.data.get('password'))
            if not user:
                raise ValidationError('用户名、密码错误或账号已禁用')
            refresh = RefreshToken.for_user(user)
            return Response({'access': str(refresh.access_token), 'refresh': str(refresh), 'user': data_serializer(UserSerializer, user, request)})
        raise ValidationError('未知操作')


class LoginView(AuthView):
    @extend_schema(request=LoginInput, responses=OpenApiTypes.OBJECT, description='返回 access、refresh 和用户；JSON 数据位于统一封装的 data 字段。')
    def post(self, request):
        return super().post(request, 'login')


class RegisterView(AuthView):
    @extend_schema(request=RegisterSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request):
        return super().post(request, 'register')


@extend_schema_view(post=extend_schema(request=RecoverInput, responses=OpenApiTypes.OBJECT))
class RecoverView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'recover'

    def post(self, request):
        user = User.objects.filter(username=request.data.get('username')).first()
        if not user:
            raise ValidationError('用户名不存在')
        if not user.is_active:
            raise PermissionDenied('账号已禁用，请联系管理员')
        if not user.security_answer:
            raise ValidationError('请联系管理员重置')
        if 'new_password' not in request.data:
            return Response({'security_question': user.security_question})
        if not check_password(normalize_answer(str(request.data.get('security_answer', ''))), user.security_answer):
            raise ValidationError('密保答案错误')
        password = serializers.CharField().run_validation(request.data.get('new_password'))
        validate_new_password(password, user)
        if user.check_password(password):
            raise ValidationError('新密码不能与原密码相同')
        user.set_password(password)
        user.save(update_fields=['password'])
        return Response({'message': '密码已重置，请重新登录'})


@extend_schema_view(get=extend_schema(responses=UserSerializer), patch=extend_schema(request=UserSerializer, responses=UserSerializer))
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(data_serializer(UserSerializer, request.user, request))

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


@extend_schema_view(post=extend_schema(request=PasswordInput, responses=OpenApiTypes.OBJECT))
class PasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not request.user.check_password(request.data.get('old_password', '')):
            raise ValidationError('原密码错误')
        password = serializers.CharField().run_validation(request.data.get('new_password'))
        validate_new_password(password, request.user)
        if request.user.check_password(password):
            raise ValidationError('新密码不能与原密码相同')
        request.user.set_password(password)
        request.user.save(update_fields=['password'])
        return Response({'message': '密码已修改，请重新登录'})


@extend_schema_view(post=extend_schema(request=RefreshInput, responses=OpenApiTypes.OBJECT))
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data.get('refresh', ''))
            if str(token['user_id']) != str(request.user.id):
                raise PermissionDenied('不能注销其他用户的凭证')
            token.blacklist()
        except PermissionDenied:
            raise
        except Exception:
            raise ValidationError('无效或已退出的刷新凭证')
        return Response({'message': '已退出'})


class SpotFilter(filters.FilterSet):
    price_min = filters.NumberFilter(field_name='reference_price', lookup_expr='gte')
    price_max = filters.NumberFilter(field_name='reference_price', lookup_expr='lte')
    tags = filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = ScenicSpot
        fields = ['province', 'level', 'tags']


class SpotViewSet(EnvelopeModelViewSet):
    queryset = ScenicSpot.objects.all()
    serializer_class = SpotSerializer
    filterset_class = SpotFilter
    search_fields = ['name', 'city', 'province']
    ordering_fields = ['rating', 'reference_price', 'id']

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'import_data']:
            return [IsAdminRole()]
        if self.action == 'favorite':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        query = super().get_queryset()
        if self.request.query_params.get('favorites') == '1':
            return query.filter(favorited_by=self.request.user) if self.request.user.is_authenticated else query.none()
        return query

    @action(detail=True, methods=['post'])
    def favorite(self, request, pk=None):
        with transaction.atomic():
            spot = ScenicSpot.objects.select_for_update().get(pk=self.get_object().pk)
            active = not spot.favorited_by.filter(pk=request.user.id).exists()
            (spot.favorited_by.add if active else spot.favorited_by.remove)(request.user)
        return Response(data_serializer(SpotSerializer, spot, request))

    @extend_schema(request={'multipart/form-data': CsvInput}, responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=['post'], url_path='import')
    def import_data(self, request):
        file = request.FILES.get('file')
        if not file or file.size > 5 * 1024 * 1024:
            raise ValidationError('请选择不超过 5MB 的 CSV 文件')
        try:
            return Response(import_csv(file.read()))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValidationError(str(exc))


class TripViewSet(EnvelopeModelViewSet):
    queryset = TripPlan.objects.select_related('owner').prefetch_related('items', 'collaborators').all()
    serializer_class = TripSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['title']

    def get_queryset(self):
        query = super().get_queryset()
        if self.action == 'list':
            if self.request.query_params.get('scope') == 'public':
                return query.filter(is_public=True)
            return query.filter(Q(owner=self.request.user) | Q(collaborators=self.request.user)).distinct()
        return query

    def get_object(self):
        obj = super().get_object()
        if self.action == 'destroy' and is_admin(self.request.user):
            return obj
        require_trip_read(self.request.user, obj)
        return obj

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            trip = TripPlan.objects.select_for_update().get(pk=self.get_object().pk)
            require_trip_write(request.user, trip)
            serializer = self.get_serializer(trip, data=request.data, partial=kwargs.get('partial', False))
            serializer.is_valid(raise_exception=True)
            serializer.save()
        return Response(serializer.data)

    def perform_destroy(self, obj):
        if obj.owner_id != self.request.user.id and not is_admin(self.request.user):
            raise PermissionDenied('只有创建者或管理员可以删除路书')
        obj.delete()

    @extend_schema(request=None, responses=TripSerializer, description='增加一天；DELETE 仅移除最后一个空白日。天数表示当前安排，可随规划扩展。')
    @action(detail=True, methods=['post', 'delete'], url_path='days')
    def plan_days(self, request, pk=None):
        with transaction.atomic():
            trip = TripPlan.objects.select_for_update().get(pk=self.get_object().pk)
            require_trip_write(request.user, trip)
            if request.method == 'POST':
                if trip.days >= 30:
                    raise ValidationError('一份路书最多安排 30 天，较长旅行可分成多份路书')
                trip.days += 1
            else:
                if trip.days <= 1:
                    raise ValidationError('请至少保留第 1 天，方便继续规划')
                if trip.items.filter(day_number=trip.days).exists():
                    raise ValidationError('最后一天还有行程，请先移动或删除这些事项')
                trip.days -= 1
            trip.save(update_fields=['days', 'updated_at'])
        return Response(self.get_serializer(trip).data)

    @extend_schema(request=InviteInput, responses=TripSerializer)
    @action(detail=True, methods=['post'])
    def invite(self, request, pk=None):
        with transaction.atomic():
            trip = TripPlan.objects.select_for_update().get(pk=self.get_object().pk)
            require_trip_write(request.user, trip)
            user = User.objects.filter(username=request.data.get('username'), is_active=True).first()
            if not user:
                raise ValidationError('用户不存在或已禁用')
            if user.id == request.user.id or user.id == trip.owner_id or trip.collaborators.filter(pk=user.id).exists():
                raise ValidationError('不能邀请自己或已加入的成员')
            trip.collaborators.add(user)
            trip.save(update_fields=['updated_at'])
            notify(user, request.user, 'invite', f'{request.user.username} 邀请你参与《{trip.title}》', f'/trips/{trip.id}')
        return Response(self.get_serializer(trip).data)

    @extend_schema(request=ItemSerializer, responses={201: ItemSerializer})
    @action(detail=True, methods=['post'])
    def items(self, request, pk=None):
        with transaction.atomic():
            trip = TripPlan.objects.select_for_update().get(pk=self.get_object().pk)
            require_trip_write(request.user, trip)
            serializer = ItemSerializer(data=request.data, context={'request': request, 'trip': trip})
            serializer.is_valid(raise_exception=True)
            serializer.save(trip=trip)
            trip.save(update_fields=['updated_at'])
        return Response(serializer.data, status=201)

    @extend_schema(request=ParseInput, responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=['post'])
    def parse(self, request):
        text = serializers.CharField(min_length=10, max_length=20000).run_validation(request.data.get('text'))
        return Response(parse_guide(text))

    @extend_schema(request=ParsedTripInput, responses={201: TripSerializer})
    @action(detail=False, methods=['post'], url_path='create-parsed')
    def create_parsed(self, request):
        rows = request.data.get('items')
        if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
            raise ValidationError('请提供 1～200 条行程明细')
        with transaction.atomic():
            serializer = TripSerializer(data=request.data, context={'request': request})
            serializer.is_valid(raise_exception=True)
            trip = serializer.save(owner=request.user)
            for row in rows:
                item = ItemSerializer(data=row, context={'request': request, 'trip': trip})
                item.is_valid(raise_exception=True)
                item.save(trip=trip)
        return Response(self.get_serializer(trip).data, status=201)

    @extend_schema(responses={(200, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'): OpenApiTypes.BINARY})
    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        trip = self.get_object()
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = '行程预算'
        def safe(value):
            return "'" + value if isinstance(value, str) and value[:1] in ['=', '+', '-', '@', '\t', '\r'] else value
        sheet.append([safe(trip.title)])
        sheet.append(['天数', '事项', '分类', '团队金额（元）', '备注'])
        for item in trip.items.all():
            sheet.append([item.day_number, safe(item.custom_title or (item.spot.name if item.spot else '事项')), item.get_category_display(), item.estimated_cost, safe(item.note)])
        budget = self.get_serializer(trip).data['budget']
        from decimal import Decimal
        sheet.append(['总预算', '', '', Decimal(budget['total_cost'])])
        sheet.append(['参与人数', budget['participant_count']])
        sheet.append(['人均 AA', '', '', Decimal(budget['per_person_cost'])])
        for cell in sheet[2]:
            cell.font = Font(bold=True, color='29445A')
            cell.fill = PatternFill('solid', fgColor='A9D8F3')
        for column, width in [('A', 15), ('B', 40), ('C', 18), ('D', 22), ('E', 70)]:
            sheet.column_dimensions[column].width = width
        sheet.freeze_panes = 'A3'
        output = io.BytesIO()
        workbook.save(output)
        response = HttpResponse(output.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = "attachment; filename*=UTF-8''" + escape_uri_path(trip.title + '.xlsx')
        return response


class ItemViewSet(viewsets.GenericViewSet):
    queryset = TripItem.objects.select_related('trip').all()
    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated]

    def partial_update(self, request, pk=None):
        with transaction.atomic():
            item = self.get_object()
            trip = TripPlan.objects.select_for_update().get(pk=item.trip_id)
            require_trip_write(request.user, trip)
            serializer = self.get_serializer(item, data=request.data, partial=True, context={'request': request, 'trip': trip})
            serializer.is_valid(raise_exception=True)
            serializer.save()
            trip.save(update_fields=['updated_at'])
        return Response(serializer.data)

    def destroy(self, request, pk=None):
        with transaction.atomic():
            item = self.get_object()
            trip = TripPlan.objects.select_for_update().get(pk=item.trip_id)
            require_trip_write(request.user, trip)
            item.delete()
            trip.save(update_fields=['updated_at'])
        return Response({'deleted': True})


class NoteViewSet(EnvelopeModelViewSet):
    queryset = TravelNote.objects.select_related('author').all()
    serializer_class = NoteSerializer
    search_fields = ['title', 'content', 'author__username']

    def get_queryset(self):
        query = super().get_queryset()
        user = self.request.user
        if self.action == 'list':
            if self.request.query_params.get('mine') == '1':
                return query.filter(author=user) if user.is_authenticated else query.none()
            query = query.filter(Q(visibility='public') | Q(author=user)) if user.is_authenticated else query.filter(visibility='public')
            if self.request.query_params.get('favorites') == '1':
                query = query.filter(favorited_by=user) if user.is_authenticated else query.none()
        return query

    def get_object(self):
        obj = super().get_object()
        if self.action in ['update', 'partial_update', 'destroy'] and is_admin(self.request.user):
            return obj
        require_note_read(self.request.user, obj)
        return obj

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.author_id != self.request.user.id and not is_admin(self.request.user):
            raise PermissionDenied('仅作者或管理员可以编辑')
        serializer.save()

    def perform_destroy(self, obj):
        if obj.author_id != self.request.user.id and not is_admin(self.request.user):
            raise PermissionDenied('仅作者或管理员可以删除')
        obj.delete()

    def toggle(self, request, relation):
        with transaction.atomic():
            note = TravelNote.objects.select_for_update().get(pk=self.get_object().pk)
            require_note_read(request.user, note)
            manager = getattr(note, relation)
            active = not manager.filter(pk=request.user.id).exists()
            (manager.add if active else manager.remove)(request.user)
            if active and relation == 'liked_by':
                notify(note.author, request.user, 'like', f'{request.user.username} 点赞了《{note.title}》', f'/notes/{note.id}')
        return Response(data_serializer(NoteSerializer, note, request))

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def like(self, request, pk=None):
        return self.toggle(request, 'liked_by')

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def favorite(self, request, pk=None):
        return self.toggle(request, 'favorited_by')


class CommentViewSet(viewsets.GenericViewSet):
    queryset = Comment.objects.select_related('author', 'note', 'trip', 'parent').all()
    serializer_class = CommentSerializer

    def target(self, data, write=False):
        fields = [x for x in ['note', 'spot', 'trip'] if data.get(x)]
        if len(fields) != 1:
            raise ValidationError('必须且只能指定一个评论目标')
        field = fields[0]
        value = data[field]
        if not str(value).isdigit():
            raise ValidationError('无效的评论目标')
        obj = get_object_or_404({'note': TravelNote, 'spot': ScenicSpot, 'trip': TripPlan}[field], pk=value)
        if field == 'note':
            require_note_read(self.request.user, obj)
        if field == 'trip':
            (require_trip_write if write else require_trip_read)(self.request.user, obj)
        return field, obj

    @extend_schema(parameters=[OpenApiParameter(name, OpenApiTypes.INT, description='note/spot/trip 必须且只能选一个') for name in ['note', 'spot', 'trip']])
    def list(self, request):
        field, target = self.target(request.query_params)
        query = self.get_queryset().filter(**{field: target}, parent__isnull=True).prefetch_related('replies__author')
        if field == 'trip':
            query = query.order_by('-created_at', '-id')
        page = self.paginate_queryset(query)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    def create(self, request):
        if not request.user.is_authenticated:
            raise PermissionDenied('请先登录')
        field, target = self.target(request.data, write=True)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            comment = serializer.save(author=request.user)
            recipients = []
            if field == 'trip':
                recipients = [target.owner, *target.collaborators.all()]
            elif field == 'note':
                recipients = [target.author]
            if comment.parent:
                recipients.append(comment.reply_to or comment.parent.author)
            for recipient in {u.id: u for u in recipients}.values():
                notify(recipient, request.user, 'comment', f'{request.user.username}：{comment.content[:150]}', f'/{ {"note": "notes", "spot": "spots", "trip": "trips"}[field]}/{target.id}')
        return Response(serializer.data, status=201)

    def destroy(self, request, pk=None):
        comment = self.get_object()
        allowed = comment.author_id == request.user.id or is_admin(request.user) or (comment.note_id and comment.note.author_id == request.user.id) or (comment.trip_id and comment.trip.owner_id == request.user.id)
        if not allowed:
            raise PermissionDenied('无权删除此评论')
        comment.delete()
        return Response({'deleted': True})


class NotificationViewSet(viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Notification.objects.none()
        return Notification.objects.filter(recipient=self.request.user)

    def list(self, request):
        page = self.paginate_queryset(self.get_queryset())
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        return Response({'count': self.get_queryset().filter(is_read=False).count()})

    @action(detail=True, methods=['post'])
    def read(self, request, pk=None):
        obj = self.get_object()
        obj.is_read = True
        obj.save(update_fields=['is_read'])
        return Response(self.get_serializer(obj).data)

    @action(detail=False, methods=['post'], url_path='read-all')
    def read_all(self, request):
        return Response({'updated': self.get_queryset().filter(is_read=False).update(is_read=True)})


@extend_schema_view(post=extend_schema(request={'multipart/form-data': UploadInput}, responses={201: OpenApiTypes.OBJECT}))
class UploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get('file')
        extension = Path(file.name).suffix.lower() if file else ''
        if not file or extension not in ['.jpg', '.jpeg', '.png', '.webp'] or file.size > 5 * 1024 * 1024:
            raise ValidationError('仅支持不超过 5MB 的 JPG/PNG/WebP 图片')
        try:
            image = Image.open(file)
            if image.format not in ['JPEG', 'PNG', 'WEBP'] or image.width * image.height > 25_000_000:
                raise ValueError('图片格式或分辨率不支持')
            image.verify()
            file.seek(0)
            image = Image.open(file).convert('RGB')
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=90)
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            raise ValidationError('无效图片内容')
        name = default_storage.save('notes/' + uuid.uuid4().hex + '.jpg', ContentFile(output.getvalue()))
        return Response({'url': request.build_absolute_uri(default_storage.url(name)), 'path': name}, status=201)


@extend_schema_view(get=extend_schema(responses=OpenApiTypes.OBJECT))
class StatsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        spots = ScenicSpot.objects.all()
        result = {'provinces': list(spots.values('province').annotate(value=Count('id')).order_by('-value')[:10]), 'levels': list(spots.values('level').annotate(value=Count('id'))), 'prices': [{'name': '免费', 'value': spots.filter(reference_price=0).count()}, {'name': '1～100元', 'value': spots.filter(reference_price__gt=0, reference_price__lte=100).count()}, {'name': '100元以上', 'value': spots.filter(reference_price__gt=100).count()}], 'total_spots': spots.count()}
        if request.user.is_authenticated:
            trips = TripPlan.objects.filter(Q(owner=request.user) | Q(collaborators=request.user)).distinct()
            result['personal'] = {'favorite_provinces': list(request.user.favorite_spots.values('province').annotate(value=Count('id'))), 'trips': [{'title': trip.title, 'budget': data_serializer(TripSerializer, trip, request)['budget']} for trip in trips], 'trip_count': trips.count()}
        return Response(result)


class AdminUserSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        read_only_fields = ['id', 'username', 'email', 'avatar', 'security_question']


class AdminUserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all().order_by('id')
    serializer_class = AdminUserSerializer
    permission_classes = [IsAdminRole]
    search_fields = ['username', 'email']

    def partial_update(self, request, pk=None):
        user = self.get_object()
        serializer = self.get_serializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if user.id == request.user.id and (data.get('role', user.role) != 'admin' or not data.get('is_active', True)):
            raise ValidationError('不能禁用或降级当前管理员自己')
        serializer.save()
        return Response(serializer.data)


@extend_schema_view(get=extend_schema(responses=OpenApiTypes.OBJECT), delete=extend_schema(request=ContentDeleteInput, responses=OpenApiTypes.OBJECT))
class AdminContentView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        # Do not expose private note bodies to management lists.
        return Response({'notes': list(TravelNote.objects.values('id', 'title', 'author__username', 'visibility')[:100]), 'comments': list(Comment.objects.values('id', 'content', 'author__username')[:100])})

    def delete(self, request):
        model = {'note': TravelNote, 'comment': Comment}.get(request.data.get('type'))
        if not model or not str(request.data.get('id', '')).isdigit():
            raise ValidationError('内容类型或 ID 无效')
        get_object_or_404(model, pk=request.data['id']).delete()
        return Response({'deleted': True})
