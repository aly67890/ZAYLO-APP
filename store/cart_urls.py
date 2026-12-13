
from django.urls import path

from .cart_api import (
    cart_api,
    add_to_cart_api,
    cart_item_api,
)
from .checkout_api import checkout_api

urlpatterns = [
    path('', cart_api, name='api_cart'),
    path('add/', add_to_cart_api, name='api_cart_add'),
    path('<int:item_id>/', cart_item_api, name='api_cart_item'),
    path('checkout/', checkout_api, name='api_checkout'),
]
