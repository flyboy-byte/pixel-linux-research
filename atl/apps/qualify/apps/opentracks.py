# The list opens and a track can be started. Saved: the track, stopped. The window narrows while recording.
# No GPS in the container, so the track has no points.
APP = dict(
    package='de.dennisguse.opentracks',
    run1='493,983,3 493,983,3 493,983,3 v:Record,,6 a:rec,,1 g:{narrow},,3 a:narrow,,1 m:200:999:2500,,4 k:Escape,,3 a:list,,1 q:,,1',
    primary=[('see', 'rec', 'Total ?time')],
    saved=[('sql', '**/databases/database.db', 'select name from tracks where time_stop is not null')],
    reopen=[('see', 'reopen', r'20\d\d-\d\d-\d\d')],
    width=[('narrowed', 'narrow'), ('see', 'list', r'20\d\d-\d\d-\d\d')],
)
