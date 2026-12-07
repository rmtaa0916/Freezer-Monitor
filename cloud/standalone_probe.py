#!/usr/bin/env python3
"""One-shot compatibility test for an explicitly authorized Xiaomi CLI profile.
No daemon, secret export, image upload, or automatic retry.
"""
import argparse
import json
import re
import subprocess
from urllib.parse import urlsplit

def classify_output(text):
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return "UNRECOGNIZED_JSON"
    candidates = set()
    def walk(value):
        if isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, str) and value.startswith("https://"):
            try:
                u = urlsplit(value)
                host = u.hostname or ""
                if (host == "livestreaming.io.mi.com" or
                    host.endswith(".livestreaming.io.mi.com")) and not u.username and not u.password and u.port in (None, 443) and u.path.endswith(".m3u8"):
                    candidates.add(value)
            except ValueError:
                pass
    walk(data)
    return "TRUSTED_HLS_ADDRESS_RECEIVED" if len(candidates) == 1 else "NO_UNIQUE_HLS_ADDRESS"

def probe(device_id, runner=subprocess.run):
    if not re.fullmatch(r"[0-9]+", device_id):
        return "INVALID_DEVICE_ID"
    try:
        result = runner(["mi", "--channel", "cloud", "-o", "json", "action", device_id, "start-hls-stream", "--in", "1"],
                        capture_output=True, text=True, timeout=35, check=False)
    except FileNotFoundError:
        return "CLI_NOT_INSTALLED"
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    if result.returncode:
        return {10:"AUTHORIZATION_REQUIRED", 3:"DEVICE_NOT_FOUND", 4:"AMBIGUOUS_DEVICE", 5:"DEVICE_OFFLINE",
                6:"ACTION_UNAVAILABLE", 8:"NETWORK_ERROR", 9:"CLOUD_ERROR"}.get(result.returncode, "CLI_ERROR")
    return classify_output(result.stdout)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--device-id", required=True)
    p.add_argument("--authorized-test", action="store_true")
    args = p.parse_args()
    if not args.authorized_test:
        p.error("Explicitly authorize a single action using --authorized-test")
    print(probe(args.device_id))
