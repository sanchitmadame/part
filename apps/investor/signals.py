from django.dispatch import receiver
from django.db.models.signals import post_save

from apps.investor.helpers import action_wallet_transaction, action_user_order
from apps.investor.models import WalletTransaction, WalletLog, Wallet, UserOrder


@receiver(post_save, sender=WalletTransaction)
def wallet_transaction_done(sender, instance, created, **kwargs):
    if created:
        action_wallet_transaction(wallet_transaction=instance)


@receiver(post_save, sender=UserOrder)
def user_order_done(sender, instance, created, **kwargs):
    if created:
        action_user_order(user_order=instance)
