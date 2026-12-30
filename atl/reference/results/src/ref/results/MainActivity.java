package ref.results;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Tests startActivityForResult / onActivityResult ordering and payload delivery:
 *   101: RESULT_OK with str/num/flag extras
 *   102: RESULT_CANCELED with extra
 *   103: finish() without calling setResult()
 *   104: RESULT_FIRST_USER + 7 with num extra
 */
public class MainActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private static final int[] REQS = {101, 102, 103, 104};
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int step;
    private int lastReq;
    private boolean inFlight;
    private boolean finished;

    private static void ev(String s) {
        Log.i(TAG, "results " + s);
    }

    private static String formatExtras(Intent data) {
        if (data == null) return "null";
        Bundle b = data.getExtras();
        if (b == null || b.isEmpty()) return "empty";
        List<String> keys = new ArrayList<>(b.keySet());
        Collections.sort(keys);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < keys.size(); i++) {
            if (i > 0) sb.append(",");
            String k = keys.get(i);
            Object v = b.get(k);
            sb.append(k).append("=").append(v);
        }
        return sb.toString();
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView tv = new TextView(this);
        tv.setText("Results A");
        setContentView(tv);
        ev("A:onCreate");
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

    private void scheduleNext() {
        if (inFlight || finished) return;
        if (step < REQS.length) {
            final int req = REQS[step++];
            lastReq = req;
            inFlight = true;
            handler.postDelayed(() -> {
                ev("A:startForResult req=" + req);
                Intent i = new Intent(this, ResultActivity.class);
                i.putExtra("req", req);
                startActivityForResult(i, req);
            }, 400);
        } else {
            finished = true;
            handler.postDelayed(() -> {
                ev("A:done");
                finish();
            }, 400);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("A:onResume");
        if (inFlight) {
            // On real Android, onActivityResult runs before onResume. If a runtime skips
            // delivery (e.g., finish without setResult), log it and keep testing.
            final int expectedReq = lastReq;
            handler.postDelayed(() -> {
                if (inFlight && lastReq == expectedReq && !isFinishing()) {
                    ev("A:missingActivityResult req=" + expectedReq);
                    inFlight = false;
                    scheduleNext();
                }
            }, 250);
            return;
        }
        scheduleNext();
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("A:onPause");
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("A:onStop");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        inFlight = false;
        ev("A:onActivityResult req=" + requestCode + " code=" + resultCode + " data=" + formatExtras(data));
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        ev("A:onDestroy");
    }
}
