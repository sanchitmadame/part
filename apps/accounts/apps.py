from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "apps.accounts"

    def ready(self):
        # import the signals module so its receivers get registered
        import apps.accounts.tasks.email_notification
        import apps.accounts.signals  # noqa

