# Creates a new KeePassDX vault, unlocks it, adds an entry, saves, closes, and reopens it.
APP = dict(
    package='com.kunzisoft.keepass.libre',
    screen='1080x1100',
    narrow=540,
    secs=30,
    env=dict(HOMEKEEP='1'),
    run1='p:0.25:0.95,,1.5 vo:Create_new_vault,4,2 vo:SAVE,6,2 vo:Save,6,2 p:0.95:0.09,,2 p:0.88:0.97,,2 '
         'vo:Password,6,0.6 p:0.35:0.31,,0.4 t:qualifypass,,0.4 '
         'p:0.35:0.38,,0.4 t:qualifypass,,0.4 vt:OK,8,4 '
         'vo:Ask,5,1.5 p:0.50:0.60,,3.5 a:open,,1 '
         'p:0.50:0.50,,1.2 p:0.91:0.95,,1.5 vt:Add_entry,8,1.5 '
         'p:0.50:0.50,,1.0 t:QualifyEntry,,0.6 '
         'p:0.91:0.96,,2.5 p:0.50:0.50,,1.0 a:entry,,1 q:,,1',
    run2='a:start,,2 p:0.50:0.50,,1.0 vt:keepass.kdbx,8,2.5 '
         'p:0.50:0.50,,1.0 vt:Password,8,0.5 t:qualifypass,,0.5 '
         'p:0.86:0.96,,5 p:0.50:0.50,,1.0 a:reopen,,1',
    primary=[('see', 'entry', r'[QO]ualifyEntry')],
    saved=[('data', '**/*.kdbx', r'\A\x03\xd9\xa2\x9a')],
    reopen=[('see', 'reopen', r'[QO]ualifyEntry')],
    skip_width=True,
)
