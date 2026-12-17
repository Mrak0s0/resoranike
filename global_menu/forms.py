from django import forms
from django.utils import timezone

from .models import Reservation, Order, Review


class ReservationForm(forms.ModelForm):
    """
    Форма бронювання столика.

    Тут ми описуємо не тільки поля, а й додаткові правила:
    - дата не може бути в минулому;
    - кількість гостей не може перевищувати кількість місць за столиком;
    - час бронювання має бути в межах робочого часу.
    """

    class Meta:
        model = Reservation
        fields = ['table', 'customer_name', 'customer_phone', 'guests_count', 'date', 'time', 'comment']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
            'comment': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_date(self):
        date = self.cleaned_data['date']

        if date < timezone.localdate():
            raise forms.ValidationError('Нельзя забронировать столик на прошедшую дату.')

        return date

    def clean(self):
        cleaned_data = super().clean()
        table = cleaned_data.get('table')
        guests_count = cleaned_data.get('guests_count')
        reservation_time = cleaned_data.get('time')

        if table and guests_count and guests_count > table.seats:
            self.add_error(
                'guests_count',
                f'За этим столиком только {table.seats} мест.'
            )

        if reservation_time:
            # Приклад простого правила:
            # ресторан працює з 11:00 до 23:00.
            if reservation_time.hour < 11 or reservation_time.hour >= 23:
                self.add_error(
                    'time',
                    'Бронирование доступно только с 11:00 до 23:00.'
                )

        return cleaned_data


class OrderForm(forms.ModelForm):
    """
    Форма оформлення замовлення.

    Головне правило:
    якщо обрана доставка, адреса обов'язкова.
    якщо самовивіз, адресу можна не вводити.
    """

    class Meta:
        model = Order
        fields = ['customer_name', 'customer_phone', 'delivery_type', 'address', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        delivery_type = cleaned_data.get('delivery_type')
        address = cleaned_data.get('address')

        if delivery_type == 'delivery' and not address:
            self.add_error('address', 'Для доставки нужно указать адрес.')

        return cleaned_data


class ReviewForm(forms.ModelForm):
    """
    Форма відгуку.

    Тут можна обмежити довжину тексту і зробити поле rating більш дружнім.
    """

    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.NumberInput(attrs={
                'min': 1,
                'max': 5,
            }),
            'text': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Расскажите, что вам понравилось',
            }),
        }

    def clean_text(self):
        text = self.cleaned_data['text'].strip()

        if len(text) < 10:
            raise forms.ValidationError('Отзыв должен быть не короче 10 символов.')

        return text
