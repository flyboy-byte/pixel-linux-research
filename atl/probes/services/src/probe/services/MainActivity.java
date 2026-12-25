package probe.services;

import android.app.*;
import android.app.job.*;
import android.content.*;
import android.os.*;
import android.widget.TextView;
import java.io.*;

/** Life cycles of services and jobs. The expected orders are Android's documented ones. CHECK lines go to the log. */
public class MainActivity extends Activity {
	static final StringBuffer events = new StringBuffer();
	static final Handler main = new Handler(Looper.getMainLooper());
	private static void check(String what, String is, String want) {
		System.out.println("CHECK " + (is.equals(want) ? "ok   " : "WRONG ") + what + ": " + is + (is.equals(want) ? "" : ", want " + want));
	}
	static void event(String e) { events.append(e).append(' '); }
	static void expect(String what, String want) {
		check(what, events.toString().trim(), want);
		events.setLength(0);
	}

	/** started and bound */
	public static class Plain extends Service {
		static Plain last;
		int id;
		public void onCreate() { last = this; event("create"); }
		public int onStartCommand(Intent i, int flags, int id) { this.id = id; event("start" + id); return START_NOT_STICKY; }
		public IBinder onBind(Intent i) { event("bind"); return new Binder(); }
		public boolean onUnbind(Intent i) { event("unbind"); return false; }
		public void onDestroy() { event("destroy"); }
	}

	public static class Words extends IntentService {
		public Words() { super("words"); }
		protected void onHandleIntent(Intent i) {
			SystemClock.sleep(150);
			event(i.getStringExtra("w") + (Looper.myLooper() == Looper.getMainLooper() ? "-on-main" : ""));
		}
		public void onDestroy() { super.onDestroy(); event("destroy"); }
	}

	public static class Job extends JobService {
		static int runs;
		public boolean onStartJob(final JobParameters p) {
			event("job" + p.getJobId() + ":" + p.getExtras().getString("k"));
			main.postDelayed(new Runnable() { public void run() { jobFinished(p, ++runs == 1); } }, 50);
			return true;
		}
		public boolean onStopJob(JobParameters p) { event("stop"); return false; }
		public void onDestroy() { event("destroy"); }
	}

	/** what androidx's JobIntentService does: a plain service with a job engine, fed piece by piece */
	public static class Work extends Service {
		JobServiceEngine engine;
		public void onCreate() {
			engine = new JobServiceEngine(this) {
				public boolean onStartJob(final JobParameters p) {
					new Thread() {
						public void run() {
							for (JobWorkItem w; (w = p.dequeueWork()) != null; p.completeWork(w)) {
								SystemClock.sleep(50);
								event(w.getIntent().getStringExtra("w"));
							}
							event("empty");
						}
					}.start();
					return true;
				}
				public boolean onStopJob(JobParameters p) { return true; }
			};
		}
		public IBinder onBind(Intent i) { return engine.getBinder(); }
		public void onDestroy() { event("destroy"); }
	}

	final ServiceConnection connection = new ServiceConnection() {
		public void onServiceConnected(ComponentName n, IBinder b) { event("connected"); }
		public void onServiceDisconnected(ComponentName n) { event("disconnected"); }
	};

	static final android.net.Uri watched = android.net.Uri.parse("content://probe.services/watched");

	void step(int at, Runnable r) { main.postDelayed(r, at); }
	Intent word(Class<?> c, String w) { return new Intent(this, c).putExtra("w", w); }

	protected void onCreate(Bundle state) {
		super.onCreate(state);
		TextView t = new TextView(this);
		t.setText("services: see the log");
		setContentView(t);
		final Intent plain = new Intent(this, Plain.class);
		final JobScheduler jobs = (JobScheduler)getSystemService(JOB_SCHEDULER_SERVICE);
		step(100, new Runnable() { public void run() { startService(plain); startService(plain); } });
		step(500, new Runnable() { public void run() {
			expect("start twice", "create start1 start2");
			check("stopSelfResult of an old start", "" + Plain.last.stopSelfResult(1), "false");
			check("stopSelfResult of the last one", "" + Plain.last.stopSelfResult(2), "true");
		} });
		step(900, new Runnable() { public void run() {
			expect("stopped by itself", "destroy");
			startService(plain);
			bindService(plain, connection, BIND_AUTO_CREATE);
			main.postDelayed(new Runnable() { public void run() { stopService(plain); } }, 200);
		} });
		step(1500, new Runnable() { public void run() {
			expect("stopped while bound: lives on", "create start1 bind connected");
			unbindService(connection);
		} });
		step(1900, new Runnable() { public void run() {
			expect("unbound", "unbind destroy");
			startService(word(Words.class, "a"));
			startService(word(Words.class, "b"));
		} });
		step(2700, new Runnable() { public void run() {
			expect("IntentService: in order, off the main thread, then stops", "a b destroy");
			PersistableBundle extras = new PersistableBundle();
			extras.putString("k", "v");
			jobs.schedule(new JobInfo.Builder(7, new ComponentName(MainActivity.this, Job.class)).setExtras(extras).setOverrideDeadline(0).setBackoffCriteria(100, JobInfo.BACKOFF_POLICY_LINEAR).build());
			check("job is pending", "" + jobs.getAllPendingJobs().size(), "1");
		} });
		step(3700, new Runnable() { public void run() {
			expect("job that asks to be run again once", "job7:v destroy job7:v destroy");
			check("job is gone", "" + jobs.getAllPendingJobs().size(), "0");
			JobInfo info = new JobInfo.Builder(8, new ComponentName(MainActivity.this, Work.class)).setOverrideDeadline(0).build();
			jobs.enqueue(info, new JobWorkItem(word(Work.class, "x")));
			jobs.enqueue(info, new JobWorkItem(word(Work.class, "y")));
		} });
		step(4500, new Runnable() { public void run() {
			expect("enqueued work", "x y empty destroy");
			try {
				for (int mode : new int[] {MODE_PRIVATE, MODE_APPEND, MODE_APPEND}) {
					OutputStream o = openFileOutput("f", mode);
					o.write('z');
					o.close();
				}
				check("openFileOutput appends", "" + openFileInput("f").available(), "3");
			} catch (IOException e) {
				check("openFileOutput appends", e.toString(), "3");
			}
			// waits for a change; three in a row run it once, 300 ms after the last
			PersistableBundle extras = new PersistableBundle();
			extras.putString("k", "changed");
			Job.runs = 1;
			jobs.schedule(new JobInfo.Builder(9, new ComponentName(MainActivity.this, Job.class)).setExtras(extras)
				.addTriggerContentUri(new JobInfo.TriggerContentUri(watched, 0)).setTriggerContentUpdateDelay(300).setTriggerContentMaxDelay(2000).build());
		} });
		for (int at : new int[] {4700, 4800, 4900}) {
			step(at, new Runnable() { public void run() {
				event("change");
				getContentResolver().notifyChange(watched, null);
			} });
		}
		step(5700, new Runnable() { public void run() {
			expect("job that waits for changes", "change change change job9:changed destroy");
			// changes never stop for 300 ms, but the job may not wait longer than 500
			PersistableBundle extras = new PersistableBundle();
			extras.putString("k", "late");
			Job.runs = 1;
			jobs.schedule(new JobInfo.Builder(10, new ComponentName(MainActivity.this, Job.class)).setExtras(extras)
				.addTriggerContentUri(new JobInfo.TriggerContentUri(watched, 0)).setTriggerContentUpdateDelay(300).setTriggerContentMaxDelay(500).build());
		} });
		for (int at = 5800; at < 6800; at += 100) {
			step(at, new Runnable() { public void run() { getContentResolver().notifyChange(watched, null); } });
		}
		step(6750, new Runnable() { public void run() {
			expect("job with a longest wait", "job10:late destroy");
			System.out.println("CHECK done");
		} });
	}
}
