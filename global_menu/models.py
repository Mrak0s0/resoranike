from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Category(models.Model):
    name = models.CharField("Назва категорії", max_length=100)
    slug = models.SlugField("URL-мітка", unique=True)
    order = models.PositiveIntegerField("Порядок сортування", default=0)

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Dish(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='dishes',
        verbose_name="Категорія"
    )
    name = models.CharField("Назва страви", max_length=150)
    slug = models.SlugField("URL-мітка", unique=True)
    description = models.TextField("Опис / Склад", blank=True)
    price = models.DecimalField("Ціна", max_digits=8, decimal_places=2)
    weight = models.PositiveIntegerField("Вага (у грамах)", null=True, blank=True)
    calories = models.PositiveIntegerField("Калорійність (ккал)", null=True, blank=True)
    image = models.ImageField("Фотографія", upload_to='dishes/', blank=True, null=True)

    is_available = models.BooleanField("В наявності", default=True)
    is_vegetarian = models.BooleanField("Вегетаріанське", default=False)
    is_spicy = models.BooleanField("Гостре", default=False)
    is_chef_special = models.BooleanField("Від шефа / Хіт", default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Страва"
        verbose_name_plural = "Страви"
        ordering = ['category__order', 'name']

    def __str__(self):
        return f"{self.name} ({self.price} грн)"


class Table(models.Model):
    LOCATION_CHOICES = [
        ('main', 'Основний зал'),
        ('terrace', 'Тераса'),
        ('vip', 'VIP-кімната'),
    ]

    number = models.PositiveIntegerField("Номер столика", unique=True)
    seats = models.PositiveIntegerField("Кількість місць")
    location = models.CharField("Зона", max_length=20, choices=LOCATION_CHOICES, default='main')
    is_active = models.BooleanField("Доступний для бронювання", default=True)

    class Meta:
        verbose_name = "Столик"
        verbose_name_plural = "Столики"
        ordering = ['number']

    def __str__(self):
        return f"Столик №{self.number} ({self.seats} ос. — {self.get_location_display()})"


class Reservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Очікує підтвердження'),
        ('confirmed', 'Підтверджено'),
        ('cancelled', 'Скасовано'),
        ('completed', 'Завершено'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Користувач (якщо авторизований)"
    )
    table = models.ForeignKey(
        Table,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name="Столик"
    )
    customer_name = models.CharField("Ім'я гостя", max_length=100)
    customer_phone = models.CharField("Телефон", max_length=20)
    guests_count = models.PositiveIntegerField("Кількість гостей", default=2)
    date = models.DateField("Дата бронювання")
    time = models.TimeField("Час бронювання")
    comment = models.TextField("Побажання (дитячий стільчик, біля вікна тощо)", blank=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Бронювання"
        verbose_name_plural = "Бронювання"
        ordering = ['-date', '-time']

    def __str__(self):
        return f"Бронь: {self.customer_name} | {self.date} о {self.time} (Стіл №{self.table.number})"

class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Нове'),
        ('cooking', 'Готується'),
        ('delivering', 'У дорозі'),
        ('completed', 'Виконано'),
        ('cancelled', 'Скасовано'),
    ]
    DELIVERY_CHOICES = [
        ('delivery', "Доставка кур'єром"),
        ('pickup', 'Самовивіз'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Клієнт")
    customer_name = models.CharField("Ім'я отримувача", max_length=100)
    customer_phone = models.CharField("Телефон", max_length=20)
    delivery_type = models.CharField("Спосіб отримання", max_length=20, choices=DELIVERY_CHOICES, default='delivery')
    address = models.CharField("Адреса доставки", max_length=255, blank=True)
    comment = models.TextField("Коментар до замовлення", blank=True)
    status = models.CharField("Статус замовлення", max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField("Створено", auto_now_add=True)

    class Meta:
        verbose_name = "Замовлення"
        verbose_name_plural = "Замовлення"
        ordering = ['-created_at']

    def __str__(self):
        return f"Замовлення #{self.id} від {self.customer_name}"

    @property
    def total_price(self):
        """Автоматичний підрахунок загальної суми замовлення"""
        return sum(item.get_cost() for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name="Замовлення")
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, verbose_name="Страва")
    price = models.DecimalField("Ціна на момент замовлення", max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField("Кількість", default=1)

    class Meta:
        verbose_name = "Позиція замовлення"
        verbose_name_plural = "Позиції замовлення"

    def __str__(self):
        return f"{self.dish.name} x {self.quantity}"

    def get_cost(self):
        return self.price * self.quantity

class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    rating = models.PositiveSmallIntegerField(
        "Оцінка (1-5)",
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    text = models.TextField("Текст відгуку")
    is_published = models.BooleanField("Опубліковано (пройшов модерацію)", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Відгук"
        verbose_name_plural = "Відгуки"
        ordering = ['-created_at']

    def __str__(self):
        return f"Відгук від {self.user.username} ({self.rating}/5)"