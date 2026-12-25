package probe.permissions;

import android.app.Activity;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;

/** What the app is told about permissions, against what Android would say before the user answered anything */
public class MainActivity extends Activity {
	private static final String A = "android.permission.";

	private void check(boolean want, String... names) {
		for (String name : names) {
			boolean got = checkSelfPermission(name) == PackageManager.PERMISSION_GRANTED;
			Log.i("PROBE", (got == want ? "ok   " : "bad  ") + name + (got ? " granted" : " denied"));
		}
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		setContentView(new TextView(this));
		check(true, A + "VIBRATE", A + "FOREGROUND_SERVICE_DATA_SYNC", "probe.permissions.OWN");
		check(true, A + "POST_NOTIFICATIONS", A + "WRITE_EXTERNAL_STORAGE"); // here without a question
		check(false, A + "CAMERA", A + "RECORD_AUDIO", A + "READ_CONTACTS", "some.other.app.SECRET");
		check(false, A + "INTERNET", A + "WAKE_LOCK", A + "ACCESS_FINE_LOCATION"); // not in the manifest
		requestPermissions(new String[] {A + "CAMERA", A + "VIBRATE"}, 7);
	}

	@Override
	public void onRequestPermissionsResult(int code, String[] names, int[] results) {
		boolean ok = code == 7 && results.length == 2 && results[0] == PackageManager.PERMISSION_DENIED && results[1] == PackageManager.PERMISSION_GRANTED;
		Log.i("PROBE", (ok ? "ok   " : "bad  ") + "asked: the camera is refused, vibration granted");
		Log.i("PROBE", "DONE");
	}
}
