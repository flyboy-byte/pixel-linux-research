# ATL Application Data Durability Findings

`atl=0c1897e+changes series-tree=30b1354ad image=atl-test-lc@a791cbfc7921 arch=amd64 where=container checks-on date=2026-12-30`

Round 2 reconciliation against base commit `0c1897e` (`atl/phone/atl-app`, `atl/phone/atl-open`) and Docker image `atl-test-lc` (`a791cbfc7921`, x86_64).
Nothing in `atl/phone/` or ATL itself was edited.

## Run command

```bash
atl/durability/run.sh
```

Prints `atl/stamp.sh "$IMAGE"`, builds three disposable APKs (`v1.apk`, `v2.apk` same key, `v2-otherkey.apk` different key) under `atl/durability/out/`, runs host tests (`test_atl_app.py`) against `atl/phone/atl-app` and `atl/phone/atl-open` with disposable `XDG_DATA_HOME`/`HOME`, and runs container tests (`test_container.py`) in `atl-test-lc` (override with `IMAGE=...`) with `--memory 2g --network none` and disposable `/mnt` (data) and `/home/b/.cache` (cache) mounts matching `atl/phone/atl-open`.

`run.sh` exits non-zero if either suite fails **or** reports 0 tests / a missing `SUMMARY` line.
Temporary files default to `$HOME/.cache/atl-gem-durability` (override with `TMPDIR`).

## Results (latest full run: `atl/durability/run.sh`, exit 1)

- Host (`test_atl_app.py`): **16 passed, 2 failed** (18 total)
- Container (`test_container.py`): **15 passed, 0 failed** (15 total)

The 2 host failures are the still-open items from Round 1: leftover `new.part` on `OSError` in `os.replace()` (finding #4) and `atl-open` ignoring `XDG_DATA_HOME` (finding #8).

## Reconciliation of all 8 Round 1 findings

| # | Original finding (Round 1, `db5dc4b` / `atl-test-patched`) | Status on `0c1897e` / `atl-test-lc` | Evidence / smallest reproducer / reason |
|---|---|---|---|
| 1 | App cache routed to `/tmp/atl_cache/<pkg>`, ignored `$data/cache`, lost on every restart | **Fixed** (moved to `/mnt/<pkg>.apk_/cache`, not `$data/cache`) | `test_container.py`: `paths_and_cache_separation` (`cacheDir=/mnt/durability.atl.apk_/cache`, `codeCacheDir=/mnt/durability.atl.apk_/cache/code_cache`, `cache_in_host_data=True`) and `cache_persists_across_restart` (`cache=norm1-cache-v1`). Note: host `$data/cache` (`/home/b/.cache`) is still unused (`cache_cleared_by_wipe=False`). |
| 2 | Non-atomic `signer` write could bypass key check (0-byte) or lock out updates (partial) | **Fixed** | Fixed in `4c34dbd` (`atl/phone/atl-app:428-433,457,479`): `replace()` writes `.new` + `fsync` + `os.replace`, and `before is not None and before != who` rejects 0-byte and truncated `signer`. Proved by `test_atl_app.py`: `replace_atomicity_on_interrupted_write`, `empty_signer_blocks_other_key`, `partial_signer_fails_closed` (all PASS). |
| 3 | Non-atomic `.desktop` write could truncate launcher entry and lock out `install`/`remove` | **Fixed** (external damage still fails closed) | Fixed in `4c34dbd` (`atl/phone/atl-app:428-433,496`): `.desktop` is written via `replace()`. Proved by `test_atl_app.py`: `replace_atomicity_on_interrupted_write` (PASS). Externally truncating `.desktop` refuses `install`/`remove` to avoid overwriting another app's entry (`truncated_desktop_fails_closed`, PASS). |
| 4 | Failed `os.replace(part, target)` mutated `no-net` and left `new.part` behind | **Partly fixed — `new.part` still there** | `no-net` mutation **fixed** in `0c1897e` (`atl/phone/atl-app:473-478`, moved after `os.replace`); proved by `test_atl_app.py`: `failed_replace_keeps_state` (PASS in both `--net->--no-net` and `--no-net->--net`). Leftover `new.part` **still there**: `except Problem:` (`atl/phone/atl-app:459`) does not catch `OSError`. Smallest reproducer: `test_atl_app.py` test `failed_replace_cleans_part` (FAIL — replace `durability.atl.apk` with a dir, run `atl-app install v2.apk`). Does not lose data or flip settings; next install overwrites `new.part`. |
| 5 | APK filename change silently switches to an empty data directory | **Not a real loss** (under `atl-open`; underlying ATL behavior still there) | Verified directly on `atl-test-lc`: writing as `/opt/atl/apks/durability-v1.apk` and reading as `/opt/atl/apks/durability-v2.apk` on the same `/mnt` produced `plain= MISSING db_tok= MISSING dirs= ['durability-v1.apk_', 'durability-v2.apk_']`. Not a real loss for installed apps because `atl/phone/atl-open:90` always bind-mounts the APK at `/opt/atl/apks/$name.apk`. |
| 6 | Missing `signer` + corrupt `<pkg>.apk` blocks recovery via `install` | **Not a real loss** (intended fail-closed) | With both `signer` absent and `<pkg>.apk` corrupted, no trusted key remains on disk; refusing `install` (`the signature does not hold: not a zip file`) prevents an untrusted key from replacing the app over existing data. Data stays intact, and `atl-app remove <pkg> --keep-data` then `atl-app install v2.apk` recovers cleanly (`test_atl_app.py`: `missing_signer_corrupt_target_fails_closed_and_recovers`, PASS). |
| 7 | Bit flip in compressed `AndroidManifest.xml` raised uncaught `zlib.error` traceback | **Fixed** | Fixed in `03bf1a8` (`atl/phone/atl-app:10,293`): `zlib.error` is caught and raised as `Problem`. Proved by `test_atl_app.py`: `corrupt_manifest_clean_error` (PASS — flipping offset 59, verified to raise `zlib.error`, produces `atl-app: can't read the file: Error -3 while decompressing data: invalid literal/lengths set`, no traceback, old APK and data intact). |
| 8 | `atl-open` ignores `XDG_DATA_HOME` for app data | **Still there** | `atl/phone/atl-open:6` hardcodes `data=$HOME/.local/share/atl-apps/$name` while line 27 uses `${XDG_DATA_HOME:-$HOME/.local/share}` when reading `.desktop`. Smallest reproducer: `test_atl_app.py` test `atl_open_respects_xdg_data_home` (FAIL — stubbed `atl-wayland-box` with distinct `HOME`/`XDG_DATA_HOME` created `$HOME/.local/share/atl-apps/durability.atl`, `used_xdg=False used_home_default=True`). |

## What `test_atl_app.py` covers beyond `atl/phone/test/app.sh`

- Real `v1 -> v2` upgrade and `v2 -> v1` downgrade with `files/`, `shared_prefs/`, `databases/`, `cache/`, `keyring.word`, and `--no-net`
- Real differently-signed APK (`v2-otherkey.apk`) refusal
- 1-bit flip in `classes.dex` and verified `zlib.error` flip in compressed `AndroidManifest.xml`
- Pre-existing truncated `new.part` recovery and `flock` release after `SIGKILL`
- `remove --keep-data` with failed corrupt/wrong-key reinstalls, plus full `remove` and clean reinstall
- `empty_signer_blocks_other_key`, `partial_signer_fails_closed`, `missing_signer_corrupt_target_fails_closed_and_recovers`, `missing_signer_keeps_nonet_from_desktop`, `truncated_desktop_fails_closed`
- Direct unit test of `atl-app`'s `replace()` confirming `fsync` + unchanged target on simulated mid-write `OSError`
- Forced `os.replace(part, target)` `OSError` in both `--net -> --no-net` and `--no-net -> --net` directions (state preservation and `new.part` cleanup)
- `atl-open` `XDG_DATA_HOME` vs `HOME` data location

## Key container results (`atl-test-lc`, 15/15 passed)

- `paths_and_cache_separation`: `filesDir=/mnt/durability.atl.apk_/files`, `cacheDir=/mnt/durability.atl.apk_/cache`, `codeCacheDir=/mnt/durability.atl.apk_/cache/code_cache`, `noBackupDir=/mnt/durability.atl.apk_/no_backup/durability.atl`, `dbPath=/mnt/durability.atl.apk_/databases/dur.db`, `data_survived_cache_wipe=True`, `cache_cleared_by_wipe=False`
- `normal_write_restart_read` & `cache_persists_across_restart`: `journal=delete db_state=EXISTS:7168 cache=norm1-cache-v1`
- `sharedprefs_apply_immediate_finish`, `sharedprefs_apply_immediate_sigkill`, `sharedprefs_apply_after_3s_sigkill`: all kept both `commit` and `apply` values
- `write_all_sigkill_delete` & `write_all_sigkill_wal`: `ro_err=NONE`, `db_integ=ok`, files and prefs intact
- `sqlite_uncommitted_rollback_delete` & `sqlite_uncommitted_rollback_wal`: `base` kept, `uncomm=MISSING`, `integ=ok`
- `sqlite_stress_sigkill_delete` & `sqlite_stress_sigkill_wal`: `counter=30 events=30 atomic=step=30 integ=ok`
- `file_synced_survives_unclosed_and_trunc_sigkill`: `synced=uf1-base-synced`, `unclosed=EMPTY`, `trunc_window=EMPTY`
- `update_v1_to_v2_data_and_sqlite_upgrade`: `pre_tok=upd1 upg=1->2:2 post_ver=2 post_tok=upd2`
- `remove_keep_data_vs_full_remove_in_container`: `kept_ok=True clean_ok=True`

## Also noted (not tested as failures)

- `atl/phone/atl-app` does not `fsync()` `new.part` before `os.replace(part, target)`, does not `fsync()` parent directories after `os.replace()`, and writes icons with `write_text()` (line 488).
- Android app cache now persists inside `/mnt/<pkg>.apk_/cache`, not host `$data/cache` (`/home/b/.cache`).

## Not tested

- Physical power loss / kernel panic / block-device write reordering (e.g., `dm-flakey`)
- ARM64 / phone hardware / f2fs / eMMC behavior
- Full live `atl-open` launch with real `bwrap` and Wayland compositor (`atl-open` tested only with a stubbed `atl-wayland-box` for path resolution)
- Real third-party APKs
- Live race `SIGKILL` during `atl-app`'s actual `copyfile`/`write` syscalls (tested via simulated `OSError` and pre-damaged files instead)
- `SharedPreferences` `.bak` recovery after a corrupt XML file
