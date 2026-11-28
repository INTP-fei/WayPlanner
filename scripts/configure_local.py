"""Configure only the project-owned MySQL at 127.0.0.1:3307; no global changes."""
import os
import secrets
import shutil
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
env_file = root / '.env'
if env_file.exists():
    raise SystemExit('Project .env already exists; keep current credentials. Use migrations to initialize.')
password = secrets.token_hex(20)
root_password = secrets.token_hex(24)
demo_password = 'Travel-' + secrets.token_hex(6) + '!'
sql = f"""
CREATE DATABASE IF NOT EXISTS wayplanner CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'wayplanner'@'127.0.0.1' IDENTIFIED BY '{password}';
GRANT ALL PRIVILEGES ON wayplanner.* TO 'wayplanner'@'127.0.0.1';
GRANT ALL PRIVILEGES ON test_wayplanner.* TO 'wayplanner'@'127.0.0.1';
ALTER USER 'root'@'localhost' IDENTIFIED BY '{root_password}';
"""
result = subprocess.run([shutil.which('mysql') or 'mysql', '--protocol=TCP', '--host=127.0.0.1', '--port=3307', '--user=root', '--connect-timeout=5'], input=sql, text=True, capture_output=True)
if result.returncode:
    raise SystemExit('Project database configuration failed: ' + result.stderr)
env_file.write_text('\n'.join([
    'DJANGO_SECRET_KEY=' + secrets.token_urlsafe(64), 'DJANGO_DEBUG=1',
    'DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,testserver', 'DB_NAME=wayplanner',
    'DB_USER=wayplanner', 'DB_PASSWORD=' + password, 'DB_HOST=127.0.0.1', 'DB_PORT=3307',
    'CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173',
    'DEMO_PASSWORD=' + demo_password, 'MYSQL_ROOT_PASSWORD=' + root_password,
    'AI_BASE_URL=', 'AI_API_KEY=', 'AI_MODEL=', '',
]), encoding='utf-8')
print('Project database/user configured. Random credentials saved to ignored .env (not printed).')
