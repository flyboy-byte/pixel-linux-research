# The sign-in page opens and lists a server's ways to sign in (live matrix.org, no account).
# Nothing is saved before signing in. The window narrows on the server form, then Next is tried again.
APP = dict(
    package='im.vector.app',
    net='bridge',
    secs=45,
    run1='270,916,6 a:server,,1 v:Next,,12 a:methods,,2 g:{narrow},,4 a:narrow,,1 v:Next,,10 a:again,,1 q:,,1',
    primary=[('see', 'methods', 'Continue with|Forgot password|Password')],
    width=[('narrowed', 'narrow'), ('see', 'again', 'server')],
    notes=dict(saved='nothing is saved before signing in', reopen='nothing is saved before signing in'),
)
