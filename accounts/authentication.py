from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class BearerAuthentication(TokenAuthentication):
    keyword = "Bearer"

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        lifetime = timedelta(hours=getattr(settings, "TOKEN_LIFETIME_HOURS", 24))
        if timezone.now() - token.created > lifetime:
            token.delete()
            raise AuthenticationFailed("انتهت صلاحية الجلسة، سجّل الدخول من جديد")
        return user, token