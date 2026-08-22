"""
Routes: Billing
Description: Stripe payment integration
Version: 2.0
"""

import logging
from typing import Optional

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.routes.analyze import get_current_user
from config import settings
from database.connection import get_db
from models.user import User


router = APIRouter(prefix="/billing", tags=["Billing"])

logger = logging.getLogger(__name__)

# Stripe uses the secret key only on the backend.
stripe.api_key = settings.STRIPE_SECRET_KEY


class CheckoutResponse(BaseModel):
    success: bool
    checkout_url: str = ""
    error: Optional[str] = None


@router.post("/create-checkout", response_model=CheckoutResponse)
async def create_checkout(
    current_user: User = Depends(get_current_user),
):
    """
    Creates a Stripe Checkout Session for the Pro subscription.
    """

    if not settings.STRIPE_SECRET_KEY:
        raise HTTPException(
            status_code=503,
            detail="Stripe payments are not configured.",
        )

    if not settings.FRONTEND_URL:
        raise HTTPException(
            status_code=503,
            detail="Frontend URL is not configured.",
        )

    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": "usd",
                        "product_data": {
                            "name": "NLP Reader — Pro Plan",
                            "description": (
                                "Unlimited NLP analysis — 5 languages"
                            ),
                        },
                        "unit_amount": 4900,
                        "recurring": {
                            "interval": "month",
                        },
                    },
                    "quantity": 1,
                }
            ],
            mode="subscription",
            success_url=(
                f"{settings.FRONTEND_URL}"
                "/frontend/success.html"
            ),
            cancel_url=(
                f"{settings.FRONTEND_URL}"
                "/frontend/index.html"
            ),
            customer_email=current_user.email,
            metadata={
                "user_id": str(current_user.id),
            },
            subscription_data={
                "metadata": {
                    "user_id": str(current_user.id),
                }
            },
        )

        return CheckoutResponse(
            success=True,
            checkout_url=checkout_session.url or "",
        )

    except stripe.error.StripeError:
        logger.exception(
            "Stripe checkout failed for user_id=%s",
            current_user.id,
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to create Stripe checkout session.",
        )

    except Exception:
        logger.exception(
            "Unexpected checkout error for user_id=%s",
            current_user.id,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to create checkout session.",
        )


@router.get("/status")
async def billing_status(
    current_user: User = Depends(get_current_user),
):
    """
    Returns the current billing status of the authenticated user.
    """

    return {
        "success": True,
        "data": {
            "user_id": current_user.id,
            "email": current_user.email,
            "plan": current_user.plan,
            "is_paid": current_user.plan == "paid",
        },
    }


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Stripe webhook endpoint.

    IMPORTANT:
    This endpoint intentionally does NOT use JWT authentication.
    Stripe authenticates the request through the webhook signature.
    """

    if not settings.STRIPE_WEBHOOK_SECRET:
        logger.error("Stripe webhook secret is not configured.")

        raise HTTPException(
            status_code=503,
            detail="Stripe webhook is not configured.",
        )

    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    if not sig_header:
        raise HTTPException(
            status_code=400,
            detail="Missing Stripe signature.",
        )

    try:
        event = stripe.Webhook.construct_event(
            payload,
            sig_header,
            settings.STRIPE_WEBHOOK_SECRET,
        )

    except ValueError:
        logger.warning("Stripe webhook contained invalid payload.")

        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload.",
        )

    except stripe.error.SignatureVerificationError:
        logger.warning("Stripe webhook signature verification failed.")

        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature.",
        )

    except Exception:
        logger.exception("Unexpected Stripe webhook error.")

        raise HTTPException(
            status_code=400,
            detail="Invalid Stripe webhook.",
        )

    event_type = event.get("type")
    event_data = event.get("data", {}).get("object", {})

    logger.info(
        "Received Stripe webhook: %s",
        event_type,
    )

    # ---------------------------------------------------------
    # Initial checkout completed
    # ---------------------------------------------------------

    if event_type == "checkout.session.completed":
        user_id = (
            event_data.get("metadata", {}).get("user_id")
        )

        if not user_id:
            logger.warning(
                "Checkout completed without user_id metadata."
            )
            return {"status": "ignored"}

        result = await db.execute(
            select(User).where(User.id == str(user_id))
        )

        user = result.scalar_one_or_none()

        if not user:
            logger.warning(
                "Stripe checkout user not found: %s",
                user_id,
            )
            return {"status": "ignored"}

        user.plan = "paid"

        await db.commit()

        logger.info(
            "User upgraded to paid: user_id=%s",
            user_id,
        )

        return {"status": "ok"}

    # ---------------------------------------------------------
    # Subscription updated
    # ---------------------------------------------------------

    if event_type == "customer.subscription.updated":
        user_id = (
            event_data.get("metadata", {}).get("user_id")
        )

        if not user_id:
            logger.warning(
                "Subscription update without user_id metadata."
            )
            return {"status": "ignored"}

        result = await db.execute(
            select(User).where(User.id == str(user_id))
        )

        user = result.scalar_one_or_none()

        if not user:
            logger.warning(
                "Subscription user not found: %s",
                user_id,
            )
            return {"status": "ignored"}

        subscription_status = event_data.get("status")

        if subscription_status in {
            "active",
            "trialing",
        }:
            user.plan = "paid"

        elif subscription_status in {
            "canceled",
            "unpaid",
            "incomplete_expired",
        }:
            user.plan = "free"

        await db.commit()

        logger.info(
            "Subscription updated: user_id=%s status=%s",
            user_id,
            subscription_status,
        )

        return {"status": "ok"}

    # ---------------------------------------------------------
    # Subscription deleted/canceled
    # ---------------------------------------------------------

    if event_type == "customer.subscription.deleted":
        user_id = (
            event_data.get("metadata", {}).get("user_id")
        )

        if not user_id:
            logger.warning(
                "Subscription deletion without user_id metadata."
            )
            return {"status": "ignored"}

        result = await db.execute(
            select(User).where(User.id == str(user_id))
        )

        user = result.scalar_one_or_none()

        if not user:
            logger.warning(
                "Canceled subscription user not found: %s",
                user_id,
            )
            return {"status": "ignored"}

        user.plan = "free"

        await db.commit()

        logger.info(
            "Subscription canceled: user_id=%s",
            user_id,
        )

        return {"status": "ok"}

    # ---------------------------------------------------------
    # Other Stripe events
    # ---------------------------------------------------------

    logger.info(
        "Stripe event ignored: %s",
        event_type,
    )

    return {"status": "ok"}