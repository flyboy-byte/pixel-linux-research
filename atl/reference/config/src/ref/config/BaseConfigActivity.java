package ref.config;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.res.Configuration;
import android.os.Build;
import android.os.Bundle;
import android.util.DisplayMetrics;
import android.widget.EditText;
import android.widget.TextView;
import java.util.HashMap;
import java.util.Map;

/**
 * Shared base for configuration-change matrix probes.
 * Logs normalized callback order, gen counter, Configuration vs DisplayMetrics consistency,
 * resource qualifier resolution, inflated layout tag, EditText/Bundle saved state, and
 * non-configuration instance retention across rotation and display resize/density changes.
 */
public abstract class BaseConfigActivity extends Activity {
    private static final Map<String, Integer> NEXT_GEN = new HashMap<>();
    private static final Map<String, Configuration> LAST_CFG = new HashMap<>();
    private static final Map<String, Integer> LAST_W = new HashMap<>();
    private static final Map<String, Integer> LAST_H = new HashMap<>();

    protected int gen;
    protected int count;
    protected String note = "";
    private TextView layoutTagView;
    private EditText editView;
    private BroadcastReceiver finishReceiver;

    protected abstract String scenario();
    protected abstract String prefix();

    protected void ev(String msg) {
        ConfigLog.ev(scenario(), prefix() + ":" + msg);
    }

    private String snapshot(Configuration c, String label) {
        String s = scenario();
        Integer lw = LAST_W.get(s);
        Integer lh = LAST_H.get(s);
        Configuration prev = LAST_CFG.get(s);
        boolean sizeChanged = (lw != null && lh != null)
                && (c.screenWidthDp != lw || c.screenHeightDp != lh);
        boolean dpiChanged = (prev != null) && (c.densityDpi != prev.densityDpi);

        DisplayMetrics dm = getResources().getDisplayMetrics();
        String layoutTag = (layoutTagView != null && layoutTagView.getTag() != null)
                ? String.valueOf(layoutTagView.getTag())
                : "none";
        String resQ = ConfigLog.resQualifiers(getResources());

        ConfigLog.info(s, prefix() + ":" + label + " gen=" + gen, prev, c, dm, getResources());

        LAST_W.put(s, c.screenWidthDp);
        LAST_H.put(s, c.screenHeightDp);
        LAST_CFG.put(s, new Configuration(c));

        return "orient=" + ConfigLog.orient(c)
                + " aspect=" + ConfigLog.aspect(c)
                + " sizeChanged=" + sizeChanged
                + " dpiChanged=" + dpiChanged
                + " dmMatch=" + ConfigLog.dmMatchesCfg(dm, c)
                + " layout=" + layoutTag
                + " res=" + resQ;
    }

    private void registerFinishReceiver() {
        finishReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                if (ConfigLog.ACTION_FINISH.equals(intent.getAction())) {
                    ev("finish()");
                    finish();
                }
            }
        };
        IntentFilter filter = new IntentFilter(ConfigLog.ACTION_FINISH);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(finishReceiver, filter, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(finishReceiver, filter);
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String s = scenario();
        int n = NEXT_GEN.containsKey(s) ? NEXT_GEN.get(s) : 1;
        gen = n;
        NEXT_GEN.put(s, n + 1);

        setContentView(R.layout.cfg_main);
        layoutTagView = findViewById(R.id.layout_tag);
        editView = findViewById(R.id.cfg_edit);

        boolean retained = getLastNonConfigurationInstance() != null;
        if (savedInstanceState == null) {
            count = 1;
            note = "init";
            if (editView != null) editView.setText("typed-1");
        } else {
            count = savedInstanceState.getInt("count", -1);
            note = savedInstanceState.getString("note", "null");
        }

        Configuration c = getResources().getConfiguration();
        String extra = (savedInstanceState != null)
                ? " prevGen=" + savedInstanceState.getInt("prevGen", -1)
                        + " count=" + count + " note=" + note
                : "";
        ev("onCreate gen=" + gen + " saved=" + (savedInstanceState != null)
                + " retained=" + retained + extra + " " + snapshot(c, "onCreate"));
        registerFinishReceiver();
    }

    @Override
    protected void onStart() {
        super.onStart();
        ev("onStart gen=" + gen);
    }

    @Override
    protected void onRestoreInstanceState(Bundle savedInstanceState) {
        super.onRestoreInstanceState(savedInstanceState);
        String edit = editView != null ? editView.getText().toString() : "none";
        ev("onRestoreInstanceState gen=" + gen
                + " prevGen=" + savedInstanceState.getInt("prevGen", -1)
                + " count=" + savedInstanceState.getInt("count", -1)
                + " note=" + savedInstanceState.getString("note", "null")
                + " edit=" + edit);
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("onResume gen=" + gen);
    }

    @Override
    public Object onRetainNonConfigurationInstance() {
        ev("onRetainNonConfigurationInstance gen=" + gen);
        return "retained-" + scenario() + "-" + gen;
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        Configuration resCfg = getResources().getConfiguration();
        boolean cfgSynced = resCfg.orientation == newConfig.orientation
                && resCfg.screenWidthDp == newConfig.screenWidthDp
                && resCfg.screenHeightDp == newConfig.screenHeightDp
                && resCfg.densityDpi == newConfig.densityDpi;
        ev("onConfigurationChanged gen=" + gen + " cfgSynced=" + cfgSynced + " "
                + snapshot(newConfig, "onConfigurationChanged"));
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("onPause gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("onStop gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putInt("prevGen", gen);
        outState.putInt("count", count);
        outState.putString("note", note);
        ev("onSaveInstanceState gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onDestroy() {
        if (finishReceiver != null) {
            try { unregisterReceiver(finishReceiver); } catch (IllegalArgumentException ignored) {}
            finishReceiver = null;
        }
        super.onDestroy();
        ev("onDestroy gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
        if (isFinishing()) {
            ev("END");
        }
    }
}
