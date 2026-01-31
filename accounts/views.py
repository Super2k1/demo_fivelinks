from django.contrib.auth import authenticate
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample
from .serializers import UserAuthenticationSerializer


class LoginView(APIView):
    """
    API endpoint for user authentication.
    
    POST /api/auth/login/
        Authenticates a user and returns JWT tokens.
        
        Request body:
            {
                "email": "user@example.com",
                "password": "password123"
            }
        
        Response (200):
            {
                "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                "role": "client"
            }
        
        Response (401):
            {
                "detail": "Invalid credentials"
            }
    """
    permission_classes = []

    @extend_schema(
        request=UserAuthenticationSerializer,
        responses={
            200: OpenApiResponse(
                description='Successfully authenticated',
                examples=[
                    OpenApiExample(
                        'Success Response',
                        value={
                            "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                            "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                            "role": "client"
                        }
                    )
                ]
            ),
            401: OpenApiResponse(
                description='Invalid credentials',
                examples=[
                    OpenApiExample(
                        'Invalid Credentials',
                        value={"detail": "Invalid credentials"}
                    )
                ]
            )
        },
        tags=['Authentication'],
        summary='User Login',
        description='Authenticate a user with email and password to receive JWT tokens',
    )
    def post(self, request):
        serializer = UserAuthenticationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password']
        )

        if not user:
            return Response(
                {"detail": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        refresh = RefreshToken.for_user(user)

        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "role": user.role,
        })
