from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db import transaction
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from .forms import ReservationForm, OrderForm, ReviewForm


from .models import Category, Dish, Table, Reservation, Order, OrderItem, Review
from .cart import Cart

class HomeView(TemplateView):
    template_name = 'restaurant/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['chef_specials'] = Dish.objects.filter(is_available=True, is_chef_special=True)[:6]
        context['reviews'] = Review.objects.filter(is_published=True)[:4]
        return context


class MenuListView(ListView):
    model = Dish
    template_name = 'restaurant/menu.html'
    context_object_name = 'dishes'

    def get_queryset(self):
        queryset = Dish.objects.filter(is_available=True).select_related('category')

        category_slug = self.request.GET.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        if self.request.GET.get('veg'):
            queryset = queryset.filter(is_vegetarian=True)
        if self.request.GET.get('spicy'):
            queryset = queryset.filter(is_spicy=True)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['active_category'] = self.request.GET.get('category')
        return context

class DishDetailView(DetailView):
    model = Dish
    template_name = 'restaurant/dish_detail.html'
    context_object_name = 'dish'

class ReservationCreateView(LoginRequiredMixin, CreateView):
    model = Reservation
    form_class = ReservationForm
    template_name = 'restaurant/reservation.html'
    success_url = reverse_lazy('reservation_success')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tables'] = Table.objects.filter(is_active=True)
        return context

    def form_valid(self, form):
        reservation = form.save(commit=False)

        is_occupied = Reservation.objects.filter(
            table=reservation.table,
            date=reservation.date,
            time=reservation.time
        ).exclude(status='cancelled').exists()

        if is_occupied:
            form.add_error('table', 'Этот столик уже забронирован на выбранное время.')
            return self.form_invalid(form)

        reservation.user = self.request.user
        reservation.save()

        messages.success(self.request, 'Столик успешно забронирован.')
        return super().form_valid(form)


class CartDetailView(View):
    def get(self, request):
        cart = Cart(request)
        return render(request, 'restaurant/cart.html', {'cart': cart})


class CartAddView(View):
    def post(self, request, dish_id):
        cart = Cart(request)
        dish = get_object_or_404(Dish, id=dish_id, is_available=True)

        try:
            quantity = int(request.POST.get('quantity', 1))
        except ValueError:
            quantity = 1

        # Обмежуємо кількість знизу і зверху.
        # Це захищає кошик від випадкових або навмисно поганих значень.
        quantity = max(1, min(quantity, 20))

        override = request.POST.get('override') == 'True'

        cart.add(dish=dish, quantity=quantity, override_quantity=override)
        messages.success(request, f'«{dish.name}» добавлено в корзину.')
        return redirect(request.META.get('HTTP_REFERER', 'menu'))


class CartRemoveView(View):
    def post(self, request, dish_id):
        cart = Cart(request)
        dish = get_object_or_404(Dish, id=dish_id)
        cart.remove(dish)
        return redirect('cart_detail')


class OrderCreateView(LoginRequiredMixin ,CreateView):
    model = Order
    form_class = OrderForm
    template_name = 'restaurant/order_create.html'

    def dispatch(self, request, *args, **kwargs):

        if len(Cart(request)) == 0:
            return redirect('menu')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cart'] = Cart(self.request)
        return context

    @transaction.atomic
    def form_valid(self, form):
        cart = Cart(self.request)
        order = form.save(commit=False)

        if self.request.user.is_authenticated:
            order.user = self.request.user
        order.save()

        order_items = [
            OrderItem(
                order=order,
                dish=item['dish'],
                price=item['price'],
                quantity=item['quantity']
            )
            for item in cart
        ]
        OrderItem.objects.bulk_create(order_items)

        cart.clear()
        return render(self.request, 'restaurant/order_created.html', {'order': order})

class ReviewCreateView(LoginRequiredMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = 'restaurant/review_form.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        # Автор відгуку завжди поточний користувач.
        form.instance.user = self.request.user

        # Відгук не публікується одразу,
        # бо в моделі is_published має default=False.
        messages.info(
            self.request,
            'Спасибо! Ваш отзыв появится на сайте после модерации.'
        )

        return super().form_valid(form)



class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'restaurant/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['orders'] = Order.objects.filter(user=self.request.user).prefetch_related('items__dish')
        context['reservations'] = Reservation.objects.filter(user=self.request.user).select_related('table')
        return context

class RegisterView(CreateView):
    """
    Реєстрація нового користувача ресторанного сайту.

    UserCreationForm створює стандартного Django-користувача:
    username + password1 + password2.
    """
    form_class = UserCreationForm
    template_name = 'restaurant/register.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        # Зберігаємо нового користувача.
        user = form.save()

        # Одразу логінимо користувача після реєстрації.
        # Так йому не треба ще раз вводити логін і пароль.
        login(self.request, user)

        messages.success(self.request, 'Регистрация успешна. Добро пожаловать!')
        return redirect(self.success_url)
