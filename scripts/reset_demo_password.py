"""Rotate only the three seeded demonstration accounts; keep secrets out of output."""
import os
import re
import secrets
import sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import transaction
from core.models import User
password = 'Travel-' + secrets.token_hex(8) + '!'
with transaction.atomic():
    for user in User.objects.filter(username__in=['admin', 'xiaoqing', 'chenyu']):
        user.set_password(password)
        user.save(update_fields=['password'])
env = root / '.env'
env.write_text(re.sub(r'^DEMO_PASSWORD=.*$', lambda _: 'DEMO_PASSWORD=' + password, env.read_text(encoding='utf-8'), flags=re.M), encoding='utf-8')
# Discard failed browser snapshots that may contain the old demo password in accessibility text.
temporary = (root / 'tmp' / 'browser-tests').resolve()
if temporary.exists():
    for path in temporary.rglob('error-context.md'):
        if path.resolve().is_relative_to(temporary):
            path.unlink()
print('Demo account passwords rotated. Read DEMO_PASSWORD in the local ignored .env.')
