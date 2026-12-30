# A song plays. Saved: a playlist made by hand. The window narrows while the song is playing.
APP = dict(
    package='org.fossify.musicplayer',
    sound=True,
    run1='v:Playlists,,2 v:More_options,,2 v:Create_new_playlist,,3 t:QualifyList,,1 v:OK,,3 a:made,,1 '
         'v:Tracks,,3 v:Qualify_Tone,,5 a:playing,,1 g:{narrow},,4 a:narrow,,1 q:,,1',
    run2='v:Playlists,,3 a:reopen,,1',
    primary=[('see', 'playing', 'Qualify Tone'), ('sound',)],
    saved=[('sql', '**/databases/*.db', "select * from playlists where title='QualifyList'")],
    reopen=[('see', 'reopen', 'QualifyList')],
    width=[('narrowed', 'narrow'), ('see', 'narrow', 'Qualify Tone')],
)
