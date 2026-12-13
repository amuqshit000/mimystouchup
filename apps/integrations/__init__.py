"""Swappable adapters for payments, image moderation and chat replies.

Choose implementations with the INTEGRATIONS setting (environment variables). The defaults need
no credentials and never contact a real service."""

from django.conf import settings
from django.utils.module_loading import import_string


def get_adapter(name: str):
    return import_string(settings.INTEGRATIONS[name])()


def payment_adapter():
    return get_adapter("PAYMENT_ADAPTER")


def moderation_adapter():
    return get_adapter("MODERATION_ADAPTER")


def chat_reply_adapter():
    return get_adapter("CHAT_REPLY_ADAPTER")
