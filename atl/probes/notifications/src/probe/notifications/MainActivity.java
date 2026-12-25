package probe.notifications;

import android.app.*;
import android.content.*;
import android.graphics.Bitmap;
import android.os.*;
import android.util.Log;
import android.widget.TextView;

/** Every kind of notification; the other side of it is printed by ../../fake-phone.py */
public class MainActivity extends Activity {
	private NotificationManager manager;
	private final Handler main = new Handler(Looper.getMainLooper());

	private static void check(boolean ok, String what) {
		Log.i("PROBE", (ok ? "ok   " : "bad  ") + what);
	}

	private Notification.Builder make(String channel, String title) {
		return new Notification.Builder(this, channel).setSmallIcon(android.R.drawable.ic_menu_help).setContentTitle(title).setContentText("short");
	}

	private boolean isActive(String tag, int id) {
		for (android.service.notification.StatusBarNotification n : manager.getActiveNotifications()) {
			if (n.getId() == id && (tag == null ? n.getTag() == null : tag.equals(n.getTag())))
				return true;
		}
		return false;
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		setContentView(new TextView(this));
		manager = (NotificationManager)getSystemService(NOTIFICATION_SERVICE);
		manager.createNotificationChannel(new NotificationChannel("normal", "Normal", NotificationManager.IMPORTANCE_DEFAULT));
		manager.createNotificationChannel(new NotificationChannel("loud", "Loud", NotificationManager.IMPORTANCE_HIGH));
		manager.createNotificationChannel(new NotificationChannel("quiet", "Quiet", NotificationManager.IMPORTANCE_LOW));
		manager.createNotificationChannel(new NotificationChannel("off", "Off", NotificationManager.IMPORTANCE_NONE));
		NotificationChannel loud = manager.getNotificationChannel("loud");
		check(loud != null && "Loud".contentEquals(loud.getName()) && loud.getImportance() == 4 && manager.getNotificationChannels().size() == 4, "channels are kept");
		main.postDelayed(new Runnable() { public void run() { show(); } }, 1500);
	}

	private void show() {
		Bitmap picture = Bitmap.createBitmap(600, 300, Bitmap.Config.ARGB_8888);
		picture.eraseColor(0xff3366cc);
		Intent open = new Intent(this, Opened.class).putExtra("number", 7);
		Intent press = new Intent(this, Pressed.class).putExtra("word", "yes");
		manager.notify(1, make("normal", "tap me").setContentIntent(PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE)).build());
		if (new java.io.File(getFilesDir(), "only-one").exists()) // for a tap by hand or finger.py
			return;
		manager.notify(2, make("loud", "press me").addAction(new Notification.Action.Builder(0, "Yes", PendingIntent.getBroadcast(this, 0, press, PendingIntent.FLAG_IMMUTABLE)).build()).build());
		manager.notify("a", 3, make("quiet", "same id, tag a").build());
		manager.notify("b", 3, make("quiet", "same id, tag b").build());
		manager.notify(4, make("off", "must not appear").build());
		manager.notify(5, make("normal", "long").setStyle(new Notification.BigTextStyle().bigText("the long text")).setLargeIcon(picture).build());
		manager.notify(6, make("normal", "inbox").setStyle(new Notification.InboxStyle().addLine("one").addLine("two")).build());
		manager.notify(7, make("quiet", "download").setProgress(200, 90, false).build());
		manager.notify(8, make("normal", "two seconds").setTimeoutAfter(2000).build());
		manager.notify(20, make("normal", "message 1").setGroup("g").build());
		manager.notify(21, make("normal", "summary must not appear").setGroup("g").setGroupSummary(true).build());
		new Notification.MessagingStyle("me").addMessage("hello", 1, "Ann").addMessage("hi", 2, (CharSequence)null).setBuilder(make("normal", "chat"));
		Notification.Builder chat = make("normal", "chat");
		new Notification.MessagingStyle("me").addMessage("hello", 1, "Ann").addMessage("hi", 2, (CharSequence)null).setBuilder(chat);
		manager.notify(9, chat.build());
		check(isActive("a", 3) && isActive("b", 3) && !isActive(null, 4), "the app sees what it shows");
		startService(new Intent(this, Worker.class));
		main.postDelayed(new Runnable() { public void run() {
			manager.notify(7, make("quiet", "download").setProgress(200, 180, false).build());
			manager.cancel("a", 3);
			check(!isActive("a", 3) && isActive("b", 3), "one of two with the same id is gone");
		} }, 2500);
		main.postDelayed(new Runnable() { public void run() {
			check(!isActive(null, 8), "the one with a time limit is gone");
			check(!isActive(null, 90), "the service's is gone with it");
			manager.cancelAll();
			check(manager.getActiveNotifications().length == 0, "all gone");
		} }, 6000);
	}
}
