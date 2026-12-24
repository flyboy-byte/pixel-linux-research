package probe.contrast;

import android.app.Activity;
import android.content.res.Configuration;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Log;
import android.util.TypedValue;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Default button next to a black-label control. The labels dump still sees both. */
public class MainActivity extends Activity {
    private static void log(String s) {
        Log.i("ATLCONTRAST", s);
        System.out.println("ATLCONTRAST " + s);
    }

    private int themeColor(int attr) {
        TypedValue value = new TypedValue();
        if (!getTheme().resolveAttribute(attr, value, true)) return 0;
        if (value.resourceId != 0) return getResources().getColor(value.resourceId);
        return value.data;
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        int night = getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        int primary = themeColor(android.R.attr.textColorPrimary);
        log("uiModeNight=" + night + " textColorPrimary=#" + Integer.toHexString(primary)
            + " sdk=" + android.os.Build.VERSION.SDK_INT);

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);

        TextView caption = new TextView(this);
        caption.setText("Caption");
        box.addView(caption);

        Button plain = new Button(this);
        plain.setText("PlainButton");
        box.addView(plain);

        Button black = new Button(this);
        black.setText("BlackLabel");
        black.setTextColor(Color.BLACK);
        box.addView(black);

        Button white = new Button(this);
        white.setText("WhiteLabel");
        white.setTextColor(Color.WHITE);
        box.addView(white);

        setContentView(box);
        log("ready");
    }
}
