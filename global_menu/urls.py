from django.urls import path
from django.views.generic import TemplateView
from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('menu/', views.MenuListView.as_view(), name='menu'),
    path('menu/<slug:slug>/', views.DishDetailView.as_view(), name='dish_detail'),

    path('reserve/', views.ReservationCreateView.as_view(), name='reservation_create'),
    path('reserve/success/', TemplateView.as_view(template_name='restaurant/reservation_success.html'), name='reservation_success'),

    path('cart/', views.CartDetailView.as_view(), name='cart_detail'),
    path('cart/add/<int:dish_id>/', views.CartAddView.as_view(), name='cart_add'),
    path('cart/remove/<int:dish_id>/', views.CartRemoveView.as_view(), name='cart_remove'),
    path('order/create/', views.OrderCreateView.as_view(), name='order_create'),

    path('review/add/', views.ReviewCreateView.as_view(), name='review_add'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
]