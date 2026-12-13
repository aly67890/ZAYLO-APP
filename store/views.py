
from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .models import (
    Category,
    Notification,
    Order,
    OrderItem,
    Product,
    Review,
    Wishlist,
)


# --------------------------------------------------
# ORDER STATUS RULES
# --------------------------------------------------

ALLOWED_STATUS_TRANSITIONS = {
    'Pending': ['Confirmed', 'Cancelled'],
    'Confirmed': ['Shipped', 'Cancelled'],
    'Shipped': ['Delivered'],
    'Delivered': [],
    'Cancelled': [],
}


def restore_order_stock(order):
    """
    Restore stock for every item in an order.
    Call this only inside an atomic transaction.
    """

    order_items = order.items.select_for_update().order_by('product_id')

    for item in order_items:
        product = Product.objects.select_for_update().get(
            id=item.product_id
        )

        product.stock += item.quantity

        product.save(update_fields=['stock'])


def change_order_status(order, new_status):
    """
    Change an order status safely.
    Stock is restored when an order is cancelled.
    """

    if new_status not in dict(Order.STATUS_CHOICES):
        return False

    if new_status not in ALLOWED_STATUS_TRANSITIONS.get(
        order.status, []
    ):
        return False

    old_status = order.status

    if new_status == 'Cancelled':
        restore_order_stock(order)

    order.status = new_status
    order.save(update_fields=['status'])

    Notification.objects.create(
        user=order.user,
        message=(
            f"Your order #{order.id} status has changed "
            f"from {old_status} to {new_status}."
        )
    )

    return True


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

def home(request):

    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    sort = request.GET.get('sort', '')

    products = Product.objects.filter(
        available=True
    ).select_related('category')

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        )

    if category_id.isdigit():
        products = products.filter(
            category_id=category_id
        )

    if sort == 'price_low':
        products = products.order_by('price')

    elif sort == 'price_high':
        products = products.order_by('-price')

    elif sort == 'name':
        products = products.order_by('name')

    categories = Category.objects.all()

    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'category_id': category_id,
        'sort': sort,
    }

    return render(
        request,
        'store/home.html',
        context
    )


# --------------------------------------------------
# PRODUCT DETAILS AND REVIEWS
# --------------------------------------------------

def product_detail(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if request.method == 'POST':

        if not request.user.is_authenticated:
            messages.error(
                request,
                'Please log in to submit a review.'
            )
            return redirect('login')

        try:
            rating = int(request.POST.get('rating', 0))
        except (ValueError, TypeError):
            rating = 0

        comment = request.POST.get(
            'comment', ''
        ).strip()

        if rating not in [1, 2, 3, 4, 5]:

            messages.error(
                request,
                'Please select a valid rating.'
            )

        else:

            Review.objects.update_or_create(
                product=product,
                user=request.user,
                defaults={
                    'rating': rating,
                    'comment': comment,
                }
            )

            messages.success(
                request,
                'Your review has been saved!'
            )

            return redirect(
                'product_detail',
                product_id=product.id
            )

    reviews = product.reviews.select_related(
        'user'
    ).order_by('-created_at')

    average_rating = reviews.aggregate(
        average=Avg('rating')
    )['average'] or 0

    context = {
        'product': product,
        'reviews': reviews,
        'average_rating': average_rating,
    }

    return render(
        request,
        'store/product_detail.html',
        context
    )


# --------------------------------------------------
# SHOPPING CART
# --------------------------------------------------

def cart_detail(request):

    cart = Cart(request)

    return render(
        request,
        'store/cart.html',
        {'cart': cart}
    )


@require_POST
def cart_add(request, product_id):

    cart = Cart(request)

    product = get_object_or_404(
        Product,
        id=product_id,
        available=True
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 0

    current_quantity = cart.cart.get(
        str(product.id), {}
    ).get('quantity', 0)

    if quantity < 1:

        messages.error(
            request,
            'Please enter a valid quantity.'
        )

        return redirect(
            'product_detail',
            product_id=product.id
        )

    if current_quantity + quantity > product.stock:

        messages.error(
            request,
            f'Only {product.stock} item(s) are currently available.'
        )

        return redirect(
            'product_detail',
            product_id=product.id
        )

    cart.add(product, quantity)

    messages.success(
        request,
        f'{product.name} added to your cart.'
    )

    return redirect('cart_detail')


@require_POST
def cart_update(request, product_id):

    cart = Cart(request)

    product = get_object_or_404(
        Product,
        id=product_id
    )

    try:
        quantity = int(request.POST.get('quantity', 0))
    except (ValueError, TypeError):
        quantity = -1

    if quantity < 0 or quantity > product.stock:

        messages.error(
            request,
            'Please enter a valid quantity within available stock.'
        )

        return redirect('cart_detail')

    cart.update(product, quantity)

    return redirect('cart_detail')


@require_POST
def cart_remove(request, product_id):

    cart = Cart(request)

    product = get_object_or_404(
        Product,
        id=product_id
    )

    cart.remove(product)

    messages.success(
        request,
        f'{product.name} removed from your cart.'
    )

    return redirect('cart_detail')


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

def register(request):

    if request.method == 'POST':

        form = UserCreationForm(request.POST)

        if form.is_valid():

            user = form.save()

            login(request, user)

            messages.success(
                request,
                'Your account has been created successfully!'
            )

            return redirect('home')

    else:

        form = UserCreationForm()

    return render(
        request,
        'store/register.html',
        {'form': form}
    )


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

def user_login(request):

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            return redirect('home')

    else:

        form = AuthenticationForm()

    return render(
        request,
        'store/login.html',
        {'form': form}
    )


# --------------------------------------------------
# USER LOGOUT
# --------------------------------------------------

@require_POST
def user_logout(request):

    logout(request)

    return redirect('home')


# --------------------------------------------------
# USER PROFILE
# --------------------------------------------------

@login_required
def profile(request):

    return render(
        request,
        'store/profile.html'
    )


# --------------------------------------------------
# CUSTOMER ORDERS
# --------------------------------------------------

@login_required
def my_orders(request):

    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related(
        'items__product'
    ).order_by('-created_at')

    return render(
        request,
        'store/my_orders.html',
        {
            'orders': orders,
        }
    )


@login_required
def order_detail(request, order_id):

    order = get_object_or_404(
        Order.objects.prefetch_related(
            'items__product'
        ),
        id=order_id,
        user=request.user
    )

    return render(
        request,
        'store/order_detail.html',
        {
            'order': order,
        }
    )


# --------------------------------------------------
# CHECKOUT
# --------------------------------------------------

@login_required
def checkout(request):

    cart = Cart(request)

    if not cart.cart:

        messages.error(
            request,
            'Your cart is empty.'
        )

        return redirect('cart_detail')

    if request.method == 'POST':

        full_name = request.POST.get(
            'full_name', ''
        ).strip()

        phone = request.POST.get(
            'phone', ''
        ).strip()

        address = request.POST.get(
            'address', ''
        ).strip()

        city = request.POST.get(
            'city', ''
        ).strip()

        if not all([
            full_name,
            phone,
            address,
            city
        ]):

            messages.error(
                request,
                'Please complete all fields.'
            )

            return redirect('checkout')

        if len(phone) < 7 or len(phone) > 20:

            messages.error(
                request,
                'Please enter a valid phone number.'
            )

            return redirect('checkout')

        try:

            with transaction.atomic():

                order_lines = []
                total = Decimal('0.00')

                # Lock and validate every product.
                for item in cart:

                    product = Product.objects.select_for_update().get(
                        id=item['product'].id
                    )

                    quantity = item['quantity']

                    if not product.available:

                        raise ValueError(
                            f'{product.name} is no longer available.'
                        )

                    if product.stock < quantity:

                        raise ValueError(
                            f'Insufficient stock for {product.name}. '
                            f'Available quantity: {product.stock}.'
                        )

                    price = Decimal(str(product.price))

                    order_lines.append({
                        'product': product,
                        'quantity': quantity,
                        'price': price,
                    })

                    total += price * quantity

                # Create the order.
                order = Order.objects.create(
                    user=request.user,
                    full_name=full_name,
                    phone=phone,
                    address=address,
                    city=city,
                    total_amount=total
                )

                # Create order items and deduct stock.
                for line in order_lines:

                    OrderItem.objects.create(
                        order=order,
                        product=line['product'],
                        quantity=line['quantity'],
                        price=line['price']
                    )

                    product = line['product']

                    product.stock -= line['quantity']

                    product.save(
                        update_fields=['stock']
                    )

                Notification.objects.create(
                    user=request.user,
                    message=(
                        f'Your order #{order.id} '
                        'has been placed successfully!'
                    )
                )

        except Product.DoesNotExist:

            messages.error(
                request,
                'A product in your cart no longer exists.'
            )

            return redirect('cart_detail')

        except ValueError as error:

            messages.error(
                request,
                str(error)
            )

            return redirect('cart_detail')

        # Clear the cart only after successful checkout.
        request.session['cart'] = {}
        request.session.modified = True

        return redirect(
            'order_success',
            order_id=order.id
        )

    return render(
        request,
        'store/checkout.html',
        {'cart': cart}
    )


# --------------------------------------------------
# ORDER SUCCESS
# --------------------------------------------------

@login_required
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(
        request,
        'store/order_success.html',
        {'order': order}
    )


# --------------------------------------------------
# WISHLIST
# --------------------------------------------------

@require_POST
@login_required
def add_to_wishlist(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )

    messages.success(
        request,
        f'{product.name} added to your wishlist.'
    )

    return redirect(
        'product_detail',
        product_id=product.id
    )


@login_required
def my_wishlist(request):

    wishlist_items = Wishlist.objects.filter(
        user=request.user
    ).select_related('product')

    return render(
        request,
        'store/wishlist.html',
        {
            'wishlist_items': wishlist_items
        }
    )


@require_POST
@login_required
def remove_from_wishlist(request, product_id):

    Wishlist.objects.filter(
        user=request.user,
        product_id=product_id
    ).delete()

    messages.success(
        request,
        'Product removed from your wishlist.'
    )

    return redirect('my_wishlist')


# --------------------------------------------------
# NOTIFICATIONS
# --------------------------------------------------

@login_required
def my_notifications(request):

    notifications = Notification.objects.filter(
        user=request.user
    )

    unread_count = notifications.filter(
        is_read=False
    ).count()

    return render(
        request,
        'store/notifications.html',
        {
            'notifications': notifications,
            'unread_count': unread_count,
        }
    )


@require_POST
@login_required
def mark_notification_read(request, notification_id):

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        user=request.user
    )

    notification.is_read = True

    notification.save(
        update_fields=['is_read']
    )

    return redirect('my_notifications')


# --------------------------------------------------
# ADMIN: UPDATE ORDER STATUS
# --------------------------------------------------

@require_POST
@staff_member_required
def update_order_status(request, order_id):

    new_status = request.POST.get('status')

    try:

        with transaction.atomic():

            order = get_object_or_404(
                Order.objects.select_for_update(),
                id=order_id
            )

            if change_order_status(order, new_status):

                messages.success(
                    request,
                    f'Order #{order.id} updated to {new_status}.'
                )

            else:

                messages.error(
                    request,
                    'That order status change is not allowed.'
                )

    except Product.DoesNotExist:

        messages.error(
            request,
            'Could not restore stock for this order.'
        )

    return redirect('admin_orders')


# --------------------------------------------------
# ADMIN: ORDER DASHBOARD
# --------------------------------------------------

@staff_member_required
def admin_orders(request):

    selected_status = request.GET.get(
        'status', ''
    )

    search_query = request.GET.get(
        'search', ''
    ).strip()

    all_orders = Order.objects.all()

    total_orders = all_orders.count()

    pending_orders = all_orders.filter(
        status='Pending'
    ).count()

    confirmed_orders = all_orders.filter(
        status='Confirmed'
    ).count()

    shipped_orders = all_orders.filter(
        status='Shipped'
    ).count()

    delivered_orders = all_orders.filter(
        status='Delivered'
    ).count()

    cancelled_orders = all_orders.filter(
        status='Cancelled'
    ).count()

    delivered_revenue = all_orders.filter(
        status='Delivered'
    ).aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0.00')

    orders = all_orders.select_related(
        'user'
    ).prefetch_related(
        'items__product'
    ).order_by('-created_at')

    valid_statuses = dict(Order.STATUS_CHOICES)

    if selected_status in valid_statuses:

        orders = orders.filter(
            status=selected_status
        )

    elif selected_status:

        selected_status = ''

    if search_query:

        search_filter = (
            Q(full_name__icontains=search_query) |
            Q(user__username__icontains=search_query)
        )

        if search_query.isdigit():

            search_filter |= Q(
                id=int(search_query)
            )

        orders = orders.filter(search_filter)

    paginator = Paginator(orders, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    context = {
        'orders': page_obj,
        'page_obj': page_obj,
        'status_choices': Order.STATUS_CHOICES,
        'selected_status': selected_status,
        'search_query': search_query,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'confirmed_orders': confirmed_orders,
        'shipped_orders': shipped_orders,
        'delivered_orders': delivered_orders,
        'delivered_revenue': delivered_revenue,
        'cancelled_orders': cancelled_orders,
    }

    return render(
        request,
        'store/admin_orders.html',
        context
    )


# --------------------------------------------------
# CUSTOMER: CANCEL ORDER
# --------------------------------------------------

@require_POST
@login_required
def cancel_order(request, order_id):

    try:

        with transaction.atomic():

            order = get_object_or_404(
                Order.objects.select_for_update(),
                id=order_id,
                user=request.user
            )

            if change_order_status(order, 'Cancelled'):

                messages.success(
                    request,
                    f'Order #{order.id} cancelled successfully.'
                )

            else:

                messages.error(
                    request,
                    'This order can no longer be cancelled.'
                )

    except Product.DoesNotExist:

        messages.error(
            request,
            'Could not restore stock for this order.'
        )

    return redirect('my_orders')
