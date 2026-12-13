
from django.contrib import admin

from .models import (
    Category,
    Product,
    Order,
    OrderItem,
    Review,
    Wishlist,
    Notification,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'price',
        'category',
        'stock',
        'available',
    )

    list_filter = ('category', 'available')
    search_fields = ('name',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'status',
        'total_amount',
        'created_at',
    )

    list_filter = ('status', 'created_at')

    search_fields = (
        'full_name',
        'phone',
        'user__username',
    )

    def save_model(self, request, obj, form, change):
        old_status = None

        if change:
            old_order = Order.objects.get(pk=obj.pk)
            old_status = old_order.status

        super().save_model(request, obj, form, change)

        if change and old_status != obj.status:
            Notification.objects.create(
                user=obj.user,
                message=f'Your order #{obj.id} is now {obj.status}.',
            )


admin.site.register(OrderItem)
admin.site.register(Review)
admin.site.register(Wishlist)
admin.site.register(Notification)
