# Opens the public server list (live network; no account).
APP = dict(
    package='org.joinmastodon.android',
    net='bridge',
    secs=30,
    run1='vt:Pick_another_server,15,6 a:servers,,1 q:,,1',
    primary=[('see', 'servers', r'mastodon\.|server|Pick a server|Search')],
    notes=dict(saved='no account signed in', reopen='no account signed in'),
    skip_width=True,
)
