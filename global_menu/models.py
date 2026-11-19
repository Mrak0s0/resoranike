from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Category(models.Model):
    name = models.CharField("Название категории", max_length=100)
    slug = models.SlugField("URL-метка", unique=True)
    order = models.PositiveIntegerField("Порядок сортировки", default=0)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Dish(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='dishes',
        verbose_name="Категория"
    )
    name = models.CharField("Название блюда", max_length=150)
    slug = models.SlugField("URL-метка", unique=True)
    description = models.TextField("Описание / Состав", blank=True)
    price = models.DecimalField("Цена", max_digits=8, decimal_places=2)
    weight = models.PositiveIntegerField("Вес (в граммах)", null=True, blank=True)
    calories = models.PositiveIntegerField("Калорийность (ккал)", null=True, blank=True)
    image = models.ImageField("Фотография", upload_to='dishes/', blank=True, null=True)

    is_available = models.BooleanField("В наличии", default=True)
    is_vegetarian = models.BooleanField("Вегетарианское", default=False)
    is_spicy = models.BooleanField("Острое", default=False)
    is_chef_special = models.BooleanField("От шефа / Хит", default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Блюдо"
        verbose_name_plural = "Блюда"
        ordering = ['category__order', 'name']

    def __str__(self):
        return f"{self.name} ({self.price} грн)"


class Table(models.Model):
    LOCATION_CHOICES = [
        ('main', 'Основной зал'),
        ('terrace', 'Терраса'),
        ('vip', 'VIP-комната'),
    ]

    number = models.PositiveIntegerField("Номер столика", unique=True)
    seats = models.PositiveIntegerField("Количество мест")
    location = models.CharField("Зона", max_length=20, choices=LOCATION_CHOICES, default='main')
    is_active = models.BooleanField("Доступен для брони", default=True)

    class Meta:
        verbose_name = "Столик"
        verbose_name_plural = "Столики"
        ordering = ['number']

    def __str__(self):
        return f"Столик №{self.number} ({self.seats} чел. — {self.get_location_display()})"


class Reservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает подтверждения'),
        ('confirmed', 'Подтверждено'),
        ('cancelled', 'Отменено'),
        ('completed', 'Завершено'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Пользователь (если авторизован)"
    )
    table = models.ForeignKey(
        Table,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name="Столик"
    )
    customer_name = models.CharField("Имя гостя", max_length=100)
    customer_phone = models.CharField("Телефон", max_length=20)
    guests_count = models.PositiveIntegerField("Количество гостей", default=2)
    date = models.DateField("Дата брони")
    time = models.TimeField("Время брони")
    comment = models.TextField("Пожелания (детский стульчик, у окна и т.д.)", blank=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"
        ordering = ['-date', '-time']

    def __str__(self):
        return f"Бронь: {self.customer_name} | {self.date} в {self.time} (Стол №{self.table.number})"

class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('cooking', 'Готовится'),
        ('delivering', 'В пути'),
        ('completed', 'Выполнен'),
        ('cancelled', 'Отменен'),
    ]
    DELIVERY_CHOICES = [
        ('delivery', 'Доставка курьером'),
        ('pickup', 'Самовывоз'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Клиент")
    customer_name = models.CharField("Имя получателя", max_length=100)
    customer_phone = models.CharField("Телефон", max_length=20)
    delivery_type = models.CharField("Способ получения", max_length=20, choices=DELIVERY_CHOICES, default='delivery')
    address = models.CharField("Адрес доставки", max_length=255, blank=True)
    comment = models.TextField("Комментарий к заказу", blank=True)
    status = models.CharField("Статус заказа", max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        ordering = ['-created_at']

    def __str__(self):
        return f"Заказ #{self.id} от {self.customer_name}"

    @property
    def total_price(self):
        """Автоматический подсчет общей суммы заказа"""
        return sum(item.get_cost() for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name="Заказ")
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, verbose_name="Блюдо")
    price = models.DecimalField("Цена на момент заказа", max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField("Количество", default=1)

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"

    def __str__(self):
        return f"{self.dish.name} x {self.quantity}"

    def get_cost(self):
        return self.price * self.quantity

class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    rating = models.PositiveSmallIntegerField(
        "Оценка (1-5)",
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    text = models.TextField("Текст отзыва")
    is_published = models.BooleanField("Опубликован (прошел модерацию)", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ['-created_at']

    def __str__(self):
        return f"Отзыв от {self.user.username} ({self.rating}/5)"