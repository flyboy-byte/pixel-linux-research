# Status: three tracks

As of 2026-12-26, 19:15. The phone runs our newest build; nothing is half-installed.

**Start here next time:** 1. `scripts/phone upstream` and the answers to our requests. 2. **Sleep uses about 390 mA**, a full battery in 11 hours: [the plan](SLEEP.md). 3. The Wi-Fi bug after installing packages ([HARDWARE](HARDWARE.md), can be caused on purpose). 4. Row 10 and 11 once Logan has tried them.

**In one line:** the phone works well with our own builds. A stranger's 7a still has no Wi-Fi, no sound and no sensors. Sensors are sent, the kernel half of sound is **merged**, Wi-Fi waits on the kernel.

| | [Hardware](HARDWARE.md) | [Everyday use](EVERYDAY.md) | [Android apps](ANDROID-APPS.md) |
|---|---|---|---|
| **State** | Moving again: two merged today | **Active** | Resting |
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data and fingerprint work, with our own builds | Fourteen fixes by others tried on the 7a; Tokalot is the default keyboard | 11 apps open without Waydroid; installs as two packages |
| **Upstream** | Wi-Fi after sleep and the Wi-Fi files are **merged**. The rest waits on kernel [#254](https://github.com/omamobile/linux-omamobile/pull/254) and a memory limit | The update fix is **merged**. Derek decides merges with our 7a tests | They use Waydroid and haven't asked for this |
| **Our contribution** | 10 merged, 5 waiting | 1 merged, 8 waiting | One memory fix [sent to ATL](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) |
| **Goal** | Wi-Fi works on a fresh 7a install: **1 of 4** steps | A stranger's 7a [behaves like ours](HARDWARE.md#what-a-strangers-7a-lacks-today) | Good enough to show: **5 of 8** checks |

## The plan: one list, worked from the top
It changes as we learn, and we keep going down it. Polish and working right after an install come before big features (Logan, 2026-12-25).

| | What | State | Next move |
|---|---|---|---|
| 1 | **Calls ring** | **Works on the phone.** Logan's test calls showed two more bugs: the ring stopped after 1.5 s, and a second call right after the first rang 13 s late. Ringing until answered is **merged** (2026-12-26, [omatel #14](https://github.com/omamobile/omatel/pull/14)); sent: [#1669](https://github.com/omamobile/omamobile/pull/1669). Our finished [omatel #5](https://github.com/omamobile/omatel/pull/5) is offered to its author | Read the answers. No more test calls |
| 2 | **The rest a stranger's 7a lacks** ([the list](HARDWARE.md#what-a-strangers-7a-lacks-today)) | Most of it is sent. **Phone service at boot is written and has its proof:** about 28 starts in two days, all but one three-minute start reached calls and texts by themselves 73 to 250 s after power-on, and every one stopped cleanly | Send it when #1615 is in. **New on the list, and the worst one: 3 restarts and the phone is back in Android** (#804); our readings for the fix are on [#1011](https://github.com/omamobile/omamobile/pull/1011). **Also found and sent:** the home screen waited 12 s for nothing ([#1670](https://github.com/omamobile/omamobile/pull/1670)), and a restart in the first seconds left calls and Wi-Fi off for good ([#1671](https://github.com/omamobile/omamobile/pull/1671), Wi-Fi in #1643). Then call audio, which is off in the package too. **Sensors sent** ([#1672](https://github.com/omamobile/omamobile/pull/1672)); **sound works** on upstream's kernel plus one patch; **all three ran together** in one start (set 42, now our everyday kernel, on today's upstream, all checks pass). **the amplifier patch is merged** (2026-12-26, [#488](https://github.com/omamobile/linux-omamobile/pull/488)). **Next:** the sound card (branch `lynx-sound`, ready on top of #1672, with the dependency on `omamobile-audio` Derek asks for); it goes up when #1672 is in |
| 3 | **Derek's next batch** (about 11:00 to 14:00) | Nothing waits on us | Read every answer; rebase [#1636](https://github.com/omamobile/omamobile/pull/1636) after #1657, [#1643](https://github.com/omamobile/omamobile/pull/1643) after #1615 |
| 4 | **Lock and sleep** | Works; [what was fixed](EVERYDAY.md#screen-lock-and-sleep) | Whatever still bothers Logan, then fixes by others |
| 5 | **ATL, worked on now** (Logan, 2026-12-25) | [Memory fix sent](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411), its check passes. **Measured against Waydroid:** about 240 MB per app, while Waydroid takes 1258 MB before the first one; a first app in 2 s against 18 s; Waydroid is faster once it runs | microG [reaches Google's sign-in page on the phone](ANDROID-APPS.md#ideas-in-order-of-use), and YouTube plays there on our ordinary build. Next: a real sign-in, by Logan, whenever they like |
| 6 | **One clean build of our own** (Logan, 2026-12-26) | [Kernel list](../recipes/kernel.list): 27 changes on the newest upstream, running as `43-ours`, every check passed. [Package list](../recipes/packages.list): 90 commits on the newest upstream, 26 more open fixes by others among them. **Installed on the phone 2026-12-26.** The first start after an install comes up without Wi-Fi, an [open bug](HARDWARE.md). Interface tests: 398 pass | Use it: that is how the others' fixes get tested. When upstream merges something, delete its line |
| 7 | **Pick the phone up and it wakes** (new idea, nobody upstream has it) | **Works, seen by Logan and in the log** (2026-12-26): the sensor chip reports it and the screen service answers 0.35 s later, no key pressed. From deep sleep: the sensor chip woke the phone on its own six times in a row, seen in the log with the motion sensor. **Real lifts from deep sleep: two of two in town**, 0.4 s each | Sent, off by default: [#1682](https://github.com/omamobile/omamobile/pull/1682). Next from the same chip: a double twist for the flashlight, steps |
| 8 | **Silence a ringing call** (nobody could, only decline it) | Written, tested and on the phone: a volume key, or turning the phone over. The ringtone stops, the call rings on. Checked against the live phone service and motion sensor, not yet with a real call | [omatel #14](https://github.com/omamobile/omatel/pull/14) is in, so the agent's half can go: rebase, then send |
| 9 | **Brave Nightly works like Brave on Android** (Logan, 2026-12-26) | On the phone: one bar with the address, a tab button and the menu; the tabs open over the whole page; pages are phone-sized; the tabs come back. [The launcher](../scripts/on-phone/brave/brave-phone) sets Brave's own settings once and passes the phone's flags. Tried by touch on Wikipedia and YouTube | Done (Logan, 2026-12-26) |
| 10 | **Twist the phone twice and the flashlight switches** (new idea) | On the phone since 2026-12-26. The sensor chip offers the gesture; **works in Logan's hand** (2026-12-26, on and off, in the log) | Goes up after #1682, off by default |
| 11 | **Step counter** (new idea, nobody upstream has it) | On the phone since 2026-12-26, with a card on the home screen. The sensor chip offers it and takes the request; **a walk in town on 2026-12-26 counted 0.** Reports came in, all read as 0: the number is most likely an integer that we read as a float. Fix written, not tried yet | Goes up after a walk, off by default |
| 12 | **Sleep that lasts** (the biggest one for daily use) | Asleep it draws about 390 mA, 11 hours on a full battery. The 7 Pro's best with the same chip is 230, stock Android 32 to 50 | [SLEEP.md](SLEEP.md): first what the 7a wastes above the 7 Pro, then real deep sleep |

**Waiting on Logan:** another short walk once the step fix is on; two short earpiece sounds by ear; later, a yes to send the Wi-Fi sleep fix to the kernel mailing lists, as Derek asked.

## Comments and reviews (looked at 2026-12-26, 18:56)
| Thread | What came | Do we owe anything? |
|---|---|---|
| [#1682](https://github.com/omamobile/omamobile/pull/1682), pick up to wake | Derek likes it. He wants a pocket test, a lift from real sleep, a second try when the hub refuses, the switch in the README | Code and README done, trip numbers [reported](https://github.com/omamobile/omamobile/pull/1682#issuecomment-8109238386). **Open:** ten minutes of walking with it in a pocket, a hand over the sensor, and whether it lights again when you lock it and lower your hand |
| [#1643](https://github.com/omamobile/omamobile/pull/1643), Wi-Fi at boot | Derek: earlier points all done. An idea for the failed starts ([HARDWARE](HARDWARE.md)). It needs a published kernel with #473 first | Yes: his two test starts; a rebase after #1615 and #1672 |
| [#1636](https://github.com/omamobile/omamobile/pull/1636), motion stream | Derek: #1657 first. Then both streams must stop while the phone is locked, with a test and a README line | Yes, once #1657 is in |
| Kernel [#488](https://github.com/omamobile/linux-omamobile/pull/488), speakers | **Merged.** Derek, for the sound card: depend on `omamobile-audio`, take the protection files, volume at the "media" stage. Somnius: microphone 3 should work by Google's files, and the 7 Pro's profile would use it as the second channel | Sound card: Derek's list is done on our branch. **Open:** a 7a sound profile with microphones 0 and 2, and why 3 is silent |
| Kernel [#254](https://github.com/omamobile/linux-omamobile/pull/254) | A second reader confirms both bugs. No new code yet | No. Run the fix when it is out |
| Kernel [#254](https://github.com/omamobile/linux-omamobile/pull/254), Wi-Fi interrupts | Its author found two bugs in it and asks Derek to hold the merge. The same code is in our [#473](https://github.com/omamobile/linux-omamobile/pull/473) | Yes: run the author's fix on the 7a the day it is out ([offered](https://github.com/omamobile/linux-omamobile/pull/254#issuecomment-8097181254)), then update #473. Our own small fix runs on the phone until then |
| [#1618](https://github.com/omamobile/omamobile/pull/1618), Services page | Somnius: mobile data without a connection was called a crash. Right | No. Fixed and [answered](https://github.com/omamobile/omamobile/pull/1618#issuecomment-8097328779) |
| [#1672](https://github.com/omamobile/omamobile/pull/1672), sensors | A full review, no blockers: an updated phone would miss the sensors package, and no test noticed a missing overlay | No. Both fixed and [answered](https://github.com/omamobile/omamobile/pull/1672#issuecomment-8097973583) |
| Kernel [#253](https://github.com/omamobile/linux-omamobile/pull/253), [#255](https://github.com/omamobile/linux-omamobile/pull/255) | Closed by their author: #253 isn't needed, #255 became our #473 | No |
| [#1615](https://github.com/omamobile/omamobile/pull/1615), modem settings | A second look at our two changes: both right, no further questions | No. Derek's turn |
| [ATL !411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411), memory fix | The style check failed on one blank line; fixed, passes | No. Their turn |
| [#1643](https://github.com/omamobile/omamobile/pull/1643), Wi-Fi at boot | The switches for the sound chip and the Wi-Fi power pin were missing. Right: both were only in our own overlays. [Answered](https://github.com/omamobile/omamobile/pull/1643#issuecomment-8085540692), split in two | No. Pushed and [reported](https://github.com/omamobile/omamobile/pull/1643#issuecomment-8085998023): Wi-Fi comes up without #253, and the address is right. 2026-12-26: told them the second try isn't enough; it stays a draft until the cause is found |
| [#1647](https://github.com/omamobile/omamobile/issues/1647), speakers off after a quick restart | Somnius wrote the fix, [#1675](https://github.com/omamobile/omamobile/pull/1675). We showed the bug on the 7a and that the fix cures it | No. Derek decides |
| [#1636](https://github.com/omamobile/omamobile/pull/1636), [#1643](https://github.com/omamobile/omamobile/pull/1643) | Derek's reviews of today, all answered | No. Derek's turn |
| [#1657](https://github.com/omamobile/omamobile/pull/1657), [#1659](https://github.com/omamobile/omamobile/pull/1659), [#1638](https://github.com/omamobile/omamobile/pull/1638) | No look yet | No |

- **Derek merges in one batch a day**, so far about 11:00 to 14:00 our time. What is ready before then gets its turn.
- **Our tests count.** #1637 was merged 14 minutes after our report. Eleven other fixes we tested are still open, seven of them reported after today's batch.
- **No pile of new pull requests** before the ones above move. Tests go first to things this phone really shows.

## Honest position
- **Strong:** the code gets accepted. 11 of our 22 pull requests are merged, three of them today, and the hardest one (Wi-Fi after sleep) went in with the cause fixed.
- **Weak:** it all works on one phone, with our own kernel and patches. Nobody has done a clean install to prove the rest.
- **Not in our hands:** kernel #254 and the memory limit. Almost every merge also goes through one person, Derek.

Left alone: [#1504](https://github.com/omamobile/omamobile/pull/1504), because the lock answers fast here and the 7a would show no difference. [#1457](https://github.com/omamobile/omamobile/pull/1457), no sleep on a computer's cable. Derek is deciding how it should behave.

Older plans and test logs: [archive/](archive/README.md).
