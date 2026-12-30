# ATL Application Data Durability Findings

Tested against base commit `db5dc4b` (x86_64 host, Docker image `atl-test-patched`, id `sha256:600751322fe2e7f7726f5e32c2c156579bd4f86293486d3a892240ae637b2883`).
Nothing in `atl/phone/` or ATL itself was edited.

## Run command

```bash
atl/durability/run.sh
```

Builds three disposable APKs (`v1.apk`, `v2.apk` same key, `v2-otherkey.apk` different key) under `atl/durability/out/`, runs host tests against `atl/phone/atl-app` and `atl/phone/atl-open` with a disposable `XDG_DATA_HOME`, then runs container tests in `atl-test-patched` with `--memory 2g --network none` and disposable `/mnt` (data) and `/home/b/.cache` (cache) mounts matching `atl/phone/atl-open`.

Temporary files default to `$HOME/.cache/atl-gem-durability` (override with `TMPDIR`).

## Results (latest full run: `atl/durability/run.sh`, exit 1)

- Host (`test_atl_app.py`): **11 passed, 7 failed** (18 total)
- Container (`test_container.py`): **13 passed, 3 failed** (16 total)

### What passed (data kept / handled cleanly)

- Fresh install, valid `.desktop`, `atl-app list`, `v1 -> v2` update keeping data and `--no-net`
- Wrong-key update refused, corrupt `classes.dex` update refused, truncated APK update refused, data and old APK untouched
- Half-written pre-existing `new.part` does not harm old APK; next valid update recovers and clears `new.part`
- Downgrade `v2 -> v1` (same key) is allowed (`rc=0`) and preserves data (`atl-app` does not compare `versionCode`)
- `flock` blocks `install` and `remove` while open; after `SIGKILL` of the lock holder, kernel releases lock and update succeeds
- `remove --keep-data` keeps `data/`, `cache/`, `signer`, `no-net`; failed/wrong-key reinstalls leave data untouched; same-key reinstall restores everything
- Full `remove` deletes `atl-apps/<pkg>/`, `.desktop`, and icon; reinstall starts clean with internet back on
- Missing `signer` with valid target APK still preserves `--no-net` inferred from `.desktop`
- Normal write + clean restart keeps `files/` (`plain`, `synced`, `atomic`), `SharedPreferences` (`commit` and `apply`), and SQLite (`dur.db`, `PRAGMA integrity_check=ok`)
- `SharedPreferences.apply()` survived immediate `finish()`, immediate `SIGKILL`, and 3 s-delayed `SIGKILL` in `atl-test-patched`
- `write_all` + immediate `SIGKILL` kept files, prefs, and SQLite rows in both `DELETE` and `WAL` journal modes (`integrity_check=ok`)
- SQLite uncommitted transaction + `SIGKILL` rolled back cleanly in both `DELETE` and `WAL` modes (`base` row intact, `uncommitted` missing, `integrity_check=ok`)
- SQLite stress loop + mid-flight `SIGKILL` kept consistent counters and `integrity_check=ok` in both `DELETE` (`counter=29, events=29, atomic=step=29`) and `WAL` (`counter=28, events=28, atomic=step=28`). Note: an earlier run where `read_all` used only `OPEN_READONLY` failed to open `dur.db` after mid-flight `SIGKILL` in `DELETE` mode (consistent with a hot rollback journal requiring write access to roll back); this run added an `OPEN_READWRITE` fallback, and `ro_err=NONE` happened on this run.
- Synced baseline file survived `SIGKILL` alongside an unclosed `BufferedOutputStream` (`EMPTY`) and naive truncating overwrite (`EMPTY`)
- Real `atl-app` `v1 -> v2` update kept v1 files/prefs/DB readable by v2, ran `SQLiteOpenHelper.onUpgrade(1 -> 2)` preserving both v1 rows (`1->2:2`), and persisted subsequent v2 writes
- In-container `remove --keep-data` kept runtime data; full `remove` wiped runtime data (`MISSING`)

## Real defects / data-loss risks (with smallest reproducers)

### 1. App cache is routed to `/tmp/atl_cache/<pkg>`, ignoring `$data/cache`, and lost on every restart
- **Where:** `atl-test-patched` (`Context.getCacheDir()` / `getCodeCacheDir()`) + `atl/phone/atl-open:88-89` (`--tmpfs /tmp` and `--bind "$data/cache" /home/b/.cache`).
- **Observed:**
  - `filesDir=/mnt/durability.atl.apk_/files`
  - `cacheDir=/tmp/atl_cache/durability.atl`
  - `codeCacheDir=/tmp/atl_cache/durability.atl/code_cache`
  - `noBackupDir=/mnt/durability.atl.apk_/no_backup/durability.atl`
  - `dbPath=/mnt/durability.atl.apk_/databases/dur.db`
  - `cache_in_host_cache=False`, `cache_in_host_data=False`, `codecache_in_host_cache=False`, `codecache_in_host_data=False`
  - `cache_persists_across_restart`: `cache=MISSING` after clean exit and restart.
- **Smallest reproducer:** `test_container.py` tests `paths_and_cache_separation` and `cache_persists_across_restart` (write to `getCacheDir()`, exit, restart, read back).
- **Impact:** Under `atl-open`'s `--tmpfs /tmp`, every app loses its cache and code cache on every exit (and `$data/cache` stays unused). Without `--tmpfs /tmp`, apps share `/tmp/atl_cache/`.

### 2. Non-atomic `signer` write can bypass key check (0-byte) or lock out updates (partial)
- **Where:** `atl/phone/atl-app:448-450,469` (`record.write_text(who + '\n')` truncates in place, no temp+rename or `fsync`).
- **Observed:**
  - Empty `signer` (0 bytes, e.g. crash/power loss during `write_text`): `before` is `""` (falsy), so `if before and before != who:` is skipped and `atl-app install v2-otherkey.apk` **succeeds**, replacing the app with a different signing key over existing data.
  - Truncated `signer` (16 bytes): `atl-app install v2.apk` (same key) is refused with `another key`, and `remove --keep-data` preserves the broken `signer`.
- **Smallest reproducer:** `atl-app install v1.apk`; truncate `$XDG_DATA_HOME/atl-apps/durability.atl/signer` to 0 bytes -> `atl-app install v2-otherkey.apk` succeeds (or truncate to 16 bytes -> `atl-app install v2.apk` fails). See `test_atl_app.py` tests `empty_signer_blocks_other_key` and `partial_signer_blocks_same_key_update`.

### 3. Non-atomic `.desktop` write locks out both `install` and `remove`
- **Where:** `atl/phone/atl-app:423-425,486` (`entry(apk.package).write_text(...)` truncates in place).
- **Observed:** Truncating `<pkg>.desktop` to `[Desktop En` makes `ours()` return `False`, so `atl-app install v2.apk` fails with `something else is in the launcher as durability.atl already` (and `atl-app remove` fails too).
- **Smallest reproducer:** `atl-app install v1.apk`; overwrite `$XDG_DATA_HOME/applications/durability.atl.desktop` with `[Desktop En`; run `atl-app install v2.apk`. See `test_atl_app.py` test `truncated_desktop_recovery`.

### 4. Failed `os.replace()` mutates `no-net` and leaves `new.part` behind
- **Where:** `atl/phone/atl-app:451-468` (`offline.touch()`/`unlink()` runs before `os.replace(part, target)`, and `except Problem:` does not catch `OSError` to unlink `new.part`).
- **Observed:** Forcing `os.replace` to fail (`IsADirectoryError`) returned `rc=1`, mutated `no-net` (`no_net_mutated=True`), and left `new.part` on disk (`part_left=True`).
- **Smallest reproducer:** `test_atl_app.py` test `failed_replace_keeps_nonet_and_cleans_part`.

### 5. APK filename change silently switches to an empty data directory
- **Where:** ATL derives data subdir from the APK basename (`durability-v1.apk_/` vs `durability-v2.apk_/`). `atl-open:90` masks this by always bind-mounting the APK at `/opt/atl/apks/$name.apk`.
- **Observed:** Writing with `/opt/atl/apks/durability-v1.apk` and reading with `/opt/atl/apks/durability-v2.apk` on the same `/mnt` produced `plain=MISSING db_tok=MISSING` and created two dirs: `durability-v1.apk_` and `durability-v2.apk_`.
- **Smallest reproducer:** `test_container.py` test `apk_filename_change_preserves_data`.

### 6. Missing `signer` + corrupt `<pkg>.apk` blocks recovery via `install`
- **Where:** `atl/phone/atl-app:448` (`signer(target)` raises `Problem` when `record` does not exist and `target` is corrupt).
- **Observed:** `atl-app install v2.apk` fails with `atl-app: the signature does not hold: not a zip file`. Workaround: `atl-app remove <pkg> --keep-data` deletes `<pkg>.apk` while keeping data.
- **Smallest reproducer:** `test_atl_app.py` test `missing_signer_corrupt_target_recovery`.

### 7. Bit flip in compressed `AndroidManifest.xml` raises uncaught `zlib.error` traceback
- **Where:** `atl/phone/atl-app:291-294` (`Apk.__init__` does not catch `zlib.error`).
- **Observed:** Old APK and app data remain intact, but `atl-app` exits with a Python traceback instead of a clean `atl-app: ...` message.
- **Smallest reproducer:** Flip byte 100 of `v2.apk` and run `atl-app install`. See `test_atl_app.py` test `corrupt_manifest_clean_error`.

### 8. `atl-open` ignores `XDG_DATA_HOME` for app data
- **Where:** `atl/phone/atl-open:6` hardcodes `data=$HOME/.local/share/atl-apps/$name`, while line 27 uses `${XDG_DATA_HOME:-$HOME/.local/share}` when reading `.desktop`.
- **Observed:** Running `atl-open` with stubbed `atl-wayland-box` and distinct `HOME` / `XDG_DATA_HOME` created `$HOME/.local/share/atl-apps/durability.atl` instead of `$XDG_DATA_HOME/atl-apps/durability.atl`.
- **Smallest reproducer:** `test_atl_app.py` test `atl_open_respects_xdg_data_home`.

## Also noted (not tested as failures)

- `atl/phone/atl-app` makes no `fsync()` calls on `new.part`, `signer`, `.desktop`, icon, or parent directory.

## Not tested

- Physical power loss / kernel panic / block-device write reordering (e.g., `dm-flakey`)
- ARM64 / phone hardware / f2fs / eMMC behavior
- Full live `atl-open` launch with real `bwrap` and Wayland compositor (tested `atl-open` only with a stubbed `atl-wayland-box` for path check; tested runtime durability directly in `atl-test-patched` with matching mounts)
- Real third-party APKs (e.g., NewPipe, DragTree, microG)
- Live race `SIGKILL` during `atl-app`'s actual `copyfile`/`write_text` syscalls (tested the resulting truncated/empty states deterministically instead)
- `SharedPreferences` `.bak` recovery after a corrupt XML file
- `rc_k` print variable in `test_container.py` was fixed after the run above (syntax-checked only; did not re-run the 4.5-minute container suite for that print fix)
