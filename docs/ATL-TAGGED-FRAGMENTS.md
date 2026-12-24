# Tagged fragment replace

2026-12-23. Laptop ATL only. Candidate patch, not an upstream merge and not a phone result.

Pinned ATL `9cac450` implements `FragmentTransaction.replace(int, Fragment)` and leaves `findFragmentByTag` returning null. Apps that call `replace(int, Fragment, String)` fail on the unfilled runtime with `NoSuchMethodError`. A filled JAR can hide that call as a no-op.

The candidate is [atl/patches/fragment-tagged-replace.patch](../atl/patches/fragment-tagged-replace.patch), applied after [atl/patches/fragment-creation.patch](../atl/patches/fragment-creation.patch). It stores the fragment tag, implements `getTag()` and `findFragmentByTag`, and keeps the two-argument replace.

Reproduce from `atl/`, using a new output directory:

```sh
./tagged-fragments.sh results/tagged-fragments-01/run-again
```

The measured run is `atl/results/tagged-fragments-01/run/`. Both arms used image `sha256:f2ee2e025c01c1ea8563f5601ac71cee2a847bcab3b1e649279ce082a6c7d1e5`, the same probe APK, default SDK, and fresh storage. Only the unfilled JAR changed.

- Before JAR `bbb5746b900d78fab769ebf9d7f3b4c88e4d5fa8a25be767f9e1e524c36709b3`: two-argument replace still showed `second`, then the tagged call threw `NoSuchMethodError` for `replace(ILandroid/app/Fragment;Ljava/lang/String;)`.
- After JAR `1ad4b0dd649c8628aec88c1a588308a2aad5518e7f3ae022a82fcf97c01433e9`: tagged replace showed `tagged`, `findFragmentByTag("tagged")` returned that instance, the previous tag `held` was gone, and each recorded callback fired once.

Full hashes, preserved failed runs, and the older control-JAR discrepancy are in [atl/results/tagged-fragments-01/EVIDENCE.md](../atl/results/tagged-fragments-01/EVIDENCE.md). Not tested: phone, ARM, `add` with a tag, `findFragmentById`, back stack, or saved state.
