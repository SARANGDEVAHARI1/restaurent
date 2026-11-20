from django.contrib import admin

# Register your models here.
from .models import *

admin.site.register(Food)
admin.site.register(Table)
admin.site.register(Order)
admin.site.register(OrderItem)