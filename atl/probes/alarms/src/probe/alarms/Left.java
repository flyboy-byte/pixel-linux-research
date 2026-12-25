package probe.alarms;

import android.content.*;

/** For alarms that one run of the app leaves to the next */
public class Left extends BroadcastReceiver {
	static int heard;
	static long at;
	static String extra;

	public void onReceive(Context c, Intent i) {
		heard++;
		at = System.currentTimeMillis();
		extra = i.getStringExtra("word") + " " + i.getIntExtra("number", 0) + " " + i.getLongExtra("big", 0) + " " + i.getBooleanExtra("yes", false);
		android.util.Log.i("PROBE", "receiver got " + extra.replace('\n', '|'));
		if (heard == 2 && new java.io.File(c.getDataDir(), "show").exists()) // as an alarm clock does
			c.startActivity(new Intent(c, Shown.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
	}
}
