package ref.config;

import android.app.Activity;
import android.content.res.Configuration;
import android.os.Bundle;
import android.widget.TextView;

/** Activity declaring orientation|screenSize|smallestScreenSize|keyboardHidden: expected to stay alive. */
public class HandledActivity extends Activity {
    private static final String SCENARIO = "config-handled";
    private static int nextGen = 1;
    private static int lastW = -1;
    private static int lastH = -1;
    private int gen;
    private TextView label;

    private String cfgSummary(Configuration c) {
        boolean changed = (lastW >= 0) && (c.screenWidthDp != lastW || c.screenHeightDp != lastH);
        lastW = c.screenWidthDp;
        lastH = c.screenHeightDp;
        return "orient=" + ConfigLog.orient(c)
                + " aspect=" + ConfigLog.aspect(c)
                + " sizeChanged=" + changed;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        gen = nextGen++;
        Configuration c = getResources().getConfiguration();
        label = new TextView(this);
        label.setText("Config Handled gen=" + gen + " " + ConfigLog.orient(c));
        setContentView(label);
        ConfigLog.ev(SCENARIO, "H:onCreate gen=" + gen + " saved=" + (savedInstanceState != null) + " " + cfgSummary(c));
        ConfigLog.info(SCENARIO, "H:onCreate gen=" + gen, c);
    }

    @Override
    protected void onStart() {
        super.onStart();
        ConfigLog.ev(SCENARIO, "H:onStart gen=" + gen);
    }

    @Override
    protected void onResume() {
        super.onResume();
        ConfigLog.ev(SCENARIO, "H:onResume gen=" + gen);
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        label.setText("Config Handled gen=" + gen + " " + ConfigLog.orient(newConfig));
        ConfigLog.ev(SCENARIO, "H:onConfigurationChanged gen=" + gen + " " + cfgSummary(newConfig));
        ConfigLog.info(SCENARIO, "H:onConfigurationChanged gen=" + gen, newConfig);
    }

    @Override
    protected void onPause() {
        super.onPause();
        ConfigLog.ev(SCENARIO, "H:onPause gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onStop() {
        super.onStop();
        ConfigLog.ev(SCENARIO, "H:onStop gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putInt("prevGen", gen);
        ConfigLog.ev(SCENARIO, "H:onSaveInstanceState gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onRestoreInstanceState(Bundle savedInstanceState) {
        super.onRestoreInstanceState(savedInstanceState);
        ConfigLog.ev(SCENARIO, "H:onRestoreInstanceState gen=" + gen
                + " prevGen=" + savedInstanceState.getInt("prevGen", -1));
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        ConfigLog.ev(SCENARIO, "H:onDestroy gen=" + gen
                + " changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }
}
