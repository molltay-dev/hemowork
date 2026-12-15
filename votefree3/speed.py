#!/usr/bin/env python3
import argparse
import http.client
import statistics
import sys
import time


def measure(conn, size):
    payload = bytes(size)

    def transfer(body=None):
        upload = body is not None
        path = "/__up" if upload else f"/__down?bytes={size}"
        start = time.perf_counter()
        conn.request("POST" if upload else "GET", path, body)
        response = conn.getresponse()
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        count = 0
        while chunk := response.read(65536):
            count += len(chunk)
        elapsed = time.perf_counter() - start
        if not upload and count != size:
            raise OSError(f"Получено {count} из {size} байт")
        return size * 8 / elapsed / 1e6

    conn.connect()
    delays = []
    for _ in range(3):
        start = time.perf_counter()
        conn.request("GET", "/__down?bytes=1")
        response = conn.getresponse()
        if response.status != 200 or len(response.read()) != 1:
            raise OSError(f"Неожиданный ответ Cloudflare (HTTP {response.status})")
        delays.append(1000 * (time.perf_counter() - start))
    print(f"Задержка HTTPS: {statistics.median(delays):.1f} мс", flush=True)
    print(f"Скачивание: {transfer():.2f} Мбит/с", flush=True)
    print(f"Отдача: {transfer(payload):.2f} Мбит/с")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Скорость соединения VPS с Cloudflare")
    parser.add_argument("--mb", type=int, default=10, help="МБ в каждую сторону (1–50)")
    args = parser.parse_args()
    if not 1 <= args.mb <= 50:
        parser.error("Укажите от 1 до 50 МБ")
    conn = http.client.HTTPSConnection("speed.cloudflare.com", timeout=30)
    try:
        measure(conn, args.mb * 1000000)
    except (OSError, http.client.HTTPException) as error:
        sys.exit(f"Замер не завершён: {error}")
    finally:
        conn.close()
