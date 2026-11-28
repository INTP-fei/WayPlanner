from rest_framework.renderers import JSONRenderer
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied


class EnvelopeRenderer(JSONRenderer):
    def render(self, data, accepted_media_type=None, renderer_context=None):
        status = renderer_context['response'].status_code if renderer_context else 200
        if status in [204, 304]:
            return b''
        if status >= 400:
            def message(value):
                if isinstance(value, dict):
                    key = next(iter(value), '')
                    return ('' if key in ['detail', 'non_field_errors'] else key + ': ') + message(value.get(key, '请求失败'))
                if isinstance(value, list):
                    return message(value[0]) if value else '请求失败'
                return str(value)
            result = {'code': status, 'message': message(data), 'data': None}
        else:
            result = {'code': status, 'message': 'success', 'data': data}
        return super().render(result, accepted_media_type, renderer_context)


def exception_handler(exc, context):
    from rest_framework.views import exception_handler as default_handler
    response = default_handler(exc, context)
    if response is None:
        import logging
        logging.getLogger(__name__).exception('Unhandled API error')
        return Response({'detail': '服务器错误，请稍后重试'}, status=500)
    return response


class Pagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({'count': self.page.paginator.count, 'results': data})

    def get_paginated_response_schema(self, schema):
        return {'type': 'object', 'required': ['count', 'results'], 'properties': {'count': {'type': 'integer', 'example': 100}, 'results': schema}}


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_active and request.user.role == 'admin')


def is_admin(user):
    return user.is_authenticated and user.role == 'admin'


def trip_member(user, trip):
    return user.is_authenticated and (trip.owner_id == user.id or trip.collaborators.filter(pk=user.id).exists())


def require_trip_read(user, trip):
    if not trip.is_public and not trip_member(user, trip):
        raise PermissionDenied('此路书仅对创建者与协作者可见')


def require_trip_write(user, trip):
    if not trip_member(user, trip):
        raise PermissionDenied('只有创建者与协作者可以编辑或讨论')


def require_note_read(user, note):
    if note.visibility == 'private' and note.author_id != user.id:
        raise PermissionDenied('此游记仅作者可见')
