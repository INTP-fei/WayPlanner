"""Explicit schemas for non-model API requests."""
from rest_framework import serializers
from .serializers import ItemSerializer

class LoginInput(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

class RecoverInput(serializers.Serializer):
    username = serializers.CharField()
    security_answer = serializers.CharField(required=False, write_only=True)
    new_password = serializers.CharField(required=False, write_only=True)

class PasswordInput(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

class RefreshInput(serializers.Serializer):
    refresh = serializers.CharField()

class UploadInput(serializers.Serializer):
    file = serializers.ImageField()

class CsvInput(serializers.Serializer):
    file = serializers.FileField()

class InviteInput(serializers.Serializer):
    username = serializers.CharField()

class ParseInput(serializers.Serializer):
    text = serializers.CharField(min_length=10, max_length=20000)

class ParsedTripInput(serializers.Serializer):
    title = serializers.CharField(max_length=150)
    days = serializers.IntegerField(min_value=1, max_value=30)
    is_public = serializers.BooleanField(default=False)
    items = ItemSerializer(many=True, min_length=1, max_length=200)

class ContentDeleteInput(serializers.Serializer):
    type = serializers.ChoiceField(choices=['note', 'comment'])
    id = serializers.IntegerField(min_value=1)
