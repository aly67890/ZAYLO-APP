
from rest_framework import serializers
from .models import Product, Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description']


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'description',
            'price',
            'stock',
            'category',
            'image',
            'available',
        ]

    def get_image(self, obj):
        request = self.context.get('request')

        if obj.image:
            image_url = obj.image.url

            if request:
                return request.build_absolute_uri(image_url)

            return image_url

        return None
