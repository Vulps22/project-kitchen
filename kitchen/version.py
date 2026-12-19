import os
import time

STARTED = time.time_ns()


def newest(path):
    latest = 0
    for root, _, files in os.walk(path):
        for name in files:
            latest = max(latest, os.stat(os.path.join(root, name)).st_mtime_ns)
    return latest


def fingerprint(web_dir):
    return f"{STARTED}-{newest(web_dir)}"
