package probe.notifications;

import android.content.*;
import android.util.Log;

public class Pressed extends BroadcastReceiver {
	@Override
	public void onReceive(Context context, Intent intent) {
		Log.i("PROBE", "ok   button pressed: " + intent.getStringExtra("word"));
	}
}
