# payments/admin.py
from django.contrib import admin
from .models import Payment, TestAccess


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'test', 'amount', 'status', 'created_at', 'paid_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'test__title', 'razorpay_order_id')


@admin.register(TestAccess)
class TestAccessAdmin(admin.ModelAdmin):
    list_display = ('user', 'test', 'unlocked_at')
    search_fields = ('user__username', 'test__title')
