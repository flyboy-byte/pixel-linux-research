# Shows a server's public page without an account: the public rules of mastodon.social (live network).
# Nothing is saved without an account, so saved and reopen stay unchecked. The window narrows on the rules.
APP = dict(
    package='org.joinmastodon.android',
    net='bridge',
    run1='v:Join_mastodon.social,,10 a:rules,,1 g:{narrow},,4 a:narrow,,1 m:200:900:200:300,,3 a:scrolled,,1 q:,,1',
    primary=[('see', 'rules', 'Server rules'), ('see', 'rules', 'mastodon.social')],
    width=[('narrowed', 'narrow'), ('see', 'narrow', 'Server rules'), ('see', 'scrolled', 'I agree')],
    notes=dict(saved='nothing is saved without an account', reopen='nothing is saved without an account'),
)
