"""VS Code terminal entry: python run.py (uses the project's .venv).

Starts the project-owned MySQL in the background if necessary, then Django.
An existing database server is reused and never shut down by this entry point.
"""
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
import pymysql

PROJECT = Path(__file__).resolve().parent.parent
DATABASE_DIR = PROJECT / 'database'
load_dotenv(PROJECT / '.env')


def connect(*, admin=False):
    return pymysql.connect(
        host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', '3307')),
        user='root' if admin else os.getenv('DB_USER', 'wayplanner'),
        password=os.environ['MYSQL_ROOT_PASSWORD'] if admin else os.getenv('DB_PASSWORD', ''),
        database=None if admin else os.getenv('DB_NAME', 'wayplanner'),
        connect_timeout=2,
    )


def check_database():
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')


def ensure_database():
    host = os.getenv('DB_HOST', '127.0.0.1')
    port = int(os.getenv('DB_PORT', '3307'))
    with socket.socket() as probe:
        probe.settimeout(2)
        running = probe.connect_ex((host, port)) == 0
    if running:
        check_database()
        print(f'[WayPlanner] Reusing MySQL at {host}:{port}.', flush=True)
        return None

    if host not in ['127.0.0.1', 'localhost'] or port != 3307:
        raise RuntimeError('Configured MySQL is unavailable. Start your configured database first.')
    if not (DATABASE_DIR / 'mysql-data' / 'mysql.ibd').is_file():
        raise RuntimeError('Project MySQL data is missing. Follow README initialization steps first.')
    if not os.getenv('MYSQL_ROOT_PASSWORD'):
        raise RuntimeError('MYSQL_ROOT_PASSWORD is needed to manage the local database. Alternatively start MySQL separately.')
    executable = shutil.which('mysqld')
    if not executable:
        raise RuntimeError('mysqld was not found in PATH.')

    base = Path(executable).resolve().parent.parent
    flags = (subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else 0
    with (DATABASE_DIR / 'mysql.log').open('ab') as log:
        process = subprocess.Popen(
            [executable, '--no-defaults', f'--basedir={base}', '--datadir=./mysql-data',
             '--port=3307', '--bind-address=127.0.0.1', '--mysqlx=0', '--console'],
            cwd=DATABASE_DIR, stdout=log, stderr=subprocess.STDOUT, creationflags=flags,
        )
    print('[WayPlanner] Starting project MySQL in the background...', flush=True)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError('MySQL exited during startup. See database/mysql.log.')
        try:
            check_database()
            print('[WayPlanner] MySQL ready at 127.0.0.1:3307.', flush=True)
            return process
        except pymysql.MySQLError:
            time.sleep(0.3)
    # Do not leave a successfully launched server unmanaged on a failed startup.
    stop_database(process)
    raise RuntimeError('MySQL did not become ready. Check .env and database/mysql.log.')


def stop_database(process):
    if process is None or process.poll() is not None:
        return
    with connect(admin=True) as connection:
        with connection.cursor() as cursor:
            cursor.execute('SELECT @@datadir')
            actual = Path(cursor.fetchone()[0])
            # MySQL may report a relative path, interpreted against its launch cwd.
            if not actual.is_absolute():
                actual = DATABASE_DIR / actual
            if actual.resolve() != (DATABASE_DIR / 'mysql-data').resolve():
                raise RuntimeError('Refusing to stop a database with a different data directory.')
            cursor.execute('SHUTDOWN')
    process.wait(timeout=20)
    print('[WayPlanner] Project MySQL stopped. Data retained.', flush=True)


def main():
    database = None
    child = None
    try:
        database = ensure_database()
        if '--check' in sys.argv:
            print('[WayPlanner] Database connection check passed.', flush=True)
            return 0
        command = [sys.executable, '-u', str(PROJECT / 'backend' / 'manage.py'),
                   'runserver', '127.0.0.1:8000']
        if os.getenv('WAYPLANNER_DEBUG') == '1':
            command.append('--noreload')
        child = subprocess.Popen(command, cwd=PROJECT / 'backend')
        return child.wait()
    except KeyboardInterrupt:
        print('\n[WayPlanner] Stopping backend...', flush=True)
        if child and child.poll() is None:
            # The Django child shares this terminal and receives the same Ctrl+C.
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=10)
        return 0
    finally:
        stop_database(database)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        # Do not print credentials or connection arguments.
        print(f'[WayPlanner] Startup failed ({type(error).__name__}). Check .env and database/mysql.log.', file=sys.stderr)
        sys.exit(1)
