from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from core.services import import_csv

class Command(BaseCommand):
    help = 'Import scenic spots from a UTF-8/GBK CSV (name, city, province required).'
    def add_arguments(self, parser):
        parser.add_argument('file')
        parser.add_argument('--update', action='store_true', help='Update matching name/city records while preserving relations.')
    def handle(self, *args, **options):
        try:
            result = import_csv(Path(options['file']).read_bytes(), update_existing=options['update'])
        except (ValueError, OSError) as exc:
            raise CommandError(str(exc))
        self.stdout.write(str(result))
