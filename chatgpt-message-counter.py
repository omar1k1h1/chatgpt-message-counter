#!/usr/bin/env python3
"""
count_chatgpt_messages.py

Usage:
  python count_chatgpt_messages.py /path/to/chatgpt-export.zip
  python count_chatgpt_messages.py /path/to/unzipped/export/folder
  python count_chatgpt_messages.py /path/to/export.zip --csv messages_by_month.csv

What it does:
- Reads your ChatGPT data export (ZIP or folder).
- Counts how many messages YOU (role="user") sent, and how many replies the assistant sent.
- Prints totals and a monthly breakdown.
- (Optional) writes a CSV with per-month counts via --csv.

Notes:
- Fixes double-counting by processing conversations.json once and skipping it
  in the generic JSON crawl.
"""

import sys
import os
import json
import zipfile
import argparse
import csv
from datetime import datetime
from collections import Counter
try:
    from datetime import datetime, UTC
except ImportError:  # Python < 3.11
    from datetime import datetime, timezone as _tz
    UTC = _tz.utc

def parse_timestamp(ts):
    """Parse several timestamp formats into timezone-aware datetime (UTC)."""
    if ts is None:
        return None
    try:
        if isinstance(ts, (int, float)):
            return datetime.fromtimestamp(ts, UTC)
        if isinstance(ts, str) and ts.isdigit():
            return datetime.fromtimestamp(int(ts), UTC)
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d"):
        try:
            dt = datetime.strptime(ts, fmt)
            return dt.replace(tzinfo=UTC)  # export times are UTC
        except Exception:
            continue
    return None


def count_from_mapping(mapping):
    """Count user/assistant messages from the conversations.json 'mapping' structure."""
    user_count, asst_count = 0, 0
    monthly = Counter()
    for node in mapping.values():
        msg = node.get("message") if isinstance(node, dict) else None
        if not isinstance(msg, dict):
            continue
        author = (msg.get("author") or {}).get("role")
        create_time = msg.get("create_time") or msg.get("update_time")
        dt = parse_timestamp(create_time)
        ym = dt.strftime("%Y-%m") if dt else "Unknown"
        if author == "user":
            user_count += 1
            monthly[("user", ym)] += 1
        elif author in ("assistant", "tool"):
            asst_count += 1
            monthly[("assistant", ym)] += 1
    return user_count, asst_count, monthly


def scan_conversations_json(obj):
    """Walk the top-level conversations list in conversations.json."""
    total_user, total_asst, monthly = 0, 0, Counter()
    if isinstance(obj, list):
        for conv in obj:
            mapping = conv.get("mapping") if isinstance(conv, dict) else None
            if isinstance(mapping, dict):
                u, a, m = count_from_mapping(mapping)
                total_user += u
                total_asst += a
                monthly.update(m)
    return total_user, total_asst, monthly


def generic_scan_json(obj):
    """
    Generic fallback: recursively search any JSON for nodes with:
      x["author"]["role"] in {"user", "assistant"}
    Uses create_time if present for month bucketing (else "Unknown").
    """
    total_user, total_asst, monthly = 0, 0, Counter()

    def recurse(x):
        nonlocal total_user, total_asst, monthly
        if isinstance(x, dict):
            author = None
            create_time = None
            if "author" in x and isinstance(x["author"], dict):
                author = x["author"].get("role")
            if "create_time" in x:
                create_time = x["create_time"]
            if author in ("user", "assistant"):
                dt = parse_timestamp(create_time)
                ym = dt.strftime("%Y-%m") if dt else "Unknown"
                if author == "user":
                    total_user += 1
                    monthly[("user", ym)] += 1
                else:
                    total_asst += 1
                    monthly[("assistant", ym)] += 1
            for v in x.values():
                recurse(v)
        elif isinstance(x, list):
            for v in x:
                recurse(v)

    recurse(obj)
    return total_user, total_asst, monthly


def read_json_from_zip(zf, name):
    with zf.open(name) as f:
        return json.load(f)


def iter_json_files_in_zip(zf, skip_names=frozenset()):
    for name in zf.namelist():
        if name.lower().endswith(".json") and name not in skip_names:
            yield name


def iter_json_files_in_dir(root, skip_paths=frozenset()):
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            if fn.lower().endswith(".json") and fp not in skip_paths:
                yield fp


def count_in_zip(path):
    total_user, total_asst, monthly = 0, 0, Counter()
    with zipfile.ZipFile(path) as zf:
        cand = [n for n in zf.namelist() if n.lower().endswith("conversations.json")]
        skip = set()
        if cand:
            obj = read_json_from_zip(zf, cand[0])
            u, a, m = scan_conversations_json(obj)
            total_user += u
            total_asst += a
            monthly.update(m)
            skip.add(cand[0])  # ← avoid double counting conversations.json
        for name in iter_json_files_in_zip(zf, skip_names=skip):
            try:
                obj = read_json_from_zip(zf, name)
                u, a, m = generic_scan_json(obj)
                total_user += u
                total_asst += a
                monthly.update(m)
            except Exception:
                continue
    return total_user, total_asst, monthly


def count_in_dir(path):
    total_user, total_asst, monthly = 0, 0, Counter()
    conv_json = os.path.join(path, "conversations.json")
    skip = set()
    if os.path.isfile(conv_json):
        with open(conv_json, "r", encoding="utf-8") as f:
            obj = json.load(f)
        u, a, m = scan_conversations_json(obj)
        total_user += u
        total_asst += a
        monthly.update(m)
        skip.add(conv_json)  # ← avoid double counting conversations.json
    for fp in iter_json_files_in_dir(path, skip_paths=skip):
        try:
            with open(fp, "r", encoding="utf-8") as f:
                obj = json.load(f)
            u, a, m = generic_scan_json(obj)
            total_user += u
            total_asst += a
            monthly.update(m)
        except Exception:
            continue
    return total_user, total_asst, monthly


def write_csv(monthly, csv_path):
    months = sorted({k[1] for k in monthly.keys()})
    rows = []
    for ym in months:
        u = monthly.get(("user", ym), 0)
        a = monthly.get(("assistant", ym), 0)
        rows.append({"month": ym, "user": u, "assistant": a, "total": u + a})
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["month", "user", "assistant", "total"])
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description="Count ChatGPT messages from an export (ZIP or folder).")
    ap.add_argument("target", help="Path to chatgpt export .zip or folder")
    ap.add_argument("--csv", metavar="OUT.csv", help="Also write a CSV with per-month counts")
    args = ap.parse_args()

    target = args.target
    if not os.path.exists(target):
        print(f"Path not found: {target}")
        sys.exit(1)

    if zipfile.is_zipfile(target):
        user_count, asst_count, monthly = count_in_zip(target)
    elif os.path.isdir(target):
        user_count, asst_count, monthly = count_in_dir(target)
    else:
        print("Please provide either a .zip export file or an export folder.")
        sys.exit(1)

    total = user_count + asst_count
    print("====== ChatGPT Message Counts ======")
    print(f"Your messages (role=user):      {user_count}")
    print(f"Assistant messages:             {asst_count}")
    print(f"Total messages:                 {total}\n")
    print("Per-month breakdown (YYYY-MM):")
    months = sorted(set([k[1] for k in monthly.keys()]))
    for ym in months:
        u = monthly.get(("user", ym), 0)
        a = monthly.get(("assistant", ym), 0)
        t = u + a
        print(f"  {ym}: total={t}  (you={u}, assistant={a})")

    if args.csv:
        write_csv(monthly, args.csv)
        print(f"\nWrote CSV: {args.csv}")


if __name__ == "__main__":
    main()
