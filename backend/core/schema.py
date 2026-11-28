from drf_spectacular.openapi import AutoSchema

class EnvelopeSchema(AutoSchema):
    def _get_response_for_code(self, serializer, status_code, media_types=None, direction='response'):
        response = super()._get_response_for_code(serializer, status_code, media_types, direction)
        if str(status_code) == '204':
            return response
        for media_type, content in response.get('content', {}).items():
            if 'json' not in media_type:
                continue
            schema = content.get('schema', {})
            content['schema'] = {'type': 'object', 'required': ['code', 'message', 'data'], 'properties': {'code': {'type': 'integer', 'example': int(status_code) if str(status_code).isdigit() else 200}, 'message': {'type': 'string', 'example': 'success'}, 'data': schema}}
        return response
