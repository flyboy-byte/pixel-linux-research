# Long-term goals

Logan's engineering ambitions, last written 2026-12-30. **Directions to explore, not requirements or a roadmap.** Change them
when something better shows up. What is being done now lives in [STATUS.md](STATUS.md).

**Reading this as a new session:** each section says what Logan wants, then, under *Claude suggests*, places you might look.
The first is intent. The second is only a proposal: take it, beat it or ignore it, and don't report it as Logan's plan.

## The whole idea
A phone that is a real, open computer: one you can understand down to the hardware, change, and trust for daily use. And the
ability to keep building it with what Logan has, which is one Pixel 7a and a 16 GB laptop, with no desktop and no budget for more
phones. So favour work that **carries over to other mobile Linux devices**: the 7a is the bench, not the point.

## Make it good to use
**Android apps.** Everyday apps run well on mobile Linux and feel like the phone's own: they install, open, notify, sleep and
go away like anything else, at a reasonable cost. [AHL is the target](ANDROID-APPS.md); ATL is kept, frozen.
*Claude suggests:* what an app costs when you aren't looking at it; typing, Back, notifications and file picking; one way to
install and manage apps whatever runs them.

**Efficiency and battery.** A phone that lasts the day, and software that only spends what it needs.
*Claude suggests:* [real deep sleep](SLEEP.md) is likely the largest gap to stock Android; then whatever wakes the phone or draws
while idle. Measure first; a fix that helps every Tensor or every mobile Linux phone is worth more.

**Everyday use.** Works right after an install, and polished, before big new features.
*Claude suggests:* close [what a stranger's 7a lacks](HARDWARE.md#what-a-strangers-7a-lacks-today); use the phone the way a person
would and fix what gets in the way.

## Explore what an open phone can do
**Beyond a smartphone.** Try things nobody on mobile Linux has, and things locked-down phones don't allow.
*Claude suggests:* the phone as a pocket server, instrument or controller; docked and driving a screen; local speech and other
on-device tools; automation from a shell, locally or from another machine.

**Hardware, radio and reverse engineering.** Understand what the closed parts do and put it to use; follow curiosity into
experimental systems work and unexpected capabilities.
*Claude suggests:* list what the modem, Wi-Fi, Bluetooth, GNSS, NFC, sensors and accelerators can do that nothing uses yet,
then pick one. Stay legal on the air, and keep the [hard limits](../AGENTS.md) that protect the phone.

**Our own tools and systems.** Useful things of our own, beyond fixing others'.
*Claude suggests:* the phone test and remote-control tools, the dashboard and dictation already exist; make the best of them
something another person could install.

## Stay able to build it
**Independent development.** Change and maintain complex software on accessible hardware, without a build farm.
*Claude suggests:* replace one component inside a released build before rebuilding the world (first done for AHL, 2026-12-30);
incremental and cross builds; reproducible setups; write down what worked so the next person can repeat it.

**Upstream and sustainability.** Fixes go back where they belong, and small projects get help with what limits them: testing on
real hardware, build access, maintenance.
*Claude suggests:* test other people's changes on the 7a; small, proven, general changes; lower the cost of building a project
so more people can help it. Don't carry patches that could be upstream.

## Standing
From Logan: run our own build on the newest upstream; contribute first, while personal curiosity still drives; no hours on one
app's looks; say what was tested and what wasn't.

**Not planned:** new phones or work that needs a second device; ATL development unless Logan reopens it. An ATL and AHL mix stays
possible if evidence favours it, and isn't being built.

The words behind this: [direction of 2026-12-30](archive/DIRECTION-2026-12-30.md). Older goals: [archive/GOALS.md](archive/GOALS.md).
