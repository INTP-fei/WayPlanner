from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.views import *

router = DefaultRouter()
router.register('spots', SpotViewSet)
router.register('trips', TripViewSet)
router.register('items', ItemViewSet)
router.register('notes', NoteViewSet)
router.register('comments', CommentViewSet)
router.register('notifications', NotificationViewSet, basename='notifications')
router.register('admin/users', AdminUserViewSet, basename='admin-users')
urlpatterns = [
    path('api/auth/recover/', RecoverView.as_view()),
    path('api/auth/refresh/', TokenRefreshView.as_view()),
    path('api/auth/logout/', LogoutView.as_view()),
    path('api/auth/register/', RegisterView.as_view()),
    path('api/auth/login/', LoginView.as_view()),
    path('api/me/', MeView.as_view()),
    path('api/me/password/', PasswordView.as_view()),
    path('api/upload/image/', UploadView.as_view()),
    path('api/stats/', StatsView.as_view()),
    path('api/admin/content/', AdminContentView.as_view()),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/', include(router.urls)),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
