package probe.vibration;

import android.app.Activity;
import android.os.*;
import android.util.Log;
import android.view.HapticFeedbackConstants;
import android.widget.TextView;

/** Every way an app can ask for vibration. With EXTRA nothing: buzzes on a real phone. run.sh shows what the service was asked */
public class MainActivity extends Activity {
	private final Handler main = new Handler(Looper.getMainLooper());

	private void at(int ms, Runnable what) {
		main.postDelayed(what, ms);
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		final TextView text = new TextView(this);
		setContentView(text);
		final Vibrator v = (Vibrator)getSystemService(VIBRATOR_SERVICE);
		String has = "has vibrator " + v.hasVibrator() + ", strength " + v.hasAmplitudeControl();
		text.setText(has);
		Log.i("PROBE", has);
		at(500, new Runnable() { public void run() { v.vibrate(40); } });
		at(1000, new Runnable() { public void run() { v.vibrate(VibrationEffect.createOneShot(30, 128)); } });
		at(1500, new Runnable() { public void run() { v.vibrate(new long[] {0, 50, 100, 50}, -1); } });
		at(2000, new Runnable() { public void run() { v.vibrate(new long[] {0, 100, 300}, 1); } }); // an alarm: until cancel()
		at(3500, new Runnable() { public void run() { v.cancel(); } });
		at(4500, new Runnable() { public void run() { text.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS); } });
		at(5000, new Runnable() {
			public void run() {
				try {
					v.vibrate(0);
					Log.i("PROBE", "CHECK FAIL 0 ms accepted");
				} catch (IllegalArgumentException e) {
					Log.i("PROBE", "CHECK ok 0 ms refused");
				}
			}
		});
	}
}
