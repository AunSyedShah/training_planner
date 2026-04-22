from django.apps import AppConfig


class MainAppConfig(AppConfig):
    name = "main_app"
    
    def ready(self):
        """Import signals when app is ready."""
        import main_app.signals  # noqa

