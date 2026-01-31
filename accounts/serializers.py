from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model.
    
    Fields:
        - id: User ID (read-only)
        - username: Username for login
        - email: User email address
        - password: User password (write-only)
        - is_verified: Email verification status (read-only)
        - date_of_birth: User's date of birth
        - role: User role (read-only, cannot be changed via API)
        - date_joined: Account creation date (read-only)
        - last_login: Last login timestamp (read-only)
    
    Notes:
        - Password is write-only and not returned in responses
        - Role is read-only to prevent privilege escalation
        - Password is optional for updates but required for creation
    """
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'password',
            'is_verified',
            'date_of_birth',
            'role',
            'date_joined',
            'last_login',
        ]
        read_only_fields = [
            'id',
            'is_verified',
            'date_joined',
            'last_login',
            'role',  # ⛔ prevent role escalation
        ]

    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data['email'] = validated_data['email'].lower()

        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()
        return instance


class UserAuthenticationSerializer(serializers.Serializer):
    """
    Serializer for user authentication (login).
    
    Fields:
        - email: User email address (required)
        - password: User password (required)
    
    This serializer validates login credentials and is used by the LoginView.
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.lower()
    

class UserRoleUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating user roles (admin only).
    
    Fields:
        - role: User role (admin, reviewer, client)
    """
    class Meta:
        model = User
        fields = ['role']
