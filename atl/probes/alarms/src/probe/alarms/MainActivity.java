package probe.alarms;

import android.app.*;
import android.content.*;
import android.os.*;
import android.util.Log;
import android.widget.TextView;

/** Sets alarms of every kind and writes down when they ring; "bad" is a failure */
public class MainActivity extends Activity {
	private long start;
	private int repeats, wrong, listened;
	private AlarmManager manager;

	private long since() { return SystemClock.elapsedRealtime() - start; }

	private static void check(String what, boolean good, String seen) { Log.i("PROBE", (good ? "ok   " : "bad  ") + what + ": " + seen); }

	private PendingIntent intent(int code, String action) {
		return PendingIntent.getBroadcast(this, code, new Intent(action), PendingIntent.FLAG_IMMUTABLE);
	}

	private void on(String action, final Runnable run) {
		registerReceiver(new BroadcastReceiver() { public void onReceive(Context c, Intent i) { run.run(); } }, new IntentFilter(action));
	}

	private void timely(String what, long due) { timely(what, due, since()); }

	/** each judged by the clock it was set on */
	private static void timely(String what, long due, long now) { long late = now - due; check(what, late >= 0 && late < 150, late + " ms late"); }

	private PendingIntent left(int code) {
		return PendingIntent.getBroadcast(this, code, new Intent(this, Left.class).setAction("left").putExtra("word", "line\none").putExtra("number", 42).putExtra("big", 1L << 40).putExtra("yes", true), PendingIntent.FLAG_IMMUTABLE);
	}

	/** what run.sh starts after the first run was killed */
	private void second(final long left) {
		Log.i("PROBE", "second run, " + (left - System.currentTimeMillis()) + " ms before the alarm the first one left");
		manager.cancel(left(21));
		new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { public void run() {
			long late = Left.at - left;
			check("an alarm of the run before", Left.heard == 1 && late >= 0 && late < 150, Left.heard + " times, " + late + " ms late");
			check("with what it carried", "line\none 42 1099511627776 true".equals(Left.extra), String.valueOf(Left.extra).replace('\n', '|'));
		} }, Math.max(left - System.currentTimeMillis(), 0) + 2500);
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		setContentView(new TextView(this));
		manager = (AlarmManager)getSystemService(ALARM_SERVICE);
		start = SystemClock.elapsedRealtime();
		final long left = getSharedPreferences("probe", 0).getLong("left", 0);
		if (left != 0) {
			second(left);
			return;
		}
		final long wall = System.currentTimeMillis();
		on("wall", new Runnable() { public void run() { timely("by the clock", 1500, System.currentTimeMillis() - wall); } });
		on("boot", new Runnable() { public void run() { timely("since boot", 1000); } });
		on("past", new Runnable() { public void run() { check("in the past rings at once", since() < 500, since() + " ms"); } });
		on("moved", new Runnable() { public void run() { timely("set again, rings once at the new time", 2500, System.currentTimeMillis() - wall); } });
		on("never", new Runnable() { public void run() { wrong++; } });
		on("again", new Runnable() { public void run() { if (++repeats == 3) manager.cancel(intent(5, "again")); } });
		manager.setExact(AlarmManager.RTC_WAKEUP, wall + 1500, intent(1, "wall"));
		manager.setExactAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, start + 1000, intent(2, "boot"));
		manager.set(AlarmManager.RTC, wall - 5000, intent(3, "past"));
		manager.setExact(AlarmManager.RTC, wall + 700, intent(4, "moved"));
		manager.setExact(AlarmManager.RTC, wall + 2500, intent(4, "moved"));
		manager.setRepeating(AlarmManager.ELAPSED_REALTIME, start + 500, 500, intent(5, "again"));
		manager.setExact(AlarmManager.RTC, wall + 800, intent(6, "never"));
		manager.cancel(intent(6, "never"));
		final AlarmManager.OnAlarmListener gone = new AlarmManager.OnAlarmListener() { public void onAlarm() { wrong++; } };
		manager.setExact(AlarmManager.RTC, wall + 900, "gone", gone, null);
		manager.cancel(gone);
		manager.setExact(AlarmManager.ELAPSED_REALTIME, start + 2000, "listener", new AlarmManager.OnAlarmListener() { public void onAlarm() { listened++; timely("listener", 2000); } }, null);
		getSharedPreferences("probe", 0).edit().putLong("left", wall + 20000).commit();
		manager.setExact(AlarmManager.RTC_WAKEUP, wall + 20000, left(20));
		manager.setExact(AlarmManager.RTC_WAKEUP, wall + 21000, left(21));
		// how most apps do it: an intent that names the receiver
		manager.setExact(AlarmManager.RTC_WAKEUP, wall + 1200, PendingIntent.getBroadcast(this, 7, new Intent(new Intent(this, Named.class).putExtra("word", "named")), PendingIntent.FLAG_IMMUTABLE));
		new Thread() { public void run() { sendBroadcast(new Intent("probe.alarms.CALL").putExtra("word", "called")); } }.start();
		new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { public void run() {
			check("repeats until cancelled", repeats == 3, repeats + " times");
			check("cancelled ones stay silent", wrong == 0, wrong + " rang");
			check("a receiver called by its name", Named.heard == 1 && "named".equals(Named.extra), Named.heard + " times, " + Named.extra);
			check("a receiver called by its action, from a thread", Listening.heard == 1 && "called".equals(Listening.extra), Listening.heard + " times, " + Listening.extra);
			check("listener rings once", listened == 1, listened + " times");
		} }, 5000);
	}
}
