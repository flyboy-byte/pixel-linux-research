# The APM firmware's sleep record (gs101, gs201), read only

Which power states the chip has really entered: MIF, SoC, sleep and SICD counts, from the `FLEXPMU_DBG` buffer in the APM SRAM,
as Google's kernel reads it. 32-bit reads inside that SRAM only; nothing is written. **Do not load it as it is: on the 7a (kernel 47, 2027-01-01) `insmod` and the first read hard-reset the phone**, with nothing in the journal or pstore. Which read did it is not known. The likely reason is that part of that SRAM is closed to the application processor. Next try: one read at a time, each offset written to the log and synced before it is read.

```sh
make -C <kernel tree> ARCH=arm64 LLVM=1 O=<its build dir> M=$PWD modules     # after modules_prepare with our config
insmod flexpmu_dbg_ro.ko; cat /sys/kernel/debug/flexpmu_dbg; rmmod flexpmu_dbg_ro
```

Without a `Module.symvers` the build needs `KBUILD_MODPOST_WARN=1`. First look: before and after a few sleeps. On the 9a
([omamobile#988](https://github.com/omamobile/omamobile/issues/988)) every power-down count stayed at zero.
