package ref.lifecycle;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.TextView;

/**
 * Activity B in the two-activity lifecycle order probe.
 * Mode "flow" (default): waits 3000 ms in onResume() so A.onStop/onSaveInstanceState settle before B finishes.
 * Mode "immediate": calls finish() immediately in onResume().
 */
public class SecondActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private String mode = "flow";
    private String scenario = "lifecycle";
    private boolean scheduledFinish;

    private void ev(String s) {
        Log.i(TAG, scenario + " " + s);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String m = getIntent().getStringExtra("mode");
        if (m != null && !m.isEmpty()) mode = m;
        scenario = "immediate".equals(mode) ? "lifecycle-immediate" : "lifecycle";
        TextView tv = new TextView(this);
        tv.setText("Lifecycle B (" + mode + ")");
        setContentView(tv);
        ev("B:onCreate saved=" + (savedInstanceState != null));
    }

    @Override
    protected void onStart() {
        super.onStart();
        ev("B:onStart");
    }

    @Override
    protected void onRestart() {
        super.onRestart();
        ev("B:onRestart");
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("B:onResume");
        if (scheduledFinish) return;
        scheduledFinish = true;
        if ("immediate".equals(mode)) {
            ev("B:finish()");
            finish();
        } else {
            handler.postDelayed(() -> {
                ev("B:finish()");
                finish();
            }, 3000);
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("B:onPause changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("B:onStop changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        ev("B:onSaveInstanceState changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onRestoreInstanceState(Bundle savedInstanceState) {
        super.onRestoreInstanceState(savedInstanceState);
        ev("B:onRestoreInstanceState");
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        ev("B:onDestroy changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }
}
