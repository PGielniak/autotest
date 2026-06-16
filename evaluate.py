#!/usr/bin/env python3
"""
evaluate.py — Fixed evaluation harness for the scraping experiments (read-only).

Spins up the local target server on a free port, runs scraper.py, compares the
extracted records to the server's ground truth, and prints a summary.

Usage:
    python evaluate.py
"""
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
SERVER = ROOT / "server.py"
SCRAPER = ROOT / "scraper.py"
OUTPUT_FILE = ROOT / "output.json"


def find_free_port() -> int:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def wait_for_server(url: str, timeout: float = 20.0) -> bool:
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as _:
                return True
        except Exception:
            time.sleep(0.2)
    return False


def normalize(text) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def compute_metrics(extracted: list[dict], truth: list[dict]) -> dict:
    truth_by_name = {normalize(p["name"]): p for p in truth}
    extracted_by_name = {normalize(p.get("name", "")): p for p in extracted if p.get("name")}

    matched_names = set(truth_by_name.keys()) & set(extracted_by_name.keys())
    tp = len(matched_names)
    precision = tp / len(extracted) if extracted else 0.0
    recall = tp / len(truth) if truth else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    field_correct = 0
    total_fields = 0
    for name in matched_names:
        t = truth_by_name[name]
        e = extracted_by_name[name]

        # Price within $0.01
        try:
            if abs(float(e.get("price", 0)) - float(t["price"])) <= 0.01:
                field_correct += 1
        except Exception:
            pass
        total_fields += 1

        # Category exact (case-insensitive)
        if normalize(e.get("category")) == normalize(t["category"]):
            field_correct += 1
        total_fields += 1

        # Availability
        if bool(e.get("available")) == bool(t["available"]):
            field_correct += 1
        total_fields += 1

        # Rating within 0.05
        try:
            if abs(float(e.get("rating", 0)) - float(t["rating"])) <= 0.05:
                field_correct += 1
        except Exception:
            pass
        total_fields += 1

    fields_accuracy = field_correct / total_fields if total_fields else 0.0

    return {
        "f1": f1,
        "precision": precision,
        "recall": recall,
        "fields_accuracy": fields_accuracy,
        "status": "ok",
    }


def main() -> int:
    port = find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    server = subprocess.Popen(
        [sys.executable, str(SERVER), "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        if not wait_for_server(base_url, timeout=20):
            print("status: crash")
            print("f1: 0.000000")
            print("precision: 0.000000")
            print("recall: 0.000000")
            print("fields_accuracy: 0.000000")
            print("duration_seconds: 0.000")
            return 1

        start = time.time()
        try:
            result = subprocess.run(
                [sys.executable, str(SCRAPER), "--url", base_url, "--output", str(OUTPUT_FILE)],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            print("status: crash")
            print("f1: 0.000000")
            print("precision: 0.000000")
            print("recall: 0.000000")
            print("fields_accuracy: 0.000000")
            print("duration_seconds: 120.000")
            return 1

        duration = time.time() - start
        if result.returncode != 0:
            print("status: crash")
            print("f1: 0.000000")
            print("precision: 0.000000")
            print("recall: 0.000000")
            print("fields_accuracy: 0.000000")
            print(f"duration_seconds: {duration:.3f}")
            return 1

        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                extracted = json.load(f)
        except Exception:
            print("status: crash")
            print("f1: 0.000000")
            print("precision: 0.000000")
            print("recall: 0.000000")
            print("fields_accuracy: 0.000000")
            print(f"duration_seconds: {duration:.3f}")
            return 1

        import urllib.request
        with urllib.request.urlopen(f"{base_url}/ground_truth", timeout=10) as response:
            truth = json.loads(response.read().decode("utf-8"))

        metrics = compute_metrics(extracted, truth)

        print("---")
        print(f"f1: {metrics['f1']:.6f}")
        print(f"precision: {metrics['precision']:.6f}")
        print(f"recall: {metrics['recall']:.6f}")
        print(f"fields_accuracy: {metrics['fields_accuracy']:.6f}")
        print(f"duration_seconds: {duration:.3f}")
        print(f"status: {metrics['status']}")
        return 0

    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            try:
                os.kill(server.pid, signal.SIGKILL)
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main())
