
import os
import re
from django.shortcuts import render, redirect, get_object_or_404
from .models import *
from django.contrib.auth.models import User, auth
from django.contrib.auth.decorators import login_required
from django.db.models import ProtectedError
from django.utils import timezone
from huggingface_hub import InferenceClient

# Create your views here.
@login_required(login_url='/login/')
def adminfn(request):
    if request.user.username != 'admin':
        return redirect('/login/')
    total_foods = Food.objects.count()
    total_tables = Table.objects.count()
    today_str = str(timezone.localdate())
    active_orders = Order.objects.filter(created_at__date=today_str).exclude(status='Delivered').count()
    selected_date = request.GET.get('date') or today_str
    recent_orders = Order.objects.filter(created_at__date=selected_date).order_by('-created_at')
    daily_total = 0
    for order in recent_orders:
        order.total_amount = sum(item.price * item.quantity for item in order.items.all())
        if order.status == 'Delivered':
            daily_total += order.total_amount
    today_delivered_orders = Order.objects.filter(created_at__date=today_str, status='Delivered')
    today_revenue = sum(
        item.price * item.quantity
        for o in today_delivered_orders
        for item in o.items.all()
    )
    context = {
        'total_foods': total_foods,
        'total_tables': total_tables,
        'active_orders': active_orders,
        'recent_orders': recent_orders,
        'selected_date': selected_date,
        'today_str': today_str,
        'daily_total': daily_total,
        'today_revenue': today_revenue,
    }
    return render(request, 'admindash.html', context)

@login_required(login_url='/login/')
def billfn(request, id):
    if request.user.username != 'admin':
        return redirect('/login/')
    order = get_object_or_404(Order, id=id)
    bill_items = []
    grand_total = 0
    for item in order.items.all():
        subtotal = item.price * item.quantity
        grand_total += subtotal
        bill_items.append({
            'name': item.food.name,
            'price': item.price,
            'quantity': item.quantity,
            'subtotal': subtotal,
        })
    return render(request, 'bill.html', {
        'order': order,
        'bill_items': bill_items,
        'grand_total': grand_total,
    })

@login_required(login_url='/login/')
def crudfoodfn(request):
    if request.user.username != 'admin':
        return redirect('/login/')
    if request.method == 'POST':
        name = request.POST['name']
        description = request.POST.get('description', '')
        price = request.POST['price']
        category = request.POST['category']
        image = request.FILES['image']
        Food.objects.create(
            name=name,
            description=description,
            price=price,
            category=category,
            image=image
        )
        return redirect('/crudfood/')
    foods = Food.objects.all()
    return render(request, 'crudfood.html', {'foods': foods})

@login_required(login_url='/login/')
def editfoodfn(request, id):
    if request.user.username != 'admin':
        return redirect('/login/')
    food = get_object_or_404(Food, id=id)
    if request.method == 'POST':
        food.name = request.POST['name']
        food.description = request.POST.get('description', '')
        food.price = request.POST['price']
        food.category = request.POST['category']
        if 'image' in request.FILES:
            food.image = request.FILES['image']
        food.save()
        return redirect('/crudfood/')
    foods = Food.objects.all()
    return render(request, 'crudfood.html', {'foods': foods, 'edit_food': food})

@login_required(login_url='/login/')
def deletefoodfn(request, id):
    if request.user.username != 'admin':
        return redirect('/login/')
    try:
        Food.objects.filter(id=id).delete()
    except ProtectedError:
        foods = Food.objects.all()
        return render(request, 'crudfood.html', {
            'foods': foods,
            'er': 'Cannot delete this food item because it is part of existing orders.'
        })
    return redirect('/crudfood/')

@login_required(login_url='/login/')
def crudtablefn(request):
    if request.user.username != 'admin':
        return redirect('/login/')
    if request.method == 'POST':
        table_number = request.POST['table_number']
        capacity = request.POST['capacity']
        is_available = 'is_available' in request.POST
        if Table.objects.filter(table_number=table_number).exists():
            tables = Table.objects.all().order_by('table_number')
            return render(request, 'crudtable.html', {
                'tables': tables,
                'er': f'Table {table_number} already exists'
            })
        Table.objects.create(
            table_number=table_number,
            capacity=capacity,
            is_available=is_available
        )
        return redirect('/crudtable/')
    tables = Table.objects.all().order_by('table_number')
    return render(request, 'crudtable.html', {'tables': tables})

@login_required(login_url='/login/')
def toggletablefn(request, id):
    if request.user.username != 'admin':
        return redirect('/login/')
    table = get_object_or_404(Table, id=id)
    table.is_available = not table.is_available
    table.save()
    return redirect('/crudtable/')

@login_required(login_url='/login/')
def deletetablefn(request, id):
    if request.user.username != 'admin':
        return redirect('/login/')
    try:
        Table.objects.filter(id=id).delete()
    except ProtectedError:
        tables = Table.objects.all().order_by('table_number')
        return render(request, 'crudtable.html', {
            'tables': tables,
            'er': 'Cannot delete this table because it has orders linked to it.'
        })
    return redirect('/crudtable/')

def menufn(request):
    if request.GET.get('clear_table') == '1':
        request.session.pop('qr_table_id', None)
        request.session.pop('qr_table_number', None)
    qr_table_num = request.GET.get('table')
    if qr_table_num:
        qr_table = Table.objects.filter(table_number=qr_table_num).first()
        if qr_table:
            request.session['qr_table_id'] = qr_table.id
            request.session['qr_table_number'] = qr_table.table_number

    category_filter = request.GET.get('category', '')
    if category_filter:
        foods = Food.objects.filter(category=category_filter)
    else:
        foods = Food.objects.all()
    categories = Food.objects.values_list('category', flat=True).distinct()
    cart = request.session.get('cart', {})
    cart_count = sum(cart.values())

    session_order_ids = request.session.get('my_order_ids', [])
    if session_order_ids:
        my_orders = Order.objects.filter(id__in=session_order_ids).order_by('-created_at')[:5]
    else:
        my_orders = []

    return render(request, 'menu.html', {
        'foods': foods,
        'categories': categories,
        'selected_category': category_filter,
        'cart_count': cart_count,
        'my_orders': my_orders,
        'qr_table_number': request.session.get('qr_table_number'),
    })

def addtocartfn(request, id):
    cart = request.session.get('cart', {})
    food_id = str(id)
    try:
        qty = int(request.POST.get('quantity', 1)) if request.method == 'POST' else 1
    except (ValueError, TypeError):
        qty = 1
    qty = max(1, min(qty, 50))
    cart[food_id] = cart.get(food_id, 0) + qty
    request.session['cart'] = cart
    return redirect('/menu/')

def cartfn(request):
    if request.GET.get('clear_table') == '1':
        request.session.pop('qr_table_id', None)
        request.session.pop('qr_table_number', None)
    qr_table_num = request.GET.get('table')
    if qr_table_num:
        qr_table = Table.objects.filter(table_number=qr_table_num).first()
        if qr_table:
            request.session['qr_table_id'] = qr_table.id
            request.session['qr_table_number'] = qr_table.table_number

    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    for food_id, qty in cart.items():
        food = Food.objects.filter(id=int(food_id)).first()
        if food:
            subtotal = food.price * qty
            total += subtotal
            cart_items.append({
                'food': food,
                'quantity': qty,
                'subtotal': subtotal,
            })
    qr_table_id = request.session.get('qr_table_id')
    qr_table_obj = Table.objects.filter(id=qr_table_id).first() if qr_table_id else None
    tables = Table.objects.filter(is_available=True).order_by('table_number')
    return render(request, 'cartpage.html', {
        'cart_items': cart_items,
        'total': total,
        'tables': tables,
        'qr_table': qr_table_obj,
    })

def updatecartfn(request, id):
    cart = request.session.get('cart', {})
    food_id = str(id)
    action = request.GET.get('action', '')
    if food_id in cart:
        if action == 'inc':
            cart[food_id] += 1
        elif action == 'dec':
            cart[food_id] -= 1
            if cart[food_id] <= 0:
                del cart[food_id]
        elif action == 'remove':
            del cart[food_id]
    request.session['cart'] = cart
    return redirect('/cart/')

def placeorderfn(request):
    if request.method == 'POST':
        cart = request.session.get('cart', {})
        if not cart:
            return redirect('/cart/')
        table_id = request.POST.get('table_id') or request.session.get('qr_table_id')
        table = None
        if table_id:
            table = Table.objects.filter(id=table_id).first()
            if table:
                table.is_available = False
                table.save()
        customer_name = request.POST.get('customer_name', '').strip()
        if not customer_name:
            if table:
                customer_name = f"Table {table.table_number} Guest"
            else:
                customer_name = "Walk-in Guest"
        today_date = timezone.localdate()
        today_count = Order.objects.filter(created_at__date=today_date).count()
        order = Order.objects.create(
            user=None,
            customer_name=customer_name,
            table=table,
            daily_number=today_count + 1,
            status='Pending'
        )
        for food_id, qty in cart.items():
            food = Food.objects.filter(id=int(food_id)).first()
            if food:
                OrderItem.objects.create(
                    order=order,
                    food=food,
                    quantity=qty,
                    price=food.price
                )
        my_order_ids = request.session.get('my_order_ids', [])
        my_order_ids.append(order.id)
        request.session['my_order_ids'] = my_order_ids[-10:]
        request.session['cart'] = {}
        return redirect('/menu/')
    return redirect('/cart/')

@login_required(login_url='/login/')
def kitchenfn(request):
    if request.user.username not in ['kitchen', 'admin']:
        return redirect('/login/')
    today_date = timezone.localdate()
    today_orders = Order.objects.filter(created_at__date=today_date)
    active_orders = today_orders.exclude(status='Delivered').order_by('created_at')
    context = {
        'active_orders': active_orders,
        'pending_count': today_orders.filter(status='Pending').count(),
        'preparing_count': today_orders.filter(status='Preparing').count(),
        'ready_count': today_orders.filter(status='Ready').count(),
    }
    return render(request, 'kitchendash.html', context)

@login_required(login_url='/login/')
def updateorderstatusfn(request, id):
    if request.user.username not in ['kitchen', 'admin']:
        return redirect('/login/')
    if request.method == 'POST':
        order = get_object_or_404(Order, id=id)
        new_status = request.POST.get('status')
        if new_status in ['Pending', 'Preparing', 'Ready', 'Delivered']:
            order.status = new_status
            order.save()
            if new_status == 'Delivered' and order.table:
                has_other_active = Order.objects.filter(table=order.table).exclude(status='Delivered').exists()
                if not has_other_active:
                    order.table.is_available = True
                    order.table.save()
    return redirect('/kitchendash/')

def logoutfn(request):
    auth.logout(request)
    return redirect('/login/')

def smart_menu_reply(question, foods):
    q = question.lower().strip()
    food_list = list(foods)
    if not food_list:
        return "Our menu is currently being updated. Please check back shortly!"

    if q in ['hi', 'hello', 'hey', 'hii', 'good morning', 'good evening']:
        names = ", ".join(f"{f.name} (₹{f.price})" for f in food_list)
        return f"Hello! Welcome to Backers & Co. Today on our menu we have: {names}. How can I help you choose?"

    matched_dishes = [f for f in food_list if f.name.lower() in q]
    if matched_dishes:
        lines = [
            f"• {f.name} ({f.category}) — ₹{f.price}{': ' + f.description if f.description else ''}"
            for f in matched_dishes
        ]
        return "Here are the details from our menu:\n" + "\n".join(lines)

    num_match = re.search(r'(\d+)', q)
    if num_match and any(w in q for w in ['under', 'below', 'less', 'within', 'budget']):
        limit = float(num_match.group(1))
        under_items = [f for f in food_list if float(f.price) <= limit]
        if under_items:
            lines = [f"• {f.name} ({f.category}) — ₹{f.price}" for f in under_items]
            return f"Here are our dishes under ₹{int(limit)}:\n" + "\n".join(lines)
        return f"Sorry, we don't have any dishes under ₹{int(limit)} right now."

    if any(w in q for w in ['cheap', 'lowest', 'least', 'affordable']):
        cheapest = min(food_list, key=lambda f: f.price)
        return f"Our most affordable item is {cheapest.name} ({cheapest.category}) for just ₹{cheapest.price}."

    if any(w in q for w in ['expensive', 'highest', 'premium', 'costly']):
        priciest = max(food_list, key=lambda f: f.price)
        return f"Our signature dish is {priciest.name} ({priciest.category}) at ₹{priciest.price}."

    for f in food_list:
        cat = f.category.lower()
        if cat in q or (cat.endswith('s') and cat[:-1] in q):
            cat_items = [x for x in food_list if x.category.lower() == cat]
            lines = [f"• {x.name} — ₹{x.price}" for x in cat_items]
            return f"In {f.category}, we serve:\n" + "\n".join(lines)

    if any(w in q for w in ['drink', 'beverage', 'juice', 'soda', 'thirsty', 'cool']):
        drinks = [f for f in food_list if any(k in f.category.lower() or k in f.name.lower() for k in ['drink', 'beverage', 'soda', 'lime', 'juice'])]
        if drinks:
            return "For drinks, we recommend:\n" + "\n".join(f"• {f.name} — ₹{f.price}" for f in drinks)

    if any(w in q for w in ['best', 'recommend', 'suggest', 'popular', 'special', 'famous', 'good', 'eat', 'hungry']):
        top_items = sorted(food_list, key=lambda f: f.price, reverse=True)
        lines = [
            f"• {f.name} ({f.category}) — ₹{f.price}{': ' + f.description if f.description else ''}"
            for f in top_items
        ]
        return "Our chef's top recommendations at Backers & Co. are:\n" + "\n".join(lines)

    lines = [
        f"• {f.name} ({f.category}) — ₹{f.price}{': ' + f.description if f.description else ''}"
        for f in food_list
    ]
    return "Here is what we currently have on the Backers & Co. menu:\n" + "\n".join(lines)


def chatfn(request):
    if request.method == 'POST':
        a = request.POST.get('x', '').strip()
        foods = Food.objects.all()
        if foods.exists():
            menu_lines = [
                f"- {f.name} ({f.category}): ₹{f.price} - {f.description}"
                for f in foods
            ]
            menu_text = "\n".join(menu_lines)
        else:
            menu_text = "No items currently on the menu."

        system_prompt = (
            "You are the friendly Menu Helper for Backers & Co. restaurant. "
            "Answer the customer's question ONLY using the menu below. "
            "If a dish is not on the menu, politely say it is not available. "
            "Keep your reply short and helpful.\n\n"
            f"MENU:\n{menu_text}"
        )

        api_key = os.environ.get('HF_API_KEY', '')
        try:
            if not api_key:
                raise ValueError("HF_API_KEY not set")
            client = InferenceClient(api_key=api_key)
            r = client.chat_completion(
                model='meta-llama/Llama-3.2-1B-Instruct:featherless-ai',
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': a},
                ],
                max_tokens=300,
                stream=False,
            )
            y = r.choices[0].message.content
        except Exception:
            y = smart_menu_reply(a, foods)

        return render(request, 'chatpage.html', {'q': a, 'x': y})
    return render(request, 'chatpage.html')




def registerfn(request):
    if not request.user.is_authenticated or request.user.username != 'admin':
        return redirect('/login/')
    if request.method == 'POST':
        f = request.POST['fname']
        u = request.POST['uname']
        e = request.POST['em']
        p1 = request.POST['psw1']
        p2 = request.POST['psw2']
        if p1 == p2:
            if User.objects.filter(username=u).exists():
                return render(request, "register.html", {'er': 'username already exists'})
            elif User.objects.filter(email=e).exists():
                return render(request, "register.html", {'er': 'email already exists'})
            else:
                User.objects.create_user(username=u, first_name=f, email=e, password=p1)
                return redirect('/login/')
        else:
            return render(request, "register.html", {'er': 'password not matching'})
    return render(request, 'register.html')





def loginfn(request):
    if request.method == 'POST':
        u = request.POST['uname']
        p1 = request.POST['psw1']
        user = auth.authenticate(request,username=u,password=p1)
        if user is not None:
            auth.login(request, user)

            if user.username == 'admin':
                return redirect('/admindash/')

            elif user.username == 'kitchen':
                return redirect('/kitchendash/')

            else:
                return redirect('/menu/')

        else:
            return render(request, 'login.html', {'er': 'Invalid username or password'})
    return render(request, 'login.html')
