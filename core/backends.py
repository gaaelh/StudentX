from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailOrUsernameBackend(ModelBackend):

    def authenticate(self, request, username=None,
                     password=None, **kwargs):

        if not username or not password:
            return None

        username = username.strip()

        if '@' in username:
            users = User.objects.filter(email__iexact=username)
        else:
            users = User.objects.filter(username=username)

        if users.count() != 1:
            return None

        user = users.first()

        if not user.check_password(password):
            return None

        if not self.user_can_authenticate(user):
            return None

        if user.is_staff and not user.email.lower().endswith('@studentx.com'):
            return None

        return user
    
    def user_can_authenticate(self, user):

        if not super().user_can_authenticate(user):
            return False

        if user.is_staff:
            return user.email.lower().endswith('@studentx.com')

        return True