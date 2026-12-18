"""Run the ReqRes performance smoke and write repeatable results.

Default target is the local ReqRes-compatible stub: the public shared demo
returned 429s during a 5-user run, so defaulting to it would waste quota and
produce meaningless latency numbers. Use `--target public` only for a short,
low-concurrency check when you have quota/API key.

Examples:
    python perf/run_perf.py --target local --output-prefix perf/results/local-5u20s
    python perf/run_perf.py --target public --users 5 --run-time 20s --output-prefix perf/results/public-5u20s
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import os
import subprocess
import sys
import threading
from datetime import datetime
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path

PERF_DIR = Path(__file__).resolve().parent
ROOT = PERF_DIR.parent
sys.path.insert(0, str(PERF_DIR))
from mock_server import make_server  # noqa: E402


def _locust_version():
    try:
        return version("locust")
    except PackageNotFoundError:
        return "unknown"


def _run_locust(base_url, prefix, users, spawn_rate, run_time, output_path):
    cmd = [
        sys.executable,
        "-m",
        "locust",
        "-f",
        str(PERF_DIR / "locustfile.py"),
        "--headless",
        "-u",
        str(users),
        "-r",
        str(spawn_rate),
        "-t",
        run_time,
        "--only-summary",
        "--exit-code-on-error",
        "1",
        "--csv",
        str(prefix),
        "--html",
        str(prefix) + ".html",
        "--host",
        base_url,
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    output_path.write_text(proc.stdout, encoding="utf-8")
    print(proc.stdout)
    return proc.returncode, cmd


def _parse_summary(prefix):
    stats_path = Path(str(prefix) + "_stats.csv")
    if not stats_path.exists():
        return None
    with stats_path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    aggregate = next((r for r in rows if r.get("Name") == "Aggregated"), None)
    if not aggregate:
        return None
    requests = int(float(aggregate.get("Request Count", 0)))
    failures = int(float(aggregate.get("Failure Count", 0)))
    error_rate = (failures / requests * 100) if requests else 0.0
    return {
        "requests": requests,
        "failures": failures,
        "error_rate": error_rate,
        "p50_ms": float(aggregate.get("50%", 0) or 0),
        "p95_ms": float(aggregate.get("95%", 0) or 0),
        "avg_ms": float(aggregate.get("Average Response Time", 0) or 0),
    }


def main():
    parser = argparse.ArgumentParser(description="ReqRes low-concurrency performance smoke")
    parser.add_argument("--target", choices=("local", "public"), default="local")
    parser.add_argument("--users", type=int, default=5)
    parser.add_argument("--spawn-rate", type=float, default=1.0)
    parser.add_argument("--run-time", default="20s")
    parser.add_argument("--output-prefix", default=None)
    parser.add_argument("--public-base-url", default=os.getenv("REQRES_BASE_URL", "https://reqres.in/api"))
    args = parser.parse_args()

    if args.users < 1:
        parser.error("--users must be >= 1")
    if args.target == "public" and args.users > 5:
        parser.error("public shared demo is rate-limited; keep --users <= 5 (default 5)")
    if importlib.util.find_spec("locust") is None:
        print("ERROR: Locust is not installed. Run: python -m pip install -r requirements-perf.txt")
        return 2

    if args.output_prefix:
        prefix = Path(args.output_prefix)
        if not prefix.is_absolute():
            prefix = ROOT / prefix
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        prefix = ROOT / "perf" / "results" / f"{args.target}-{stamp}"
    prefix = prefix.resolve()
    prefix.parent.mkdir(parents=True, exist_ok=True)
    output_path = Path(str(prefix) + "_console.txt")

    server = None
    server_thread = None
    if args.target == "local":
        server = make_server("127.0.0.1", 0)
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        base_url = f"http://127.0.0.1:{server.server_address[1]}/api"
        print(f"Using local ReqRes-compatible stub at {base_url} (not the public API).")
    else:
        base_url = args.public_base_url
        print("WARNING: using the public ReqRes shared demo; keep users <= 5 and run time short.")
        print("Shared-demo quota may return 429; see perf/README.md for the recorded 429 run.")

    started = datetime.now().isoformat(timespec="seconds")
    rc = 2
    try:
        rc, cmd = _run_locust(base_url, prefix, args.users, args.spawn_rate, args.run_time, output_path)
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
            if server_thread is not None:
                server_thread.join(timeout=5)

    summary = _parse_summary(prefix)
    lines = [
        f"started: {started}",
        f"target: {args.target}",
        f"base_url: {base_url}",
        f"users: {args.users}",
        f"spawn_rate: {args.spawn_rate}/s",
        f"run_time: {args.run_time}",
        f"locust_version: {_locust_version()}",
        f"locust_exit_code: {rc}",
    ]
    if summary:
        lines += [
            f"requests: {summary['requests']}",
            f"failures: {summary['failures']}",
            f"error_rate: {summary['error_rate']:.2f}%",
            f"p50_ms: {summary['p50_ms']:.0f}",
            f"p95_ms: {summary['p95_ms']:.0f}",
            f"avg_ms: {summary['avg_ms']:.0f}",
        ]
    else:
        lines.append("summary: stats CSV not produced")
    lines.append(f"output_prefix: {prefix}")
    summary_text = "\n".join(lines) + "\n"
    Path(str(prefix) + "_summary.txt").write_text(summary_text, encoding="utf-8")
    print("\n" + summary_text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
