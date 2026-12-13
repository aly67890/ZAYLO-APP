
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from store import views


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),

    path(
    'product/<int:product_id>/',
    views.product_detail,
    name='product_detail'
),

path('cart/', views.cart_detail, name='cart_detail'),

path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),

path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),

path(
    'cart/update/<int:product_id>/',
    views.cart_update,
    name='cart_update'
),

path('register/', views.register, name='register'),

path('login/', views.user_login, name='login'),

path('logout/', views.user_logout, name='logout'),

path('profile/', views.profile, name='profile'),

path(
    'checkout/',
    views.checkout,
    name='checkout'
),

path(
    'order-success/<int:order_id>/',
    views.order_success,
    name='order_success'
),

path(
    'my-orders/',
    views.my_orders,
    name='my_orders'
),

path('order/<int:order_id>/', views.order_detail, name='order_detail'),


path('wishlist/', views.my_wishlist, name='my_wishlist'),

path(
    'wishlist/add/<int:product_id>/',
    views.add_to_wishlist,
    name='add_to_wishlist'
),

path(
    'wishlist/remove/<int:product_id>/',
    views.remove_from_wishlist,
    name='remove_from_wishlist'
),


path(
    'notifications/',
    views.my_notifications,
    name='my_notifications'
),

path(
    'notifications/read/<int:notification_id>/',
    views.mark_notification_read,
    name='mark_notification_read'
),

path(
    'order/update-status/<int:order_id>/',
    views.update_order_status,
    name='update_order_status'
),

path(
    'admin-orders/',
    views.admin_orders,
    name='admin_orders'
),

path(
    'order/cancel/<int:order_id>/',
    views.cancel_order,
    name='cancel_order'
),

path('api/', include('store.api_urls')),
path('api/auth/', include('store.auth_urls')),
path('api/cart/', include('store.cart_urls')),

]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
