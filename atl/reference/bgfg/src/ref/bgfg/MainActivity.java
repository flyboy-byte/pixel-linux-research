package ref.bgfg;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Bundle;
import android.os.PowerManager;
import android.util.Log;
import android.widget.TextView;

/**
 * Logs lifecycle, saved state, PowerManager.isInteractive(), and screen on/off broadcasts
 * across backgrounding/foregrounding (Home) and screen off/on transitions.
 */
public class MainActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private static final String INFO = "REFINFO";
    private String scenario = "bgfg";
    private PowerManager powerManager;
    private BroadcastReceiver screenReceiver;

    private void ev(String s) {
        Log.i(TAG, scenario + " " + s);
    }

    private String interactive() {
        if (powerManager == null) return "unknown";
        return String.valueOf(powerManager.isInteractive());
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String extra = getIntent().getStringExtra("scenario");
        if (extra != null && !extra.isEmpty()) scenario = extra;
        powerManager = (PowerManager) getSystemService(Context.POWER_SERVICE);

        TextView tv = new TextView(this);
        tv.setText("BgFg " + scenario);
        setContentView(tv);

        screenReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                String action = intent.getAction();
                if (Intent.ACTION_SCREEN_OFF.equals(action)) {
                    ev("B:broadcast SCREEN_OFF interactive=" + interactive());
                } else if (Intent.ACTION_SCREEN_ON.equals(action)) {
                    ev("B:broadcast SCREEN_ON interactive=" + interactive());
                }
            }
        };
        IntentFilter filter = new IntentFilter();
        filter.addAction(Intent.ACTION_SCREEN_OFF);
        filter.addAction(Intent.ACTION_SCREEN_ON);
        registerReceiver(screenReceiver, filter);

        ev("B:onCreate saved=" + (savedInstanceState != null) + " interactive=" + interactive());
    }

    @Override
    protected void onStart() {
        super.onStart();
        ev("B:onStart interactive=" + interactive());
    }

    @Override
    protected void onRestart() {
        super.onRestart();
        ev("B:onRestart interactive=" + interactive());
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("B:onResume interactive=" + interactive());
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        Log.i(INFO, scenario + " B:onWindowFocusChanged hasFocus=" + hasFocus);
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("B:onPause interactive=" + interactive() + " finishing=" + isFinishing());
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("B:onStop interactive=" + interactive() + " finishing=" + isFinishing());
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putString("scenario", scenario);
        ev("B:onSaveInstanceState interactive=" + interactive() + " finishing=" + isFinishing());
    }

    @Override
    protected void onRestoreInstanceState(Bundle savedInstanceState) {
        super.onRestoreInstanceState(savedInstanceState);
        ev("B:onRestoreInstanceState");
    }

    @Override
    protected void onDestroy() {
        if (screenReceiver != null) {
            try { unregisterReceiver(screenReceiver); } catch (IllegalArgumentException ignored) {}
            screenReceiver = null;
        }
        super.onDestroy();
        ev("B:onDestroy interactive=" + interactive() + " finishing=" + isFinishing());
    }
}
