from django.contrib import admin

from .models import Category, Dish, Table, Reservation, Order, OrderItem, Review


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('order', 'name')


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_available', 'is_chef_special')
    list_filter = ('category', 'is_available', 'is_vegetarian', 'is_spicy', 'is_chef_special')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ('number', 'seats', 'location', 'is_active')
    list_filter = ('location', 'is_active')


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'customer_phone', 'table', 'date', 'time', 'status')
    list_filter = ('status', 'date', 'table')
    search_fields = ('customer_name', 'customer_phone')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_name', 'customer_phone', 'delivery_type', 'status', 'created_at')
    list_filter = ('status', 'delivery_type', 'created_at')
    search_fields = ('customer_name', 'customer_phone', 'address')
    inlines = [OrderItemInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'rating', 'is_published', 'created_at')
    list_filter = ('is_published', 'rating', 'created_at')
    search_fields = ('user__username', 'text')
    actions = ['publish_reviews']

    @admin.action(description='Опубликовать выбранные отзывы')
    def publish_reviews(self, request, queryset):
        queryset.update(is_published=True)
