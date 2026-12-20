#!/usr/bin/env python3
"""Encrypted off-site disaster-recovery backups for MGS.

The normal backup path uses only the versioned public key. The private key is
read from 1Password exclusively during an isolated restore test. Archives are
uploaded to the canonical MGS-AGENTS Shared Drive and validated by metadata,
size, MD5 and SHA-256 readback.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import email.utils
import fcntl
import hashlib
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

REPO = Path("/root/mgs-agent")
CONFIG_PATH = REPO / "config/backup/mgs-offsite-backup.json"
ENV_PATH = REPO / ".env"
HERMES = Path("/root/.local/bin/hermes")
FOLDER_MIME = "application/vnd.google-apps.folder"
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive"
FULL_BACKUP_RESERVE_BYTES = 2 * 1024**3
MGS_DATA_SUFFIXES = {
    "", ".json", ".jsonl", ".db", ".sqlite", ".csv", ".tsv", ".md",
    ".txt", ".yaml", ".yml", ".toml", ".py", ".sh", ".bash", ".js",
    ".ts", ".html", ".css", ".sql", ".xml",
}
GLOBAL_SKIP_DIRS = {
    ".git", "backups", "reports", "tmp", "work", "node_modules",
    "__pycache__", ".cache", ".pytest_cache", ".mypy_cache", ".ruff_cache",
}
DATA_SKIP_PREFIXES = {
    "data/generated",
    "data/ares/creative-inventory",
    "data/ares/creative-ops/ready",
    "data/ares/creative-ops/raw",
    "data/ares/creative-ops/processed",
}
FULL_DIRS = (
    "context", "docs", "scripts", "profiles", "skills", "contracts",
    "references", "patches", "api", "tests", "config", "data", ".secrets",
)
FULL_APP_DIRS = ("apps/finance-system",)
APP_SKIP_DIRS = {"private", "node_modules", "__pycache__", ".cache", ".pytest_cache"}
FULL_FILES = ("AGENT.md", "CLAUDE.md", ".env")
QUICK_FILES = (
    "AGENT.md",
    "context/knowledge-governance.md",
    "context/mgs-os-map.md",
    "data/agent-checkpoints.json",
    "data/knowledge-registry.json",
    "data/knowledge-inbox.jsonl",
    "data/knowledge-regression-cases.json",
    "data/authorized-users.json",
    "data/infra-inventory.json",
    "logs/events-audit.jsonl",
    "config/backup/mgs-offsite-backup.json",
    "config/backup/mgs-dr-backup-public.asc",
)


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso_now() -> str:
    return utcnow().isoformat()


def load_config() -> dict[str, Any]:
    data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise RuntimeError("unsupported backup config schema")
    return data


def load_env(path: Path = ENV_PATH) -> None:
    if not path.exists():
        return
    for raw in path.read_text(errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.removeprefix("export ").split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def append_event(config: dict[str, Any], event: str, **fields: Any) -> None:
    path = Path(config["log_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"ts_utc": iso_now(), "event": event, **fields}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5_file(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def op_item(item_name: str) -> dict[str, Any]:
    load_env()
    vault = os.environ.get("OP_DEFAULT_VAULT", "MGS Conteúdo")
    proc = subprocess.run(
        ["op", "item", "get", item_name, "--vault", vault, "--format", "json"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=90,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"1Password item lookup failed for {item_name}: rc={proc.returncode}")
    return json.loads(proc.stdout)


def service_account(config: dict[str, Any]) -> dict[str, Any]:
    item = op_item(config["service_account_item"])
    for field in item.get("fields", []):
        value = field.get("value") or ""
        if "private_key" in value and "client_email" in value:
            data = json.loads(value)
            required = {"client_email", "private_key"}
            if not required.issubset(data):
                break
            return data
    raise RuntimeError("Google Drive service-account JSON not found in 1Password item")


def private_backup_key(config: dict[str, Any]) -> str:
    item = op_item(config["backup_key_item"])
    for field in item.get("fields", []):
        if field.get("label") == "private_key":
            value = field.get("value") or ""
            if value.startswith("-----BEGIN PGP PRIVATE KEY BLOCK-----"):
                return value
    raise RuntimeError("disaster-recovery private key not found in 1Password item")


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def drive_access_token(sa: dict[str, Any]) -> str:
    now = int(time.time())
    header = {"alg": "RS256", "typ": "JWT"}
    claim = {
        "iss": sa["client_email"],
        "scope": DRIVE_SCOPE,
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now,
        "exp": now + 3600,
    }
    message = (
        b64url(json.dumps(header, separators=(",", ":")).encode())
        + "."
        + b64url(json.dumps(claim, separators=(",", ":")).encode())
    ).encode()
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise RuntimeError("Google Drive service-account key is not RSA")
    signature = key.sign(message, padding.PKCS1v15(), hashes.SHA256())
    assertion = message.decode() + "." + b64url(signature)
    body = urllib.parse.urlencode(
        {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion}
    ).encode()
    request = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if not result.get("access_token"):
        raise RuntimeError("Google token response did not include access_token")
    return result["access_token"]


class Drive:
    def __init__(self, token: str):
        self.token = token

    def request(
        self,
        url: str,
        *,
        method: str = "GET",
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = 90,
    ) -> Any:
        merged = {"Authorization": "Bearer " + self.token, "User-Agent": "mgs-disaster-recovery"}
        if headers:
            merged.update(headers)
        for attempt in range(6):
            request = urllib.request.Request(url, data=data, headers=merged, method=method)
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    raw = response.read()
                    if not raw:
                        return None
                    return json.loads(raw) if "json" in response.headers.get("Content-Type", "") else raw
            except urllib.error.HTTPError as exc:
                if exc.code in {429, 500, 502, 503, 504} and attempt < 5:
                    time.sleep(min(32, 2 ** attempt))
                    continue
                detail = exc.read().decode(errors="ignore")[:500]
                raise RuntimeError(f"Drive HTTP {exc.code}: {detail}") from exc
            except (TimeoutError, urllib.error.URLError) as exc:
                if attempt < 5:
                    time.sleep(min(32, 2 ** attempt))
                    continue
                raise RuntimeError(f"Drive request failed: {type(exc).__name__}") from exc

    def metadata(self, file_id: str) -> dict[str, Any]:
        fields = "id,name,mimeType,parents,driveId,size,md5Checksum,trashed,createdTime,appProperties,capabilities(canAddChildren,canEdit)"
        query = urllib.parse.urlencode({"supportsAllDrives": "true", "fields": fields})
        return self.request(f"https://www.googleapis.com/drive/v3/files/{file_id}?{query}") or {}

    def ensure_folder(self, parent_id: str, name: str, marker: str) -> str:
        safe_name = name.replace("'", "\\'")
        q = f"'{parent_id}' in parents and mimeType='{FOLDER_MIME}' and name='{safe_name}' and trashed=false"
        params = {
            "q": q,
            "fields": "files(id,name,mimeType,parents,driveId,trashed,appProperties)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
            "pageSize": "20",
        }
        found = (self.request("https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode(params)) or {}).get("files", [])
        if len(found) > 1:
            raise RuntimeError(f"ambiguous Drive folder {name}: {len(found)} matches")
        if found:
            return found[0]["id"]
        body = {
            "name": name,
            "mimeType": FOLDER_MIME,
            "parents": [parent_id],
            "appProperties": {"mgs_dr_folder": marker},
        }
        params = {"supportsAllDrives": "true", "fields": "id,name,parents,driveId,appProperties"}
        created = self.request(
            "https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode(params),
            method="POST",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        return created["id"]

    def upload_resumable(
        self,
        parent_id: str,
        path: Path,
        *,
        tier: str,
        mode: str,
        sha256: str,
        existing_id: str | None = None,
    ) -> dict[str, Any]:
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        metadata = {
            "name": path.name,
            "parents": [parent_id],
            "appProperties": {
                "mgs_dr": "true",
                "tier": tier,
                "mode": mode,
                "sha256": sha256,
            },
        }
        if existing_id:
            before=self.metadata(existing_id)
            if before.get('parents')!=[parent_id] or before.get('driveId') or before.get('name')!=path.name or before.get('mimeType')!='application/pgp-encrypted' or int(before.get('size') or 0)!=0:
                raise RuntimeError('private backup slot pre-upload binding mismatch')
            metadata.pop('parents')
        params = {
            "uploadType": "resumable",
            "supportsAllDrives": "true",
            "fields": "id,name,size,md5Checksum,parents,driveId,trashed,createdTime,appProperties",
        }
        headers = {
            "Authorization": "Bearer " + self.token,
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": mime,
            "X-Upload-Content-Length": str(path.stat().st_size),
            "User-Agent": "mgs-disaster-recovery",
        }
        request = urllib.request.Request(
            "https://www.googleapis.com/upload/drive/v3/files" + ('/'+existing_id if existing_id else '') + "?" + urllib.parse.urlencode(params),
            data=json.dumps(metadata).encode(),
            headers=headers,
            method="PATCH" if existing_id else "POST",
        )
        with urllib.request.urlopen(request, timeout=90) as response:
            session_url = response.headers["Location"]
        size = path.stat().st_size
        chunk_size = 8 * 1024 * 1024
        sent = 0
        final: dict[str, Any] | None = None

        def committed(headers, lower, upper):
            value = headers.get("Range", "")
            match = re.fullmatch(r"bytes=0-([0-9]+)", value)
            offset = int(match.group(1)) + 1 if match else 0
            if (value and not match) or not lower <= offset <= upper:
                raise RuntimeError("Drive resumable status has invalid committed range")
            return offset

        def cooldown(headers, attempt):
            value = headers.get("Retry-After", "")
            if value:
                try:
                    delay = float(value)
                except ValueError:
                    delay = (email.utils.parsedate_to_datetime(value) - utcnow()).total_seconds()
                if delay > 60:
                    raise RuntimeError(f"Drive upload cooldown pending; Retry-After={value}")
            else:
                delay = min(32, 2 ** attempt)
            time.sleep(max(0, delay))

        stalled = 0
        with path.open("rb") as fh:
            while sent < size:
                fh.seek(sent)
                chunk = fh.read(chunk_size)
                start = sent
                end = sent + len(chunk) - 1
                chunk_headers = {
                    "Content-Type": mime,
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {start}-{end}/{size}",
                }
                chunk_request = urllib.request.Request(session_url, data=chunk, headers=chunk_headers, method="PUT")
                try:
                    with urllib.request.urlopen(chunk_request, timeout=300) as response:
                        raw = response.read()
                        final = json.loads(raw)
                        sent = size
                except urllib.error.HTTPError as exc:
                    if exc.code == 308:
                        sent = committed(exc.headers, start, end + 1)
                    elif exc.code in {429, 500, 502, 503, 504}:
                        sent, final = self._reconcile_upload(session_url, size, start, end + 1, cooldown, committed, exc.headers)
                    else:
                        raise RuntimeError(f"Drive upload HTTP {exc.code}; session requires reconciliation") from None
                except (TimeoutError, urllib.error.URLError):
                    sent, final = self._reconcile_upload(session_url, size, start, end + 1, cooldown, committed, {})
                stalled = stalled + 1 if sent == start else 0
                if stalled >= 5:
                    raise RuntimeError("Drive upload made no progress after five reconciled attempts")
        if not final:
            raise RuntimeError("Drive resumable upload ended without final metadata")
        return final

    def _reconcile_upload(self, session_url, size, lower, upper, cooldown, committed, headers):
        """Probe the SAME session after an ambiguous PUT; never replay blindly."""
        for attempt in range(5):
            cooldown(headers, attempt)
            probe = urllib.request.Request(session_url, data=b"", method="PUT", headers={
                "Content-Length": "0", "Content-Range": f"bytes */{size}",
            })
            try:
                with urllib.request.urlopen(probe, timeout=90) as response:
                    return size, json.loads(response.read())
            except urllib.error.HTTPError as exc:
                if exc.code == 308:
                    return committed(exc.headers, lower, upper), None
                if exc.code not in {429, 500, 502, 503, 504}:
                    raise RuntimeError(f"Drive upload status HTTP {exc.code}; no replay") from None
                headers = exc.headers
            except (TimeoutError, urllib.error.URLError):
                headers = {}
        raise RuntimeError("Drive upload status unavailable after five probes; no replay")

    def download(self, file_id: str, output: Path) -> None:
        url = f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true"
        request = urllib.request.Request(
            url,
            headers={"Authorization": "Bearer " + self.token, "User-Agent": "mgs-disaster-recovery"},
        )
        with urllib.request.urlopen(request, timeout=300) as response, output.open("wb") as fh:
            shutil.copyfileobj(response, fh, length=1024 * 1024)

    def list_managed(self, parent_id: str) -> list[dict[str, Any]]:
        q = f"'{parent_id}' in parents and trashed=false and appProperties has {{ key='mgs_dr' and value='true' }}"
        params = {
            "q": q,
            "fields": "files(id,name,size,md5Checksum,parents,driveId,trashed,createdTime,appProperties)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
            "pageSize": "1000",
            "orderBy": "createdTime desc",
        }
        return (self.request("https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode(params)) or {}).get("files", [])

    def trash(self, file_id: str) -> dict[str, Any]:
        params = {"supportsAllDrives": "true", "fields": "id,name,trashed,appProperties"}
        return self.request(
            f"https://www.googleapis.com/drive/v3/files/{file_id}?" + urllib.parse.urlencode(params),
            method="PATCH",
            data=b'{"trashed":true}',
            headers={"Content-Type": "application/json"},
        ) or {}


def classify_full_tier(now: dt.datetime) -> str:
    if now.day == 1:
        return "monthly"
    if now.weekday() == 6:
        return "weekly"
    return "daily"


def safe_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"corrupt zip member: {bad}")
        for member in archive.infolist():
            target = Path(member.filename)
            if target.is_absolute() or ".." in target.parts:
                raise RuntimeError(f"unsafe zip member: {member.filename}")


def archive_write_if_present(archive: zipfile.ZipFile, source: Path, arcname: str) -> bool:
    """Archive a live file, tolerating deletion after inventory enumeration."""
    try:
        archive.write(source, arcname)
    except FileNotFoundError:
        if not source.exists():
            return False
        raise
    return True


QUICK_PROFILE_ENTRIES = (
    "state.db", "config.yaml", ".env", "auth.json", "cron", "channel_directory.json",
    "channel_aliases.json", "pairing", "platforms/pairing", "projects.db",
    "response_store.db", "memory_store.db", "verification_evidence.db", "kanban",
    "sessions", "memories",
)
PROFILE_SKIP_DIRS = {
    "home", "lsp", "bin", "cache", "logs", "artifacts", "browser-profiles",
    "browser-profile-backups", "state-snapshots", "backups", "checkpoints",
    "node_modules", "__pycache__", ".cache", ".git",
}


def iter_profile_files(profile: str, mode: str) -> Iterable[tuple[Path, Path]]:
    home = Path("/root/.hermes/profiles") / profile
    if not home.is_dir():
        raise RuntimeError(f"Hermes profile home is missing: {profile}")
    candidates: list[Path] = []
    if mode == "quick":
        roots = [home / rel for rel in QUICK_PROFILE_ENTRIES]
    else:
        roots = [home]
    for root in roots:
        if root.is_file():
            candidates.append(root)
            continue
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            current = Path(dirpath)
            dirnames[:] = [name for name in dirnames if name not in PROFILE_SKIP_DIRS]
            for filename in filenames:
                candidates.append(current / filename)
    seen: set[Path] = set()
    for path in candidates:
        if not path.is_file() or path.is_symlink() or path in seen:
            continue
        if path.name.endswith((".db-wal", ".db-shm", ".db-journal", ".pyc", ".pyo")):
            continue
        seen.add(path)
        yield path, path.relative_to(home)


def run_hermes_backup(profile: str, mode: str, output: Path) -> dict[str, Any]:
    rows = list(iter_profile_files(profile, mode))
    with tempfile.TemporaryDirectory(prefix=f"mgs-profile-{profile}-", dir=str(output.parent)) as raw:
        scratch = Path(raw)
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for source, rel in rows:
                if source.suffix == ".db":
                    snapshot = scratch / (hashlib.sha256(str(source).encode()).hexdigest() + ".db")
                    try:
                        sqlite_snapshot(source, snapshot)
                        archive.write(snapshot, rel.as_posix())
                    finally:
                        snapshot.unlink(missing_ok=True)
                else:
                    archive_write_if_present(archive, source, rel.as_posix())
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"Hermes backup did not create {output}")
    safe_zip(output)
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
    markers = {Path(name).name for name in names}
    if not markers.intersection({"config.yaml", "state.db", ".env"}):
        raise RuntimeError(f"Hermes backup for {profile} has no expected state marker")
    return {
        "component": f"hermes-{profile}",
        "filename": output.name,
        "size_bytes": output.stat().st_size,
        "sha256": sha256_file(output),
        "member_count": len(names),
    }


def is_skipped_rel(rel: Path) -> bool:
    parts = rel.parts
    if any(part in GLOBAL_SKIP_DIRS for part in parts):
        return True
    posix = rel.as_posix()
    if any(posix == prefix or posix.startswith(prefix + "/") for prefix in DATA_SKIP_PREFIXES):
        return True
    if rel.name.startswith(".env.bak"):
        return True
    if rel.suffix in {".pyc", ".pyo", ".log"}:
        return True
    return False


def iter_mgs_files(mode: str) -> Iterable[tuple[Path, Path]]:
    seen: set[Path] = set()
    forced: set[Path] = set()
    if mode == "quick":
        candidates = [REPO / rel for rel in QUICK_FILES]
    else:
        candidates = [REPO / rel for rel in FULL_FILES]
        for dirname in FULL_DIRS:
            root = REPO / dirname
            if not root.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                current = Path(dirpath)
                rel_dir = current.relative_to(REPO)
                dirnames[:] = [
                    name for name in dirnames
                    if not is_skipped_rel(rel_dir / name)
                ]
                for filename in filenames:
                    candidates.append(current / filename)
        for dirname in FULL_APP_DIRS:
            root = REPO / dirname
            if not root.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                current = Path(dirpath)
                dirnames[:] = [name for name in dirnames if name not in APP_SKIP_DIRS]
                for filename in filenames:
                    candidates.append(current / filename)
        registry_path = REPO / "data/knowledge-registry.json"
        if registry_path.is_file():
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            entries = registry if isinstance(registry, list) else registry.get("entries", registry.get("items", []))
            for entry in entries:
                source = str(entry.get("canonical_source") or "")
                source_path = Path(source)
                candidate = source_path if source_path.is_absolute() else REPO / source_path
                if candidate.is_symlink():
                    continue
                path = candidate.resolve()
                try:
                    relative = path.relative_to(REPO.resolve())
                except ValueError:
                    continue
                registered_report = "reports" in relative.parts[:-1]
                registered_plugin_readme = (
                    len(relative.parts) == 3 and relative.parts[0] == "plugins"
                    and relative.name == "README.md"
                )
                if not (registered_report or registered_plugin_readme):
                    continue
                if path.is_file() and not path.is_symlink() and path.suffix.lower() in {".md", ".json", ".txt"} and path.stat().st_size <= 10 * 1024 * 1024:
                    candidates.append(path)
                    forced.add(path)
        candidates.append(REPO / "logs/events-audit.jsonl")
    for path in candidates:
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(REPO)
        if is_skipped_rel(rel) and path not in forced:
            continue
        if rel.parts and rel.parts[0] == "data" and rel.suffix.lower() not in MGS_DATA_SUFFIXES:
            continue
        if path in seen:
            continue
        seen.add(path)
        yield path, Path("mgs-agent") / rel


def sqlite_snapshot(src: Path, dst: Path) -> None:
    source = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    target = sqlite3.connect(dst)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()


def add_runtime_metadata(archive: zipfile.ZipFile) -> None:
    cron = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False).stdout
    archive.writestr("mgs-agent/runtime/root.crontab", cron)
    unit_dir = Path("/etc/systemd/system")
    patterns = ("zeus*.service", "atena*.service", "ares*.service", "mgs*.service")
    units: set[Path] = set()
    for pattern in patterns:
        units.update(unit_dir.glob(pattern))
    for unit in sorted(units):
        if unit.is_file() and not unit.is_symlink():
            archive_write_if_present(archive, unit, "mgs-agent/runtime/systemd/" + unit.name)


def validate_mgs_archive_sources(path: Path) -> None:
    """Check the frozen knowledge references against the component, not the VPS."""
    prefix = "mgs-agent/"
    stores = (
        ("data/knowledge-registry.json", "entries", "canonical_source"),
        ("data/knowledge-regression-cases.json", "cases", "source"),
    )
    with zipfile.ZipFile(path) as archive:
        members = {member.filename for member in archive.infolist() if not member.is_dir()}
        missing: set[str] = set()
        for filename, rows_key, source_key in stores:
            member = prefix + filename
            if member not in members:
                missing.add(filename)
                continue
            for row in json.loads(archive.read(member))[rows_key]:
                source = row[source_key]
                if re.match(r"^[a-z][a-z0-9+.-]*:", source, re.IGNORECASE):
                    continue
                relative = Path(source)
                if relative.is_absolute():
                    if not relative.is_relative_to(REPO):
                        continue  # Other components and live paths are not certified here.
                    relative = relative.relative_to(REPO)
                if ".." in relative.parts or prefix + relative.as_posix() not in members:
                    missing.add(relative.as_posix())
        if missing:
            sample = ", ".join(sorted(missing)[:3])[:320]
            raise RuntimeError(f"MGS archive missing {len(missing)} repository knowledge source(s): {sample}")


def build_mgs_zip(mode: str, output: Path, scratch: Path) -> dict[str, Any]:
    entries = list(iter_mgs_files(mode))
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for source, arcname in entries:
            if source.suffix.lower() in {".db", ".sqlite"}:
                snapshot = scratch / (hashlib.sha256(str(source).encode()).hexdigest() + source.suffix)
                try:
                    sqlite_snapshot(source, snapshot)
                    archive.write(snapshot, arcname.as_posix())
                finally:
                    snapshot.unlink(missing_ok=True)
            else:
                archive_write_if_present(archive, source, arcname.as_posix())
        add_runtime_metadata(archive)
        git_head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False
        ).stdout.strip()
        archive.writestr(
            "mgs-agent/runtime/backup-source.json",
            json.dumps({"created_at_utc": iso_now(), "mode": mode, "git_head": git_head}, indent=2) + "\n",
        )
    safe_zip(output)
    if mode == "full":
        validate_mgs_archive_sources(output)
    return {
        "component": "mgs-agent",
        "filename": output.name,
        "size_bytes": output.stat().st_size,
        "sha256": sha256_file(output),
        "member_count": len(entries) + 2,
    }


def op_field(item_name: str, field_name: str) -> str:
    item = op_item(item_name)
    for field in item.get("fields", []):
        if field.get("label") == field_name or field.get("id") == field_name:
            value = str(field.get("value") or "")
            if value:
                return value
    raise RuntimeError(f"1Password field unavailable: {item_name}/{field_name}")


def runcloud_ssh(command: str, *, stdin_path: Path | None = None, stdout_path: Path | None = None, timeout: int = 600) -> subprocess.CompletedProcess[bytes]:
    password = op_field("Runcloud Server 01 - 162.55.28.178- zeus Acesso", "password")
    read_fd, write_fd = os.pipe()
    os.write(write_fd, (password + "\n").encode())
    os.close(write_fd)
    source_file = stdin_path.open("rb") if stdin_path else None
    target_file = stdout_path.open("wb") if stdout_path else None
    try:
        process = subprocess.run(
            ["sshpass", "-d", str(read_fd), "ssh", "-o", "StrictHostKeyChecking=yes", "-o", "UserKnownHostsFile=/root/.ssh/known_hosts_mgs", "-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no", "-o", "ConnectTimeout=20", "zeus@162.55.28.178", command],
            pass_fds=(read_fd,), stdin=source_file or subprocess.DEVNULL, stdout=target_file or subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False,
        )
    finally:
        os.close(read_fd)
        if source_file:
            source_file.close()
        if target_file:
            target_file.close()
    if process.returncode != 0:
        raise RuntimeError(f"RunCloud SSH operation failed: rc={process.returncode}")
    return process


def finance_dump_component(output: Path) -> dict[str, Any]:
    dump = "sudo -n -u mgs_pg env LD_LIBRARY_PATH=/opt/mgs-postgresql18/usr/lib/x86_64-linux-gnu /opt/mgs-postgresql18/usr/lib/postgresql/18/bin/pg_dump -h /run/mgs-postgresql18 -U mgs_pg -Fc mgs_finance"
    runcloud_ssh(dump, stdout_path=output, timeout=900)
    os.chmod(output, 0o600)
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("finance PostgreSQL dump was not created")
    restore = "sudo -n -u mgs_pg env LD_LIBRARY_PATH=/opt/mgs-postgresql18/usr/lib/x86_64-linux-gnu /opt/mgs-postgresql18/usr/lib/postgresql/18/bin/pg_restore --list"
    listing = runcloud_ssh(restore, stdin_path=output, timeout=300).stdout.decode(errors="replace")
    if not listing.strip():
        raise RuntimeError("finance PostgreSQL dump archive list is empty")
    return {"component": "finance-postgresql", "filename": output.name, "format": "postgres-custom", "size_bytes": output.stat().st_size, "sha256": sha256_file(output), "restore_list_lines": len(listing.splitlines())}


FINANCE_INFRA_PATHS = (
    "etc/systemd/system/mgs-finance-dash.service",
    "etc/systemd/system/mgs-finance-dash.socket",
    "etc/systemd/system/mgs-postgresql18.service",
    "etc/nginx-rc/conf.d/mgs-finance-dash.conf",
    "etc/nginx-rc/conf.d/mgs-finance-dash.d/main.conf",
    "etc/nginx-rc/conf.d/mgs-finance-dash.d/headers.conf",
    "etc/nginx-rc/conf.d/mgs-finance-dash.d/proxy.conf",
    "etc/nginx-rc/conf.d/mgs-finance-dash.d/server.crt",
    "etc/nginx-rc/conf.d/mgs-finance-dash.d/server.key",
    "etc/nginx-rc/conf.d/mgs-finance-dash.domains.d/dash.mgsdigitalcorp.com.conf",
    "etc/nginx-rc/extra.d/mgs-finance-dash.location.main-before.access-gate.conf",
    "etc/nginx-rc/extra.d/mgs-finance-dash.location.main-before.origin-gate.conf",
    "home/mgsfinance/.config/finance/auth.json",
    "var/lib/mgs-postgresql18/data/postgresql.conf",
    "var/lib/mgs-postgresql18/data/postgresql.auto.conf",
    "var/lib/mgs-postgresql18/data/pg_hba.conf",
    "var/lib/mgs-postgresql18/data/pg_ident.conf",
)


def safe_tar(path: Path) -> list[str]:
    names: list[str] = []
    with tarfile.open(path, "r:gz") as archive:
        for member in archive.getmembers():
            pure = PurePosixPath(member.name)
            if pure.is_absolute() or ".." in pure.parts or member.issym() or member.islnk() or member.isdev() or not (member.isfile() or member.isdir()):
                raise RuntimeError("unsafe disaster-recovery tar member")
            names.append(member.name)
    return names


def finance_infra_component(output: Path) -> dict[str, Any]:
    files = " ".join(FINANCE_INFRA_PATHS)
    runcloud_ssh(f"sudo -n tar -C / --numeric-owner -czf - {files}", stdout_path=output, timeout=300)
    os.chmod(output, 0o600)
    names = safe_tar(output)
    if set(names) != set(FINANCE_INFRA_PATHS):
        raise RuntimeError("finance infrastructure archive member mismatch")
    return {"component": "finance-infrastructure", "filename": output.name, "format": "tar-gzip", "size_bytes": output.stat().st_size, "sha256": sha256_file(output), "member_count": len(names)}


def validate_restore_database_name(name: str) -> str:
    if not re.fullmatch(r"mgs_finance_dr_[a-z0-9_]{8,64}", name or ""):
        raise ValueError("invalid isolated finance restore database name")
    return name


def materialize_finance_restore(dump_path: Path, database: str, *, drop_after_success: bool) -> dict[str, Any]:
    database = validate_restore_database_name(database)
    pg = "sudo -n -u mgs_pg env LD_LIBRARY_PATH=/opt/mgs-postgresql18/usr/lib/x86_64-linux-gnu"
    bin_dir = "/opt/mgs-postgresql18/usr/lib/postgresql/18/bin"
    socket = "/run/mgs-postgresql18"
    exists = runcloud_ssh(f"{pg} {bin_dir}/psql -h {socket} -d postgres -Atqc \"SELECT 1 FROM pg_database WHERE datname='{database}'\"").stdout.decode().strip()
    if exists:
        raise RuntimeError("isolated finance restore database already exists")
    runcloud_ssh(f"{pg} {bin_dir}/createdb -h {socket} -T template0 {database}")
    try:
        runcloud_ssh(f"{pg} {bin_dir}/pg_restore --exit-on-error --no-owner --no-privileges -h {socket} -d {database}", stdin_path=dump_path, timeout=900)
        sql = "SELECT json_build_object('scenarios',(SELECT count(*) FROM scenarios),'source_cells',(SELECT count(*) FROM source_cells),'audit_events',(SELECT count(*) FROM audit_events),'finance_ledger',(SELECT count(*) FROM finance_ledger))"
        raw = runcloud_ssh(f"{pg} {bin_dir}/psql -h {socket} -d {database} -Atqc \"{sql}\"").stdout.decode().strip()
        counts = json.loads(raw)
        if any(int(counts.get(key, 0)) <= 0 for key in ("scenarios", "source_cells", "audit_events")) or int(counts.get("finance_ledger", -1)) < 0:
            raise RuntimeError("isolated finance restore has an invalid required-table count")
    except Exception:
        raise RuntimeError(f"isolated finance restore failed; database retained for investigation: {database}") from None
    dropped = False
    if drop_after_success:
        runcloud_ssh(f"{pg} {bin_dir}/dropdb --force -h {socket} {database}")
        verify = runcloud_ssh(f"{pg} {bin_dir}/psql -h {socket} -d postgres -Atqc \"SELECT 1 FROM pg_database WHERE datname='{database}'\"").stdout.decode().strip()
        if verify:
            raise RuntimeError("isolated finance restore database drop readback failed")
        dropped = True
    return {"database": database, "counts": counts, "dropped_after_success": dropped, "production_database_untouched": True}


class FullBackupSpaceError(RuntimeError):
    """Not enough local staging space to proceed with the full backup."""


def require_full_backup_space(path: Path, stage: str, pending_bytes: int) -> None:
    available = shutil.disk_usage(path).free
    required = pending_bytes + FULL_BACKUP_RESERVE_BYTES
    if available < required:
        raise FullBackupSpaceError(
            f"full backup staging: insufficient space before {stage}; "
            f"available_bytes={available}, estimated_required_bytes={required}, "
            f"reserve_bytes={FULL_BACKUP_RESERVE_BYTES}, path={path}"
        )


def full_backup_previous_peak(config: dict[str, Any]) -> int | None:
    """Estimate the simultaneous footprint from the most recent complete full receipt."""
    receipt = state_load(config)["last_success"].get("full")
    if not isinstance(receipt, dict) or receipt.get("status") != "PASS" or receipt.get("mode") != "full":
        return None
    bundle = receipt.get("bundle")
    if not isinstance(bundle, dict):
        return None
    components = bundle.get("components")
    if not isinstance(components, list) or len(components) != len(config["profiles"]) + 3:
        return None
    sizes = [item.get("size_bytes") for item in components if isinstance(item, dict)]
    if len(sizes) != len(components):
        return None
    parts = [*sizes, bundle.get("bundle_size_bytes"), receipt.get("remote_size_bytes")]
    peak = 0
    for part in parts:
        if type(part) is not int or part <= 0:
            return None
        peak += part
    return peak


def build_bundle(mode: str, work: Path, config: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
    components: list[dict[str, Any]] = []
    component_paths: list[Path] = []
    for profile in config["profiles"]:
        path = work / f"hermes-{profile}-{mode}.zip"
        components.append(run_hermes_backup(profile, mode, path))
        component_paths.append(path)
    mgs_zip = work / f"mgs-agent-{mode}.zip"
    components.append(build_mgs_zip(mode, mgs_zip, work))
    component_paths.append(mgs_zip)
    if mode == "full":
        finance_infra = work / "finance-infrastructure.tar.gz"
        components.append(finance_infra_component(finance_infra))
        component_paths.append(finance_infra)
        finance_dump = work / "finance-postgresql.dump"
        components.append(finance_dump_component(finance_dump))
        component_paths.append(finance_dump)
    manifest = {
        "schema_version": 1,
        "created_at_utc": iso_now(),
        "mode": mode,
        "profiles": config["profiles"],
        "components": components,
    }
    bundle = work / f"mgs-dr-{mode}-bundle.zip"
    if mode == "full":
        # Components already occupy space: only the stored ZIP and ciphertext
        # still need allocation. The reserve also covers ZIP/GPG overhead.
        require_full_backup_space(work, "bundle assembly", 2 * sum(path.stat().st_size for path in component_paths))
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_STORED) as archive:
        for component in component_paths:
            archive.write(component, component.name)
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    safe_zip(bundle)
    manifest["bundle_size_bytes"] = bundle.stat().st_size
    manifest["bundle_sha256"] = sha256_file(bundle)
    return bundle, manifest


def encrypt_bundle(bundle: Path, output: Path, config: dict[str, Any], work: Path) -> str:
    public_key = Path(config["public_key_path"])
    if not public_key.is_file():
        raise RuntimeError("versioned disaster-recovery public key is missing")
    gnupg = work / "gnupg-public"
    gnupg.mkdir(mode=0o700)
    subprocess.run(["gpg", "--homedir", str(gnupg), "--batch", "--import", str(public_key)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    listing = subprocess.run(
        ["gpg", "--homedir", str(gnupg), "--batch", "--with-colons", "--list-keys"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    ).stdout
    fingerprint = next((line.split(":")[9] for line in listing.splitlines() if line.startswith("fpr:")), "")
    if len(fingerprint) != 40:
        raise RuntimeError("could not resolve disaster-recovery public-key fingerprint")
    subprocess.run(
        [
            "gpg", "--homedir", str(gnupg), "--batch", "--yes", "--trust-model", "always",
            "--recipient", fingerprint, "--output", str(output), "--encrypt", str(bundle),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=True,
    )
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("GPG did not create encrypted archive")
    return fingerprint


def drive_client(config: dict[str, Any]) -> Drive:
    return Drive(drive_access_token(service_account(config)))


def validate_drive_root(drive: Drive, config: dict[str, Any]) -> dict[str, Any]:
    meta = drive.metadata(config["drive_root_id"])
    if meta.get("driveId") != config["drive_root_id"] or meta.get("trashed") is True:
        raise RuntimeError("configured backup destination is not the canonical live Shared Drive")
    if not (meta.get("capabilities") or {}).get("canAddChildren"):
        raise RuntimeError("Drive credential cannot add backup children")
    return meta


def state_load(config: dict[str, Any]) -> dict[str, Any]:
    path = Path(config["state_path"])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        data = {"schema_version": 1, "last_success": {}, "last_restore_test": {}}
    data.setdefault("schema_version", 1)
    data.setdefault("last_success", {})
    data.setdefault("last_restore_test", {})
    return data


def apply_retention(drive: Drive, folder_id: str, keep: int) -> list[str]:
    files = sorted(drive.list_managed(folder_id), key=lambda row: row.get("createdTime", ""), reverse=True)
    trashed: list[str] = []
    for row in files[keep:]:
        if (row.get("appProperties") or {}).get("mgs_dr") != "true":
            continue
        result = drive.trash(row["id"])
        if result.get("trashed") is not True:
            raise RuntimeError(f"Drive retention readback failed for {row['id']}")
        trashed.append(row["id"])
    return trashed


# Hourly :23 overlapped the daily 04:15 run for about 1854s on 2026-12-18.
# Allow a 35-minute wait while leaving 25 minutes in the native 3600s
# window for quick collection, encryption, upload, full-stream check and ACK.
QUICK_LOCK_WAIT_SECONDS = 2100.0


def acquire_lock(config: dict[str, Any], *, timeout_seconds: float = 1800.0):
    """Wait for the shared backup/restore lock, without taking over its owner."""
    if timeout_seconds < 0:
        raise ValueError("lock timeout must be non-negative")
    path = Path(config["lock_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a")
    deadline = time.monotonic() + timeout_seconds
    try:
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return handle
            except BlockingIOError as exc:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeError(
                        "another MGS off-site backup or restore is already running "
                        f"(lock wait exceeded {timeout_seconds:g}s)"
                    ) from exc
                time.sleep(min(1.0, remaining))
    except BaseException:
        handle.close()
        raise


def backup(mode: str, *, apply_retention_policy: bool = True, private_archive_canary: bool = False) -> dict[str, Any]:
    config = load_config()
    lock = (acquire_lock(config, timeout_seconds=QUICK_LOCK_WAIT_SECONDS)
            if mode == "quick" else acquire_lock(config))
    started = time.monotonic()
    try:
        now = utcnow()
        tier = "hourly" if mode == "quick" else classify_full_tier(now)
        staging = REPO / "tmp"
        if mode == "full":
            estimate = full_backup_previous_peak(config)
            if estimate is not None:
                require_full_backup_space(staging, "component collection", estimate)
        with tempfile.TemporaryDirectory(prefix="mgs-dr-backup-", dir=str(staging)) as tmpdir:
            work = Path(tmpdir)
            bundle, manifest = build_bundle(mode, work, config)
            stamp = now.strftime("%Y%m%dT%H%M%SZ")
            encrypted = work / f"mgs-dr-{tier}-{stamp}.zip.gpg"
            if mode == "full":
                require_full_backup_space(work, "encryption", bundle.stat().st_size)
            fingerprint = encrypt_bundle(bundle, encrypted, config, work)
            encrypted_sha = sha256_file(encrypted)
            encrypted_md5 = md5_file(encrypted)
            drive = drive_client(config)
            import mgs_private_backup_upload as private_archive
            direct=private_archive.destination(drive,tier,canary=private_archive_canary)
            if private_archive_canary and not direct:raise RuntimeError('private backup canary is not prepared')
            if direct:
                root_meta=direct['root'];tier_folder=direct['parent_id'];slot=private_archive.reserve_slot(tier_folder,encrypted,tier,mode,encrypted_sha,encrypted_md5,canary=private_archive_canary)
                uploaded=drive.upload_resumable(tier_folder,encrypted,tier=tier,mode=mode,sha256=encrypted_sha,existing_id=slot)
            else:
                root_meta = validate_drive_root(drive, config)
                import ares_archive_locations as archive_locations
                if archive_locations.active():raise RuntimeError('archive direct upload required after whole-Drive cutover; no Shared Drive fallback')
                dr_root = drive.ensure_folder(config["drive_root_id"], config["drive_folder_name"], "root")
                tier_folder = drive.ensure_folder(dr_root, tier, tier)
                uploaded = drive.upload_resumable(tier_folder, encrypted, tier=tier, mode=mode, sha256=encrypted_sha)
            readback = drive.metadata(uploaded["id"])
            if readback.get("parents") != [tier_folder] or (bool(readback.get('driveId')) if direct else readback.get("driveId") != config["drive_root_id"]):
                raise RuntimeError("Drive upload placement readback mismatch")
            if int(readback.get("size") or 0) != encrypted.stat().st_size:
                raise RuntimeError("Drive upload size readback mismatch")
            if readback.get("md5Checksum") != encrypted_md5:
                raise RuntimeError("Drive upload MD5 readback mismatch")
            if (readback.get("appProperties") or {}).get("sha256") != encrypted_sha:
                raise RuntimeError("Drive upload SHA-256 property readback mismatch")
            if direct:
                import ares_archive_bridge as archive_bridge
                verifier=archive_bridge.Drive();hashes=verifier.hashes(uploaded['id'])
                if hashes!={'size':str(encrypted.stat().st_size),'md5':encrypted_md5,'sha256':encrypted_sha}:raise RuntimeError('private backup independent SA stream mismatch')
            trashed = apply_retention(drive, tier_folder, int(config["retention_count"][tier])) if apply_retention_policy and not direct else []
            result = {
                "status": "PASS",
                "mode": mode,
                "tier": tier,
                "created_at_utc": iso_now(),
                "duration_seconds": round(time.monotonic() - started, 3),
                "remote_file_id": readback["id"],
                "remote_name": readback["name"],
                "remote_size_bytes": int(readback["size"]),
                "encrypted_sha256": encrypted_sha,
                "encrypted_md5": encrypted_md5,
                "public_key_fingerprint": fingerprint,
                "drive_id": root_meta.get("driveId"),
                "storage_backend": "private_owner_slot_sa_upload" if direct else "canonical_shared_drive",
                "archive_root_id": root_meta['id'] if direct else None,
                "tier_folder_id": tier_folder,
                "retention_trashed_count": len(trashed),
                "retention_applied": bool(apply_retention_policy and not direct),
                "archive_retention_preview_only": bool(direct),
                "archive_sha256_stream_verified": bool(direct),
                "bundle": manifest,
            }
            if direct:result['archive_native_ack']=private_archive.publish_ack(result)
            state = state_load(config)
            state["last_success"][mode] = result
            state["updated_at_utc"] = iso_now()
            atomic_json(Path(config["state_path"]), state)
            append_event(config, "backup_success", mode=mode, tier=tier, remote_file_id=readback["id"], size_bytes=int(readback["size"]), sha256=encrypted_sha, retention_trashed_count=len(trashed))
            return result
    except Exception as exc:
        append_event(config, "backup_failure", mode=mode, error_type=type(exc).__name__, error=str(exc)[:500])
        raise
    finally:
        lock.close()


def finalize_direct_backup(remote_id: str, expected_name: str) -> dict[str, Any]:
    """Resume verification/ACK only; never upload or create another snapshot."""
    import mgs_private_backup_upload as private_archive
    import mgs_backup_automation as automation
    import ares_archive_bridge as bridge
    config = load_config()
    lock = acquire_lock(config, timeout_seconds=0)
    started = time.monotonic()
    try:
        plan = bridge.read_json(automation.PLAN)
        binding = private_archive.contract()
        journal = bridge.read_json(private_archive.HOME / 'slots-journal.json', {})
        rows = [v for v in journal.get('intents', {}).values() if v.get('id') == remote_id]
        if len(rows) != 1 or not binding or not isinstance(plan, dict):
            raise RuntimeError('exact existing direct backup slot required')
        row = rows[0]['binding']
        private_archive.validate_slot(row, plan, binding)
        if row['name'] != expected_name or row['mode'] != 'quick' or row.get('canary') is not False:
            raise RuntimeError('backup finalization scope mismatch')
        drive = bridge.Drive(True)
        meta = drive.meta(remote_id)
        bridge.require_publisher(meta, bridge.CANONICAL_SA)
        if (meta.get('trashed') is not False or meta.get('driveId')
                or meta.get('parents') != [row['parent_id']] or meta.get('name') != expected_name
                or str(meta.get('size')) != str(row['size'])
                or meta.get('md5Checksum') != row['md5'] or meta.get('sha256Checksum') != row['sha256']):
            raise RuntimeError('existing backup native bytes mismatch; no upload replay')
        hashes = drive.hashes(remote_id)
        if hashes != {'size': str(row['size']), 'md5': row['md5'], 'sha256': row['sha256']}:
            raise RuntimeError('existing backup independent full-stream mismatch')
        result = {
            'status': 'PASS', 'mode': 'quick', 'tier': 'hourly',
            'created_at_utc': meta['createdTime'], 'verified_at_utc': iso_now(),
            'remote_file_id': remote_id, 'remote_name': expected_name,
            'remote_size_bytes': row['size'], 'encrypted_md5': row['md5'],
            'encrypted_sha256': row['sha256'], 'drive_id': None,
            'storage_backend': 'private_owner_slot_sa_upload',
            'archive_root_id': plan['archiveRootId'], 'tier_folder_id': row['parent_id'],
            'retention_applied': False, 'retention_trashed_count': 0,
            'archive_retention_preview_only': True, 'archive_sha256_stream_verified': True,
            'recovery': 'same_snapshot_existing_upload_finalized',
            'bundle_manifest': 'preserved_inside_original_ciphertext_not_reopened',
            'duration_seconds': round(time.monotonic() - started, 3),
        }
        result['archive_native_ack'] = private_archive.publish_ack(result)
        ack = json.loads(drive.raw(result['archive_native_ack']['file_id']))
        if ack.get('file_id') != remote_id or ack.get('sha256') != row['sha256'] or ack.get('status') != 'verified':
            raise RuntimeError('finalized backup ACK GET mismatch')
        state = state_load(config)
        state.setdefault('recovered_occurrences', {})[remote_id] = result
        prior = state['last_success'].get('quick') or {}
        if not prior.get('created_at_utc') or parse_iso(prior['created_at_utc']) < parse_iso(result['created_at_utc']):
            state['last_success']['quick'] = result
        state['updated_at_utc'] = iso_now()
        atomic_json(Path(config['state_path']), state)
        append_event(config, 'backup_finalization_recovered', remote_file_id=remote_id,
                     ack_id=result['archive_native_ack']['file_id'], sha256=row['sha256'],
                     same_snapshot=True, upload_replayed=False)
        return result
    finally:
        lock.close()


def safe_extract(archive: zipfile.ZipFile, destination: Path) -> None:
    destination = destination.resolve()
    for member in archive.infolist():
        target = (destination / member.filename).resolve()
        try:
            target.relative_to(destination)
        except ValueError as exc:
            raise RuntimeError(f"unsafe restore member: {member.filename}") from exc
    archive.extractall(destination)


def sqlite_check(path: Path, *, repair_derived_fts: bool = False) -> list[str]:
    connection = sqlite3.connect(path if repair_derived_fts else f"file:{path}?mode=ro", uri=not repair_derived_fts)
    repaired: list[str] = []
    try:
        row = connection.execute("PRAGMA quick_check").fetchone()
        result = row[0] if row else "missing quick_check result"
        if result == "ok":
            return repaired
        if repair_derived_fts and "malformed inverted index for FTS5 table" in result:
            tables = [
                record[0]
                for record in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' "
                    "AND sql LIKE 'CREATE VIRTUAL TABLE%USING fts5%'"
                )
            ]
            for table in tables:
                quoted = table.replace('"', '""')
                connection.execute(f'INSERT INTO "{quoted}"("{quoted}") VALUES (\'rebuild\')')
                repaired.append(table)
            connection.commit()
            row = connection.execute("PRAGMA quick_check").fetchone()
            result = row[0] if row else "missing post-rebuild quick_check result"
            if result == "ok":
                return repaired
        raise RuntimeError(f"SQLite integrity check failed: {path.name}: {result}")
    finally:
        connection.close()


def validate_restored_profile(profile: str, component_zip: Path, root: Path) -> dict[str, Any]:
    target = root / f"hermes-{profile}"
    env = dict(os.environ)
    env["HERMES_HOME"] = str(target)
    proc = subprocess.run(
        [str(HERMES), "import", str(component_zip), "--force"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=900,
        check=False,
    )
    if proc.returncode != 0:
        # Do not leak raw importer output (archives may contain credentials).
        output = (proc.stdout or "") + (proc.stderr or "")
        reason = next((label for needle, label in (
            ("No space left on device", "insufficient staging disk space"),
            ("Import refused", "runtime ownership conflict"),
            ("backup archive is damaged", "archive CRC/decompression failure"),
            ("integrity check failed", "SQLite integrity failure"),
        ) if needle in output), "importer rejected archive; inspect isolated drill")
        raise RuntimeError(f"isolated Hermes import failed for {profile}: rc={proc.returncode}; {reason}")
    markers = [target / "config.yaml", target / "state.db"]
    if not any(path.exists() for path in markers):
        raise RuntimeError(f"isolated Hermes import for {profile} has no expected marker")
    dbs = list(target.rglob("*.db"))
    repaired_fts: list[str] = []
    for db in dbs:
        repaired_fts.extend(sqlite_check(db, repair_derived_fts=True))
    return {
        "profile": profile,
        "imported": True,
        "sqlite_checked": len(dbs),
        "derived_fts_rebuilt": sorted(set(repaired_fts)),
        "target_markers": sum(path.exists() for path in markers),
    }


def restore_test(remote_id: str | None = None, *, finance_database: str | None = None, drop_finance_database: bool = False) -> dict[str, Any]:
    config = load_config()
    lock = acquire_lock(config)
    started = time.monotonic()
    try:
        state = state_load(config)
        if not remote_id:
            full = state.get("last_success", {}).get("full") or {}
            quick = state.get("last_success", {}).get("quick") or {}
            remote_id = full.get("remote_file_id") or quick.get("remote_file_id")
        if not remote_id:
            raise RuntimeError("no successful remote backup is available for restore test")
        scratch = Path(os.environ.get("TMPDIR") or "/root/.hermes/profiles/zeus/cache/scratch")
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mgs-dr-restore-", dir=str(scratch)) as tmpdir:
            work = Path(tmpdir)
            drive = drive_client(config)
            validate_drive_root(drive, config)
            remote = drive.metadata(remote_id)
            if (remote.get("appProperties") or {}).get("mgs_dr") != "true" or remote.get("trashed") is True:
                raise RuntimeError("restore target is not a live managed MGS DR backup")
            extracted = work / "bundle"
            extracted.mkdir()
            # Ciphertext and decrypted container are staging, not recovery data.
            # End their existing temporary lifecycle before importing profiles;
            # retaining all three layers plus expanded profiles can exhaust disk.
            with tempfile.TemporaryDirectory(prefix="transport-", dir=str(work)) as transport_dir:
                transport = Path(transport_dir)
                remote_size = int(remote.get("size") or 0)
                if shutil.disk_usage(work).free < remote_size * 3 + 2 * 1024**3:
                    raise RuntimeError("insufficient staging disk space before restore download")
                encrypted = transport / remote["name"]
                drive.download(remote_id, encrypted)
                if encrypted.stat().st_size != remote_size:
                    raise RuntimeError("downloaded backup size mismatch")
                if md5_file(encrypted) != remote.get("md5Checksum"):
                    raise RuntimeError("downloaded backup MD5 mismatch")
                expected_sha = (remote.get("appProperties") or {}).get("sha256")
                if not expected_sha or sha256_file(encrypted) != expected_sha:
                    raise RuntimeError("downloaded backup SHA-256 mismatch")
                private_key = private_backup_key(config)
                gnupg = transport / "gnupg-private"
                gnupg.mkdir(mode=0o700)
                key_file = transport / "private.asc"
                key_file.write_text(private_key, encoding="utf-8")
                os.chmod(key_file, 0o600)
                subprocess.run(["gpg", "--homedir", str(gnupg), "--batch", "--import", str(key_file)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                key_file.unlink(missing_ok=True)
                bundle = transport / "bundle.zip"
                subprocess.run(
                    ["gpg", "--homedir", str(gnupg), "--batch", "--yes", "--output", str(bundle), "--decrypt", str(encrypted)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    check=True,
                )
                safe_zip(bundle)
                with zipfile.ZipFile(bundle) as archive:
                    required = sum(member.file_size for member in archive.infolist())
                    if shutil.disk_usage(work).free < required + 2 * 1024**3:
                        raise RuntimeError("insufficient staging disk space before component extraction")
                    safe_extract(archive, extracted)
            manifest = json.loads((extracted / "manifest.json").read_text(encoding="utf-8"))
            component_results: list[dict[str, Any]] = []
            finance_dump_path: Path | None = None
            for component in manifest.get("components", []):
                path = extracted / component["filename"]
                if not path.is_file() or path.stat().st_size != int(component["size_bytes"]):
                    raise RuntimeError(f"restore component size mismatch: {component['component']}")
                if sha256_file(path) != component["sha256"]:
                    raise RuntimeError(f"restore component SHA mismatch: {component['component']}")
                if component.get("format") == "postgres-custom":
                    finance_dump_path = path
                    restore = "sudo -n -u mgs_pg env LD_LIBRARY_PATH=/opt/mgs-postgresql18/usr/lib/x86_64-linux-gnu /opt/mgs-postgresql18/usr/lib/postgresql/18/bin/pg_restore --list"
                    listing = runcloud_ssh(restore, stdin_path=path, timeout=300).stdout.decode(errors="replace")
                    if not listing.strip():
                        raise RuntimeError("restored finance PostgreSQL archive list is empty")
                elif component.get("format") == "tar-gzip":
                    names = safe_tar(path)
                    if set(names) != set(FINANCE_INFRA_PATHS):
                        raise RuntimeError("restored finance infrastructure archive member mismatch")
                else:
                    safe_zip(path)
                    if component["component"] == "mgs-agent" and manifest.get("mode") == "full":
                        validate_mgs_archive_sources(path)
            isolated = work / "isolated"
            isolated.mkdir()
            for profile in config["profiles"]:
                component = next(row for row in manifest["components"] if row["component"] == f"hermes-{profile}")
                component_path = extracted / component["filename"]
                with zipfile.ZipFile(component_path) as archive:
                    required = sum(member.file_size for member in archive.infolist())
                    largest_db = max((member.file_size for member in archive.infolist() if member.filename.endswith(".db")), default=0)
                if shutil.disk_usage(work).free < required + largest_db + 2 * 1024**3:
                    raise RuntimeError(f"insufficient staging disk space before isolated import for {profile}")
                # Each profile is independently validated; its sandbox need not
                # coexist with the next one. No production profile is touched.
                with tempfile.TemporaryDirectory(prefix=f"profile-{profile}-", dir=str(isolated)) as profile_dir:
                    component_results.append(validate_restored_profile(profile, component_path, Path(profile_dir)))
            mgs_component = next(row for row in manifest["components"] if row["component"] == "mgs-agent")
            mgs_root = isolated / "mgs"
            mgs_root.mkdir()
            with zipfile.ZipFile(extracted / mgs_component["filename"]) as archive:
                safe_extract(archive, mgs_root)
            restored_repo = mgs_root / "mgs-agent"
            if not (restored_repo / "context/mgs-os-map.md").is_file():
                raise RuntimeError("restored MGS OS map is missing")
            dbs = list(restored_repo.rglob("*.db")) + list(restored_repo.rglob("*.sqlite"))
            for db in dbs:
                sqlite_check(db)
            knowledge_validation = "not_applicable"
            knowledge_tool = restored_repo / "scripts/mgs-knowledge-control.py"
            if knowledge_tool.is_file():
                proc = subprocess.run(
                    [sys.executable, str(knowledge_tool), "--root", str(restored_repo), "validate"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=120,
                    check=False,
                )
                if proc.returncode != 0:
                    raise RuntimeError("restored MGS knowledge validation failed")
                knowledge_validation = "PASS"
            finance_component = next((row for row in manifest.get("components", []) if row.get("component") == "finance-postgresql"), None)
            finance_infra_component_row = next((row for row in manifest.get("components", []) if row.get("component") == "finance-infrastructure"), None)
            finance_materialized = None
            if finance_database:
                if finance_dump_path is None:
                    raise RuntimeError("materialized finance restore requested but bundle has no PostgreSQL component")
                finance_materialized = materialize_finance_restore(finance_dump_path, finance_database, drop_after_success=drop_finance_database)
            result = {
                "status": "PASS",
                "tested_at_utc": iso_now(),
                "duration_seconds": round(time.monotonic() - started, 3),
                "remote_file_id": remote_id,
                "remote_name": remote["name"],
                "remote_size_bytes": int(remote["size"]),
                "download_sha256": expected_sha,
                "bundle_mode": manifest.get("mode"),
                "components_validated": len(manifest.get("components", [])),
                "profiles": component_results,
                "mgs_sqlite_checked": len(dbs),
                "knowledge_validation": knowledge_validation,
                "finance_postgresql_present": finance_component is not None,
                "finance_postgresql_archive_list": "PASS" if finance_component else "not_applicable",
                "finance_postgresql_materialized": finance_materialized,
                "finance_infrastructure_present": finance_infra_component_row is not None,
                "finance_infrastructure_members": int(finance_infra_component_row.get("member_count", 0)) if finance_infra_component_row else 0,
                "isolated_only": True,
            }
            state = state_load(config)
            state["last_restore_test"] = result
            state["last_restore_attempt"] = {"status": "PASS", "tested_at_utc": result["tested_at_utc"], "remote_file_id": remote_id}
            state["updated_at_utc"] = iso_now()
            atomic_json(Path(config["state_path"]), state)
            append_event(config, "restore_test_success", remote_file_id=remote_id, bundle_mode=manifest.get("mode"), components=len(manifest.get("components", [])), duration_seconds=result["duration_seconds"])
            return result
    except Exception as exc:
        state = state_load(config)
        state["last_restore_attempt"] = {"status": "FAIL", "tested_at_utc": iso_now(), "remote_file_id": remote_id or "", "error_type": type(exc).__name__, "error": str(exc)[:500]}
        state["updated_at_utc"] = iso_now()
        atomic_json(Path(config["state_path"]), state)
        append_event(config, "restore_test_failure", remote_file_id=remote_id or "", error_type=type(exc).__name__, error=str(exc)[:500])
        raise
    finally:
        lock.close()


def parse_iso(value: str) -> dt.datetime:
    parsed = dt.datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


def monitor() -> tuple[bool, list[str]]:
    config = load_config()
    state = state_load(config)
    now = utcnow()
    issues: list[str] = []
    quick = state.get("last_success", {}).get("quick") or {}
    full = state.get("last_success", {}).get("full") or {}
    restore = state.get("last_restore_test") or {}
    restore_attempt = state.get("last_restore_attempt") or {}
    if not quick.get("created_at_utc"):
        issues.append("nenhum backup horário aprovado")
    elif (now - parse_iso(quick["created_at_utc"])).total_seconds() > float(config["monitor"]["max_quick_age_hours"]) * 3600:
        issues.append("backup horário acima do RPO")
    if not full.get("created_at_utc"):
        issues.append("nenhum backup completo aprovado")
    elif (now - parse_iso(full["created_at_utc"])).total_seconds() > float(config["monitor"]["max_full_age_hours"]) * 3600:
        issues.append("backup completo atrasado")
    if not restore.get("tested_at_utc"):
        issues.append("nenhum restore test aprovado")
    elif (now - parse_iso(restore["tested_at_utc"])).total_seconds() > float(config["monitor"]["max_restore_age_days"]) * 86400:
        issues.append("restore test vencido")
    if restore_attempt.get("status") == "FAIL" and (not restore.get("tested_at_utc") or parse_iso(restore_attempt["tested_at_utc"]) > parse_iso(restore["tested_at_utc"])):
        issues.append("restore test mais recente falhou")
    return not issues, issues


def main() -> int:
    parser = argparse.ArgumentParser(description="MGS encrypted off-site backup and restore drill")
    sub = parser.add_subparsers(dest="command", required=True)
    backup_parser = sub.add_parser("backup")
    backup_parser.add_argument("--mode", choices=("quick", "full"), required=True)
    backup_parser.add_argument("--no-retention", action="store_true")
    finalize_parser = sub.add_parser("finalize-direct")
    finalize_parser.add_argument("--remote-id", required=True)
    finalize_parser.add_argument("--expected-name", required=True)
    restore_parser = sub.add_parser("restore-test")
    restore_parser.add_argument("--remote-id")
    restore_parser.add_argument("--finance-database")
    restore_parser.add_argument("--drop-finance-database", action="store_true")
    sub.add_parser("monitor")
    sub.add_parser("status")
    args = parser.parse_args()
    try:
        if args.command == "backup":
            result = backup(args.mode, apply_retention_policy=not args.no_retention)
            print(json.dumps({k: result[k] for k in ("status", "mode", "tier", "remote_file_id", "remote_name", "remote_size_bytes", "duration_seconds", "retention_trashed_count", "retention_applied")}, ensure_ascii=False))
        elif args.command == "finalize-direct":
            print(json.dumps(finalize_direct_backup(args.remote_id, args.expected_name), ensure_ascii=False))
        elif args.command == "restore-test":
            if args.drop_finance_database and not args.finance_database:
                raise ValueError("--drop-finance-database requires --finance-database")
            result = restore_test(args.remote_id, finance_database=args.finance_database, drop_finance_database=args.drop_finance_database)
            print(json.dumps(result, ensure_ascii=False))
        elif args.command == "monitor":
            healthy, issues = monitor()
            if not healthy:
                print("[MGS-DR-ALERT] <@344196393512075265> Backup/recuperação fora do SLA: " + "; ".join(issues) + ". Zeus investigará a rotina.")
        elif args.command == "status":
            config = load_config()
            healthy, issues = monitor()
            state = state_load(config)
            print(json.dumps({"healthy": healthy, "issues": issues, "state": state}, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "error_type": type(exc).__name__, "error": str(exc)[:500]}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
