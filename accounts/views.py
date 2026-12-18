from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response


def user_data(user):
    return {
        "id": user.id,
        "name": user.get_full_name() or user.username,
        "role": user.role,
    }


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    user = authenticate(
        username=request.data.get("username"),
        password=request.data.get("password"),
    )
    if user is None:
        return Response(
            {"ok": False, "message": "اسم المستخدم أو كلمة المرور غير صحيحة"},
            status=401,
        )
    Token.objects.filter(user=user).delete()
    token= Token.objects.create(user=user)
    return Response({"ok": True, "token": token.key, "user": user_data(user)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"ok": True})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response({"ok": True, "user": user_data(request.user)})