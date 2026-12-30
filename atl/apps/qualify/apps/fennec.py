# Loads a public page (https://example.org) without signing in.
APP = dict(
    package='org.mozilla.fennec_fdroid',
    net='bridge',
    secs=40,
    run1='vo:Not_now,6,1 vo:Skip,4,1 vo:Save_and_continue,4,1 vt:Search_or_enter_address,12,1 '
         't:https://example.org,,0.5 k:Return,,10 a:page,,1 q:,,1',
    primary=[('see', 'page', 'Example Domain')],
    notes=dict(saved='browsing check only', reopen='browsing check only'),
    skip_width=True,
)
