package probe.media;

import android.app.Activity;
import android.content.res.AssetFileDescriptor;
import android.media.*;
import android.os.*;
import android.util.Log;
import android.widget.TextView;
import java.io.*;

/** Plays sounds in every way apps do. steps.*: 5 s, the pitch is 400 Hz in the first second and 200 Hz more in each next one.
 *  check.py reads from the recording what was really heard */
public class MainActivity extends Activity {
	private final Handler main = new Handler(Looper.getMainLooper());
	private long began;

	private static void check(boolean ok, String what) {
		Log.i("PROBE", (ok ? "ok   " : "bad  ") + what);
	}

	private static boolean near(long value, long want, long by) {
		return Math.abs(value - want) <= by;
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		setContentView(new TextView(this));
		main.postDelayed(new Runnable() { public void run() { whole(); } }, 1500);
	}

	private MediaPlayer asset(String name) {
		try {
			AssetFileDescriptor fd = getAssets().openFd(name);
			MediaPlayer mp = new MediaPlayer();
			mp.setDataSource(fd.getFileDescriptor(), fd.getStartOffset(), fd.getLength());
			fd.close(); // allowed at once
			return mp;
		} catch (IOException e) {
			throw new RuntimeException(e);
		}
	}

	private void whole() {
		final MediaPlayer mp = asset("short.ogg");
		mp.setOnPreparedListener(new MediaPlayer.OnPreparedListener() { public void onPrepared(MediaPlayer p) {
			check(p == mp && Looper.myLooper() == Looper.getMainLooper() && near(p.getDuration(), 1000, 20) && !p.isPlaying(), "prepared, " + p.getDuration() + " ms long");
			began = SystemClock.elapsedRealtime();
			p.start();
			check(p.isPlaying(), "playing");
		} });
		mp.setOnCompletionListener(new MediaPlayer.OnCompletionListener() { public void onCompletion(MediaPlayer p) {
			long took = SystemClock.elapsedRealtime() - began;
			check(near(took, 1000, 200) && !p.isPlaying() && near(p.getCurrentPosition(), 1000, 20), "at its end after " + took + " ms");
			p.release();
			parts();
		} });
		mp.prepareAsync();
	}

	private void parts() {
		final MediaPlayer mp = asset("steps.mp3");
		try {
			mp.prepare();
		} catch (IOException e) {
			check(false, "prepare " + e);
			return;
		}
		check(near(mp.getDuration(), 5000, 80), "the MP3 is " + mp.getDuration() + " ms long");
		mp.setOnSeekCompleteListener(new MediaPlayer.OnSeekCompleteListener() { public void onSeekComplete(MediaPlayer p) {
			p.setOnSeekCompleteListener(null);
			check(near(p.getCurrentPosition(), 2000, 10), "went to " + p.getCurrentPosition());
			p.start(); // 800 Hz
		} });
		mp.seekTo(2000);
		main.postDelayed(new Runnable() { public void run() {
			mp.pause();
			final int at = mp.getCurrentPosition();
			check(near(at, 2500, 200) && !mp.isPlaying(), "paused at " + at);
			main.postDelayed(new Runnable() { public void run() {
				check(near(mp.getCurrentPosition(), at, 45), "still at " + mp.getCurrentPosition());
				mp.setVolume(0.25f, 0.25f);
				mp.start();
				main.postDelayed(new Runnable() { public void run() {
					check(near(mp.getCurrentPosition(), at + 1000, 150), "a second later at " + mp.getCurrentPosition());
					mp.release();
					loop();
				} }, 1000);
			} }, 700);
		} }, 600);
	}

	private void loop() {
		final MediaPlayer mp = MediaPlayer.create(this, getResources().getIdentifier("blip", "raw", getPackageName()));
		check(mp != null, "from a resource");
		AudioManager audio = (AudioManager)getSystemService(AUDIO_SERVICE);
		audio.setStreamVolume(AudioManager.STREAM_MUSIC, audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC) / 2, 0);
		check(audio.getStreamVolume(AudioManager.STREAM_MUSIC) == 50, "the app's own volume at half");
		mp.setLooping(true);
		mp.start();
		main.postDelayed(new Runnable() { public void run() {
			check(mp.isPlaying(), "loops");
			mp.stop();
			mp.release();
			broken();
		} }, 1500);
	}

	private void broken() {
		try {
			File junk = new File(getFilesDir(), "junk");
			FileOutputStream out = new FileOutputStream(junk);
			out.write(new byte[5000]);
			out.close();
			MediaPlayer mp = new MediaPlayer();
			mp.setDataSource(junk.getPath());
			mp.setOnErrorListener(new MediaPlayer.OnErrorListener() { public boolean onError(MediaPlayer p, int what, int extra) {
				check(true, "a broken file is an error");
				p.reset();
				try {
					p.start();
					check(false, "start without a source");
				} catch (IllegalStateException e) {
					check(true, "start without a source is refused");
				}
				p.release();
				many();
				return true;
			} });
			mp.prepareAsync();
		} catch (IOException e) {
			check(false, "junk " + e);
		}
	}

	private void many() {
		int before = new File("/proc/self/fd").list().length, threads = new File("/proc/self/task").list().length;
		for (int i = 0; i < 60; i++) {
			MediaPlayer mp = asset("steps.mp3");
			mp.prepareAsync();
			if (i % 2 == 0) {
				try {
					Thread.sleep(20);
				} catch (InterruptedException e) {
				}
			}
			mp.release();
		}
		final int b = before, t = threads;
		main.postDelayed(new Runnable() { public void run() {
			int fds = new File("/proc/self/fd").list().length, left = new File("/proc/self/task").list().length;
			check(fds <= b + 3 && left <= t + 3, "60 players opened and dropped: files " + b + " -> " + fds + ", threads " + t + " -> " + left);
			Log.i("PROBE", "DONE");
		} }, 1500);
	}
}
