
from decimal import Decimal, InvalidOperation

from .models import Product


class Cart:
    def __init__(self, request):
        self.session = request.session

        cart = self.session.get('cart')

        if not isinstance(cart, dict):
            cart = {}
            self.session['cart'] = cart
            self.session.modified = True

        self.cart = cart

        # Remove invalid cart entries.
        self._clean_cart()

    def _clean_cart(self):
        cleaned_cart = {}

        for product_id, item in self.cart.items():
            try:
                product_id = str(int(product_id))
                quantity = int(item.get('quantity', 0))

                if quantity > 0:
                    cleaned_cart[product_id] = {
                        'quantity': quantity
                    }

            except (ValueError, TypeError, AttributeError):
                continue

        if cleaned_cart != self.cart:
            self.cart = cleaned_cart
            self.save()

    def add(self, product, quantity=1):
        product_id = str(product.id)

        quantity = int(quantity)

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        if product_id in self.cart:
            self.cart[product_id]['quantity'] += quantity
        else:
            self.cart[product_id] = {
                'quantity': quantity
            }

        self.save()

    def update(self, product, quantity):
        product_id = str(product.id)

        quantity = int(quantity)

        if quantity <= 0:
            self.remove(product)

        elif product_id in self.cart:
            self.cart[product_id]['quantity'] = quantity
            self.save()

    def remove(self, product):
        product_id = str(product.id)

        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def save(self):
        self.session['cart'] = self.cart
        self.session.modified = True

    def __iter__(self):
        product_ids = list(self.cart.keys())

        products = Product.objects.filter(
            id__in=product_ids
        ).select_related('category')

        products_by_id = {
            str(product.id): product
            for product in products
        }

        # Remove products that no longer exist.
        missing_ids = [
            product_id
            for product_id in product_ids
            if product_id not in products_by_id
        ]

        for product_id in missing_ids:
            self.cart.pop(product_id, None)

        if missing_ids:
            self.save()

        for product_id in product_ids:
            product = products_by_id.get(product_id)

            if product is None:
                continue

            item = self.cart[product_id]

            price = Decimal(str(product.price))
            quantity = item['quantity']

            yield {
                'product': product,
                'quantity': quantity,
                'price': price,
                'total_price': price * quantity,
            }

    def get_total_price(self):
        return sum(
            (item['total_price'] for item in self),
            Decimal('0.00')
        )

    def get_total_items(self):
        return sum(
            item['quantity']
            for item in self
        )
