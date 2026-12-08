import json
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Tworzy bucket na media w S3/MinIO (jeśli nie istnieje) i ustawia publiczny odczyt."

    def add_arguments(self, parser):
        parser.add_argument("--retries", type=int, default=30, help="Ile razy próbować połączyć się z S3")
        parser.add_argument("--private", action="store_true", help="Nie ustawiaj publicznego odczytu")

    def handle(self, *args, retries, private, **options):
        endpoint = getattr(settings, "S3_ENDPOINT_URL", "")
        if not endpoint:
            self.stdout.write("S3 nie jest skonfigurowane – pomijam.")
            return

        import boto3
        from botocore.config import Config
        from botocore.exceptions import BotoCoreError, ClientError

        opts = settings.STORAGES["default"]["OPTIONS"]
        bucket = opts["bucket_name"]
        s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=opts["access_key"],
            aws_secret_access_key=opts["secret_key"],
            region_name="us-east-1",
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

        for attempt in range(1, retries + 1):
            try:
                existing = {b["Name"] for b in s3.list_buckets().get("Buckets", [])}
                break
            except (BotoCoreError, ClientError) as exc:
                if attempt == retries:
                    raise CommandError(f"Brak połączenia z S3 ({endpoint}): {exc}") from exc
                self.stdout.write(f"Czekam na S3 ({attempt}/{retries})...")
                time.sleep(2)

        if bucket not in existing:
            s3.create_bucket(Bucket=bucket)
            self.stdout.write(self.style.SUCCESS(f"Utworzono bucket '{bucket}'"))

        if not private:
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": ["*"]},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{bucket}/*"],
                    }
                ],
            }
            s3.put_bucket_policy(Bucket=bucket, Policy=json.dumps(policy))
        self.stdout.write(f"Bucket '{bucket}' gotowy.")
