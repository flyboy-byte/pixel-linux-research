package ref.lifecycle;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.TextView;

/**
 * Activity A in the two-activity lifecycle order probe.
 * Mode "flow" (default): A launches B, B finishes back to A, then A finishes.
 * Mode "manual": only logs callbacks; does not auto-launch or finish.
 */
public class MainActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean launchedB;
    private boolean finishingFlow;
    private boolean autoFlow;

    private static void ev(String s) {
        Log.i(TAG, "lifecycle " + s);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String mode = getIntent().getStringExtra("mode");
        autoFlow = (mode == null || "flow".equals(mode));
        TextView tv = new TextView(this);
        tv.setText("Lifecycle A");
        setContentView(tv);
        ev("A:onCreate saved=" + (savedInstanceState != null));
    }

    @Override
    protected void onStart() {
        super.onStart();
        ev("A:onStart");
    }

    @Override
    protected void onRestart() {
        super.onRestart();
        ev("A:onRestart");
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("A:onResume");
        if (!autoFlow) return;
        if (!launchedB) {
            launchedB = true;
            handler.postDelayed(() -> {
                ev("A:startActivity(B)");
                startActivity(new Intent(this, SecondActivity.class));
            }, 600);
        } else if (!finishingFlow) {
            finishingFlow = true;
            handler.postDelayed(() -> {
                ev("A:finish()");
                finish();
            }, 600);
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("A:onPause changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("A:onStop changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        ev("A:onSaveInstanceState changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
        outState.putBoolean("launchedB", launchedB);
    }

    @Override
    protected void onRestoreInstanceState(Bundle savedInstanceState) {
        super.onRestoreInstanceState(savedInstanceState);
        ev("A:onRestoreInstanceState");
        launchedB = savedInstanceState.getBoolean("launchedB", launchedB);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        ev("A:onDestroy changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }
}
