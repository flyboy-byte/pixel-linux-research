# Does a fix help a second app?

2026-12-23 • Review of saved runs only. No new hardware testing. Source reference
9cac450 compared with 2db81583. Phone baseline recorded in atl/probe 9f7b0b1.

## Evidence for reuse

The strongest lead is the AudioTrack fallback. With the same Unity APK (fc54f426)
and no working ALSA default device, the original laptop run exited after 2 s.
The FMOD thread called AudioTrack.getMinBufferSize and crashed in snd_pcm_hw_refine.
The later runtime handles an unsuccessful PCM open before that call. Its log reached
AudioTrack.play and the process was still alive at the 22 s check. The screenshot
shows only the Unity splash. Count a startup improvement, zero verified gameplay.
Several changes separate the builds, so attribution is provisional.

The fragment change has one demonstrated beneficiary, Flower Finder, with an
additional API override. Compose, DragTree and NewPipe reference the same three
AndroidX classes in their DEX files. They already launched before the change.
They are regression controls. Class references alone cannot show a second benefit.

## Where maintenance is likely to accumulate

Comparing laptop base3 and phone-all, all 11 baseline rows passed. Only YouTube
added generated calls. Across home/search/playback there were six scenario-level
additions but only three unique methods. JobParameters.getNetwork and
JobInfo.Builder.setImportantWhileForeground were already seen on laptop playback.
Context.checkCallingPermission(String) was new across the three scenarios on the
phone. Treat this as a permission review item in Claude's existing denial work.
One run cannot separate timing, account state, content and architecture effects.
DragTree used a different APK hash prefix. Do not describe the inputs as identical.

## Decision rules for the next change

- Before patching, choose a second app, one action and a visible or stored result.
  Exclude apps used to design the fix from the transfer count.
- Hold APK, SDK, image, cache state, network and audio fixed. Toggle only the
  candidate change. Record launch, completed action and restart separately.
- Count transfer only if that second app gains the action without a new exception.
  Record the number of maintained exceptions alongside the working actions.
- Retire the local patch when the upstream build passes those same actions alone.
  A global fallback that only avoids a crash stays separate from a compatibility win.

Local evidence in atl/results/panel-01 and the other worktree's atl/results/base,
base3 and phone-all. Never publish the raw evidence.
