from django.db import models
from django.contrib.auth.models import User


class Food(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    image = models.ImageField(upload_to='foods/')
    category = models.CharField(max_length=50)

    def __str__(self):
        return self.name


class Table(models.Model):
    table_number = models.PositiveIntegerField(unique=True)
    capacity = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"Table {self.table_number}"


class Order(models.Model):
    STATUS = [
        ('Pending', 'Pending'),
        ('Preparing', 'Preparing'),
        ('Ready', 'Ready'),
        ('Delivered', 'Delivered'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=100, default='Guest')
    table = models.ForeignKey(Table, on_delete=models.PROTECT, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        who = self.user.username if self.user else self.customer_name
        return f"Order #{self.id} by {who}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.food.name}"






























































# from django.db import models
# from django.contrib.auth.models import User


# class Food(models.Model):
#     name        = models.CharField(max_length=100)
#     description = models.TextField(blank=True)
#     price       = models.DecimalField(max_digits=6, decimal_places=2)
#     image       = models.ImageField(upload_to='foods/')
#     category    = models.CharField(max_length=50)

#     def __str__(self):
#         return self.name


# class Order(models.Model):
#     STATUS = [
#         ('Pending',  'Pending'),
#         ('Preparing','Preparing'),
#         ('Ready',    'Ready'),
#         ('Delivered','Delivered'),
#     ]
#     user       = models.ForeignKey(User, on_delete=models.CASCADE)
#     status     = models.CharField(max_length=20, choices=STATUS, default='Pending')
#     created_at = models.DateTimeField(auto_now_add=True)

#     def __str__(self):
#         return f"Order #{self.id} by {self.user.username}"


# class OrderItem(models.Model):
#     order    = models.ForeignKey(Order, on_delete=models.CASCADE)
#     food     = models.ForeignKey(Food, on_delete=models.CASCADE)
#     quantity = models.PositiveIntegerField(default=1)

#     def __str__(self):
#         return f"{self.quantity} x {self.food.name}"


# class Table(models.Model):
#     table_number = models.PositiveIntegerField(unique=True)
#     capacity     = models.PositiveIntegerField()
#     is_available = models.BooleanField(default=True)

#     def __str__(self):
#         return f"Table {self.table_number} (Capacity: {self.capacity})"
