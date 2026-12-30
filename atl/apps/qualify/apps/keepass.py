# A password file is made and opened. Saved: the .kdbx in ~/Documents (kept in the data folder).
# The screen is 1080 px wide because GTK's save window is wider than a phone; it narrows to 540 once the vault is open.
APP = dict(
    package='com.kunzisoft.keepass.libre',
    screen='1080x1100',
    narrow=540,
    env=dict(HOMEKEEP='1'),
    run1='v:Create_new_vault,,3 v:Create_new_vault,,4 2:240:207,,2 1029,96,5 540,290,1 t:qualifypass,,1 540,342,1 t:qualifypass,,1 '
         'v:OK,,20 a:open,,2 g:{narrow},,4 a:narrow,,1 q:,,1',
    run2='a:start,,3 v:keepass.kdbx,,3 v:keepass.kdbx,,6 540,88,3 903,80,3 960,80,3 450,235,2 t:qualifypass,,1 k:Return,,20 a:reopen,,1',
    # loaded means the groups of a new vault are listed; the bar and the lock button show while it still spins
    primary=[('see', 'open', 'General|eMail|Add node|keepass')],
    saved=[('data', 'documents/*.kdbx', r'\A\x03\xd9\xa2\x9a')],
    reopen=[('see', 'reopen', 'General|eMail|Add node')],
    width=[('narrowed', 'narrow'), ('see', 'narrow', 'Navigation drawer|Lock')],
)
