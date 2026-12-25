package probe.alarms;

import android.content.*;
import android.os.*;

/** Declared in the manifest with an action */
public class Listening extends BroadcastReceiver {
	static int heard;
	static String extra;

	public void onReceive(Context c, Intent i) {
		heard++;
		extra = i.getStringExtra("word") + (Looper.myLooper() == Looper.getMainLooper() ? "" : " on the wrong thread");
	}
}
