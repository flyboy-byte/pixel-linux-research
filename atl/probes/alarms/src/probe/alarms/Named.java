package probe.alarms;

import android.content.*;
import android.os.*;

/** Declared in the manifest without a filter: only an intent with its name reaches it */
public class Named extends BroadcastReceiver {
	static int heard;
	static String extra;

	public void onReceive(Context c, Intent i) {
		heard++;
		extra = i.getStringExtra("word") + (Looper.myLooper() == Looper.getMainLooper() ? "" : " on the wrong thread");
	}
}
