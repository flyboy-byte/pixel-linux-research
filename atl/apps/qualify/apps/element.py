# Sign-in form opens, queries matrix.org, and gets the server's answer (SSO Continue button).
# Live network; no sign-in and no account created.
APP = dict(
    package='im.vector.app',
    net='bridge',
    secs=40,
    run1='vt:SIGN_IN,15,2 vo:EDIT,4,1.5 vo:NEXT,4,8 a:methods,,1 q:,,1',
    primary=[
        ('see', 'methods', r'matrix\.org'),
        ('see', 'methods', r'Continue'),
        ('not_see', 'methods', r'SSL Error|Failed to connect|Cannot reach|Select your server'),
    ],
    notes=dict(saved='no account signed in', reopen='no account signed in'),
    skip_width=True,
)
