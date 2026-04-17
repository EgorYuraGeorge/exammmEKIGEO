from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Order, OrderItem
from .forms import OrderCreateForm, OrderStatusForm
from products.models import Product
from accounts.role_utils import get_user_role


@login_required
def order_list(request):
    user_role = get_user_role(request.user)
    
    if user_role == 'admin':
        orders = Order.objects.select_related('user').all()
        
        status_filter = request.GET.get('status', '')
        if status_filter:
            orders = orders.filter(status=status_filter)
        
        search_query = request.GET.get('search', '')
        if search_query:
            orders = orders.filter(
                Q(id__icontains=search_query) |
                Q(user__email__icontains=search_query) |
                Q(user__username__icontains=search_query)
            )
    elif user_role == 'manager':
        orders = Order.objects.select_related('user').all()
        
        status_filter = request.GET.get('status', '')
        if status_filter:
            orders = orders.filter(status=status_filter)
        
        search_query = request.GET.get('search', '')
        if search_query:
            orders = orders.filter(
                Q(id__icontains=search_query) |
                Q(user__email__icontains=search_query) |
                Q(user__username__icontains=search_query)
            )
    else:
        orders = Order.objects.filter(user=request.user)
        status_filter = ''
        search_query = ''
    
    sort_by = request.GET.get('sort', '-created_at')
    orders = orders.order_by(sort_by)
    
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'user_role': user_role,
        'status_filter': status_filter,
        'search_query': search_query,
        'sort_by': sort_by,
        'status_choices': Order.STATUS_CHOICES,
    }
    
    return render(request, 'orders/order_list.html', context)


@login_required
def order_detail(request, order_id):
    user_role = get_user_role(request.user)
    
    if user_role == 'admin' or user_role == 'manager':
        order = get_object_or_404(Order, id=order_id)
    else:
        order = get_object_or_404(Order, id=order_id, user=request.user)
    
    return render(request, 'orders/order_detail.html', {
        'order': order,
        'user_role': user_role,
    })


@login_required
def order_create(request):
    user_role = get_user_role(request.user)
    
    if user_role == 'guest':
        messages.error(request, 'Только авторизованные пользователи могут оформлять заказы.')
        return redirect('products:product_list')
    
    cart = request.session.get('cart', {})
    
    if not cart:
        messages.warning(request, 'Корзина пуста. Добавьте товары перед оформлением заказа.')
        return redirect('products:product_list')
    
    cart_items = []
    total_price = 0
    
    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, id=product_id)
        item_total = product.price * quantity
        total_price += item_total
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'price': product.price,
            'total': item_total
        })
    
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.total_amount = total_price
            order.save()
            
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    quantity=item['quantity'],
                    price=item['price']
                )
            
            request.session['cart'] = {}
            request.session.modified = True
            
            messages.success(request, f'Заказ #{order.id} успешно оформлен!')
            return redirect('orders:order_detail', order_id=order.id)
    else:
        form = OrderCreateForm()
    
    return render(request, 'orders/order_create.html', {
        'form': form,
        'cart_items': cart_items,
        'total_price': total_price,
        'user_role': user_role,
    })


@login_required
def order_cancel(request, order_id):
    user_role = get_user_role(request.user)
    
    if user_role == 'admin' or user_role == 'manager':
        order = get_object_or_404(Order, id=order_id)
    else:
        order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if order.status == 'pending':
        order.status = 'cancelled'
        order.save()
        messages.success(request, f'Заказ #{order.id} отменен.')
    else:
        messages.error(request, 'Невозможно отменить заказ в текущем статусе.')
    
    return redirect('orders:order_detail', order_id=order.id)


@login_required
def order_update_status(request, order_id):
    user_role = get_user_role(request.user)
    
    if user_role != 'admin' and user_role != 'manager':
        messages.error(request, 'У вас нет прав для выполнения этого действия.')
        return redirect('orders:order_list')
    
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        form = OrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f'Статус заказа #{order.id} изменен на "{order.get_status_display()}"')
            return redirect('orders:order_list')
    else:
        form = OrderStatusForm(instance=order)
    
    return render(request, 'orders/order_status_form.html', {
        'form': form,
        'order': order,
        'user_role': user_role,
    })