from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CartItem, Order, OrderItem


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def checkout_api(request):
    full_name = request.data.get('full_name', '').strip()
    phone = request.data.get('phone', '').strip()
    address = request.data.get('address', '').strip()
    city = request.data.get('city', '').strip()

    if not all([full_name, phone, address, city]):
        return Response(
            {'error': 'Please complete all delivery details.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        cart_items = list(
            CartItem.objects.filter(
                user=request.user
            ).select_related('product')
        )

        if not cart_items:
            return Response(
                {'error': 'Your cart is empty.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        total = 0

        for item in cart_items:
            product = item.product

            if not product.available or item.quantity > product.stock:
                return Response(
                    {'error': f'{product.name} is unavailable or has insufficient stock.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            total += product.price * item.quantity

        order = Order.objects.create(
            user=request.user,
            full_name=full_name,
            phone=phone,
            address=address,
            city=city,
            total_amount=total,
            status='Pending',
        )

        for item in cart_items:
            product = item.product

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=item.quantity,
                price=product.price,
            )

            product.stock -= item.quantity
            product.save(update_fields=['stock'])

        CartItem.objects.filter(user=request.user).delete()

    return Response(
        {
            'message': 'Order placed successfully.',
            'order_id': order.id,
            'total_amount': str(order.total_amount),
            'status': order.status,
        },
        status=status.HTTP_201_CREATED
    )