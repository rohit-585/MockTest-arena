# payments/models.py
from django.db import models
from django.contrib.auth.models import User
from exams.models import Test


class Payment(models.Model):
    STATUS_CHOICES = [
        ('created', 'Created'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='payments')
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=200, blank=True)
    amount = models.PositiveIntegerField(help_text="Amount in paise (e.g. 4900 = ₹49.00)")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.test.title} - {self.status}"


class TestAccess(models.Model):
    """Tracks which premium tests a user has unlocked via successful payment."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='unlocked_tests')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='unlocked_by')
    payment = models.OneToOneField(Payment, on_delete=models.SET_NULL, null=True, blank=True)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'test')

    def __str__(self):
        return f"{self.user.username} unlocked {self.test.title}"
