# Advances from the first screen (and location prompt) through the world map download screen.
APP = dict(
    package='app.organicmaps',
    net='bridge',
    secs=35,
    run1='vo:ONLY_THIS_TIME,8,2 vo:DON\'T_ALLOW,4,2 p:0.50:0.96,,25 a:map,,2 q:,,1',
    primary=[
        ('see', 'map', r'Europe|Africa|Ocean|America|Antarctica'),
        ('not_see', 'map', r'OpenStreetMap|Allow.*location|Download the world overview'),
    ],
    notes=dict(saved='first screen to map only', reopen='first screen to map only'),
    skip_width=True,
)
