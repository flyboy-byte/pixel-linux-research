# A picture opens and zooms. Saved: it is marked a favourite. The window narrows with the picture open.
APP = dict(
    package='org.fossify.gallery',
    run1='110,190,3 57,120,4 a:pic,,1 2:270:600,,3 a:zoom,,1 v:Toggle_favorite,,2 g:{narrow},,3 a:narrow,,1 q:,,1',
    run2='a:reopen,,3',
    primary=[('see', 'pic', 'qualify.png'), ('zooms', 'pic', 'zoom')],
    saved=[('sql', '**/databases/gallery.db', "select filename from favorites where filename like 'qualify%'")],
    reopen=[('see', 'reopen', 'Favorites')],
    width=[('narrowed', 'narrow'), ('see', 'narrow', 'qualify.png|More options')],
)
