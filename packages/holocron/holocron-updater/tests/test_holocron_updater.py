"""Tests for holocron_updater: no network, no root, no real apt. Run:
python3 -m unittest discover -s packages/holocron/holocron-updater/tests -v
"""
import fcntl
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import holocron_updater as hu  # noqa: E402

TOKEN = "github_pat_TESTONLYNOTREAL"
REPO, PKG = "kvgenius/ExampleApp", "exampleapp"
API = hu.API_BASE


def deb_bytes(pkg, ver, arch="amd64"):
    return json.dumps({"Package": pkg, "Version": ver, "Architecture": arch}).encode()


def vtuple(v):
    return tuple(int(x) for x in v.split("."))


class FakeFetcher:
    def __init__(self):
        self.files = {}
        self.calls = []

    def get_bytes(self, url, accept, limit=0):
        self.calls.append(url)
        if url not in self.files:
            raise hu.HttpError("HTTP 404 from GitHub")
        return self.files[url]

    def download(self, url, dest, limit=0):
        data = self.get_bytes(url, "application/octet-stream")
        with open(dest, "wb") as fh:
            fh.write(data)
        return hashlib.sha256(data).hexdigest()

    def add_release(self, tag, pkg=PKG, ver=None, latest=True, manifest=True, sha=None, manifest_pkg=None,
                    health_url="http://127.0.0.1:9000/status", units=("exampleapp.service",), snaps=(), sidecar=True):
        ver = ver or tag.lstrip("v")
        name = "%s_%s_amd64.deb" % (pkg, ver)
        deb = deb_bytes(pkg, ver)
        assets, base = [], "%s/repos/%s/releases/assets/" % (API, REPO)

        def add(n, data):
            url = base + str(len(self.files) + 1)
            self.files[url] = data
            assets.append({"name": n, "url": url})

        add(name, deb)
        if sidecar:
            add(name + ".sha256", ("%s  %s\n" % (hashlib.sha256(deb).hexdigest(), name)).encode())
        if manifest:
            m = {"schema_version": 1, "package": manifest_pkg or pkg, "version": ver,
                 "deb": {"asset": name, "sha256": sha or hashlib.sha256(deb).hexdigest()},
                 "health": {"url": health_url, "version_field": "server_version", "timeout_seconds": 10} if health_url else None,
                 "units": list(units), "snapshot_paths": list(snaps)}
            add("holocron.json", json.dumps(m).encode())
        rel = json.dumps({"tag_name": tag, "assets": assets}).encode()
        self.files["%s/repos/%s/releases/tags/%s" % (API, REPO, tag)] = rel
        if latest:
            self.files["%s/repos/%s/releases/latest" % (API, REPO)] = rel


class FakeSystem:
    """Stands in for dpkg, apt-get, systemctl, tar and the health endpoint."""

    def __init__(self, installed="1.0.0", healthy_versions=("1.0.0", "1.1.0")):
        self.installed = installed
        self.healthy_versions = set(healthy_versions)
        self.calls = []
        self.envs = []
        self.apt_fails = False
        self.clock = 0

    def run(self, argv, env=None, timeout=None):
        self.calls.append(list(argv))
        self.envs.append(env)
        cmd = argv[0]
        if cmd == "dpkg-query":
            return (0, "install ok installed " + self.installed) if self.installed else (1, "")
        if cmd == "dpkg" and argv[1] == "--compare-versions":
            return (0, "") if vtuple(argv[2]) >= vtuple(argv[4]) else (1, "")
        if cmd == "dpkg-deb":
            with open(argv[2]) as fh:
                data = json.load(fh)
            return 0, "".join("%s: %s\n" % (k, data[k]) for k in ("Package", "Version", "Architecture"))
        if cmd == "apt-get":
            if self.apt_fails:
                return 100, "E: failed"
            with open(argv[-1]) as fh:
                self.installed = json.load(fh)["Version"]
            return 0, "ok"
        if cmd == "tar" and "-cf" in argv:
            open(argv[argv.index("-cf") + 1], "w").close()
        return 0, ""

    def health_get(self, url):
        ok = self.installed in self.healthy_versions
        return (200, json.dumps({"server_version": self.installed}).encode()) if ok else (503, b"")

    def sleep(self, s):
        self.clock += s

    def monotonic(self):
        return self.clock

    def apt_calls(self):
        return [c for c in self.calls if c[0] == "apt-get"]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = os.path.join(self.tmp.name, "state")
        os.makedirs(self.state)
        self.cfg = {"repos": [{"repo": REPO, "package": PKG, "hold": False}], "keep_previous": 2,
                    "state_dir": self.state, "token_file": os.path.join(self.tmp.name, "token")}
        self.fetch, self.sysm, self.logs = FakeFetcher(), FakeSystem(), []
        self.fetch.add_release("v1.0.0", latest=False)  # the installed version's release, for the rollback copy

    def updater(self, token=None):
        return hu.Updater(self.cfg, self.fetch, run=self.sysm.run, health_get=self.sysm.health_get,
                          sleep=self.sysm.sleep, monotonic=self.sysm.monotonic, log=self.logs.append, token=token)

    def go(self, token=None):
        up = self.updater(token)
        up.run_all()
        return up.status["packages"][PKG]


class DecisionTests(Base):
    def test_no_manifest_means_not_opted_in(self):
        self.fetch.add_release("v1.1.0", manifest=False)
        self.assertEqual(self.go()["last_result"], "skipped:not_opted_in")
        self.assertEqual(self.sysm.apt_calls(), [])

    def test_not_installed_is_skipped_without_network(self):
        self.sysm.installed = None
        self.assertEqual(self.go()["last_result"], "skipped:not_installed")
        self.assertEqual(self.fetch.calls, [])

    def test_same_or_older_version_is_up_to_date(self):
        self.fetch.add_release("v1.1.0")
        self.sysm.installed = "1.1.0"
        self.assertEqual(self.go()["last_result"], "up_to_date")
        self.sysm.installed = "1.2.0"
        self.assertEqual(self.go()["last_result"], "up_to_date")
        self.assertEqual(self.sysm.apt_calls(), [])

    def test_held_repo_is_skipped(self):
        self.cfg["repos"][0]["hold"] = True
        self.fetch.add_release("v1.1.0")
        self.assertEqual(self.go()["last_result"], "skipped:hold")
        self.assertEqual(self.fetch.calls, [])

    def test_failed_version_is_not_retried(self):
        self.fetch.add_release("v1.1.0")
        self.sysm.healthy_versions = {"1.0.0"}
        self.assertEqual(self.go()["last_result"], "rolled_back")
        self.sysm.apt_fails = False
        before = len(self.sysm.apt_calls())
        self.assertEqual(self.go()["last_result"], "skipped:failed_version")
        self.assertEqual(len(self.sysm.apt_calls()), before)
        self.fetch.add_release("v1.2.0")
        self.sysm.healthy_versions = {"1.0.0", "1.2.0"}
        self.assertEqual(self.go()["last_result"], "upgraded")


class RefusalTests(Base):
    def test_sha256_mismatch_refuses(self):
        self.fetch.add_release("v1.1.0", sha="0" * 64, sidecar=False)
        st = self.go()
        self.assertEqual(st["last_result"], "skipped:refused")
        self.assertIn("sha256", st["last_error"])
        self.assertEqual(self.sysm.apt_calls(), [])

    def test_sidecar_and_manifest_must_agree(self):
        self.fetch.add_release("v1.1.0", sha="1" * 64)
        self.assertIn("disagree", self.go()["last_error"])

    def test_package_name_mismatch_refuses(self):
        self.fetch.add_release("v1.1.0", manifest_pkg="otherapp")
        self.assertEqual(self.go()["last_result"], "skipped:refused")
        self.assertEqual(self.sysm.apt_calls(), [])

    def test_non_loopback_health_url_refuses(self):
        for url in ("http://192.168.1.5:9000/s", "http://example.com/s", "https://127.0.0.1/s", "http://127.0.0.1.evil.com/s"):
            self.fetch.add_release("v1.1.0", health_url=url)
            self.assertEqual(self.go()["last_result"], "skipped:refused", url)
        self.assertEqual(self.sysm.apt_calls(), [])

    def test_bad_unit_and_snapshot_paths_refuse(self):
        for kw in ({"units": ("a b.service",)}, {"units": ("x.sh",)}, {"snaps": ("/etc/x",)},
                   {"snaps": ("/var/lib/../etc",)}, {"snaps": ("/var/lib/dpkg",)}, {"snaps": ("/var/lib",)}):
            self.fetch.add_release("v1.1.0", **kw)
            self.assertEqual(self.go()["last_result"], "skipped:refused", kw)

    def test_wrong_package_inside_the_deb_refuses(self):
        self.fetch.add_release("v1.1.0")
        for url, data in list(self.fetch.files.items()):
            if data == deb_bytes(PKG, "1.1.0"):
                self.fetch.files[url] = deb_bytes("evil", "1.1.0")
        self.assertEqual(self.go()["last_result"], "skipped:refused")

    def test_no_way_back_refuses_to_upgrade(self):
        self.fetch.files.pop("%s/repos/%s/releases/tags/v1.0.0" % (API, REPO))
        self.fetch.add_release("v1.1.0")
        st = self.go()
        self.assertEqual(st["last_result"], "skipped:refused")
        self.assertIn("no way back", st["last_error"])
        self.assertEqual(self.sysm.apt_calls(), [])


class InstallTests(Base):
    def test_successful_upgrade(self):
        self.fetch.add_release("v1.1.0", snaps=("/var/lib/exampleapp",))
        os.makedirs(os.path.join(self.state, "snapshots", PKG))
        st = self.go()
        self.assertEqual(st["last_result"], "upgraded")
        self.assertEqual(st["installed_version"], "1.1.0")
        (call,) = self.sysm.apt_calls()
        self.assertIn("Dpkg::Options::=--force-confold", call)
        self.assertNotIn("--allow-downgrades", call)
        self.assertEqual(self.sysm.envs[self.sysm.calls.index(call)], {"DEBIAN_FRONTEND": "noninteractive"})
        self.assertTrue(os.path.exists(os.path.join(self.state, "snapshots", PKG, "1.0.0.tar")))
        cached = os.listdir(os.path.join(self.state, "cache", PKG))
        self.assertEqual(sorted(cached), ["%s_1.0.0_amd64.deb" % PKG, "%s_1.1.0_amd64.deb" % PKG])

    def test_health_failure_rolls_back(self):
        self.fetch.add_release("v1.1.0")
        self.sysm.healthy_versions = {"1.0.0"}
        st = self.go()
        self.assertEqual(st["last_result"], "rolled_back")
        self.assertEqual(st["installed_version"], "1.0.0")
        self.assertEqual(st["failed_versions"], ["1.1.0"])
        first, second = self.sysm.apt_calls()
        self.assertNotIn("--allow-downgrades", first)
        self.assertIn("--allow-downgrades", second)
        self.assertTrue(second[-1].endswith("%s_1.0.0_amd64.deb" % PKG))

    def test_install_failure_rolls_back_and_reports_failed_if_rollback_fails(self):
        self.fetch.add_release("v1.1.0")
        self.sysm.apt_fails = True
        st = self.go()
        self.assertEqual(st["last_result"], "failed")
        self.assertEqual(st["failed_versions"], ["1.1.0"])

    def test_dry_run_installs_and_writes_nothing(self):
        self.fetch.add_release("v1.1.0")
        up = self.updater()
        up.dry_run = True
        up.run_all()
        self.assertEqual(self.sysm.apt_calls(), [])
        self.assertFalse(os.path.exists(os.path.join(self.state, "status.json")))
        self.assertTrue(any("DRY RUN" in line for line in self.logs))


class SecretTests(Base):
    def test_authorization_dropped_on_cross_host_redirect(self):
        handler = hu._AssetRedirects()
        req = urllib.request.Request(API + "/x", headers={"Authorization": "Bearer " + TOKEN, "Accept": "a"})
        new = handler.redirect_request(req, io.BytesIO(), 302, "Found", {}, "https://objects.githubusercontent.com/f")
        self.assertNotIn("authorization", [k.lower() for k in new.headers])
        self.assertNotIn("authorization", [k.lower() for k in new.unredirected_hdrs])
        same = handler.redirect_request(req, io.BytesIO(), 302, "Found", {}, API + "/y")
        self.assertIn("authorization", [k.lower() for k in same.headers])
        with self.assertRaises(hu.HttpError):
            handler.redirect_request(req, io.BytesIO(), 302, "Found", {}, "https://evil.example.com/f")
        with self.assertRaises(hu.HttpError):
            handler.redirect_request(req, io.BytesIO(), 302, "Found", {}, "http://objects.githubusercontent.com/f")
        with self.assertRaises(hu.HttpError):
            handler.redirect_request(req, io.BytesIO(), 302, "Found", {}, "https://evilgithub.com/f")

    def test_fetcher_sends_token_only_to_the_api_host(self):
        seen = []

        class Opener:
            def open(self, req, timeout=None):
                seen.append(req)
                raise OSError("no network")

        f = hu.Fetcher(TOKEN, opener=Opener())
        with self.assertRaises(hu.HttpError) as ctx:
            f.get_bytes(API + "/repos/a/b/releases/latest", "application/vnd.github+json")
        self.assertEqual(seen[0].get_header("Authorization"), "Bearer " + TOKEN)
        self.assertNotIn(TOKEN, str(ctx.exception))
        with self.assertRaises(hu.HttpError):
            f.get_bytes("https://example.com/x", "a")
        self.assertEqual(len(seen), 1)

    def test_token_never_reaches_status_or_logs(self):
        class Leaky(FakeFetcher):
            def get_bytes(self, url, accept, limit=0):
                raise RuntimeError("request with %s failed" % TOKEN)

        self.fetch = Leaky()
        st = self.go(token=TOKEN)
        self.assertEqual(st["last_result"], "failed")
        with open(os.path.join(self.state, "status.json")) as fh:
            self.assertNotIn(TOKEN, fh.read())
        self.assertNotIn(TOKEN, "\n".join(self.logs))
        self.assertTrue(any("***" in line for line in self.logs))

    def test_token_file_rules(self):
        path = self.cfg["token_file"]
        self.assertIsNone(hu.read_token(path))
        with open(path, "w") as fh:
            fh.write(TOKEN + "\n")
        os.chmod(path, 0o644)
        with self.assertRaises(hu.ConfigError):
            hu.read_token(path, enforce_owner=False)
        os.chmod(path, 0o600)
        self.assertEqual(hu.read_token(path, enforce_owner=False), TOKEN)
        if os.getuid() != 0:
            with self.assertRaises(hu.ConfigError):
                hu.read_token(path, enforce_owner=True)


class MainTests(Base):
    def write_config(self):
        path = os.path.join(self.tmp.name, "config.json")
        self.cfg["token_file"] = os.path.join(self.tmp.name, "absent")
        with open(path, "w") as fh:
            json.dump(self.cfg, fh)
        return path

    def test_lock_held_exits_quietly(self):
        path = self.write_config()
        holder = open(os.path.join(self.state, "lock"), "a")
        fcntl.flock(holder, fcntl.LOCK_EX)
        self.addCleanup(holder.close)

        class Boom:
            def get_bytes(self, *a, **k):
                raise AssertionError("must not be called")

        self.assertEqual(hu.main(["--config", path], deps={"fetcher": Boom(), "run": self.sysm.run, "log": self.logs.append}), 0)
        self.assertEqual(self.logs, [])

    def test_bad_config_exits_nonzero(self):
        bad = os.path.join(self.tmp.name, "bad.json")
        with open(bad, "w") as fh:
            json.dump({"repos": [{"repo": "no-slash", "package": PKG}]}, fh)
        self.assertEqual(hu.main(["--config", bad]), 2)

    def test_normal_run_returns_zero(self):
        self.fetch.add_release("v1.1.0")
        path = self.write_config()
        deps = {"fetcher": self.fetch, "run": self.sysm.run, "health_get": self.sysm.health_get,
                "sleep": self.sysm.sleep, "monotonic": self.sysm.monotonic, "log": self.logs.append}
        self.assertEqual(hu.main(["--config", path], deps=deps), 0)
        self.assertEqual(self.sysm.installed, "1.1.0")


if __name__ == "__main__":
    unittest.main()
