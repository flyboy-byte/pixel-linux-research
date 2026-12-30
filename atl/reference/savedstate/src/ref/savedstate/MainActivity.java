package ref.savedstate;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.EditText;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.Arrays;

/**
 * Tests onSaveInstanceState / onRestoreInstanceState / onCreate(Bundle) across recreate(),
 * EditText view-state restoration, and ensures onSaveInstanceState is skipped on finish().
 */
public class MainActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private static int launchCount;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private EditText noteInput;
    private TextView statusText;
    private int count;
    private String note = "";
    private boolean flag;
    private boolean recreated;
    private boolean droppedState;
    private boolean actionScheduled;

    private static void ev(String s) {
        Log.i(TAG, "savedstate " + s);
    }

    private static String describeBundle(Bundle b) {
        if (b == null) return "null";
        Bundle nested = b.getBundle("nested");
        ArrayList<String> list = b.getStringArrayList("list");
        return "count=" + b.getInt("count", -1)
                + " note=" + b.getString("note", "null")
                + " flag=" + b.getBoolean("flag", false)
                + " nested=" + (nested == null ? "null" : nested.getString("k", "null"))
                + " list=" + (list == null ? "null" : list.toString());
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        launchCount++;
        setContentView(R.layout.main);
        statusText = findViewById(R.id.status_text);
        noteInput = findViewById(R.id.note_input);
        if (savedInstanceState == null && launchCount == 1) {
            recreated = false;
            droppedState = false;
            count = 1;
            note = "saved-note";
            flag = true;
            noteInput.setText("typed-1");
            statusText.setText("phase=0");
            ev("S:onCreate saved=false");
        } else if (savedInstanceState == null) {
            recreated = false;
            droppedState = true;
            statusText.setText("phase=dropped");
            ev("S:onCreate saved=false droppedState=true");
        } else {
            recreated = true;
            droppedState = false;
            count = savedInstanceState.getInt("count", -1);
            note = savedInstanceState.getString("note", "");
            flag = savedInstanceState.getBoolean("flag", false);
            statusText.setText("phase=1");
            ev("S:onCreate saved=true " + describeBundle(savedInstanceState));
        }
    }

    @Override
    protected void onStart() {
        super.onStart();
        ev("S:onStart recreated=" + recreated);
    }

    @Override
    protected void onRestoreInstanceState(Bundle savedInstanceState) {
        super.onRestoreInstanceState(savedInstanceState);
        ev("S:onRestoreInstanceState " + describeBundle(savedInstanceState)
                + " edit=" + noteInput.getText().toString());
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("S:onResume recreated=" + recreated);
        if (actionScheduled) return;
        actionScheduled = true;
        if (!recreated && !droppedState) {
            handler.postDelayed(() -> {
                ev("S:recreate()");
                recreate();
            }, 600);
        } else {
            handler.postDelayed(() -> {
                ev("S:finish()");
                finish();
            }, 600);
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("S:onPause changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("S:onStop changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putInt("count", count);
        outState.putString("note", note);
        outState.putBoolean("flag", flag);
        Bundle nested = new Bundle();
        nested.putString("k", "v");
        outState.putBundle("nested", nested);
        outState.putStringArrayList("list", new ArrayList<>(Arrays.asList("a", "b")));
        ev("S:onSaveInstanceState changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        ev("S:onDestroy changing=" + isChangingConfigurations() + " finishing=" + isFinishing());
    }
}
