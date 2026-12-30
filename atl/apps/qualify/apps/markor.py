# Writes a Markdown note, closes Markor, and reopens to verify the note survived.
APP = dict(
    package='net.gsantner.markor',
    secs=30,
    env=dict(HOMEKEEP='1'),
    run1='p:0.92:0.96,,0.8 p:0.92:0.96,,0.8 p:0.92:0.96,,0.8 p:0.92:0.96,,0.8 p:0.92:0.96,,1.2 '
         'vo:OK,6,1.5 vo:OK,4,1.0 vob:Allow_access,6,1.0 a:home,,1 '
         'p:0.90:0.90,,1.5 a:dialog,,0.5 '
         'vo:Name,5,0.5 t:qualify-note,,0.5 vo:OK,5,2 '
         't:QualifyMarkorBody,,0.8 a:written,,0.5 '
         'back:,,1 back:,,1 a:list,,1 q:,,1',
    run2='a:reopen,,3',
    primary=[('see', 'written', r'QualifyMarkorBody|[qg]ualify-note')],
    saved=[('data', '**/*qualify*', r'QualifyMarkorBody')],
    reopen=[('see', 'reopen', r'[qg]ualify-note|QualifyMarkorBody')],
    skip_width=True,
)
