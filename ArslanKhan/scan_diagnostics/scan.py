#!/usr/bin/env python3
# system_health.py
# Монитор состояния системы: snapshot или периодический сбор (CPU, RAM, Disk, top processes)
# Пример:
#   python system_health.py              -> один снимок в консоль
#   python system_health.py --interval 5 --count 12 --csv -> каждые 5s 12 раз, сохраняет CSV

import argparse
import time
import psutil
import csv
import json
from datetime import datetime
from pathlib import Path

def collect_snapshot(top_n=5):
    """Собирает данные о системе и возвращает словарь результата."""
    ts = datetime.now().isoformat(timespec='seconds')
    cpu_percent = psutil.cpu_percent(interval=0.5)
    per_cpu = psutil.cpu_percent(interval=0.1, percpu=True)
    virtual = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disks.append({
                "mount": part.mountpoint,
                "fstype": part.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent
            })
        except PermissionError:
            continue

    # top processes by CPU then by memory
    procs = []
    for p in psutil.process_iter(['pid','name','username','cpu_percent','memory_info']):
        try:
            info = p.info
            mem = info.get('memory_info')
            mem_rss = mem.rss if mem else 0
            procs.append({
                "pid": info.get('pid'),
                "name": info.get('name'),
                "user": info.get('username'),
                "cpu_percent": info.get('cpu_percent'),
                "mem_rss": mem_rss
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    procs_sorted_cpu = sorted(procs, key=lambda x: (x['cpu_percent'] or 0), reverse=True)[:top_n]
    procs_sorted_mem = sorted(procs, key=lambda x: x['mem_rss'], reverse=True)[:top_n]

    snapshot = {
        "timestamp": ts,
        "cpu_percent": cpu_percent,
        "per_cpu": per_cpu,
        "virtual_memory": {
            "total": virtual.total,
            "available": virtual.available,
            "used": virtual.used,
            "percent": virtual.percent
        },
        "swap": {
            "total": swap.total,
            "used": swap.used,
            "percent": swap.percent
        },
        "disks": disks,
        "top_cpu_processes": procs_sorted_cpu,
        "top_mem_processes": procs_sorted_mem
    }
    return snapshot

def pretty_print(snapshot):
    print(f"[{snapshot['timestamp']}] CPU: {snapshot['cpu_percent']}%  RAM: {snapshot['virtual_memory']['percent']}%")
    print("Per-CPU:", ", ".join(f"{p}%" for p in snapshot['per_cpu']))
    print("Disks:")
    for d in snapshot['disks']:
        total_gb = d['total'] / (1024**3)
        used_gb = d['used'] / (1024**3)
        print(f"  {d['mount']} ({d['fstype']}): {used_gb:.1f}GB / {total_gb:.1f}GB ({d['percent']}%)")
    print("Top CPU processes:")
    for p in snapshot['top_cpu_processes']:
        mem_mb = p['mem_rss']/(1024**2)
        print(f"  PID {p['pid']:>5} {p['name'][:25]:25} CPU {p['cpu_percent']:>5}  MEM {mem_mb:6.1f}MB")
    print("Top MEM processes:")
    for p in snapshot['top_mem_processes']:
        mem_mb = p['mem_rss']/(1024**2)
        print(f"  PID {p['pid']:>5} {p['name'][:25]:25} CPU {p['cpu_percent']:>5}  MEM {mem_mb:6.1f}MB")
    print("-"*60)

def write_csv_row(csv_path: Path, snapshot):
    header = [
        "timestamp", "cpu_percent", "ram_percent", "ram_total_bytes",
        "swap_percent"
    ]
    # flat row: main metrics + first 5 top procs by cpu (pid,name,cpu,mem)
    top = snapshot['top_cpu_processes']
    for i in range(1,6):
        header += [f"proc{i}_pid", f"proc{i}_name", f"proc{i}_cpu", f"proc{i}_mem_rss"]

    exists = csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(header)
        row = [
            snapshot['timestamp'],
            snapshot['cpu_percent'],
            snapshot['virtual_memory']['percent'],
            snapshot['virtual_memory']['total'],
            snapshot['swap']['percent']
        ]
        for i in range(5):
            if i < len(top):
                p = top[i]
                row += [p['pid'], p['name'], p['cpu_percent'], p['mem_rss']]
            else:
                row += ["", "", "", ""]
        writer.writerow(row)

def write_json(json_path: Path, snapshot):
    # дописываем как массив объектов (если нет — создаём)
    if not json_path.exists():
        with json_path.open("w", encoding="utf-8") as f:
            json.dump([snapshot], f, indent=2, ensure_ascii=False)
    else:
        try:
            with json_path.open("r+", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, list):
                    data = [data]
                data.append(snapshot)
                f.seek(0)
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.truncate()
        except Exception:
            # на всякий случай перезапишем корректно
            with json_path.open("w", encoding="utf-8") as f:
                json.dump([snapshot], f, indent=2, ensure_ascii=False)

def main():
    parser = argparse.ArgumentParser(description="Simple local system health monitor")
    parser.add_argument("--interval", "-i", type=float, default=0,
                        help="Интервал в секундах между снимками. 0 = один снимок (по умолчанию).")
    parser.add_argument("--count", "-c", type=int, default=1,
                        help="Сколько снимков выполнить (по умолчанию 1). При interval=0 игнорируется.")
    parser.add_argument("--top", "-t", type=int, default=5, help="Сколько топ-процессов показывать (по умолчанию 5).")
    parser.add_argument("--csv", action="store_true", help="Сохранить в CSV (scan_system_TIMESTAMP.csv).")
    parser.add_argument("--json", action="store_true", help="Сохранить в JSON (scan_system_TIMESTAMP.json).")
    args = parser.parse_args()

    if args.interval <= 0:
        # одиночный снимок
        snap = collect_snapshot(top_n=args.top)
        pretty_print(snap)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        if args.csv:
            p = Path(f"scan_system_{ts}.csv")
            write_csv_row(p, snap)
            print(f"Saved CSV: {p}")
        if args.json:
            p = Path(f"scan_system_{ts}.json")
            write_json(p, snap)
            print(f"Saved JSON: {p}")
        return

    # периодический режим
    total = args.count if args.count > 0 else 0
    performed = 0
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = Path(f"scan_system_{ts}.csv") if args.csv else None
    json_path = Path(f"scan_system_{ts}.json") if args.json else None

    print(f"Start monitoring: interval={args.interval}s, count={total}, top={args.top}")
    try:
        while total == 0 or performed < total:
            snap = collect_snapshot(top_n=args.top)
            pretty_print(snap)
            if csv_path:
                write_csv_row(csv_path, snap)
            if json_path:
                write_json(json_path, snap)
            performed += 1
            if total and performed >= total:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Interrupted by user. Exiting.")

if __name__ == "__main__":
    main()