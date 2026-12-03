#!/usr/bin/env python3
"""holocron-updater: installs published GitHub releases of opted-in apps on the Holocron.

Pull model: a systemd timer runs this once; it asks GitHub (outbound HTTPS only) for each
configured repo's latest release, and if that release carries a holocron.json manifest and
a newer .deb than the one installed, it verifies, installs, health-checks and, if anything
fails, rolls back. Rules and rationale: holocron-auto-install.md in kvgenius/KVG_Standards.

Standard library only (Python 3.9+). Never writes the GitHub token anywhere.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API_BASE = "https://api.github.com"
API_HOST = "api.github.com"
# Hosts a release-asset download may be redirected to (fixed here, never from a manifest).
ASSET_HOST_SUFFIXES = (".githubusercontent.com", ".github.com")
ASSET_HOSTS_EXACT = ("github.com",)
DEFAULT_CONFIG = "/etc/holocron-updater/config.json"
MAX_DEB_BYTES = 300 * 1024 * 1024
MAX_SMALL_BYTES = 1024 * 1024

PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]+$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
VERSION_RE = re.compile(r"^[0-9][A-Za-z0-9.+~-]*$")
UNIT_RE = re.compile(r"^[A-Za-z0-9@._-]+\.(service|timer)$")
HEALTH_URL_RE = re.compile(r"^http://(127\.0\.0\.1|localhost)(:[0-9]{1,5})?(/[A-Za-z0-9._~/%?&=+-]*)?$")
SNAPSHOT_RE = re.compile(r"^/var/lib/[A-Za-z0-9_.@+-]+(/[A-Za-z0-9_.@+-]+)*$")
SNAPSHOT_DENY = {"dpkg", "apt", "systemd", "holocron-updater"}
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]+$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


class ConfigError(Exception):
    pass


class Refused(Exception):
    """A release is not installed for a stated reason (not an error in the updater)."""


class HttpError(Exception):
    pass


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- config

def load_config(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError) as exc:
        raise ConfigError("cannot read config %s: %s" % (path, exc))
    repos = raw.get("repos")
    if not isinstance(repos, list) or not repos:
        raise ConfigError("config needs a non-empty 'repos' list")
    entries = []
    for item in repos:
        repo, package = str(item.get("repo", "")), str(item.get("package", ""))
        if not REPO_RE.match(repo):
            raise ConfigError("invalid repo name %r" % repo)
        if not PACKAGE_RE.match(package):
            raise ConfigError("invalid package name %r" % package)
        entries.append({"repo": repo, "package": package, "hold": bool(item.get("hold", False))})
    keep = raw.get("keep_previous", 2)
    if not isinstance(keep, int) or not 0 <= keep <= 10:
        raise ConfigError("keep_previous must be an integer from 0 to 10")
    return {
        "repos": entries,
        "keep_previous": keep,
        "state_dir": str(raw.get("state_dir", "/var/lib/holocron-updater")),
        "token_file": str(raw.get("token_file", "/etc/holocron-updater/github-token")),
    }


def read_token(path, enforce_owner=True):
    """Return the token or None (absent file = public repos only). Refuses a loose file."""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ConfigError("cannot stat token file: %s" % exc.strerror)
    if st.st_mode & 0o077:
        raise ConfigError("token file must not be readable by group or others (chmod 600)")
    if enforce_owner and st.st_uid != 0:
        raise ConfigError("token file must be owned by root")
    with open(path, "r", encoding="ascii", errors="replace") as fh:
        token = fh.read().strip()
    if not token:
        return None
    if not TOKEN_RE.match(token):
        raise ConfigError("token file holds characters a token never has")
    return token


# ---------------------------------------------------------------- HTTP

class _AssetRedirects(urllib.request.HTTPRedirectHandler):
    """Follow redirects to https GitHub asset hosts only, and drop Authorization off api.github.com."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urllib.parse.urlsplit(newurl)
        host = (parts.hostname or "").lower()
        if parts.scheme != "https" or not (host in ASSET_HOSTS_EXACT or host.endswith(ASSET_HOST_SUFFIXES)):
            raise HttpError("redirect to an unexpected host refused")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and host != API_HOST:
            for table in (new.headers, new.unredirected_hdrs):
                for key in [k for k in table if k.lower() == "authorization"]:
                    del table[key]
        return new


class Fetcher:
    """GitHub reads. The token goes only to api.github.com and never into a URL or message."""

    def __init__(self, token=None, opener=None, timeout=30):
        self.token = token
        self.timeout = timeout
        self.opener = opener or urllib.request.build_opener(_AssetRedirects())

    def _open(self, url, accept):
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.hostname != API_HOST:
            raise HttpError("refusing a request outside %s" % API_HOST)
        headers = {"Accept": accept, "User-Agent": "holocron-updater", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        try:
            return self.opener.open(urllib.request.Request(url, headers=headers), timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            raise HttpError("HTTP %d from GitHub" % exc.code)
        except (urllib.error.URLError, OSError, ValueError):
            raise HttpError("GitHub request failed")

    def get_bytes(self, url, accept, limit=MAX_SMALL_BYTES):
        with self._open(url, accept) as resp:
            data = resp.read(limit + 1)
        if len(data) > limit:
            raise HttpError("response too large")
        return data

    def download(self, url, dest, limit=MAX_DEB_BYTES):
        """Stream an asset to dest; return its sha256 hex."""
        digest, size = hashlib.sha256(), 0
        with self._open(url, "application/octet-stream") as resp, open(dest, "wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise HttpError("download too large")
                digest.update(chunk)
                out.write(chunk)
        return digest.hexdigest()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def loopback_get(url, timeout=3):
    """Health probe: no proxies, no redirects. Returns (status, body)."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    try:
        with opener.open(url, timeout=timeout) as resp:
            return resp.status, resp.read(MAX_SMALL_BYTES)
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except (urllib.error.URLError, OSError, ValueError):
        return 0, b""


def run_command(argv, env=None, timeout=None):
    """Run argv (never a shell). Returns (returncode, combined output)."""
    full_env = dict(os.environ, **(env or {}))
    try:
        proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=full_env,
                              timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except OSError as exc:
        return 127, "cannot run %s: %s" % (argv[0], exc.strerror)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


# ---------------------------------------------------------------- manifest

def validate_manifest(manifest, package, tag):
    """Re-check everything on the box; the release workflow is never trusted. Returns a clean dict."""
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise Refused("manifest schema_version is not 1")
    if manifest.get("package") != package:
        raise Refused("manifest package does not match the configured package")
    version = manifest.get("version")
    if not isinstance(version, str) or not VERSION_RE.match(version) or version != re.sub(r"^v", "", tag, count=1):
        raise Refused("manifest version does not match the release tag")
    deb = manifest.get("deb") or {}
    asset, sha = deb.get("asset"), deb.get("sha256")
    if not isinstance(asset, str) or not re.match(r"^%s_%s_amd64\.deb$" % (re.escape(package), re.escape(version)), asset):
        raise Refused("manifest deb asset name is not <package>_<version>_amd64.deb")
    if not isinstance(sha, str) or not SHA_RE.match(sha):
        raise Refused("manifest sha256 is not 64 lowercase hex digits")
    health = manifest.get("health") or None
    url = field = None
    timeout = 60
    if health:
        url, field = health.get("url") or None, health.get("version_field") or None
        if url is not None and (not isinstance(url, str) or not HEALTH_URL_RE.match(url)):
            raise Refused("health url is not a loopback http url")
        if field is not None and (not isinstance(field, str) or not re.match(r"^[A-Za-z0-9_.-]+$", field)):
            raise Refused("health version_field is not a plain key")
        if field and not url:
            raise Refused("health version_field without a url")
        timeout = health.get("timeout_seconds", 60)
        if not isinstance(timeout, int) or isinstance(timeout, bool):
            raise Refused("health timeout is not an integer")
        timeout = max(5, min(600, timeout))
    units = manifest.get("units") or []
    if not isinstance(units, list) or not all(isinstance(u, str) and UNIT_RE.match(u) for u in units):
        raise Refused("a unit name is not allowed")
    snaps = manifest.get("snapshot_paths") or []
    for path in snaps:
        if (not isinstance(path, str) or not SNAPSHOT_RE.match(path) or ".." in path.split("/")
                or path.split("/")[3] in SNAPSHOT_DENY):
            raise Refused("a snapshot path is not allowed")
    return {"version": version, "asset": asset, "sha256": sha, "health_url": url, "health_field": field,
            "health_timeout": timeout, "units": units, "snapshots": snaps}


# ---------------------------------------------------------------- updater

class Updater:
    def __init__(self, cfg, fetcher, run=run_command, health_get=loopback_get, sleep=time.sleep,
                 monotonic=time.monotonic, log=print, dry_run=False, token=None):
        self.cfg, self.fetcher, self.run = cfg, fetcher, run
        self.health_get, self.sleep, self.monotonic = health_get, sleep, monotonic
        self._log, self.dry_run, self.token = log, dry_run, token
        self.state_dir = cfg["state_dir"]
        self.status_path = os.path.join(self.state_dir, "status.json")
        self.status = self._load_status()

    # -- small helpers
    def clean(self, text, limit=500):
        text = str(text)
        if self.token:
            text = text.replace(self.token, "***")
        return text[:limit]

    def log(self, msg):
        self._log("holocron-updater: " + self.clean(msg, 2000))

    def _load_status(self):
        try:
            with open(self.status_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) and isinstance(data.get("packages"), dict) else {"packages": {}}
        except (OSError, ValueError):
            return {"packages": {}}

    def save_status(self):
        if self.dry_run:
            return
        os.makedirs(self.state_dir, mode=0o750, exist_ok=True)
        tmp = self.status_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.status, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, self.status_path)

    def record(self, pkg, result, installed=None, error=None, failed=None):
        entry = self.status["packages"].setdefault(pkg, {"failed_versions": []})
        entry.update({"last_check": now_iso(), "last_result": result, "last_error": self.clean(error) if error else None})
        if installed is not None:
            entry["installed_version"] = installed
        if failed:
            entry["failed_versions"] = (entry.get("failed_versions", []) + [failed])[-10:]
        self.save_status()

    def failed_versions(self, pkg):
        return self.status["packages"].get(pkg, {}).get("failed_versions", [])

    def installed_version(self, pkg):
        rc, out = self.run(["dpkg-query", "-W", "-f=${Status} ${Version}", pkg])
        prefix = "install ok installed "
        if rc != 0 or not out.startswith(prefix):
            return None
        return out[len(prefix):].strip() or None

    def version_ge(self, a, b):
        return self.run(["dpkg", "--compare-versions", a, "ge", b])[0] == 0

    def api_json(self, path):
        return json.loads(self.fetcher.get_bytes(API_BASE + path, "application/vnd.github+json"))

    def asset_url(self, repo, release, name):
        for asset in release.get("assets") or []:
            if asset.get("name") == name:
                url = asset.get("url", "")
                if not url.startswith("%s/repos/%s/releases/assets/" % (API_BASE, repo)):
                    raise Refused("asset %s has an unexpected url" % name)
                return url
        return None

    def cache_dir(self, pkg):
        path = os.path.join(self.state_dir, "cache", pkg)
        os.makedirs(path, mode=0o750, exist_ok=True)
        return path

    def check_deb(self, path, pkg, version):
        rc, out = self.run(["dpkg-deb", "-f", path, "Package", "Version", "Architecture"])
        fields = dict(line.split(": ", 1) for line in out.splitlines() if ": " in line)
        if rc != 0 or fields.get("Package") != pkg or fields.get("Version") != version or fields.get("Architecture") != "amd64":
            raise Refused("package file does not say %s %s amd64" % (pkg, version))

    def fetch_deb(self, repo, release, name, pkg, version, expected_sha):
        """Download name from the release, verify sha256 and package fields, move into the cache."""
        url = self.asset_url(repo, release, name)
        if not url:
            raise Refused("release has no asset %s" % name)
        sha_url = self.asset_url(repo, release, name + ".sha256")
        if sha_url:
            side = self.fetcher.get_bytes(sha_url, "application/octet-stream").decode("ascii", "replace").split()
            side_sha = side[0].lower() if side else ""
            if expected_sha is not None and side_sha != expected_sha:
                raise Refused("the .sha256 asset and holocron.json disagree")
            expected_sha = expected_sha or side_sha
        if not expected_sha or not SHA_RE.match(expected_sha):
            raise Refused("no usable sha256 for %s" % name)
        part = os.path.join(self.cache_dir(pkg), name + ".part")
        try:
            if self.fetcher.download(url, part) != expected_sha:
                raise Refused("sha256 of %s does not match" % name)
            self.check_deb(part, pkg, version)
            final = os.path.join(self.cache_dir(pkg), name)
            os.replace(part, final)
            return final
        finally:
            if os.path.exists(part):
                os.remove(part)

    def ensure_rollback_deb(self, repo, pkg, installed):
        """A way back must exist before anything is upgraded."""
        if not VERSION_RE.match(installed):
            raise Refused("installed version %r cannot be matched to a release file" % installed)
        name = "%s_%s_amd64.deb" % (pkg, installed)
        path = os.path.join(self.cache_dir(pkg), name)
        if os.path.exists(path):
            self.check_deb(path, pkg, installed)
            return path
        for tag in ("v" + installed, installed):
            try:
                release = self.api_json("/repos/%s/releases/tags/%s" % (repo, urllib.parse.quote(tag)))
            except (HttpError, ValueError):
                continue
            if self.asset_url(repo, release, name) and self.asset_url(repo, release, name + ".sha256"):
                try:
                    return self.fetch_deb(repo, release, name, pkg, installed, None)
                except (HttpError, Refused):
                    break
        raise Refused("no cached or downloadable copy of the installed %s, so no way back" % installed)

    # -- install, health, rollback
    def apt_install(self, path, downgrade=False):
        argv = ["apt-get", "install", "-y", "--no-install-recommends", "-o", "Dpkg::Options::=--force-confold"]
        if downgrade:
            argv.append("--allow-downgrades")
        rc, out = self.run(argv + [path], env={"DEBIAN_FRONTEND": "noninteractive"}, timeout=1800)
        self.log("apt-get exit %d: %s" % (rc, out[-1500:].strip().replace("\n", " | ")))
        return rc == 0

    def units_cmd(self, action, units):
        for unit in units:
            self.run(["systemctl", action, unit])

    def healthy(self, m, version):
        for unit in m["units"]:
            if self.run(["systemctl", "is-active", "--quiet", unit])[0] != 0:
                return False
        if not m["health_url"]:
            return True
        deadline = self.monotonic() + m["health_timeout"]
        while True:
            status, body = self.health_get(m["health_url"])
            if status == 200:
                if not m["health_field"]:
                    return True
                try:
                    if str(json.loads(body).get(m["health_field"])) == version:
                        return True
                except (ValueError, AttributeError):
                    pass
            if self.monotonic() >= deadline:
                return False
            self.sleep(2)

    def snapshot(self, pkg, old, m):
        d = os.path.join(self.state_dir, "snapshots", pkg)
        os.makedirs(d, mode=0o750, exist_ok=True)
        path = os.path.join(d, old + ".tar")
        rc, out = self.run(["tar", "-C", "/", "-cf", path, "--"] + [p.lstrip("/") for p in m["snapshots"]])
        if rc != 0:
            raise Refused("snapshot failed: " + out[-200:])
        for name in os.listdir(d):
            if name != old + ".tar":
                os.remove(os.path.join(d, name))
        return path

    def restore_snapshot(self, path, m):
        for target in m["snapshots"]:
            if os.path.isdir(target) and not os.path.islink(target):
                for child in os.listdir(target):
                    full = os.path.join(target, child)
                    shutil.rmtree(full) if os.path.isdir(full) and not os.path.islink(full) else os.remove(full)
        return self.run(["tar", "-C", "/", "-xf", path])[0] == 0

    def rollback(self, pkg, old, bad, old_deb, snap, m):
        """Put the previous version back. Returns True when it runs and answers again."""
        self.log("rolling %s back from %s to %s" % (pkg, bad, old))
        if not old_deb or not os.path.exists(old_deb):
            self.log("ROLLBACK IMPOSSIBLE: previous package file is gone; %s is left as it is" % pkg)
            return False
        if not self.apt_install(old_deb, downgrade=True):
            return False
        if snap:
            self.units_cmd("stop", m["units"])
            if not self.restore_snapshot(snap, m):
                self.log("snapshot restore failed")
            self.units_cmd("start", m["units"])
        else:
            self.units_cmd("restart", m["units"])
        return self.healthy(m, old)

    # -- one repo
    def process_repo(self, entry):
        repo, pkg = entry["repo"], entry["package"]
        installed = self.installed_version(pkg)
        if installed is None:
            self.log("%s: not installed, first install is manual" % pkg)
            return self.record(pkg, "skipped:not_installed")
        release = self.api_json("/repos/%s/releases/latest" % repo)
        tag = str(release.get("tag_name", ""))
        manifest_url = self.asset_url(repo, release, "holocron.json")
        if not manifest_url:
            self.log("%s: latest release %s has no holocron.json, not opted in" % (repo, tag))
            return self.record(pkg, "skipped:not_opted_in", installed)
        try:
            m = validate_manifest(json.loads(self.fetcher.get_bytes(manifest_url, "application/octet-stream")), pkg, tag)
            version = m["version"]
            if self.version_ge(installed, version):
                return self.record(pkg, "up_to_date", installed)
            if version in self.failed_versions(pkg):
                return self.record(pkg, "skipped:failed_version", installed)
            old_deb = self.ensure_rollback_deb(repo, pkg, installed)
            new_deb = self.fetch_deb(repo, release, m["asset"], pkg, version, m["sha256"])
        except Refused as exc:
            self.log("%s: %s" % (pkg, exc))
            return self.record(pkg, "skipped:refused", installed, error=exc)
        if self.dry_run:
            return self.log("DRY RUN: would upgrade %s %s -> %s" % (pkg, installed, version))
        snap = None
        if m["snapshots"]:
            self.units_cmd("stop", m["units"])
            try:
                snap = self.snapshot(pkg, installed, m)
            except Refused as exc:
                self.units_cmd("start", m["units"])
                return self.record(pkg, "failed", installed, error=exc)
        self.log("upgrading %s %s -> %s" % (pkg, installed, version))
        ok = self.apt_install(new_deb)
        if ok:
            self.units_cmd("restart", m["units"])
            ok = self.healthy(m, version)
        if ok:
            self.prune_cache(pkg, version)
            return self.record(pkg, "upgraded", version)
        back = self.rollback(pkg, installed, version, old_deb, snap, m)
        if os.path.exists(new_deb):
            os.remove(new_deb)
        result = "rolled_back" if back else "failed"
        self.record(pkg, result, self.installed_version(pkg) or installed, failed=version,
                    error="%s did not install or answer; %s" % (version, "previous version is back" if back else "ROLLBACK DID NOT RESTORE A WORKING STATE"))

    def prune_cache(self, pkg, current):
        d = self.cache_dir(pkg)
        files = [f for f in os.listdir(d) if f.endswith(".deb")]
        files.sort(key=lambda f: os.path.getmtime(os.path.join(d, f)), reverse=True)
        keep = "%s_%s_amd64.deb" % (pkg, current)
        others = [f for f in files if f != keep]
        for f in others[self.cfg["keep_previous"]:]:
            os.remove(os.path.join(d, f))

    def run_all(self, only_repo=None):
        for entry in self.cfg["repos"]:
            if only_repo and entry["repo"] != only_repo:
                continue
            pkg = entry["package"]
            if entry["hold"]:
                self.log("%s: on hold" % pkg)
                self.record(pkg, "skipped:hold")
                continue
            try:
                self.process_repo(entry)
            except Exception as exc:  # one repo never stops the others
                self.log("%s: %s" % (pkg, exc))
                self.record(pkg, "failed", error="%s: %s" % (type(exc).__name__, exc))


def main(argv=None, deps=None):
    ap = argparse.ArgumentParser(description="Install published releases of opted-in apps on the Holocron.")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--dry-run", action="store_true", help="check and download, but install, roll back and snapshot nothing")
    ap.add_argument("--repo", help="only this owner/name")
    args = ap.parse_args(argv)
    deps = deps or {}
    try:
        cfg = load_config(args.config)
        if args.repo and not REPO_RE.match(args.repo):
            raise ConfigError("invalid --repo")
        loose = args.dry_run or os.environ.get("HOLOCRON_UPDATER_ALLOW_NONROOT") == "1"
        token = read_token(cfg["token_file"], enforce_owner=not loose)
        os.makedirs(cfg["state_dir"], mode=0o750, exist_ok=True)
        lock = open(os.path.join(cfg["state_dir"], "lock"), "a")
    except (ConfigError, OSError) as exc:
        print("holocron-updater: " + str(exc), file=sys.stderr)
        return 2
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        return 0  # another run is going
    try:
        _run_locked(args, cfg, token, deps)
    finally:
        lock.close()
    return 0


def _run_locked(args, cfg, token, deps):
    updater = Updater(cfg, deps.get("fetcher") or Fetcher(token), run=deps.get("run", run_command),
                      health_get=deps.get("health_get", loopback_get), sleep=deps.get("sleep", time.sleep),
                      monotonic=deps.get("monotonic", time.monotonic), log=deps.get("log", lambda s: print(s, flush=True)),
                      dry_run=args.dry_run, token=token)
    updater.run_all(args.repo)


if __name__ == "__main__":
    sys.exit(main())
