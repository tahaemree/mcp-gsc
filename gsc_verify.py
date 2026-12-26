"""Compare two directories of public static HTML without sending page data to an agent."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, urlsplit

from gsc_page import inspect_markup


def scan(folder, base):
    issues = {}
    titles = defaultdict(list)
    root = folder.resolve(strict=True)
    for path in sorted(root.rglob("*.html")):
        if (
            not path.is_file()
            or path.is_symlink()
            or not path.resolve().is_relative_to(root)
        ):
            continue
        name = path.relative_to(root).as_posix()
        route = name.removesuffix("index.html") if path.name == "index.html" else name
        url = base + quote(route)
        text = path.read_text(encoding="utf-8-sig")
        report, title = inspect_markup(url, text)
        codes = {item["code"]: 1 for item in report["findings"]}
        counts = report["counts"]
        if "missing_alt" in codes:
            codes["missing_alt"] = counts["images_without_alt"]
        if "invalid_json_ld" in codes:
            codes["invalid_json_ld"] = counts["invalid_json_ld"]
        issues[name] = codes
        if title:
            titles[" ".join(title.casefold().split())].append(name)
    if not issues:
        raise ValueError("No HTML files")
    for group in titles.values():
        if len(group) > 1:
            for name in group:
                issues[name]["duplicate_title"] = len(group) - 1
    return issues


def compare(before, after):
    changes = {"regressions": [], "improvements": []}
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path, {}), after.get(path, {})
        if path not in after:
            changes["regressions"].append({"file": path, "code": "removed_page"})
            continue
        for code in sorted(old.keys() | new.keys()):
            a, b = old.get(code, 0), new.get(code, 0)
            if a != b:
                changes["regressions" if b > a else "improvements"].append(
                    {"file": path, "code": code, "before": a, "after": b}
                )
    return {"before_pages": len(before), "after_pages": len(after), **changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument(
        "--base", required=True, help="Public base URL including trailing slash"
    )
    args = parser.parse_args()
    try:
        base = urlsplit(args.base)
        if (
            not args.base.endswith("/")
            or base.scheme not in ("http", "https")
            or not base.hostname
            or base.username is not None
            or base.query
            or base.fragment
        ):
            parser.error("Use a public HTTP(S) base URL ending in /.")
        if args.before.samefile(args.after):
            parser.error("Provide two different build directories.")
        result = compare(scan(args.before, args.base), scan(args.after, args.base))
    except (OSError, ValueError, AssertionError):
        parser.error("Check that both directories contain readable UTF-8 HTML.")
    print(json.dumps(result))
    sys.exit(int(bool(result["regressions"])))


if __name__ == "__main__":
    main()
