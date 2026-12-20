#!/usr/bin/env python3
"""Inventory all configured GitHub repositories and preserve per-file SHA-256/OTS proofs.

The register is a deduplicated history: each distinct (repository, path, SHA-256)
version gets one preservation ID and one proof path. Previous versions are retained.
"""
import base64
import csv
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

OWNER = os.environ.get("GITHUB_OWNER", "wezzo72")
TOKEN = os.environ.get("GH_TOKEN", "")
ARCHIVE_TOKEN = os.environ.get("GH_ARCHIVE_TOKEN", "")
CURRENT_REPO = os.environ.get("GITHUB_REPOSITORY", "")
API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "TheWitnessRemainsPreservation/2.0",
}
if TOKEN:
    HEADERS["Authorization"] = "Bearer " + TOKEN

REG = pathlib.Path("registry")
PROOFS = pathlib.Path("proofs")
REG.mkdir(exist_ok=True)
PROOFS.mkdir(exist_ok=True)

# Every repository identified in the account inventory, including the scanner repo.
# Repository discovery is dynamic. Authenticated runs include owned private repositories.
REPOSITORIES = []

def discover_repositories():
    discovered = []
    page = 1
    endpoint = ("/user/repos?affiliation=owner&per_page=100&sort=full_name&page="
                if ARCHIVE_TOKEN else
                f"/users/{OWNER}/repos?type=owner&per_page=100&sort=full_name&page=")
    while True:
        payload = api_json(API + endpoint + str(page))
        if not isinstance(payload, list):
            raise RuntimeError("GitHub repository discovery returned a non-list response")
        for item in payload:
            owner_login = (item.get("owner") or {}).get("login", "")
            if owner_login.lower() == OWNER.lower() and item.get("name"):
                discovered.append(item["name"])
        if len(payload) < 100:
            break
        page += 1
    names = sorted(set(discovered), key=str.lower)
    if not names:
        raise RuntimeError("No owned repositories were returned by GitHub discovery")
    return names

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def api_json(url):
    last = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=120) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in (403, 429, 500, 502, 503, 504):
                raise
            retry = exc.headers.get("Retry-After")
            time.sleep(int(retry) if retry and retry.isdigit() else min(2 ** attempt, 30))
        except Exception as exc:
            last = exc
            time.sleep(min(2 ** attempt, 30))
    raise last

def raw_bytes(full_name, branch, path, blob_sha):
    encoded_branch = urllib.parse.quote(branch, safe="")
    encoded_path = urllib.parse.quote(path, safe="/")
    url = f"https://raw.githubusercontent.com/{full_name}/{encoded_branch}/{encoded_path}"
    headers = {"User-Agent": HEADERS["User-Agent"]}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=240) as response:
            return response.read()
    except Exception:
        # Authenticated Git blob fallback, useful for private repositories.
        blob = api_json(f"{API}/repos/{full_name}/git/blobs/{blob_sha}")
        if blob.get("encoding") != "base64":
            raise RuntimeError(f"Unsupported Git blob encoding for {full_name}:{path}")
        return base64.b64decode(blob["content"])

def tree_blobs(full_name, branch):
    """Walk non-recursive Git trees so large repositories are not silently truncated."""
    ref_url = f"{API}/repos/{full_name}/git/ref/heads/{urllib.parse.quote(branch, safe='')}"
    ref = api_json(ref_url)
    commit = api_json(f"{API}/repos/{full_name}/git/commits/{ref['object']['sha']}")
    root_sha = commit["tree"]["sha"]
    stack = [("", root_sha)]
    while stack:
        prefix, tree_sha = stack.pop()
        tree = api_json(f"{API}/repos/{full_name}/git/trees/{tree_sha}")
        if tree.get("truncated"):
            raise RuntimeError(f"Git tree response truncated below {prefix or '/'}; repository not marked complete")
        for item in tree.get("tree", []):
            path = f"{prefix}/{item['path']}" if prefix else item["path"]
            if item.get("type") == "tree":
                stack.append((path, item["sha"]))
            elif item.get("type") == "blob":
                # These are outputs of this scanner, not source material to hash recursively.
                if full_name.endswith("/OS-Barran-Dodger-Bitcoin-Archive-2026") and (
                    path.startswith("registry/") or path.startswith("proofs/") or path.startswith("website/") or path.startswith("reports/")
                ):
                    continue
                yield path, item

def proof_for(full_name, path, digest, data):
    repo_key = full_name.replace("/", "__")
    path_key = hashlib.sha256(path.encode("utf-8")).hexdigest()[:20]
    proof = PROOFS / repo_key / f"{path_key}-{digest}.ots"
    proof.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="witness-proof-") as tempdir:
        source = pathlib.Path(tempdir) / "source.bin"
        source.write_bytes(data)
        sidecar = pathlib.Path(str(source) + ".ots")

        if proof.exists():
            sidecar.write_bytes(proof.read_bytes())
            upgraded = subprocess.run(
                ["ots", "upgrade", str(sidecar)],
                capture_output=True, text=True, timeout=180
            )
        else:
            stamped = subprocess.run(
                ["ots", "stamp", str(source)],
                capture_output=True, text=True, timeout=180
            )
            if stamped.returncode == 0 and sidecar.exists():
                pass
            else:
                return "", "hash-calculated-timestamp-pending", (stamped.stdout + stamped.stderr)[-1200:]
            upgraded = subprocess.run(
                ["ots", "upgrade", str(sidecar)],
                capture_output=True, text=True, timeout=180
            )

        if sidecar.exists():
            proof.write_bytes(sidecar.read_bytes())
            verified = subprocess.run(
                ["ots", "verify", str(source)],
                capture_output=True, text=True, timeout=180
            )
            output = (upgraded.stdout + upgraded.stderr + verified.stdout + verified.stderr)[-1600:]
            if verified.returncode == 0:
                return str(proof), "bitcoin-proof-verified", output
            return str(proof), "timestamp-proof-pending-or-unverified", output
        output = (upgraded.stdout + upgraded.stderr)[-1200:]
        return "", "hash-calculated-timestamp-pending", output

def load_previous():
    path = REG / "MASTER_PRESERVATION_REGISTER.jsonl"
    previous = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                key = (row["repository"], row["path"], row["sha256"])
                previous[key] = row
            except Exception:
                continue
    return previous

def main():
    global REPOSITORIES
    REPOSITORIES = discover_repositories()
    previous = load_previous()
    records = previous.copy()
    errors = []
    scanned_repositories = []
    successful_repositories = []
    run_time = utc_now()

    for name in REPOSITORIES:
        full_name = f"{OWNER}/{name}"
        try:
            meta = api_json(f"{API}/repos/{OWNER}/{urllib.parse.quote(name, safe='')}")
            branch = meta.get("default_branch") or "main"
            if meta.get("size", 0) == 0:
                successful_repositories.append(full_name)
                scanned_repositories.append({"repository": full_name, "files_seen": 0, "status": "empty-repository"})
                continue

            count = 0
            errors_before_repo = len(errors)
            for path, obj in tree_blobs(full_name, branch):
                try:
                    data = raw_bytes(full_name, branch, path, obj["sha"])
                    digest = hashlib.sha256(data).hexdigest()
                    key = (full_name, path, digest)
                    old = records.get(key, {})
                    proof_path, timestamp_status, proof_notes = proof_for(full_name, path, digest, data)
                    preservation_id = "WR-" + hashlib.sha256(
                        f"{full_name}\n{path}\n{digest}".encode("utf-8")
                    ).hexdigest()[:32].upper()
                    records[key] = {
                        "preservation_id": preservation_id,
                        "repository": full_name,
                        "repository_url": meta["html_url"],
                        "visibility": meta.get("visibility", "unknown"),
                        "branch": branch,
                        "path": path,
                        "source_url": f"https://github.com/{full_name}/blob/{branch}/{urllib.parse.quote(path, safe='/')}",
                        "git_blob_sha": obj.get("sha", ""),
                        "size_bytes": len(data),
                        "sha256": digest,
                        "first_seen_utc": old.get("first_seen_utc", run_time),
                        "last_seen_utc": run_time,
                        "present_in_latest_successful_scan": True,
                        "timestamp_status": timestamp_status,
                        "ots_proof_path": proof_path,
                        "bitcoin_transaction_id": "",
                        "notes": proof_notes,
                    }
                    count += 1
                except Exception as exc:
                    errors.append(f"{full_name}:{path}: {type(exc).__name__}: {exc}")
            repo_had_file_errors = len(errors) > errors_before_repo
            if not repo_had_file_errors:
                successful_repositories.append(full_name)
                for key, row in list(records.items()):
                    if key[0] == full_name and row.get("last_seen_utc") != run_time:
                        row["present_in_latest_successful_scan"] = False
                scan_status = "scanned"
            else:
                scan_status = "partial-with-file-errors; previous records retained"
            scanned_repositories.append({"repository": full_name, "files_seen": count, "status": scan_status})
        except Exception as exc:
            errors.append(f"{full_name}: repository scan failed: {type(exc).__name__}: {exc}")

    # Preserve previous records for repositories that could not be accessed.
    fields = [
        "preservation_id", "repository", "repository_url", "visibility", "branch",
        "path", "source_url", "git_blob_sha", "size_bytes", "sha256",
        "first_seen_utc", "last_seen_utc", "present_in_latest_successful_scan",
        "timestamp_status", "ots_proof_path", "bitcoin_transaction_id", "notes"
    ]
    rows = sorted(records.values(), key=lambda row: (row["repository"], row["path"], row["sha256"]))
    jsonl = REG / "MASTER_PRESERVATION_REGISTER.jsonl"
    jsonl.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    with (REG / "MASTER_PRESERVATION_REGISTER.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    total_current = sum(1 for row in rows if row.get("present_in_latest_successful_scan"))
    verified = sum(1 for row in rows if row.get("timestamp_status") == "bitcoin-proof-verified")
    pending = sum(1 for row in rows if row.get("timestamp_status") != "bitcoin-proof-verified")
    report = [
        "# Preservation run report", "",
        f"- Run UTC: {run_time}",
        f"- Repositories discovered dynamically: {len(REPOSITORIES)}",
        f"- Repositories successfully scanned: {len(successful_repositories)} / {len(REPOSITORIES)}",
        f"- Repositories with scan records: {len(scanned_repositories)}",
        f"- File versions retained in master register: {len(rows)}",
        f"- Files present in latest successful scans: {total_current}",
        f"- OpenTimestamps proofs verified against Bitcoin: {verified}",
        f"- Hashes with pending/unverified timestamp status: {pending}",
        f"- Errors / inaccessible items: {len(errors)}", "",
        "A SHA-256 hash proves file identity, not the truth of its contents. An OpenTimestamps proof is counted as Bitcoin-verified only when the verifier succeeds. Pending proofs are not described as confirmed.", "",
        "## Repository scan results", ""
    ]
    report += [f"- {item['repository']}: {item['files_seen']} files ({item['status']})" for item in scanned_repositories]
    report += ["", "## Errors / omissions", ""]
    report += [f"- {error}" for error in errors] if errors else ["- None reported"]
    (REG / "RUN_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FATAL: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
