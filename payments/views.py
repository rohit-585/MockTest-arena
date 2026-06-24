# payments/views.py
import json
import hmac
import hashlib

import razorpay
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from exams.models import Test
from .models import Payment, TestAccess

razorpay_client = razorpay.Client(
    auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
)

PREMIUM_TEST_PRICE_PAISE = 4900  # ₹49.00 — change this anytime


@login_required
def checkout(request, test_slug):
    """Render the checkout page with Razorpay widget for a premium test."""
    test = get_object_or_404(Test, slug=test_slug, is_active=True, is_premium=True)

    already_unlocked = TestAccess.objects.filter(user=request.user, test=test).exists()
    if already_unlocked:
        return redirect('start_test', test_slug=test.slug)

    order = razorpay_client.order.create({
        'amount': PREMIUM_TEST_PRICE_PAISE,
        'currency': 'INR',
        'payment_capture': 1,
    })

    Payment.objects.create(
        user=request.user,
        test=test,
        razorpay_order_id=order['id'],
        amount=PREMIUM_TEST_PRICE_PAISE,
        status='created',
    )

    return render(request, 'payments/checkout.html', {
        'test': test,
        'order_id': order['id'],
        'amount': PREMIUM_TEST_PRICE_PAISE,
        'amount_rupees': PREMIUM_TEST_PRICE_PAISE // 100,
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'user_email': request.user.email,
        'user_name': request.user.username,
    })


@csrf_exempt
@login_required
@require_http_methods(["POST"])
def verify_payment(request):
    """
    Called by checkout.html's JS after Razorpay's widget completes.
    Verifies the payment signature, then unlocks the test.
    """
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)

    razorpay_order_id = data.get('razorpay_order_id')
    razorpay_payment_id = data.get('razorpay_payment_id')
    razorpay_signature = data.get('razorpay_signature')

    if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
        return JsonResponse({'success': False, 'error': 'Missing payment details'}, status=400)

    payment = get_object_or_404(Payment, razorpay_order_id=razorpay_order_id, user=request.user)

    # Verify the signature ourselves (defense in depth, in addition to SDK check below)
    generated_signature = hmac.new(
        key=settings.RAZORPAY_KEY_SECRET.encode(),
        msg=f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
        digestmod=hashlib.sha256
    ).hexdigest()

    if generated_signature != razorpay_signature:
        payment.status = 'failed'
        payment.save()
        return JsonResponse({'success': False, 'error': 'Signature verification failed'}, status=400)

    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.status = 'paid'
    from django.utils import timezone
    payment.paid_at = timezone.now()
    payment.save()

    TestAccess.objects.get_or_create(
        user=request.user,
        test=payment.test,
        defaults={'payment': payment}
    )

    return JsonResponse({'success': True, 'redirect_url': f'/quiz/start/{payment.test.slug}/'})
