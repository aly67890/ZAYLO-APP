
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Notification


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_notifications_api(request):
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')

    result = []

    for notification in notifications:
        result.append({
            'id': notification.id,
            'message': notification.message,
            'link': notification.link,
            'is_read': notification.is_read,
            'created_at': notification.created_at.isoformat(),
        })

    return Response(result)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read_api(request, notification_id):
    notification = Notification.objects.filter(
        id=notification_id,
        user=request.user
    ).first()

    if notification is None:
        return Response(
            {'error': 'Notification not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    notification.is_read = True
    notification.save(update_fields=['is_read'])

    return Response({
        'message': 'Notification marked as read.',
        'id': notification.id,
        'is_read': True,
    })
