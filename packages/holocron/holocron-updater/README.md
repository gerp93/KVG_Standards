# holocron-updater

> **Superseded** by [`holocron-deploy.md`](../../../holocron-deploy.md) (a self-hosted GitHub runner on the box). Kept only for apps not yet migrated.

The box-side half of [`holocron-auto-install.md`](../../../holocron-auto-install.md): a standard-library-only
Python script, run by a systemd timer, that installs the latest published GitHub release of each opted-in app
that is already installed, health-checks it and rolls back on failure. Read that document for the rules; this
folder is only the code.

- `holocron_updater.py`: the updater (Python 3.9+, one file, no dependencies).
- `holocron-updater.service` / `holocron-updater.timer`: a oneshot run every 15 minutes (plus 2 minutes of jitter).
- `config.example.json`: placeholders only. The real file is `/etc/holocron-updater/config.json` on the box.
- `tests/`: unit tests with a fake `apt`, fake `systemctl` and fake GitHub. They need no network and no root.

## Vendoring

The package is not installed from here. The box's own setup repo copies this folder at a pinned commit, the same
way the other packages in this repo are vendored (see [`packages/godot/kvg_update`](../../godot/kvg_update)):
the copied `holocron_updater.py` starts with the first line

```
# Vendored-from: kvgenius/KVG_Standards packages/holocron/holocron-updater @ <commit> - do not hand-edit
```

and a small script in the setup repo re-copies it from a local checkout and stamps the commit. Fix bugs here, not
in the vendored copy. The script goes to `/usr/local/lib/holocron-updater/`, the two units to
`/etc/systemd/system/`, and the config and token file to `/etc/holocron-updater/` (token mode 0600, owned by root).

## Run the tests

```bash
python3 -m unittest discover -s packages/holocron/holocron-updater/tests -v
```

## Try it without changing anything

```bash
sudo python3 holocron_updater.py --dry-run --repo kvgenius/ExampleApp
```

`--dry-run` checks and downloads, but installs, snapshots and rolls back nothing and does not write `status.json`.
