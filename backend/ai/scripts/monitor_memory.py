#!/usr/bin/env python3
"""
Real-time memory monitoring for YouTube RAG Pipeline.

Monitors memory usage during model operations.

Usage:
    python scripts/monitor_memory.py
    python scripts/monitor_memory.py --interval 0.5
    python scripts/monitor_memory.py --duration 60
"""

import argparse
import sys
import time
from datetime import datetime

import psutil


def format_gb(bytes_val: int) -> str:
    """Format bytes as GB."""
    return f"{bytes_val / (1024**3):.2f}GB"


def get_memory_stats() -> dict:
    """Get comprehensive memory statistics."""
    process = psutil.Process()
    vm = psutil.virtual_memory()

    return {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "process_rss": process.memory_info().rss,
        "process_vms": process.memory_info().vms,
        "system_total": vm.total,
        "system_available": vm.available,
        "system_used": vm.used,
        "system_percent": vm.percent,
    }


def print_header():
    """Print monitoring header."""
    print("\n" + "=" * 80)
    print("YouTube RAG Pipeline - Memory Monitor")
    print("=" * 80)
    print(f"{'Time':<10} {'Process RSS':<12} {'System Used':<14} {'Available':<12} {'Usage %':<8}")
    print("-" * 80)


def print_stats(stats: dict):
    """Print memory statistics line."""
    print(
        f"{stats['timestamp']:<10} "
        f"{format_gb(stats['process_rss']):<12} "
        f"{format_gb(stats['system_used']):<14} "
        f"{format_gb(stats['system_available']):<12} "
        f"{stats['system_percent']:.1f}%"
    )


def monitor_memory(interval: float = 1.0, duration: float | None = None):
    """Monitor memory usage in real-time."""
    print_header()

    start_time = time.time()
    peak_process = 0
    peak_system_percent = 0

    try:
        while True:
            stats = get_memory_stats()
            print_stats(stats)

            # Track peaks
            if stats["process_rss"] > peak_process:
                peak_process = stats["process_rss"]
            if stats["system_percent"] > peak_system_percent:
                peak_system_percent = stats["system_percent"]

            # Check duration
            if duration and (time.time() - start_time) >= duration:
                break

            time.sleep(interval)

    except KeyboardInterrupt:
        pass

    # Print summary
    elapsed = time.time() - start_time
    print("\n" + "-" * 80)
    print("Summary:")
    print(f"  Duration: {elapsed:.1f}s")
    print(f"  Peak process memory: {format_gb(peak_process)}")
    print(f"  Peak system usage: {peak_system_percent:.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Monitor memory usage")
    parser.add_argument(
        "--interval", "-i",
        type=float,
        default=1.0,
        help="Sampling interval in seconds (default: 1.0)"
    )
    parser.add_argument(
        "--duration", "-d",
        type=float,
        default=None,
        help="Monitoring duration in seconds (default: unlimited)"
    )
    args = parser.parse_args()

    monitor_memory(interval=args.interval, duration=args.duration)
    return 0


if __name__ == "__main__":
    sys.exit(main())
