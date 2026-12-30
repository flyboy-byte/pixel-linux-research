package ref.lifecycle;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.TextView;

/** Activity B in the two-activity lifecycle order probe. Finishes after a short delay. */
public class SecondActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean scheduledFinish;

    private static void ev(String s) {
        Log.i(TAG, "lifecycle " + s);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView tv = new TextView(this);
        tv.setText("Lifecycle B");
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
        if (!scheduledFinish) {
            scheduledFinish = true;
            handler.postDelayed(() -> {
                ev("B:finish()");
                finish();
            }, 900);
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
