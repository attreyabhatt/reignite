"""Finite reader parameters, never executable code or remotely expanded app scope."""
import hashlib
import json
import math
import re
from pathlib import Path

from django.core.exceptions import ValidationError

CONTRACT = json.loads(Path(__file__).with_name("reader_contract.json").read_text(encoding="utf-8"))
ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,79}\Z")
MAX_VERSION = 2147483647


def integer(value, minimum=1):
    return type(value) is int and minimum <= value <= MAX_VERSION


def validate_reader_config(value):
    def reject():
        raise ValidationError("Invalid reader settings. Use only the documented schema, apps, IDs and parameter ranges.")

    def keys(obj, allowed):
        if not isinstance(obj, dict) or set(obj) - set(allowed):
            reject()

    keys(value, ("apps",))
    apps = value.get("apps", {})
    if not isinstance(apps, dict) or set(apps) - set(CONTRACT["apps"]):
        reject()
    if len(json.dumps(value, ensure_ascii=True, allow_nan=False).encode()) > 24000:
        reject()
    for package, app in apps.items():
        keys(app, ("enabled", "profiles"))
        if "enabled" in app and type(app["enabled"]) is not bool:
            reject()
        profiles = app.get("profiles", [])
        if not isinstance(profiles, list) or len(profiles) > 4:
            reject()
        ranges = []
        for profile in profiles:
            keys(profile, ("min_version", "max_version", "aliases", "thresholds"))
            start, end = profile.get("min_version", 1), profile.get("max_version")
            if not integer(start) or end is not None and (not integer(end) or end < start):
                reject()
            if any(start <= hi and (end or MAX_VERSION) >= lo for lo, hi in ranges):
                reject()
            ranges.append((start, end or MAX_VERSION))
            aliases = profile.get("aliases", {})
            allowed = CONTRACT["apps"][package]
            keys(aliases, allowed["ids"])
            seen = set()
            for canonical, names in aliases.items():
                if not isinstance(names, list) or not 1 <= len(names) <= 8:
                    reject()
                for name in names:
                    if not isinstance(name, str) or not ID.fullmatch(name) or name in allowed["ids"] or name in seen:
                        reject()
                    seen.add(name)
            if len(seen) > 128:
                reject()
            thresholds = profile.get("thresholds", {})
            keys(thresholds, allowed["thresholds"])
            for name, setting in thresholds.items():
                _, low, high = allowed["thresholds"][name]
                if type(setting) not in (int, float) or not math.isfinite(setting) or not low <= setting <= high:
                    reject()
    return value


def envelope(release=None):
    payload = {"schema_version": 1, "revision": release.pk if release else 0,
               "min_client_version": release.min_client_version if release else CONTRACT["min_client_version"],
               "max_client_version": release.max_client_version if release else None,
               "apps": release.config.get("apps", {}) if release else {}}
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return body, '"' + hashlib.sha256(body).hexdigest() + '"'
