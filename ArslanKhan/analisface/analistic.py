#!/usr/bin/env python3
# scan_diagnostics.py
# Простой многопоточный TCP-портсканер
# Использование:
#   python scan_diagnostics.py example.com 22,80,443
#   python scan_diagnostics.py 192.168.1.1 1-1024
#   python scan_diagnostics.py          # сканирует localhost и стандартные порты

import argparse
import socket
import threading
import queue
import time
import csv
from datetime import datetime

DEFAULT_PORTS = "22,80,443,8080"

def parse_ports(ports_str):
    """Разбирает строку портов: '22,80,8000-8010' -> set([22,80,8000..8010])"""
    ports = set()
    if not ports_str:
        ports_str = DEFAULT_PORTS
    for part in ports_str.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            try:
                start, end = part.split('-', 1)
                start = int(start); end = int(end)
                if start > end:
                    start, end = end, start
                ports.update(range(start, end+1))
            except ValueError:
                continue
        else:
            try:
                ports.add(int(part))
            except ValueError:
                continue
    return sorted(p for p in ports if 0 < p <= 65535)

def worker(host, q, timeout, results, lock):
    while True:
        try:
            port = q.get_nowait()
        except queue.Empty:
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        try:
            start = time.time()
            code = s.connect_ex((host, port))
            duration = time.time() - start
            if code == 0:
                with lock:
                    results.append((port, "open", round(duration, 3)))
            else:
                with lock:
                    results.append((port, "closed", round(duration, 3)))
        except Exception as e:
            with lock:
                results.append((port, f"error: {e}", None))
        finally:
            try:
                s.close()
            except:
                pass
            q.task_done()

def main():
    parser = argparse.ArgumentParser(description="Простой TCP портсканер")
    parser.add_argument("host", nargs="?", default="localhost",
                        help="Имя хоста или IP (по умолчанию localhost)")
    parser.add_argument("ports", nargs="?", default=DEFAULT_PORTS,
                        help="Порты (например 22,80,443 или 1-1024 или комбинация через запятую)")
    parser.add_argument("-t", "--threads", type=int, default=100, help="Кол-во потоков (по умолчанию 100)")
    parser.add_argument("--timeout", type=float, default=1.0, help="Timeout сокета в секундах (по умолчанию 1.0)")
    parser.add_argument("--csv", action="store_true", help="Сохранить результаты в CSV")
    args = parser.parse_args()

    host = args.host
    ports = parse_ports(args.ports)
    if not ports:
        print("Нет валидных портов для сканирования. Проверьте аргумент ports.")
        return

    print(f"Scan start: host={host}, ports={len(ports)} ports, threads={args.threads}, timeout={args.timeout}")
    q = queue.Queue()
    for p in ports:
        q.put(p)

    results = []
    lock = threading.Lock()
    threads = []
    start_time = time.time()
    # Создаём потоки
    for i in range(min(args.threads, len(ports))):
        t = threading.Thread(target=worker, args=(host, q, args.timeout, results, lock), daemon=True)
        t.start()
        threads.append(t)

    # Ждём завершения
    for t in threads:
        t.join()

    duration = time.time() - start_time
    # Сортируем результаты по порту
    results_sorted = sorted(results, key=lambda x: x[0])

    # Вывод
    open_ports = [r for r in results_sorted if r[1] == "open"]
    print(f"\nScan finished in {round(duration,2)}s. Open ports: {len(open_ports)}\n")
    print("{:>6}  {:>8}  {:>8}".format("PORT","STATE","RTT(s)"))
    print("-"*28)
    for port, state, rtt in results_sorted:
        rtt_str = f"{rtt:.3f}" if rtt is not None else "-"
        print(f"{port:>6}  {state:>8}  {rtt_str:>8}")

    # Сохранение CSV
    if args.csv:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"scan_results_{ts}.csv"
        try:
            with open(filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["port","state","rtt_seconds"])
                for port, state, rtt in results_sorted:
                    writer.writerow([port, state, rtt if rtt is not None else ""])
            print(f"\nResults saved to: {filename}")
        except Exception as e:
            print(f"Не удалось сохранить CSV: {e}")

if __name__ == "__main__":
    main()