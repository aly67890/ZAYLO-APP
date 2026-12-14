
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create a Django admin account using environment variables."

    def handle(self, *args, **options):
        username = os.environ.get("ZAYLO_ADMIN_USERNAME")
        email = os.environ.get("ZAYLO_ADMIN_EMAIL", "")
        password = os.environ.get("ZAYLO_ADMIN_PASSWORD")

        if not username or not password:
            raise CommandError(
                "Admin username or password environment variable is missing."
            )

        User = get_user_model()

        if User.objects.filter(username=username).exists():
            self.stdout.write("Admin account already exists.")
            return

        User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )

        self.stdout.write(
            self.style.SUCCESS("ZAYLO admin account created successfully.")
        )
