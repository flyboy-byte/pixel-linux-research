# Status: three tracks

As of 2026-12-25, 17:05.

**In one line:** the phone works well with our own builds. A stranger's 7a still has no Wi-Fi, and that is the gap that matters.

| | [Hardware](HARDWARE.md) | [Everyday use](EVERYDAY.md) | [Android apps](ANDROID-APPS.md) |
|---|---|---|---|
| **State** | Moving again: two merged today | **Active** | Resting |
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data and fingerprint work, with our own builds | Eleven fixes by others tried on the 7a; Tokalot is the default keyboard | 11 apps open without Waydroid; installs as two packages |
| **Upstream** | Wi-Fi after sleep and the Wi-Fi files are **merged**. The rest waits on kernel [#254](https://github.com/omamobile/linux-omamobile/pull/254) and a memory limit | The update fix is **merged**. Derek decides merges with our 7a tests | They use Waydroid and haven't asked for this |
| **Our contribution** | 10 merged, 4 waiting | 1 merged, 4 waiting | Nothing sent, on purpose |
| **Goal** | Wi-Fi works on a fresh 7a install: **1 of 4** steps | Answer Derek's reviews of 2026-12-25: **4 of 4** | Good enough to show: **4 of 8** checks |

## Honest position
- **Strong:** the code gets accepted. 11 of our 19 pull requests are merged, three of them today, and the hardest one (Wi-Fi after sleep) went in with the cause fixed.
- **Weak:** it all works on one phone, with our own kernel and patches. Nobody has done a clean install to prove the rest.
- **Not in our hands:** kernel #254 and the memory limit. Almost every merge also goes through one person, Derek.
- **Better:** dictation on Tokalot has its own bar on the keyboard now and works in every kind of app we tried. Its pull request is [open](https://github.com/sidewinderzz/tokalot/pull/135).

## Next, in this order
1. Screen, lock, sleep and calls working together on the 7a ([the list](EVERYDAY.md#screen-lock-and-sleep)). Calls wake the phone, ring and stay lit, confirmed by a real call. Next is whatever else Logan notices.
2. More fixes by others on the 7a.

Waiting for Derek: [#1657](https://github.com/omamobile/omamobile/pull/1657), no motion samples while the phone is locked. After it's in, rebase [#1636](https://github.com/omamobile/omamobile/pull/1636) on it.

Answered today: [#1636](https://github.com/omamobile/omamobile/pull/1636), [#1618](https://github.com/omamobile/omamobile/pull/1618), [#1643](https://github.com/omamobile/omamobile/pull/1643), and the keyboard issue [#1655](https://github.com/omamobile/omamobile/issues/1655).

**Waiting on Logan:** two short earpiece sounds by ear; a yes and a short message for the ATL dialog fix; later, a yes to send the Wi-Fi sleep fix to the kernel mailing lists, as Derek asked.

Older plans and test logs: [archive/](archive/README.md).
