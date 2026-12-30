# A vault with one manual entry. Saved: the unencrypted vault file.
# Reopened cold to verify the entry survives closing.
APP = dict(
    package='com.beemdevelopment.aegis',
    run1='p:0.89:0.96,,1.5 vt:None,10,1 p:0.89:0.96,,1.5 p:0.89:0.96,,1.5 p:0.89:0.96,,2 '
         'p:0.89:0.92,,1.5 vo:Enter_manually,4,1 '
         'vt:Name,5,0.5 t:QualifyName,,0.5 '
         'vt:Issuer,5,0.5 t:QualifyIssuer,,0.5 '
         'vt:Secret,5,0.5 t:JBSWY3DPEHPK3PXP,,0.5 '
         'vt:Save,8,4 a:done,,2 q:,,1',
    run2='a:reopen,,3',
    primary=[('see', 'done', '[QO]ualifyName|[QO]ualifyIssuer')],
    saved=[('data', '**/aegis.json', 'QualifyName')],
    reopen=[('see', 'reopen', '[QO]ualifyName|[QO]ualifyIssuer')],
    skip_width=True,
)
