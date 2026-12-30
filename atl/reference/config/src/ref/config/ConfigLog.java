package ref.config;

import android.content.pm.ActivityInfo;
import android.content.res.Configuration;
import android.content.res.Resources;
import android.util.DisplayMetrics;
import android.util.Log;
import java.util.ArrayList;
import java.util.List;

final class ConfigLog {
    private static final String TAG = "REFPROBE";
    private static final String INFO = "REFINFO";
    static final String ACTION_FINISH = "ref.config.ACTION_FINISH";

    static String orient(Configuration c) {
        if (c.orientation == Configuration.ORIENTATION_PORTRAIT) return "port";
        if (c.orientation == Configuration.ORIENTATION_LANDSCAPE) return "land";
        return "other(" + c.orientation + ")";
    }

    static String aspect(int w, int h) {
        if (w > h) return "wide";
        if (w < h) return "tall";
        return "square";
    }

    static String aspect(Configuration c) {
        return aspect(c.screenWidthDp, c.screenHeightDp);
    }

    static String diffFlags(Configuration prev, Configuration cur) {
        if (prev == null) return "initial";
        int mask = prev.diff(cur);
        if (mask == 0) return "none";
        List<String> flags = new ArrayList<>();
        if ((mask & ActivityInfo.CONFIG_ORIENTATION) != 0) flags.add("orientation");
        if ((mask & ActivityInfo.CONFIG_SCREEN_SIZE) != 0) flags.add("screenSize");
        if ((mask & ActivityInfo.CONFIG_SMALLEST_SCREEN_SIZE) != 0) flags.add("smallestScreenSize");
        if ((mask & ActivityInfo.CONFIG_SCREEN_LAYOUT) != 0) flags.add("screenLayout");
        if ((mask & ActivityInfo.CONFIG_DENSITY) != 0) flags.add("density");
        if ((mask & ActivityInfo.CONFIG_FONT_SCALE) != 0) flags.add("fontScale");
        if ((mask & ActivityInfo.CONFIG_UI_MODE) != 0) flags.add("uiMode");
        if ((mask & ActivityInfo.CONFIG_KEYBOARD_HIDDEN) != 0) flags.add("keyboardHidden");
        if ((mask & ActivityInfo.CONFIG_LOCALE) != 0) flags.add("locale");
        int known = ActivityInfo.CONFIG_ORIENTATION
                | ActivityInfo.CONFIG_SCREEN_SIZE
                | ActivityInfo.CONFIG_SMALLEST_SCREEN_SIZE
                | ActivityInfo.CONFIG_SCREEN_LAYOUT
                | ActivityInfo.CONFIG_DENSITY
                | ActivityInfo.CONFIG_FONT_SCALE
                | ActivityInfo.CONFIG_UI_MODE
                | ActivityInfo.CONFIG_KEYBOARD_HIDDEN
                | ActivityInfo.CONFIG_LOCALE;
        int rest = mask & ~known;
        if (rest != 0) flags.add("0x" + Integer.toHexString(rest));
        return String.join("|", flags);
    }

    static String resQualifiers(Resources res) {
        return res.getString(R.string.cfg_orient)
                + "," + res.getString(R.string.cfg_w)
                + "," + res.getString(R.string.cfg_h)
                + "," + res.getString(R.string.cfg_sw);
    }

    static boolean dmMatchesCfg(DisplayMetrics dm, Configuration c) {
        return aspect(dm.widthPixels, dm.heightPixels).equals(aspect(c))
                && dm.densityDpi == c.densityDpi;
    }

    static void ev(String scenario, String msg) {
        Log.i(TAG, scenario + " " + msg);
    }

    static void info(String scenario, String msg, Configuration prev, Configuration c, DisplayMetrics dm, Resources res) {
        Log.i(INFO, scenario + " " + msg
                + " wDp=" + c.screenWidthDp
                + " hDp=" + c.screenHeightDp
                + " swDp=" + c.smallestScreenWidthDp
                + " dpi=" + c.densityDpi
                + " layout=0x" + Integer.toHexString(c.screenLayout)
                + " dm=" + dm.widthPixels + "x" + dm.heightPixels + "@" + dm.densityDpi
                + " diff=" + diffFlags(prev, c)
                + " res=" + resQualifiers(res));
    }

    private ConfigLog() {}
}
