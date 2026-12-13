
from django.shortcuts import get_object_or_404
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CartItem, Product


def cart_data(request):
    items = CartItem.objects.filter(
        user=request.user
    ).select_related('product', 'product__category')

    result = []
    grand_total = 0

    for item in items:
        product = item.product
        item_total = item.get_total()
        grand_total += item_total

        image_url = None
        if product.image:
            image_url = request.build_absolute_uri(product.image.url)

        result.append({
            'id': item.id,
            'product_id': product.id,
            'name': product.name,
            'price': str(product.price),
            'quantity': item.quantity,
            'stock': product.stock,
            'image': image_url,
            'category': product.category.name,
            'item_total': str(item_total),
        })

    return {
        'items': result,
        'grand_total': str(grand_total),
        'total_items': sum(item['quantity'] for item in result),
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cart_api(request):
    return Response(cart_data(request))


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_cart_api(request):
    product_id = request.data.get('product_id')
    quantity = request.data.get('quantity', 1)

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return Response(
            {'error': 'Invalid quantity.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if quantity < 1:
        return Response(
            {'error': 'Quantity must be at least 1.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    product = get_object_or_404(
        Product,
        id=product_id,
        available=True
    )

    if product.stock < 1:
        return Response(
            {'error': 'This product is out of stock.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        item, created = CartItem.objects.get_or_create(
            user=request.user,
            product=product,
            defaults={'quantity': quantity}
        )

        if not created:
            item.quantity += quantity

        if item.quantity > product.stock:
            return Response(
                {'error': 'Requested quantity exceeds available stock.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        item.save()

    return Response(
        {
            'message': 'Product added to cart.',
            'cart': cart_data(request),
        },
        status=status.HTTP_200_OK
    )


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def cart_item_api(request, item_id):
    item = get_object_or_404(
        CartItem,
        id=item_id,
        user=request.user
    )

    if request.method == 'DELETE':
        item.delete()
        return Response({
            'message': 'Product removed from cart.',
            'cart': cart_data(request),
        })

    try:
        quantity = int(request.data.get('quantity'))
    except (TypeError, ValueError):
        return Response(
            {'error': 'Invalid quantity.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if quantity < 1:
        return Response(
            {'error': 'Quantity must be at least 1.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if quantity > item.product.stock:
        return Response(
            {'error': 'Requested quantity exceeds available stock.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    item.quantity = quantity
    item.save()

    return Response({
        'message': 'Cart updated.',
        'cart': cart_data(request),
    })
