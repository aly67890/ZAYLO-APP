
from django.urls import path

from .api_views import ProductListAPIView, CategoryListAPIView
from .orders_api import my_orders_api, cancel_order_api

from .notifications_api import (
    my_notifications_api,
    mark_notification_read_api,
)

urlpatterns = [
    path('products/', ProductListAPIView.as_view(), name='api_products'),
    path('categories/', CategoryListAPIView.as_view(), name='api_categories'),
    path('orders/', my_orders_api, name='api_my_orders'),
    path(
        'orders/<int:order_id>/cancel/',
        cancel_order_api,
        name='api_cancel_order'
    ),

    path('notifications/', my_notifications_api, name='api_notifications'),
path(
    'notifications/<int:notification_id>/read/',
    mark_notification_read_api,
    name='api_mark_notification_read'
),
]
