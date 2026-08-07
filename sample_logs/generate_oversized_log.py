"""Generates a .log file larger than the app's 100MB upload limit, for
testing the 'Error Handling-2' acceptance-criteria scenario (oversized
file rejection). Not run automatically - the resulting file is large and
not meant to be committed alongside the rest of the sample logs.

Usage:
    python sample_logs/generate_oversized_log.py [output_path] [size_mb]
"""
import sys

LINE = "2024-09-01 09:00:00 INFO Heartbeat check passed for node worker-{:06d}\n"


def generate(output_path: str, size_mb: int) -> None:
    target_bytes = size_mb * 1024 * 1024
    written = 0
    i = 0
    with open(output_path, "w", encoding="utf-8") as f:
        while written < target_bytes:
            line = LINE.format(i % 1_000_000)
            f.write(line)
            written += len(line)
            i += 1
    print(f"Wrote {written / (1024 * 1024):.1f}MB to {output_path}")


if __name__ == "__main__":
    output_path = sys.argv[1] if len(sys.argv) > 1 else "oversized_test.log"
    size_mb = int(sys.argv[2]) if len(sys.argv) > 2 else 101
    generate(output_path, size_mb)
