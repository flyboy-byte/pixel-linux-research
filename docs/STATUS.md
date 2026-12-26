# Status: three tracks

As of 2026-12-25, 18:10.

**In one line:** the phone works well with our own builds. A stranger's 7a still has no Wi-Fi, and that is the gap that matters.

| | [Hardware](HARDWARE.md) | [Everyday use](EVERYDAY.md) | [Android apps](ANDROID-APPS.md) |
|---|---|---|---|
| **State** | Moving again: two merged today | **Active** | Resting |
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data and fingerprint work, with our own builds | Thirteen fixes by others tried on the 7a; Tokalot is the default keyboard | 11 apps open without Waydroid; installs as two packages |
| **Upstream** | Wi-Fi after sleep and the Wi-Fi files are **merged**. The rest waits on kernel [#254](https://github.com/omamobile/linux-omamobile/pull/254) and a memory limit | The update fix is **merged**. Derek decides merges with our 7a tests | They use Waydroid and haven't asked for this |
| **Our contribution** | 10 merged, 4 waiting | 1 merged, 5 waiting | One memory fix [sent to ATL](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) |
| **Goal** | Wi-Fi works on a fresh 7a install: **1 of 4** steps | Answer Derek's reviews of 2026-12-25: **4 of 4** | Good enough to show: **4 of 8** checks |

## Honest position
- **Strong:** the code gets accepted. 11 of our 20 pull requests are merged, three of them today, and the hardest one (Wi-Fi after sleep) went in with the cause fixed.
- **Weak:** it all works on one phone, with our own kernel and patches. Nobody has done a clean install to prove the rest.
- **Not in our hands:** kernel #254 and the memory limit. Almost every merge also goes through one person, Derek.
- **Better:** dictation on Tokalot has its own bar on the keyboard now and works in every kind of app we tried. Its pull request is [open](https://github.com/sidewinderzz/tokalot/pull/135).

## How it's going upstream (looked at 2026-12-25, 17:45)
- **Derek merges in one batch a day**, about 11:00 to 14:00 our time on the 24th and 25th. Work that is ready and answered before then gets its turn; afterwards it waits a day. 315 pull requests are open.
- **Our tests count.** #1637 was merged 14 minutes after our report. The other eleven fixes we tested are still open: four reports came in during today's batch, seven after it. Tomorrow shows whether they move.
- **Reviews get an answer the same day.** Nothing is waiting on us. Of ours, #1657, #1659, #1638 and #1615 have had no look from Derek yet.
- **What we change:** no pile of new pull requests before those four move. Tests go first to fixes for things this phone really shows, and not only to one author's.

## Next, in this order
Logan's order (2026-12-25): polish and working right after an install come before big features. Every step costs credits, so pick what the most people notice.

1. **What a fresh install lacks.** Most of what makes our 7a good is our own builds and fixes. List what a stranger's 7a gets today, and send the cheapest missing pieces first. First one: calls that make no sound after a restart. The fix, [omatel #5](https://github.com/omamobile/omatel/pull/5), waits for its author; we offered to finish it (2026-12-25).
2. After Derek's next batch: read every answer, rebase [#1636](https://github.com/omamobile/omamobile/pull/1636) if #1657 is in, and [#1643](https://github.com/omamobile/omamobile/pull/1643) if #1615 is.
3. Lock and sleep: whatever still bothers Logan, then fixes by others for it.
4. ATL, one piece at a time: [the comparison with Waydroid, then microG](ANDROID-APPS.md#ideas-in-order-of-use).

Left alone: [#1504](https://github.com/omamobile/omamobile/pull/1504), because the lock answers fast here and the 7a would show no difference. [#1457](https://github.com/omamobile/omamobile/pull/1457), no sleep on a computer's cable. Derek is deciding how it should behave.

**Waiting on Logan:** two short earpiece sounds by ear; later, a yes to send the Wi-Fi sleep fix to the kernel mailing lists, as Derek asked.

Older plans and test logs: [archive/](archive/README.md).
