"""Local deployment facts. Only the terminal can create records."""

import json
import os
import re
from datetime import date
from pathlib import Path
from gsc_page import page_in_property


def _file(key):
    folder = Path(os.environ.get("GSC_EXPERIMENTS_DIR", ""))
    if (
        not folder.is_absolute()
        or not folder.is_dir()
        or not re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", key)
    ):
        raise ValueError
    return folder / ("seo-" + key + ".json")


def _validate(site_url, page_url, deployed_on):
    if not all(isinstance(v, str) for v in (site_url, page_url, deployed_on)):
        raise ValueError
    if not page_in_property(site_url, page_url) or "?" in page_url:
        raise ValueError
    published = date.fromisoformat(deployed_on)
    if published.isoformat() != deployed_on or published > date.today():
        raise ValueError


def save(key, site_url, page_url, deployed_on):
    _validate(site_url, page_url, deployed_on)
    data = json.dumps(
        {
            "id": key,
            "site_url": site_url,
            "page_url": page_url,
            "deployed_on": deployed_on,
        }
    )
    if len(data) > 8192:
        raise ValueError
    fd = os.open(_file(key), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf8") as stream:
        stream.write(data)


def load(key, site_url):
    file = _file(key)
    if file.is_symlink() or not file.is_file() or file.stat().st_size > 8192:
        raise ValueError
    record = json.loads(file.read_text(encoding="utf8"))
    if not isinstance(record, dict) or set(record) != {
        "id",
        "site_url",
        "page_url",
        "deployed_on",
    }:
        raise ValueError
    if record["id"] != key or record["site_url"] != site_url:
        raise ValueError
    _validate(site_url, record["page_url"], record["deployed_on"])
    return record
