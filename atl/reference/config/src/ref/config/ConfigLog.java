package ref.config;

import android.content.res.Configuration;
import android.util.Log;

final class ConfigLog {
    private static final String TAG = "REFPROBE";
    private static final String INFO = "REFINFO";

    static String orient(Configuration c) {
        if (c.orientation == Configuration.ORIENTATION_PORTRAIT) return "port";
        if (c.orientation == Configuration.ORIENTATION_LANDSCAPE) return "land";
        return "other(" + c.orientation + ")";
    }

    static String aspect(Configuration c) {
        if (c.screenWidthDp > c.screenHeightDp) return "wide";
        if (c.screenWidthDp < c.screenHeightDp) return "tall";
        return "square";
    }

    static void ev(String scenario, String msg) {
        Log.i(TAG, scenario + " " + msg);
    }

    static void info(String scenario, String msg, Configuration c) {
        Log.i(INFO, scenario + " " + msg
                + " wDp=" + c.screenWidthDp
                + " hDp=" + c.screenHeightDp
                + " smallestDp=" + c.smallestScreenWidthDp
                + " densityDpi=" + c.densityDpi);
    }

    private ConfigLog() {}
}
