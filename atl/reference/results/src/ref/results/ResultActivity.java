package ref.results;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.TextView;

/** Child activity returning configured result codes and extras. */
public class ResultActivity extends Activity {
    private static final String TAG = "REFPROBE";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int req;
    private boolean scheduled;

    private static void ev(String s) {
        Log.i(TAG, "results " + s);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        req = getIntent().getIntExtra("req", -1);
        TextView tv = new TextView(this);
        tv.setText("Result " + req);
        setContentView(tv);
        ev("R:onCreate req=" + req);
    }

    @Override
    protected void onStart() {
        super.onStart();
        ev("R:onStart req=" + req);
    }

    @Override
    protected void onResume() {
        super.onResume();
        ev("R:onResume req=" + req);
        if (scheduled) return;
        scheduled = true;
        handler.postDelayed(() -> {
            switch (req) {
                case 101: {
                    Intent d = new Intent();
                    d.putExtra("str", "hello");
                    d.putExtra("num", 42);
                    d.putExtra("flag", true);
                    ev("R:setResult req=101 code=" + RESULT_OK);
                    setResult(RESULT_OK, d);
                    break;
                }
                case 102: {
                    Intent d = new Intent();
                    d.putExtra("str", "nope");
                    ev("R:setResult req=102 code=" + RESULT_CANCELED);
                    setResult(RESULT_CANCELED, d);
                    break;
                }
                case 103: {
                    ev("R:noSetResult req=103");
                    break;
                }
                case 104: {
                    Intent d = new Intent();
                    d.putExtra("num", 99);
                    int code = RESULT_FIRST_USER + 7;
                    ev("R:setResult req=104 code=" + code);
                    setResult(code, d);
                    break;
                }
                default:
                    ev("R:unknownReq req=" + req);
                    break;
            }
            ev("R:finish req=" + req);
            finish();
        }, 900);
    }

    @Override
    protected void onPause() {
        super.onPause();
        ev("R:onPause req=" + req);
    }

    @Override
    protected void onStop() {
        super.onStop();
        ev("R:onStop req=" + req);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        ev("R:onDestroy req=" + req);
    }
}
