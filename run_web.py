"""Запуск веб-версии (FastAPI + uvicorn).

    docker compose up -d db     # 1) поднять PostgreSQL (один раз)
    python run_web.py           # 2) запустить сайт -> http://127.0.0.1:8000

    python run_web.py --start-db   # то же, но контейнер БД поднимется автоматически
    python run_web.py --sqlite     # без Docker, на файле SQLite (для быстрой отладки)
"""
import argparse
import logging
import subprocess
import sys
import time

from gallery.bootstrap import build_service
from gallery.config import IMAGES_DIR, POSTGRES_URL, SQLITE_URL, get_database_url
from gallery.exceptions import DatabaseConnectionError


def start_database_container() -> bool:
    """Выполнить `docker compose up -d --wait db`."""
    print("Запускаю контейнер PostgreSQL (docker compose up -d --wait db)…")
    try:
        subprocess.run(["docker", "compose", "up", "-d", "--wait", "db"], check=True)
    except FileNotFoundError:
        print("Команда docker не найдена. Установите Docker Desktop / Docker Engine.")
        return False
    except subprocess.CalledProcessError as exc:
        print(f"docker compose завершился с ошибкой (код {exc.returncode}). Запущен ли Docker?")
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Виртуальная галерея искусства — веб-версия")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--sqlite", action="store_true", help="использовать SQLite вместо Docker-PostgreSQL")
    parser.add_argument("--start-db", action="store_true", help="автоматически поднять контейнер БД")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.start_db and not args.sqlite and not start_database_container():
        return 1

    url = SQLITE_URL if args.sqlite else get_database_url(POSTGRES_URL)
    service = None
    attempts = 10 if args.start_db else 1
    for attempt in range(1, attempts + 1):
        try:
            service = build_service(url, IMAGES_DIR)
            break
        except DatabaseConnectionError as exc:
            if attempt == attempts:
                print(f"\n{exc}\n\nПодсказка: выполните  docker compose up -d db  "
                      "(или запустите  python run_web.py --start-db / --sqlite).")
                return 1
            time.sleep(2)

    import uvicorn
    from gallery.web.app import create_app

    print(f"\nСайт: http://{args.host}:{args.port}   (остановка — Ctrl+C)\n")
    uvicorn.run(create_app(service=service), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
