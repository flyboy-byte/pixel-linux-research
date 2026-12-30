# Durability Probes on AHL (`ahl 1.0.0-beta.1`)

Ran `durability.atl` (`v1.apk`, `v2.apk` same key, `v2-otherkey.apk` different key) on `ahl 1.0.0-beta.1 (155f7816411c)` (Android 16 / API 36, `x86_64`, headless Sway `1080x2400 scale 2.5`).

## Run command

```bash
./build.sh
AHL_BIN=/path/to/AppRun python3 ./test_ahl.py
```

`test_ahl.py` starts an isolated headless Sway session and private `dbus-daemon`, boots AHL with `env -i PATH=/usr/bin HOME=... XDG_RUNTIME_DIR=...`, launches `durability.atl` with `--size 1080x2333`, scopes `SIGKILL` strictly to PIDs matching our own `AHL_HOME` via `/proc/<pid>/environ` or `mountinfo`, and cleans up only its own processes on exit.

## Results: 20/20 passed (with `--size 1080x2333`)

| Test | Result | Evidence |
|---|---|---|
| `paths_and_cache_separation` | PASS | `/data/user/0/durability.atl/{files,cache,code_cache,no_backup,databases/dur.db}`, all 4 sentinels present on host under `$AHL_APPS/durability.atl/` |
| `normal_write_restart_read` | PASS | `journal=delete`, `db_state=EXISTS:32768`, `plain`/`synced`/`atomic`/`commit`/`apply`/`db` intact |
| `cache_persists_across_restart` | PASS | `cache=norm1-cache-v1` |
| `sharedprefs_apply_immediate_finish` | PASS | `commit=af1-c apply=af1-a` |
| `sharedprefs_apply_immediate_sigkill` | PASS | `commit=ak0-c apply=ak0-a` (both survived `SIGKILL`) |
| `sharedprefs_apply_after_3s_sigkill` | PASS | `commit=ak3-c apply=ak3-a` |
| `write_all_sigkill_delete` | PASS | `actual_jmode=truncate`, `ro_err=NONE`, `integ=ok`, files/prefs/db intact |
| `write_all_sigkill_wal` | PASS | `actual_jmode=wal`, `ro_err=NONE`, `integ=ok`, files/prefs/db intact |
| `sqlite_uncommitted_rollback_delete` | PASS | `integ=ok`, `base` kept, `uncomm=MISSING` |
| `sqlite_uncommitted_rollback_wal` | PASS | `integ=ok`, `base` kept, `uncomm=MISSING` |
| `sqlite_stress_sigkill_delete` | PASS | `integ=ok`, `ro_err=NONE`, `counter=25`, `events=25`, `atomic=step=25` |
| `sqlite_stress_sigkill_wal` | PASS | `integ=ok`, `ro_err=NONE`, `counter=26`, `events=26`, `atomic=step=26` |
| `file_synced_survives_unclosed_and_trunc_sigkill` | PASS | `synced=uf1-base-synced`, `unclosed=EMPTY`, `trunc_window=EMPTY` |
| `update_v1_to_v2_data_and_sqlite_upgrade` | PASS | `pre_tok=upd1`, `upg=1->2:2`, `post_ver=2`, `post_tok=upd2` |
| `update_otherkey_refused_keeps_data` | PASS | `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, v2 data intact |
| `downgrade_v2_to_v1_refused_keeps_data` | PASS | `INSTALL_FAILED_VERSION_DOWNGRADE`, v2 data intact |
| `corrupt_apk_refused_keeps_data` | PASS | `INSTALL_PARSE_FAILED_NO_CERTIFICATES`, v2 data intact |
| `broker_restart_keeps_data` | PASS | `plain=upd2-plain-v2`, `tok=upd2`, `integ=ok` |
| `remove_keep_data_vs_purge` | PASS | `--remove` kept `upd2`; `--remove --purge` cleared to `MISSING` |
| `clear_wipes_data` | PASS | `plain=MISSING`, `db=MISSING` |

## Notable finding (without `--size 1080x2333`)

Before switching `test_ahl.py` to launch with `--size 1080x2333`, 18/20 passed and both `sqlite_stress_sigkill_*` reported `counter != events` (`counter=21 events=43`, `counter=26 events=52`) with `integ=ok ro_err=NONE`.
Cause: **AHL cold-start resize + probe design** — AHL's default `550x1080 -> 1080x2333` launch resize recreated `MainActivity` 149 ms after `onCreate`, and `durability.atl` spawned a second concurrent `tx_stress` thread in the same process. SQLite stayed intact even with both threads writing during `SIGKILL`.

## Not tested

- Physical power loss / kernel panic / block-device write reordering (`dm-flakey`)
- ARM64 / phone hardware / f2fs / eMMC behavior
- `SharedPreferences` `.bak` recovery after corrupt XML
- `ahl` Settings' cache-clear action (`ahl_clear_caches`) and `ahl` `SIGKILL` of the broker process itself (only clean `ahl stop` + `ahl boot` tested)
- `atl/phone/atl-app` / `atl-open` host tests (ATL-specific, not applicable to AHL)
