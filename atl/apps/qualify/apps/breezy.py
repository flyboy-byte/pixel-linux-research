# Weather for a typed place (live Open-Meteo). Saved: the place. The window narrows on the forecast.
# Compose: ATL lists no view texts, so what is on screen is read off the picture.
APP = dict(
    package='org.breezyweather',
    net='bridge',
    run1='270,561,3 270,100,2 t:London,,1 k:Return,,6 100,140,5 485,963,6 270,140,8 a:weather,,1 g:{narrow},,4 a:narrow,,1 q:,,1',
    run2='a:reopen,,6',
    primary=[('see', 'weather', 'Daily fore')],
    saved=[('sql', '**/databases/breezyweather.db', "select * from locations where city like '%London%'")],
    reopen=[('see', 'reopen', 'London')],
    width=[('narrowed', 'narrow'), ('see', 'narrow', 'London|forecast')],
)
