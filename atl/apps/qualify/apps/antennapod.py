# A podcast is added and an episode plays (a public NPR feed, live). Saved: the subscription.
# The window narrows while the episode is streaming.
APP = dict(
    package='de.danoeh.antennapod',
    net='bridge',
    sound=True,
    run1='v:More,,2 v:Add_podcast,,3 270,145,2 t:https://feeds.npr.org/510318/podcast.xml,,1 k:Return,,8 v:Subscribe,,6 '
         '300,317,4 v:Stream,,12 a:playing,,2 g:{narrow},,5 a:narrow,,1 v:Pause,,3 a:paused,,1 q:,,1',
    run2='v:Subscriptions,,4 a:reopen,,1',
    primary=[('see', 'playing', 'Up First'), ('sound',)],
    saved=[('sql', '**/databases/Antennapod.db', "select title from Feeds where title like '%Up First%'")],
    reopen=[('see', 'reopen', 'Up First')],
    width=[('narrowed', 'narrow'), ('see', 'narrow', 'Up First'), ('see', 'paused', 'Stream|Play')],
)
