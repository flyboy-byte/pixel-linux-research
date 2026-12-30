# YouTube watch page under patch 113 (`smallestScreenWidthDp = 540`)

`atl=90cdcbe+changes series-tree=5b842f9ad image=atl-test-gem-ref@a3128bfa5e63 arch=amd64 where=container checks-on date=2026-12-30`

## Headline

Patch 113 (`d23f35e`) reports the **correct** `smallestScreenWidthDp` (`540` at `SCREEN=540x1100`, `160 dpi`), matching Android 35. Earlier ATL left it at `0`, which Android never reports.

Do **not** revert `smallestScreenWidthDp` to `0`. With any `smallestScreenWidthDp` in `1..599` (even `1`, which matches zero `sw*dp` APK resources), YouTube switches its reported `ClientInfo` form factor from `UNKNOWN_FORM_FACTOR` (0) to `SMALL_FORM_FACTOR` (1), and switches its watch page to the current single-row layout with the black Subscribe button on the left (`x=111`) instead of the right edge (`x=506`).

## What we reproduced (and what we did not)

- **Reproduced (4 of 4 `sw > 0` runs):** `atl/baseline.sh`'s `youtube-video` Subscribe check (`crop 90x100+440+400`, `#0f0f0f > 500`) fails with `dark=6` (`page too wide (no Subscribe button at the right)`), whereas `sw=0` passes with `dark=2031`.
- **Not reproduced:** We did **not** reproduce the YouTube video page loading forever on `d23f35e`. In all clean runs (`sw=540`, `sw=400`, `sw=1`, `sw=411` at `411x915`, and `sw=0`), the video loaded and logged `onPlaying(role=PRIMARY)`, with moving frames (`15,231–17,725` changed pixels) and audio. (Because YouTube talks to live servers, an intermittent server-side experiment or earlier hang on `SMALL_FORM_FACTOR` cannot be ruled out.)
- **Also seen in `sw540-final`:** peak audio was `-27.2 dB` (below `baseline.sh`'s `-25 dB` threshold during the quiet intro); other runs measured `-8.9 dB`.

## Evidence: controlled A/B runs on `d23f35e`

Same commit (`d23f35e`), same APK (`youtube-21.50.524.apk`), same microG (`252432038`), same flags (`-X -Xverify:none --sdk-int=29`, `ATL_DEBUG_KEEP_OPEN=1`), run minutes apart. Only `smallestScreenWidthDp` (and screen size for `sw411`) varied:

| Run | Screen | `sw` | `Lagsy.ai(sw)` | `Lahax.ak` (`Lbjha`) | Watch page layout | `Subscribe` label `(x, y)` | `dark +440+400` | `dark 540x120+0+380` | `onPlaying` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `nosw-video` | 540x1100 | `0` | `0` | `UNKNOWN_FORM_FACTOR` (0) | 2-line title, `23M views ...more`, `Blender 1.26M` + Subscribe right, pills row 2 | `(506, 482)` | `2031` | `2389` | yes |
| `sw1-video` | 540x1100 | `1` | `1` | `SMALL_FORM_FACTOR` (1) | 1-line title, `@BlenderOfficial 23M views 12y ago more`, single pill row | `(111, 483)` | `6` | `2175` | yes |
| `sw400-video` | 540x1100 | `400` | `1` | `SMALL_FORM_FACTOR` (1) | same single-row layout | `(111, 483)` | `6` | `2175` | yes |
| `sw411-video` | 411x915 | `411` | `1` | `SMALL_FORM_FACTOR` (1) | same single-row layout | `(111, 411)` | n/a | n/a | yes |
| `sw540-final` | 540x1100 | `540` | `2` | `SMALL_FORM_FACTOR` (1) | same single-row layout | `(111, 483)` | `6` | `2174` | yes |

Because `sw=1` produces the exact same layout as `sw=400`, `sw=411`, and `sw=540`, this is **not** triggered by any `sw*dp` resource qualifier (the smallest in `youtube-21.50.524.apk` is `sw200dp-land`, and there are no `sw480`/`sw500`/`sw520`/`sw540` qualifiers).

## Root cause in YouTube's bytecode

From `dexdump` on `youtube-21.50.524.apk`:

- `classes2.dex` `Lagsy;.ai:(I)I`:
  - `0` -> `0`
  - `1..479` -> `1`
  - `480..599` -> `2`
  - `600..719` -> `3`
  - `>=720` -> `4`
- `classes2.dex` `Lahax;.ak:(Landroid/content/Context;)Lbjha;` (and `Lahax;.aZ`):
  - `0` -> `Lbjha;.a` (`UNKNOWN_FORM_FACTOR`, value `0`)
  - `1`, `2` -> `Lbjha;.b` (`SMALL_FORM_FACTOR`, value `1`)
  - `3`, `4` -> `Lbjha;.c` (`LARGE_FORM_FACTOR`, value `2`)
- `classes.dex` `Llct;.st` writes `Lahax.ak(ctx).f` to `InnertubeContext$ClientInfo.O` (form factor).
- `classes2.dex` `Larwk;.<init>` sends `cff = formFactor.name()`.
- `classes.dex` `Lndo;.bJ`, `classes3.dex` `Layje;.o`, and `classes.dex` `Lsiu;.<init>` also branch on `Lbjha.b`.
- Other `Lagsy;.ah` callers (`Lpqy;.a`, `Liey;.cs`, `Lmwd;.bN`, `Lpnb;.t`, `Layhe;.k`) only test `3`/`4` (tablet), so `0` vs `1`/`2` behave identically there.
- `classes.dex` `Lrf;.Q` and `Lefz;.D` compare `smallestScreenWidthDp` against `600`, so `0` vs `540` behave identically there.

## Comparison with real Android 35 emulator

Headless Android 35 emulator (`wm size` / `wm density`, `dumpsys window displays`):

| Emulator setting | `mGlobalConfiguration` |
| --- | --- |
| `540x1100` @ `160 dpi` | `sw540dp w540dp h1100dp 160dpi lrg long port` |
| `540x1100` @ `240 dpi` | `sw360dp w360dp h733dp 240dpi nrml long port` |
| `1080x2400` @ `420 dpi` (Pixel 7a class) | `sw411dp w411dp h914dp 420dpi nrml long port` |

So `smallestScreenWidthDp = 540` is correct for `540x1100 @ 160 dpi`.

Secondary ATL mismatch observed (not the YouTube watch-page cause): at `540x1100 @ 160 dpi`, Android 35 reports `screenLayout = lrg long` (`0x23`), while ATL `src/api-impl-jni/content/android_content_Context.c` computes `screenLayout` from the monitor (`geometry.width >= 800 && geometry.height >= 800`) instead of the window dp, leaves `LONG` undefined (`0x02`), and `Activity.atl_resized()` does not update `screenLayout`.

## Proposed fix

Do **not** change `smallestScreenWidthDp` in ATL. Update `atl/baseline.sh`'s `youtube-video` Subscribe check so it accepts the black Subscribe button anywhere within the 540 px row (`540x120+0+380`, `#0f0f0f > 500`) and verifies the `Subscribe` label stays inside the 540 px screen width, rather than assuming the legacy `UNKNOWN_FORM_FACTOR` right-edge crop (`90x100+440+400`).

Proposed patch file: [0001-baseline-youtube-video-small-form-factor.patch](patches/0001-baseline-youtube-video-small-form-factor.patch) (unapplied; checked with `git apply --check` from the repo root, not run inside `atl/baseline.sh` because this task only edits inside `atl/reference`).

## Verification status

- Verified: A/B runs on `d23f35e` with `sw=0`, `sw=1`, `sw=400`, `sw=540`, and `411x915` (`sw=411`); `dexdump` of `youtube-21.50.524.apk`; Android 35 emulator `Configuration` dump; `git apply --check` of the proposed patch.
- Unverified: intermittent "load forever" on `d23f35e` (not reproduced here); `atl/baseline.sh` end-to-end with the proposed patch applied; `screenLayout` fix (left out of the patch, noted as a separate follow-up).
- Source copy `/home/logan/projects/phone/upstream/gem-src-ref/android_translation_layer` was restored to clean `d23f35e`.
