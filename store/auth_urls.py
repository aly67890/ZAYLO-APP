
from django.urls import path
from .auth_api import (
    register_api,
    login_api,
    logout_api,
    current_user_api,
)

urlpatterns = [
    path('register/', register_api, name='api_register'),
    path('login/', login_api, name='api_login'),
    path('logout/', logout_api, name='api_logout'),
    path('me/', current_user_api, name='api_current_user'),
]
