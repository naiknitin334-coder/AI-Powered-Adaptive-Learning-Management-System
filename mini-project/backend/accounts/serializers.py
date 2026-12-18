from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'first_name', 'last_name', 'full_name', 'role', 'created_at', 'updated_at')
        read_only_fields = ('id', 'email', 'role', 'created_at', 'updated_at')


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, required=False, style={'input_type': 'password'})

    def validate_email(self, value):
        normalized = value.strip().lower()
        if CustomUser.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return normalized

    def validate(self, attrs):
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        if password_confirm is not None and password != password_confirm:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})

        name = (attrs.get('name') or '').strip()
        first_name = (attrs.get('first_name') or '').strip()
        last_name = (attrs.get('last_name') or '').strip()

        if not first_name and name:
            parts = name.split(None, 1)
            first_name = parts[0]
            if not last_name and len(parts) > 1:
                last_name = parts[1]

        if not first_name:
            raise serializers.ValidationError({'first_name': 'Name is required.'})

        attrs['first_name'] = first_name
        attrs['last_name'] = last_name

        temp_user = CustomUser(
            email=attrs.get('email', ''),
            first_name=first_name,
            last_name=last_name,
        )
        validate_password(password, user=temp_user)
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm', None)
        validated_data.pop('name', None)
        return CustomUser.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data.get('last_name', ''),
            role=CustomUser.ROLE_STUDENT,
            is_staff=False,
            is_superuser=False,
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    def validate(self, attrs):
        email = attrs.get('email', '').strip().lower()
        password = attrs.get('password', '')

        user = authenticate(request=self.context.get('request'), username=email, password=password)
        if not user:
            raise serializers.ValidationError({'detail': 'Invalid email or password.'})
        if not user.is_active:
            raise serializers.ValidationError({'detail': 'This account is inactive.'})

        refresh = RefreshToken.for_user(user)
        return {
            'user': user,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }


class ProfileUpdateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(required=False, write_only=True, max_length=150)

    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'name')

    def update(self, instance, validated_data):
        name = validated_data.pop('name', None)
        if name and 'first_name' not in validated_data:
            parts = name.strip().split(None, 1)
            instance.first_name = parts[0] if parts else instance.first_name
            if len(parts) > 1 and 'last_name' not in validated_data:
                instance.last_name = parts[1]
        if 'first_name' in validated_data:
            instance.first_name = validated_data['first_name'].strip()
        if 'last_name' in validated_data:
            instance.last_name = validated_data['last_name'].strip()
        instance.save(update_fields=['first_name', 'last_name', 'updated_at'])
        return instance
