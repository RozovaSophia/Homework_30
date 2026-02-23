import stripe
from django.conf import settings
from materials.models import Course, Lesson

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_stripe_product(item):
    """
    Создает продукт в Stripe на основе курса или урока
    """
    if isinstance(item, Course):
        product_name = f"Курс: {item.title}"
    elif isinstance(item, Lesson):
        product_name = f"Урок: {item.title} (Курс: {item.course.title})"
    else:
        raise ValueError("Item must be Course or Lesson instance")

    try:
        product = stripe.Product.create(
            name=product_name,
            description=item.description[:100] if item.description else None,
        )
        return product.id
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe API error (product creation): {str(e)}")


def create_stripe_price(amount, product_id):
    """
    Создает цену в Stripe для продукта
    """
    try:
        price = stripe.Price.create(
            unit_amount=int(amount * 100),
            currency="rub",
            product=product_id,
        )
        return price.id
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe API error (price creation): {str(e)}")


def create_stripe_session(price_id):
    """
    Создает сессию для оплаты в Stripe
    """
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': price_id,
                'quantity': 1,
            }],
            mode='payment',
            success_url='http://localhost:8000/api/payment/success/',
            cancel_url='http://localhost:8000/api/payment/cancel/',
        )
        return {
            'session_id': session.id,
            'url': session.url,
        }
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe API error (session creation): {str(e)}")


def retrieve_stripe_session(session_id):
    """
    Получает информацию о сессии оплаты из Stripe
    """
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        return {
            'id': session.id,
            'status': session.status,
            'payment_status': session.payment_status,
            'amount_total': session.amount_total / 100 if session.amount_total else None,
        }
    except stripe.error.StripeError as e:
        raise Exception(f"Stripe API error (session retrieve): {str(e)}")