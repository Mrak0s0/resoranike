from django.test import TestCase

from .models import Category

class CategoryView(TestCase):
    def setUp(self):
        Category.objects.create(name="Сніданки", slug="Breakfasts", order=0)

    def test_category(self):
        category = Category.objects.get(id=1)
        self.assertEqual(str(category), "Сніданки")