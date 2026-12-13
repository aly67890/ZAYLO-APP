
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Order, OrderItem, Notification


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_orders_api(request):
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')

    result = []

    for order in orders:
        order_items = OrderItem.objects.filter(
            order=order
        ).select_related('product')

        items = []

        for item in order_items:
            image_url = None

            if item.product.image:
                image_url = request.build_absolute_uri(
                    item.product.image.url
                )

            items.append({
                'product_name': item.product.name,
                'quantity': item.quantity,
                'price': str(item.price),
                'image': image_url,
            })

        result.append({
            'id': order.id,
            'full_name': order.full_name,
            'phone': order.phone,
            'address': order.address,
            'city': order.city,
            'total_amount': str(order.total_amount),
            'status': order.status,
            'created_at': order.created_at.isoformat(),
            'items': items,
        })

    return Response(result)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_order_api(request, order_id):
    with transaction.atomic():
        order = Order.objects.select_for_update().filter(
            id=order_id,
            user=request.user
        ).first()

        if order is None:
            return Response(
                {'error': 'Order not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if order.status != 'Pending':
            return Response(
                {'error': 'Only pending orders can be cancelled.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        items = OrderItem.objects.filter(
            order=order
        ).select_related('product')

        for item in items:
            product = item.product
            product.stock += item.quantity
            product.save(update_fields=['stock'])

        order.status = 'Cancelled'
        order.save(update_fields=['status'])

        Notification.objects.create(
    user=request.user,
    message=f'Your order #{order.id} has been cancelled.',
)

    return Response({
        'message': 'Order cancelled successfully.',
        'order_id': order.id,
        'status': order.status,
    })
