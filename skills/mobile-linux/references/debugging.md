# Where bugs hide

Real causes from the 7a. The pattern matters more than the particular bug.

## Look from the side that can see it
- **USB dropped every few seconds.** The phone logged nothing; the laptop's `journalctl -k` was full of signal errors. The 7a needs its own USB signal values and was using a sibling's. The right ones were in stock's device tree.
- **A lost ping isn't a lost link.** Check what else is using it.

## The message names the victim, not the culprit
- **Wi-Fi gone after an ordinary sleep.** It looked like a chip that failed to start. The driver gave back its firmware memory for sleep and asked for it again on waking, but receive buffers had filled the pool. The clue was the timing: it failed in half a second, where a dead chip takes 20. Fix: keep the memory. The retry we wrote first was only a safety net.
- **The desktop crashed now and then.** Hyprland asked for realtime priority, which brings a limit on CPU time without a pause. Under load the kernel killed it. No bug in the code that was running.
- **Speakers missing after some restarts.** Two services conflicted and systemd dropped one without a log line. Read what the units say about each other, not only their logs.

## Doubled or missing halves
- Disabling interrupts twice and enabling once leaves them off. Error paths are where the pairs break: read what a failure undoes, and what the next start assumes.
- A feature can need a kernel option **and** a service (Bluetooth calls and file transfer do).
- `systemctl is-enabled` says "disabled" for units a package links in itself. Ask `systemctl show -p WantedBy`.
- A driver being installed doesn't mean it loads. Look for a `blacklist` line.

## State that lies
- The USB port stayed `configured` after the cable was pulled, so a service kept the phone awake for 7 hours. Check the charger's `online` as well.
- "Phone is dead" was only its boot tries used up: three restarts and the bootloader picks the other slot.
- A tool run by hand misses the settings its service gets. The speaker tool expected a different level and muted everything. Start the unit, not the binary.
- A half-typed note seemed to survive going Home. Home had never run: the command hides its errors, and it was missing a variable. Look at
  the screen after each step, not only at the end.
- A check that can't fail proves nothing. Ask what it would say if the thing were broken.

## Memory, the Pixel 7 family's special case
- Wi-Fi gets a memory pool of its own, but one allocation can take only 256 KiB while ath11k wants 2 MiB pieces. Size a pool for the largest single piece, not only the total. Counters: `/sys/kernel/debug/swiotlb/<pool>/`.
- The pool limits what Linux hands out, not what the chip can reach. Only an IOMMU does that, and here there isn't one in front of Wi-Fi.

## Interface bugs
- Contacts lost its tabs behind the keyboard because every page asked for the tallest page's height. When something is cut off, ask what is claiming the space, not how to move the thing.
- Commands over SSH aren't in the logged-in session. NetworkManager refuses Wi-Fi changes from outside it; go through the desktop.

## When the trail goes cold
Read the driver's history (`git log -S`), the sibling's notes in `device/<codename>/`, and closed issues. Swap one thing with a known-good version to halve the search. If two real tries at the cause taught nothing, write down what's known in a few lines and pick up something else.
