package probe.notifications;

import android.app.*;
import android.content.Intent;
import android.os.*;

/** A service in the foreground for two seconds */
public class Worker extends Service {
	@Override
	public IBinder onBind(Intent intent) {
		return null;
	}

	@Override
	public int onStartCommand(Intent intent, int flags, int id) {
		startForeground(90, new Notification.Builder(this, "quiet").setSmallIcon(android.R.drawable.ic_menu_help).setContentTitle("working").build());
		new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { public void run() { stopSelf(); } }, 2000);
		return START_NOT_STICKY;
	}
}
