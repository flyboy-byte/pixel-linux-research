package probe.alarms;

import android.app.Activity;
import android.os.*;
import android.util.Log;
import android.widget.TextView;

/** Opened by a receiver of an app that has no window */
public class Shown extends Activity {
	private boolean said;

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		TextView text = new TextView(this);
		text.setText("ringing");
		setContentView(text);
	}

	@Override
	public void onWindowFocusChanged(boolean focus) {
		if (!focus || said)
			return;
		said = true;
		new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { public void run() {
			Log.i("PROBE", "screen shown, " + getWindow().getDecorView().getWidth() + " wide");
			finish();
		} }, 1500);
	}
}
