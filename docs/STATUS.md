# Status: three tracks

As of 2026-12-25.

| | [Hardware](HARDWARE.md) | [Everyday use](EVERYDAY.md) | [Android apps](ANDROID-APPS.md) |
|---|---|---|---|
| **State** | Waiting on Omamobile | **Active** | Resting |
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data and fingerprint work, with our own builds | One Connections page with a data limit; the main switches passed 20 of 20 | 11 apps open without Waydroid; installs as two packages |
| **Upstream** | 7a Wi-Fi isn't in yet. It waits on kernel [#254](https://github.com/omamobile/linux-omamobile/pull/254) and on their choice for a memory limit | 40 open fixes by others were never run on a phone. Derek is using our 7a tests to decide merges | They use Waydroid and haven't asked for this |
| **Our contribution** | 8 merged, 6 waiting | 4 waiting | Nothing sent, on purpose |
| **Goal** | Wi-Fi works on a fresh 7a install: **1 of 4** steps | Try three of those fixes on the 7a, keep the good ones: **3 of 3** | Good enough to show: **4 of 8** checks |

**Next action:** Everyday use, pick the next fixes by others to try on the 7a. Our data limit now works on top of [#1623](https://github.com/omamobile/omamobile/pull/1623). [#1637](https://github.com/omamobile/omamobile/pull/1637) passed: phones can take updates again. [Tokalot on the 7a](EVERYDAY.md#tokalot-on-the-7a) is now the default keyboard and needs a real voice.

**Waiting on Logan:** one spoken sentence into Tokalot; two short earpiece sounds by ear; a yes and a short message for the ATL dialog fix.

Older plans and test logs: [archive/](archive/README.md).
