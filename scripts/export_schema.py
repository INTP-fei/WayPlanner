"""Export schema + Django migration metadata and verify import in an isolated database."""
import os
import re
import sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
import pymysql
from django.db import connection

with connection.cursor() as cursor:
    cursor.execute('SHOW TABLES')
    tables = [row[0] for row in cursor.fetchall()]
    statements = ['SET NAMES utf8mb4', 'SET FOREIGN_KEY_CHECKS=0']
    for table in tables:
        cursor.execute('SHOW CREATE TABLE `' + table.replace('`', '``') + '`')
        create = re.sub(r' AUTO_INCREMENT=\d+', '', cursor.fetchone()[1])
        statements.append(create)
    cursor.execute('SELECT app,name,applied FROM django_migrations ORDER BY id')
    metadata = cursor.fetchall()
    for app, name, applied in metadata:
        values = ','.join("'" + str(value).replace("'", "''") + "'" for value in [app, name, applied.strftime('%Y-%m-%d %H:%M:%S.%f')])
        statements.append('INSERT INTO django_migrations (app,name,applied) VALUES (' + values + ')')
    statements.append('SET FOREIGN_KEY_CHECKS=1')
path = root / 'database' / 'schema.sql'
path.write_text('-- MySQL 8 schema exported from actual migrated models.\n-- Select an EMPTY utf8mb4 database first. No business/user seed data included.\n-- django_migrations metadata is included so migrate can recognize the imported final schema.\n\n' + ';\n\n'.join(statements) + ';\n', encoding='utf-8')
admin = pymysql.connect(host=os.getenv('DB_HOST'), port=int(os.getenv('DB_PORT')), user='root', password=os.environ['MYSQL_ROOT_PASSWORD'], charset='utf8mb4', autocommit=True)
with admin.cursor() as cursor:
    cursor.execute('CREATE DATABASE wayplanner_schema_check CHARACTER SET utf8mb4')
    try:
        cursor.execute('USE wayplanner_schema_check')
        for statement in statements:
            cursor.execute(statement)
        cursor.execute('SHOW TABLES')
        actual = len(cursor.fetchall())
        if actual != len(tables):
            raise RuntimeError('Schema table count mismatch')
        print(f'Exported and successfully imported {actual} tables into isolated wayplanner_schema_check.')
    finally:
        cursor.execute('DROP DATABASE wayplanner_schema_check')
admin.close()
