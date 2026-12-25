package probe.sensors;

import android.app.Activity;
import android.content.*;
import android.hardware.*;
import android.os.*;
import android.util.Log;
import android.widget.TextView;
import java.util.*;

/** Reads every sensor and the battery, checks rates and that stopping stops. Lines: CHECK ok|FAIL what. For a phone lying flat */
public class MainActivity extends Activity {
	private SensorManager manager;
	private TextView text;
	private final Handler main = new Handler(Looper.getMainLooper());

	private class Counter implements SensorEventListener {
		int count, backwards;
		long first, latest, lateNs;
		float[] values;
		Thread thread;
		public void onSensorChanged(SensorEvent e) {
			if (count++ == 0)
				first = e.timestamp;
			if (e.timestamp < latest)
				backwards++;
			latest = e.timestamp;
			lateNs = Math.max(lateNs, SystemClock.elapsedRealtimeNanos() - e.timestamp);
			values = e.values;
			thread = Thread.currentThread();
		}
		public void onAccuracyChanged(Sensor s, int a) {}
		double rate() {
			return count < 2 ? 0 : (count - 1) * 1e9 / (latest - first);
		}
	}

	private void say(String line) {
		Log.i("PROBE", line);
		text.append(line + "\n");
	}

	private void check(boolean ok, String what) {
		say("CHECK " + (ok ? "ok " : "FAIL ") + what);
	}

	private static float size(float[] v) {
		return (float)Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
	}

	private static Intent battery;

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		text = new TextView(this);
		text.setTextSize(12);
		setContentView(text);
		manager = (SensorManager)getSystemService(SENSOR_SERVICE);
		for (Sensor s : manager.getSensorList(Sensor.TYPE_ALL))
			say("SENSOR " + s.getType() + " " + s.getName() + " min delay " + s.getMinDelay());
		check(manager.getDefaultSensor(Sensor.TYPE_PRESSURE) == null, "no barometer claimed");
		math();
		battery();

		final Sensor accel = manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER), gyro = manager.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
		final Sensor light = manager.getDefaultSensor(Sensor.TYPE_LIGHT), near = manager.getDefaultSensor(Sensor.TYPE_PROXIMITY);
		final Counter fast = new Counter(), slow = new Counter(), turn = new Counter(), lux = new Counter(), far = new Counter();
		HandlerThread other = new HandlerThread("sensors");
		other.start();
		if (accel == null) {
			say("no accelerometer");
			return;
		}
		check(manager.registerListener(slow, accel, SensorManager.SENSOR_DELAY_NORMAL), "slow accelerometer listener");
		check(manager.registerListener(fast, accel, 10000, new Handler(other.getLooper())), "100 Hz accelerometer listener");
		check(!manager.registerListener(fast, accel, 10000), "the same listener twice is refused");
		if (gyro != null)
			check(manager.registerListener(turn, gyro, SensorManager.SENSOR_DELAY_GAME), "gyroscope listener");
		final int[] types = {Sensor.TYPE_GRAVITY, Sensor.TYPE_LINEAR_ACCELERATION, Sensor.TYPE_GAME_ROTATION_VECTOR};
		final Counter[] fused = {new Counter(), new Counter(), new Counter()};
		check((manager.getDefaultSensor(types[2]) != null) == (gyro != null), "a rotation vector where there is a gyroscope");
		for (int i = 0; i < 3; i++) {
			if (manager.getDefaultSensor(types[i]) != null)
				check(manager.registerListener(fused[i], manager.getDefaultSensor(types[i]), SensorManager.SENSOR_DELAY_GAME), types[i] + " listener");
		}
		if (light != null)
			check(manager.registerListener(lux, light, SensorManager.SENSOR_DELAY_NORMAL), "light listener");
		if (near != null)
			check(manager.registerListener(far, near, SensorManager.SENSOR_DELAY_NORMAL), "proximity listener");
		main.postDelayed(new Runnable() {
			public void run() {
				say(String.format("accelerometer %.1f Hz and %.1f Hz, up to %.1f ms late: %.2f %.2f %.2f", fast.rate(), slow.rate(), fast.lateNs / 1e6, fast.values[0], fast.values[1], fast.values[2]));
				check(fast.rate() > 85 && fast.rate() < 125, "about 100 a second");
				check(slow.rate() > 3.5 && slow.rate() < 6.5, "about 5 a second for the slow one");
				check(fast.backwards == 0 && fast.lateNs > 0 && fast.lateNs < 500000000L, "times in order and on the elapsedRealtime clock");
				check(Math.abs(size(fast.values) - 9.81) < 0.5, "gravity is about 9.81");
				check(!fast.thread.equals(slow.thread) && slow.thread == Looper.getMainLooper().getThread(), "each on the thread it asked for");
				if (gyro != null) {
					say(String.format("gyroscope %.1f Hz: %.4f %.4f %.4f", turn.rate(), turn.values[0], turn.values[1], turn.values[2]));
					check(turn.rate() > 40 && turn.rate() < 65, "gyroscope about 50 a second");
				}
				if (light != null)
					check(lux.count > 0, "light: " + (lux.count > 0 ? lux.values[0] + " lx" : "nothing"));
				if (near != null)
					check(far.count > 0, "proximity: " + (far.count > 0 ? far.values[0] + " cm" : "nothing"));
				say(String.format("gravity %.1f Hz: %s, linear %s, turn %s", fused[0].rate(), Arrays.toString(fused[0].values), Arrays.toString(fused[1].values), Arrays.toString(fused[2].values)));
				check(Math.abs(size(fused[0].values) - 9.80665) < 0.01 && fused[0].rate() > 40 && fused[0].rate() < 65, "gravity alone, about 50 a second");
				check(size(fused[1].values) < 0.6, "no linear acceleration at rest");
				if (gyro != null) {
					float[] R = new float[9];
					SensorManager.getRotationMatrixFromVector(R, fused[2].values);
					check(fused[2].values.length >= 4 && Math.abs(R[8] * 9.80665 - fused[0].values[2]) < 0.2, "the rotation vector agrees with gravity");
				}
				for (Counter c : fused)
					manager.unregisterListener(c);
				final int still = fused[0].count;
				manager.unregisterListener(fast);
				manager.unregisterListener(turn);
				manager.unregisterListener(lux);
				manager.unregisterListener(far);
				final int stopped = fast.count, turned = turn.count, before = slow.count;
				main.postDelayed(new Runnable() {
					public void run() {
						check(fast.count <= stopped + 1 && turn.count == turned, "unregistered listeners hear nothing more");
						check(slow.count > before + 5, "the other listener goes on");
						check(fused[0].count == still, "and nothing more is worked out");
						manager.unregisterListener(slow);
						say("DONE");
					}
				}, 2000);
			}
		}, 4000);
	}

	private void battery() {
		battery = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
		check(battery != null, "battery state without a receiver");
		if (battery == null)
			return;
		BatteryManager m = (BatteryManager)getSystemService(BATTERY_SERVICE);
		int level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1), scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, -1);
		say("battery " + level + "/" + scale + " status " + battery.getIntExtra(BatteryManager.EXTRA_STATUS, -1) + " plugged " + battery.getIntExtra(BatteryManager.EXTRA_PLUGGED, -1)
		    + " " + battery.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10f + " C " + battery.getIntExtra(BatteryManager.EXTRA_VOLTAGE, 0) + " mV, charging " + m.isCharging());
		check(level >= 0 && level <= 100 && scale == 100, "a level");
		check(m.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) == level, "BatteryManager says the same");
		check(m.getIntProperty(99) == Integer.MIN_VALUE, "an unknown property has no value");
		registerReceiver(new BroadcastReceiver() {
			public void onReceive(Context c, Intent i) {
				say("HEARD " + i.getAction() + " level " + i.getIntExtra("level", -1) + " plugged " + i.getIntExtra("plugged", -1));
			}
		}, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
	}

	private void math() {
		float[] r = new float[9], i = new float[9], o = new float[3];
		// flat on its back, top to the north, field pointing north and down
		check(SensorManager.getRotationMatrix(r, i, new float[] {0, 0, 9.81f}, new float[] {0, 20, -40}), "rotation matrix");
		SensorManager.getOrientation(r, o);
		check(Math.abs(o[0]) + Math.abs(o[1]) + Math.abs(o[2]) < 1e-4, "flat and north: no turn");
		// top to the east: north is to its left
		SensorManager.getRotationMatrix(r, null, new float[] {0, 0, 9.81f}, new float[] {-20, 0, -40});
		SensorManager.getOrientation(r, o);
		check(Math.abs(o[0] - Math.PI / 2) < 1e-4, "top to the east: 90 degrees");
		check(!SensorManager.getRotationMatrix(r, i, new float[] {0, 0, 9.81f}, new float[] {0, 0, -40}), "a field along gravity gives none");
		// a quarter turn about z
		float h = (float)Math.sqrt(0.5);
		SensorManager.getRotationMatrixFromVector(r, new float[] {0, 0, h});
		check(Math.abs(r[1] + 1) < 1e-4 && Math.abs(r[3] - 1) < 1e-4 && Math.abs(r[8] - 1) < 1e-4, "matrix from a vector");
		float[] m = {1, 2, 3, 4, 5, 6, 7, 8, 9}, out = new float[9];
		check(SensorManager.remapCoordinateSystem(m, SensorManager.AXIS_Y, SensorManager.AXIS_MINUS_X, out)
		      && Arrays.equals(out, new float[] {-2, 1, 3, -5, 4, 6, -8, 7, 9}), "remapped axes " + Arrays.toString(out));
		check(Math.abs(SensorManager.getAltitude(1013.25f, 1013.25f)) < 0.01 && Math.abs(SensorManager.getAltitude(1013.25f, 900) - 988) < 3, "altitude");
	}
}
