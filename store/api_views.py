
from rest_framework.generics import ListAPIView
from .models import Product, Category
from .serializers import ProductSerializer, CategorySerializer


class ProductListAPIView(ListAPIView):
    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(
            available=True
        ).select_related('category').order_by('-created_at')

    def get_serializer_context(self):
        return {'request': self.request}


class CategoryListAPIView(ListAPIView):
    queryset = Category.objects.all().order_by('name')
    serializer_class = CategorySerializer
