#!/usr/bin/env python3
"""Stop running llama server processes."""

import argparse
import os
import signal
import subprocess
import sys


def find_llama_processes():
    """Find all running llama-related processes and return their details."""
    processes = []
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"Error listing processes: {e}", file=sys.stderr)
        return processes

    keywords = ["llama-server", "llama_server", "llama.cpp", "llama-cli"]
    for line in result.stdout.splitlines()[1:]:  # skip header
        lower = line.lower()
        if any(kw in lower for kw in keywords):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    pid = int(parts[1])
                except ValueError:
                    continue
                # Skip our own process
                if pid == os.getpid():
                    continue
                processes.append({"pid": pid, "line": line.strip()})
    return processes


def stop_process(pid, force=False):
    """Send a signal to stop a process. Uses SIGTERM by default, SIGKILL if force."""
    sig = signal.SIGKILL if force else signal.SIGTERM
    sig_name = "SIGKILL" if force else "SIGTERM"
    try:
        os.kill(pid, sig)
        print(f"Sent {sig_name} to process {pid}")
        return True
    except ProcessLookupError:
        print(f"Process {pid} not found (already stopped)")
        return False
    except PermissionError:
        print(f"Permission denied when trying to stop process {pid}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(description="Stop running llama server processes.")
    parser.add_argument(
        "-f", "--force",
        action="store_true",
        help="Use SIGKILL instead of SIGTERM",
    )
    parser.add_argument(
        "-p", "--pid",
        type=int,
        help="Stop a specific process by PID instead of auto-detecting",
    )
    parser.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="List llama processes without stopping them",
    )
    args = parser.parse_args()

    if args.pid:
        if args.dry_run:
            print(f"Would stop process {args.pid}")
        else:
            stop_process(args.pid, force=args.force)
        return

    processes = find_llama_processes()
    if not processes:
        print("No running llama processes found.")
        return

    print(f"Found {len(processes)} llama process(es):\n")
    for proc in processes:
        print(f"  PID {proc['pid']}: {proc['line']}")
    print()

    if args.dry_run:
        print("Dry run -- no processes were stopped.")
        return

    stopped = 0
    for proc in processes:
        if stop_process(proc["pid"], force=args.force):
            stopped += 1

    print(f"\nStopped {stopped}/{len(processes)} process(es).")


if __name__ == "__main__":
    main()
