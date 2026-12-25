package probe.awake;

import android.app.Activity;
import android.os.*;
import android.util.Log;
import android.view.WindowManager;
import android.widget.TextView;

/** Asks for the screen to stay on in each way an app can, 3 s each with 3 s between. watch.sh asks the desktop what it sees. */
public class MainActivity extends Activity {
	private TextView text;
	private final Handler main = new Handler(Looper.getMainLooper());
	private PowerManager.WakeLock lock;

	private void at(int seconds, final String name, final Runnable what) {
		main.postDelayed(new Runnable() {
			public void run() {
				what.run();
				Log.i("PROBE", "STEP " + name);
				text.append(name + "\n");
			}
		}, seconds * 1000);
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		text = new TextView(this);
		setContentView(text);
		getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); // the usual place
		PowerManager power = (PowerManager)getSystemService(POWER_SERVICE);
		lock = power.newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK, "probe:bright");
		final PowerManager.WakeLock partial = power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "probe:partial");
		at(3, "off flag cleared", new Runnable() { public void run() { getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); } });
		at(6, "on wake lock twice", new Runnable() { public void run() { lock.acquire(); lock.acquire(); } });
		at(7, "on wake lock released once", new Runnable() { public void run() { lock.release(); } });
		at(9, "off wake lock released", new Runnable() { public void run() { lock.release(); } });
		at(12, "on wake lock for 3 s", new Runnable() { public void run() { lock.acquire(3000); } });
		at(18, "on view", new Runnable() { public void run() { text.setKeepScreenOn(true); } });
		at(21, "off view", new Runnable() { public void run() { text.setKeepScreenOn(false); } });
		at(24, "off partial wake lock", new Runnable() { public void run() { partial.acquire(); } });
		at(26, "off DONE", new Runnable() { public void run() { partial.release(); } });
	}
}
