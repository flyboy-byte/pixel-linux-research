package probe.system;

import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.hardware.fingerprint.FingerprintManager;
import android.content.ContentUris;
import android.database.Cursor;
import android.media.RingtoneManager;
import android.net.Uri;
import java.io.InputStream;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Picture;
import android.graphics.Rect;
import android.os.Parcelable;
import android.text.TextPaint;
import android.text.TextUtils;
import android.util.SparseArray;
import android.view.ViewConfiguration;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.animation.TimeAnimator;
import android.content.res.ColorStateList;
import android.graphics.drawable.ColorStateListDrawable;
import android.widget.EdgeEffect;
import android.widget.TextView;
import android.text.style.URLSpan;
import android.text.style.ClickableSpan;
import android.text.method.LinkMovementMethod;
import android.text.SpannableString;
import android.content.IntentFilter;
import android.content.Intent;
import android.content.Context;
import android.content.BroadcastReceiver;
import android.app.PendingIntent;
import android.view.TouchDelegate;
import android.view.ScaleGestureDetector;
import android.view.MotionEvent;
import android.view.InputDevice;
import android.os.Parcel;
import android.accounts.AccountManager;
import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ImageDecoder;
import android.graphics.Path;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.LayerDrawable;
import android.media.MediaMetadata;
import android.media.session.MediaController;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.net.ConnectivityManager;
import android.net.LinkProperties;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.renderscript.Allocation;
import android.renderscript.Element;
import android.renderscript.RenderScript;
import android.renderscript.ScriptIntrinsicBlur;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.Log;
import android.view.View;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Small parts of the system that apps use without showing it */
public class MainActivity extends Activity {
	private final Handler main = new Handler(Looper.getMainLooper());
	private final List<String> heard = new ArrayList<>(), spoken = new ArrayList<>();
	private TextToSpeech tts;
	private int speech = 99;
	private long began;

	private void check(boolean ok, String what) {
		Log.i("PROBE", (ok ? "ok   " : "bad  ") + what);
	}

	private interface Part {
		void run() throws Exception;
	}

	private void extras() {
		Intent bare = new Intent("probe.BARE");
		boolean none = bare.getExtras() == null && bare.replaceExtras((Bundle)null).getIntExtra("n", 5) == 5 && !bare.hasExtra("n");
		bare.putExtra("n", 6).getExtras().putInt("n", 7);
		check(none && bare.getIntExtra("n", 5) == 6, "an intent without extras says so, and its own can't be changed from outside");
	}

	/** One for each type, code and intent; that is how an app finds out whether its alarm is set */
	private void prepared() throws Exception {
		Intent what = new Intent("probe.ONLYONE").putExtra("n", 1);
		int fixed = android.app.PendingIntent.FLAG_IMMUTABLE;
		check(android.app.PendingIntent.getBroadcast(this, 7, what, android.app.PendingIntent.FLAG_NO_CREATE | fixed) == null, "nothing prepared yet: no answer");
		android.app.PendingIntent first = android.app.PendingIntent.getBroadcast(this, 7, what, fixed);
		boolean found = first.equals(android.app.PendingIntent.getBroadcast(this, 7, what, android.app.PendingIntent.FLAG_NO_CREATE | fixed));
		boolean other = android.app.PendingIntent.getBroadcast(this, 8, what, android.app.PendingIntent.FLAG_NO_CREATE | fixed) == null;
		check(found && other, "a prepared intent is found again, by its code");
		List<Integer> got = new ArrayList<>();
		registerReceiver(new android.content.BroadcastReceiver() {
			@Override
			public void onReceive(android.content.Context context, Intent intent) { got.add(intent.getIntExtra("n", 0)); }
		}, new android.content.IntentFilter("probe.ONLYONE"));
		first.send();
		android.app.PendingIntent.getBroadcast(this, 7, what.putExtra("n", 2), android.app.PendingIntent.FLAG_UPDATE_CURRENT | fixed);
		first.send();
		android.app.AlarmManager alarms = getSystemService(android.app.AlarmManager.class);
		alarms.set(android.app.AlarmManager.RTC, System.currentTimeMillis() + 1500, first);
		first.cancel();
		boolean refused = false;
		try {
			first.send();
		} catch (android.app.PendingIntent.CanceledException e) {
			refused = true;
		}
		check(refused && android.app.PendingIntent.getBroadcast(this, 7, what, android.app.PendingIntent.FLAG_NO_CREATE | fixed) == null, "a cancelled one is refused and forgotten");
		android.app.PendingIntent rings = android.app.PendingIntent.getBroadcast(this, 9, new Intent("probe.ONLYONE").putExtra("n", 3), fixed);
		alarms.set(android.app.AlarmManager.RTC, System.currentTimeMillis() + 1500, rings);
		main.postDelayed(() -> check(got.equals(java.util.Arrays.asList(1, 2, 3)), "sent, updated, cancelled with its alarm, and one alarm that rings: " + got), 4000);
		android.content.ComponentCallbacks2 callback = new android.content.ComponentCallbacks2() {
			@Override
			public void onTrimMemory(int level) { Log.i("PROBE", "ok   off the screen, told to save memory: " + level); }
			@Override
			public void onConfigurationChanged(android.content.res.Configuration config) {}
			@Override
			public void onLowMemory() {}
		};
		registerComponentCallbacks(callback);
	}

	private int closed; // told by OnDismissListener

	/** Opens and closes twenty dialogs and popups. Nothing may keep them, their views or a listener that knows them afterwards. */
	private void closedOnesGo() {
		List<java.lang.ref.WeakReference<Object>> gone = new ArrayList<>();
		int[] picked = {0};
		for (int i = 0; i < 20; i++) {
			boolean popup = i % 4 == 3;
			main.postDelayed(() -> part("a dialog", () -> {
				android.widget.TextView text = new android.widget.TextView(this);
				text.setText("closing soon");
				gone.add(new java.lang.ref.WeakReference<>(text));
				if (popup) {
					android.widget.PopupWindow window = new android.widget.PopupWindow(text, 200, 80);
					window.setOnDismissListener(() -> { closed++; window.getContentView(); });
					window.showAtLocation(getWindow().getDecorView(), 0, 10, 10);
					gone.add(new java.lang.ref.WeakReference<>(window));
					main.postDelayed(window::dismiss, 100);
					return;
				}
				android.app.AlertDialog[] self = {null};
				self[0] = new android.app.AlertDialog.Builder(this).setTitle("probe").setView(text).setPositiveButton("ok", (d, which) -> self[0].cancel())
					.setItems(new String[] {"one", "two"}, (d, which) -> { picked[0]++; self[0].cancel(); }).create();
				self[0].setOnDismissListener(d -> { closed++; self[0].getWindow(); });
				self[0].show();
				gone.add(new java.lang.ref.WeakReference<>(self[0]));
				android.app.AlertDialog dialog = self[0];
				main.postDelayed(dialog::dismiss, 100);
			}), 6000 + i * 200);
		}
		for (int t = 10800; t <= 12800; t += 400)
			main.postDelayed(() -> { System.gc(); System.runFinalization(); }, t);
		main.postDelayed(() -> {
			int left = 0;
			for (java.lang.ref.WeakReference<Object> one : gone)
				left += one.get() != null ? 1 : 0;
			check(closed == 20, "twenty dialogs and popups were closed: " + closed);
			check(gone.size() == 40 && left <= 4, "closed dialogs and popups don't stay in memory: " + left + " of " + gone.size() + " left"); // the last ones may still be in a register
		}, 13400);
	}

	private void part(String name, Part part) {
		try {
			part.run();
		} catch (Throwable t) {
			check(false, name + ": " + t);
		}
	}

	private MotionEvent fingers(int action, long time, float... xy) {
		int n = xy.length / 2;
		MotionEvent.PointerProperties[] who = new MotionEvent.PointerProperties[n];
		MotionEvent.PointerCoords[] where = new MotionEvent.PointerCoords[n];
		for (int i = 0; i < n; i++) {
			who[i] = new MotionEvent.PointerProperties();
			who[i].id = i;
			where[i] = new MotionEvent.PointerCoords();
			where[i].x = xy[2 * i];
			where[i].y = xy[2 * i + 1];
		}
		return MotionEvent.obtain(1000, time, action, n, who, where, 0, 0, 1, 1, 0, 0, InputDevice.SOURCE_TOUCHSCREEN, 0);
	}

	private void touch() {
		List<String> told = new ArrayList<>();
		float[] zoom = {1};
		ScaleGestureDetector pinch = new ScaleGestureDetector(this, new ScaleGestureDetector.OnScaleGestureListener() {
			@Override
			public boolean onScaleBegin(ScaleGestureDetector d) { return told.add("begin"); }

			@Override
			public boolean onScale(ScaleGestureDetector d) {
				zoom[0] *= d.getScaleFactor();
				return true;
			}

			@Override
			public void onScaleEnd(ScaleGestureDetector d) { told.add("end"); }
		});
		pinch.onTouchEvent(fingers(MotionEvent.ACTION_DOWN, 1000, 400, 500));
		pinch.onTouchEvent(fingers(MotionEvent.ACTION_POINTER_DOWN | 1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT, 1010, 400, 500, 600, 500));
		pinch.onTouchEvent(fingers(MotionEvent.ACTION_MOVE, 1020, 350, 500, 650, 500));
		pinch.onTouchEvent(fingers(MotionEvent.ACTION_MOVE, 1030, 300, 500, 700, 500));
		pinch.onTouchEvent(fingers(MotionEvent.ACTION_MOVE, 1040, 200, 500, 800, 500));
		float x = pinch.getFocusX();
		pinch.onTouchEvent(fingers(MotionEvent.ACTION_POINTER_UP | 1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT, 1050, 200, 500, 800, 500));
		check(told.equals(java.util.Arrays.asList("begin", "end")) && zoom[0] == 2 && x == 500, "two fingers from 300 to 600 apart zoom by 2: " + told + " " + zoom[0]);
		check(fingers(MotionEvent.ACTION_MOVE, 1500, 1, 1).getDownTime() == 1000, "a touch knows when it began");

		int[] clicks = {0};
		View small = new View(this);
		small.setOnClickListener(v -> clicks[0]++);
		TouchDelegate around = new TouchDelegate(new android.graphics.Rect(0, 0, 50, 50), small);
		around.onTouchEvent(fingers(MotionEvent.ACTION_DOWN, 1000, 40, 40));
		around.onTouchEvent(fingers(MotionEvent.ACTION_UP, 1010, 40, 40));
		boolean outside = around.onTouchEvent(fingers(MotionEvent.ACTION_DOWN, 1000, 60, 60));
		check(clicks[0] == 1 && !outside, "a touch beside a small button still presses it");

		Parcel parcel = Parcel.obtain();
		Bundle state = new Bundle();
		state.putParcelable("view", new View.BaseSavedState(android.view.AbsSavedState.EMPTY_STATE));
		state.putDouble("d", 1.5);
		state.writeToParcel(parcel, 0);
		parcel.setDataPosition(0);
		Bundle back = Bundle.CREATOR.createFromParcel(parcel);
		back.setClassLoader(getClassLoader());
		check(back.getParcelable("view") instanceof View.BaseSavedState && back.getDouble("d") == 1.5, "a view's saved state goes through a parcel");
	}

	private void links() throws Exception {
		TextView text = new TextView(this);
		text.setAutoLinkMask(android.text.util.Linkify.ALL);
		text.setText("see example.org/a or write to me@example.org today, 2 of 3");
		List<String> found = new ArrayList<>();
		for (URLSpan url : text.getUrls())
			found.add(url.getURL());
		java.util.Collections.sort(found);
		check(found.equals(java.util.Arrays.asList("http://example.org/a", "mailto:me@example.org")), "addresses in a text become links: " + found);
		check(text.getMovementMethod() instanceof LinkMovementMethod, "and can be tapped");

		int[] taps = {0};
		SpannableString words = new SpannableString("tap here please");
		words.setSpan(new ClickableSpan() {
			@Override
			public void onClick(View v) { taps[0]++; }
		}, 4, 8, 0);
		TextView linked = new TextView(this);
		linked.setText(words);
		linked.setMovementMethod(LinkMovementMethod.getInstance());
		linked.setTextSize(20);
		((android.view.ViewGroup)findViewById(android.R.id.content)).addView(linked, 600, 200);
		linked.postDelayed(() -> part("a link", () -> {
			float at = linked.getLayout().getPrimaryHorizontal(6) + linked.getTotalPaddingLeft(), beside = linked.getLayout().getPrimaryHorizontal(13) + linked.getTotalPaddingLeft();
			float y = linked.getTotalPaddingTop() + linked.getLayout().getLineBaseline(0) - 5;
			linked.onTouchEvent(fingers(MotionEvent.ACTION_DOWN, 1000, at, y));
			linked.onTouchEvent(fingers(MotionEvent.ACTION_UP, 1010, at, y));
			linked.onTouchEvent(fingers(MotionEvent.ACTION_DOWN, 1100, beside, y));
			linked.onTouchEvent(fingers(MotionEvent.ACTION_UP, 1110, beside, y));
			check(taps[0] == 1, "a tap on the link opens it, one beside it doesn't: " + taps[0]);
		}), 2500);

		BroadcastReceiver receiver = new BroadcastReceiver() {
			@Override
			public void onReceive(Context context, Intent intent) {
				check(intent.getIntExtra("first", 0) == 1 && intent.getIntExtra("second", 0) == 2, "what is added when a prepared intent is sent arrives: " + intent.getIntExtra("first", 0) + " " + intent.getIntExtra("second", 0));
			}
		};
		registerReceiver(receiver, new IntentFilter("probe.PREPARED"));
		PendingIntent prepared = PendingIntent.getBroadcast(this, 1, new Intent("probe.PREPARED").putExtra("first", 1), PendingIntent.FLAG_UPDATE_CURRENT);
		prepared.getIntentSender().sendIntent(this, 0, new Intent().putExtra("second", 2), null, null);
	}

	private void edge() throws Exception {
		EdgeEffect glow = new EdgeEffect(this);
		glow.setColor(Color.RED);
		glow.setSize(100, 40);
		Bitmap b = Bitmap.createBitmap(100, 40, Bitmap.Config.ARGB_8888);
		boolean before = glow.draw(new Canvas(b));
		glow.onPull(0.5f, 0.5f);
		boolean pulled = glow.draw(new Canvas(b));
		int top = Color.alpha(b.getPixel(50, 1)), below = Color.alpha(b.getPixel(50, 35));
		glow.onRelease();
		Thread.sleep(700);
		boolean after = glow.draw(new Canvas(b));
		check(!before && pulled && top > 20 && below == 0 && !after && glow.isFinished(), "the end of a list glows while pulled and fades: " + top + " " + below);
	}

	/** text of different lengths and alphabets, against a comparison letter by letter */
	private void sorting() {
		String[] words = {"window-question", "bell", "dialog-warning", "trash-empty", "dialog", "service-login", "service-logout", "", "\u00e9t\u00e9", "\u4e2d", "bell-window-system-long", "bell-window-system-lonh", "message", "message-new-instant"};
		int wrong = 0;
		for (String a : words) {
			for (String b : words) {
				int byHand = 0;
				for (int i = 0; byHand == 0 && i < Math.min(a.length(), b.length()); i++)
					byHand = a.charAt(i) - b.charAt(i);
				if (byHand == 0)
					byHand = a.length() - b.length();
				if (a.compareTo(b) != byHand || new java.io.File("/x/" + a).compareTo(new java.io.File("/x/" + b)) != byHand && !a.isEmpty() && !b.isEmpty()) {
					wrong++;
					Log.i("PROBE", "     " + a + " | " + b + ": " + a.compareTo(b) + ", by hand " + byHand);
				}
			}
		}
		java.util.Arrays.sort(words);
		check(wrong == 0 && words[words.length - 1].equals("\u4e2d") && words[1].equals("bell"), "text is compared right: " + java.util.Arrays.toString(words));
	}

	/** as an alarm clock does it: address = third column + number */
	private void ringtones() throws Exception {
		RingtoneManager manager = new RingtoneManager(this);
		manager.setType(RingtoneManager.TYPE_ALARM);
		Cursor cursor = manager.getCursor();
		if (cursor.getCount() == 0) {
			Log.i("PROBE", "     no sounds installed here");
			return;
		}
		int opened = 0;
		Uri last = null;
		StringBuilder names = new StringBuilder();
		while (cursor.moveToNext()) {
			last = ContentUris.withAppendedId(Uri.parse(cursor.getString(RingtoneManager.URI_COLUMN_INDEX)), cursor.getLong(RingtoneManager.ID_COLUMN_INDEX));
			String listed = cursor.getString(RingtoneManager.TITLE_COLUMN_INDEX), chosen = RingtoneManager.getRingtone(this, last).getTitle(this);
			if (!listed.equals(chosen))
				names.append(listed).append(" is called ").append(chosen).append("; ");
			try (InputStream in = getContentResolver().openInputStream(last)) {
				if (in.read() == 'O' && in.read() == 'g')
					opened++;
			}
		}
		String title = RingtoneManager.getRingtone(this, last).getTitle(this);
		check(opened == cursor.getCount() && manager.getRingtonePosition(last) == opened - 1 && names.length() == 0,
		      "every sound in the list opens: " + opened + " of " + cursor.getCount() + ", the last is " + title + " " + names);
	}

	private String opens(Intent intent) {
		ResolveInfo info = getPackageManager().resolveActivity(intent, PackageManager.MATCH_DEFAULT_ONLY);
		return info == null ? "nobody" : info.activityInfo.packageName.equals(getPackageName()) ? info.activityInfo.name.replaceAll(".*[.]", "") : "another app";
	}

	private void intents() {
		Intent view = new Intent(Intent.ACTION_VIEW);
		String[][] asked = {
			{opens(new Intent(view).setData(Uri.parse("probe://a.example.org/open/1"))), "OtherActivity", "own address"},
			{opens(new Intent(view).setData(Uri.parse("probe://a.example.org/closed"))), "another app", "other path"},
			{opens(new Intent(view).setData(Uri.parse("probe://example.com/open/1"))), "another app", "other host"},
			{opens(new Intent(view).setData(Uri.parse("https://example.org/"))), "another app", "a web page"},
			{opens(new Intent(view).setDataAndType(Uri.parse("content://x/1"), "image/png")), "OtherActivity", "a picture"},
			{opens(new Intent(view).setType("video/mp4")), "nobody", "a film"},
			{opens(new Intent(view).setType("image/png").addCategory("probe.ELSE")), "nobody", "a category it lacks"},
			{opens(new Intent("android.intent.action.PICK")), "nobody", "an action it lacks"},
			{opens(new Intent("probe.NO_DEFAULT")), "nobody", "not marked as default"},
		};
		StringBuilder wrong = new StringBuilder();
		for (String[] one : asked) {
			if (!one[0].equals(one[1]))
				wrong.append(one[2]).append(" opens ").append(one[0]).append("; ");
		}
		check(wrong.length() == 0, "who opens what, " + asked.length + " cases: " + wrong);
		Intent marked = new Intent().addCategory("a");
		check(marked.hasCategory("a") && new Intent(marked).hasCategory("a") && new Intent().getCategories() == null, "an intent keeps its categories");
		startActivity(new Intent(view).setData(Uri.parse("probe://a.example.org/open/2")));
		new Handler(Looper.getMainLooper()).postDelayed(() -> check("probe://a.example.org/open/2".equals(OtherActivity.openedWith), "its own address opens inside the app: " + OtherActivity.openedWith), 1500);
	}

	private void touchLimits() {
		float density = getResources().getDisplayMetrics().density;
		ViewConfiguration limits = ViewConfiguration.get(this);
		check(Math.abs(limits.getScaledTouchSlop() - 8 * density) <= 1 && Math.abs(limits.getScaledMaximumFlingVelocity() - 8000 * density) <= 1,
		      "a finger may move 8 dp before it scrolls: " + limits.getScaledTouchSlop() + " pixels at " + density);
		MotionEvent.PointerProperties[] fingers = {new MotionEvent.PointerProperties(), new MotionEvent.PointerProperties()};
		fingers[0].id = 4;
		fingers[1].id = 7;
		MotionEvent.PointerCoords[] at = {new MotionEvent.PointerCoords(), new MotionEvent.PointerCoords()};
		MotionEvent event = MotionEvent.obtain(0, 0, MotionEvent.ACTION_MOVE, 2, fingers, at, 0, 0, 1, 1, 0, 0, InputDevice.SOURCE_TOUCHSCREEN, 0);
		check(event.findPointerIndex(7) == 1 && event.findPointerIndex(4) == 0 && event.findPointerIndex(5) == -1, "each finger is found by its number: " + event.findPointerIndex(7) + event.findPointerIndex(4) + event.findPointerIndex(5));
	}

	private void shortening() {
		TextPaint paint = new TextPaint();
		paint.setTextSize(20);
		String text = "The quick brown fox jumps over the lazy dog";
		float half = paint.measureText(text) / 2;
		String end = TextUtils.ellipsize(text, paint, half, TextUtils.TruncateAt.END).toString(), start = TextUtils.ellipsize(text, paint, half, TextUtils.TruncateAt.START).toString(),
		       middle = TextUtils.ellipsize(text, paint, half, TextUtils.TruncateAt.MIDDLE).toString();
		boolean fits = paint.measureText(end) <= half && paint.measureText(start) <= half && paint.measureText(middle) <= half;
		check(fits && end.startsWith("The quick") && end.endsWith("\u2026") && start.startsWith("\u2026") && start.endsWith("lazy dog") && middle.startsWith("The") && middle.endsWith("dog") && middle.contains("\u2026")
		      && TextUtils.ellipsize(text, paint, half * 3, TextUtils.TruncateAt.END) == text, "long text is shortened: " + end + " | " + start + " | " + middle);
	}

	private void states() {
		LinearLayout[] forms = new LinearLayout[2];
		for (int i = 0; i < 2; i++) {
			forms[i] = new LinearLayout(this);
			EditText field = new EditText(this);
			field.setId(101);
			CheckBox box = new CheckBox(this);
			box.setId(102);
			EditText unsaved = new EditText(this);
			unsaved.setId(103);
			unsaved.setSaveEnabled(false);
			forms[i].addView(field);
			forms[i].addView(box);
			forms[i].addView(unsaved);
		}
		((EditText)forms[0].getChildAt(0)).setText("typed");
		((CheckBox)forms[0].getChildAt(1)).setChecked(true);
		((EditText)forms[0].getChildAt(2)).setText("secret");
		SparseArray<Parcelable> saved = new SparseArray<>();
		forms[0].saveHierarchyState(saved);
		forms[1].restoreHierarchyState(saved);
		String text = ((EditText)forms[1].getChildAt(0)).getText().toString(), unsaved = ((EditText)forms[1].getChildAt(2)).getText().toString();
		check(text.equals("typed") && ((CheckBox)forms[1].getChildAt(1)).isChecked() && unsaved.isEmpty(), "a form keeps what was typed and ticked: " + text + unsaved);
		View button = new View(this);
		boolean before = button.hasOnClickListeners();
		button.setOnClickListener(v -> {});
		button.setContentDescription("Close");
		check(!before && button.hasOnClickListeners() && "Close".contentEquals(button.getContentDescription()) && !button.isShown(), "a view knows its name and whether it can be tapped");
		new Handler(Looper.getMainLooper()).postDelayed(() -> check(getWindow().getDecorView().isShown(), "the window's view is shown once it is there"), 1500);
	}

	private int width(TextView view, CharSequence text) {
		view.setText(text);
		view.measure(View.MeasureSpec.UNSPECIFIED, View.MeasureSpec.UNSPECIFIED);
		return view.getMeasuredWidth();
	}

	private void signs() {
		String text = "Songs & <b>Learning</b> 1 < 2";
		int plain = width(new TextView(this), text);
		TextView view = new TextView(this);
		int unstyled = width(view, new SpannableString(text)), after = width(view, text);
		check(plain > 0 && unstyled == plain && after == plain, "a text with & and < measures the same with and without spans: " + plain + " " + unstyled + " " + after);
	}

	private void copies() throws Exception {
		TextPaint big = new TextPaint(), copy = new TextPaint();
		big.setTextSize(40);
		big.setColor(Color.RED);
		copy.set(big);
		check(copy.getTextSize() == 40 && copy.getColor() == Color.RED, "a copied text style keeps size and colour");
		ColorStateListDrawable colors = new ColorStateListDrawable(new ColorStateList(new int[][] {{android.R.attr.state_pressed}, {}}, new int[] {Color.RED, Color.BLUE}));
		colors.setBounds(0, 0, 10, 10);
		Bitmap b = Bitmap.createBitmap(10, 10, Bitmap.Config.ARGB_8888);
		colors.draw(new Canvas(b));
		int calm = b.getPixel(5, 5);
		colors.setState(new int[] {android.R.attr.state_pressed});
		colors.draw(new Canvas(b));
		check(calm == Color.BLUE && b.getPixel(5, 5) == Color.RED, "a colour changes with the state");
		CharSequence label = getPackageManager().getActivityInfo(getComponentName(), 0).loadLabel(getPackageManager());
		check("System probe".contentEquals(label), "an activity without a name of its own has the app's: " + label);
		long[] seen = new long[2];
		TimeAnimator clock = new TimeAnimator();
		clock.setTimeListener((animation, total, delta) -> {
			seen[0]++;
			seen[1] = total;
		});
		clock.start();
		new Handler(Looper.getMainLooper()).postDelayed(() -> {
			boolean ran = clock.isRunning();
			clock.cancel();
			check(ran && !clock.isRunning() && seen[0] > 10 && seen[1] > 500, "a clock ticks with every frame: " + seen[0] + " times in " + seen[1] + " ms");
		}, 1500);
	}

	private void padding() throws Exception {
		TextView view = new TextView(this);
		view.setText("word");
		view.setPadding(30, 20, 10, 5);
		check(view.getTotalPaddingLeft() == 30 && view.getCompoundPaddingRight() == 10 && view.getExtendedPaddingTop() == 20, "a text knows its padding");
		Picture picture = new Picture();
		picture.beginRecording(10, 10).drawColor(Color.GREEN);
		picture.endRecording();
		Bitmap b = Bitmap.createBitmap(40, 40, Bitmap.Config.ARGB_8888);
		new Canvas(b).drawPicture(picture, new Rect(20, 20, 40, 40));
		check(b.getPixel(30, 30) == Color.GREEN && b.getPixel(10, 10) == 0, "a recorded picture is drawn where it should be");
	}

	private void fingerprint() {
		FingerprintManager manager = (FingerprintManager)getSystemService(FINGERPRINT_SERVICE);
		if (manager == null) {
			Log.i("PROBE", "     no fingerprint service");
			return;
		}
		manager.authenticate(null, null, 0, new FingerprintManager.AuthenticationCallback() {
			@Override
			public void onAuthenticationError(int code, CharSequence why) { check(code == 12, "a fingerprint prompt says there is no reader: " + why); }

			@Override
			public void onAuthenticationSucceeded(FingerprintManager.AuthenticationResult result) { check(false, "a fingerprint was accepted without a reader"); }
		}, null);
	}

	/** the page runs in WebKit's own sandbox inside ours, which needs parts of the system to be there */
	private void web() {
		WebView web = new WebView(this);
		web.getSettings().setJavaScriptEnabled(true);
		web.setWebViewClient(new WebViewClient() {
			@Override
			public void onPageFinished(WebView view, String url) {
				view.evaluateJavascript("document.getElementById('a').textContent + (2 + 3)", value -> check("\"page5\"".equals(value), "a web page is shown and runs: " + value));
			}
		});
		((android.view.ViewGroup)findViewById(android.R.id.content)).addView(web, 600, 300);
		web.loadDataWithBaseURL("https://example.org/", "<html><body><p id=a>page</p></body></html>", "text/html", "UTF-8", null);
	}

	private void music() {
		MediaSession session = new MediaSession(this, "probe", null);
		session.setCallback(new MediaSession.Callback() {
			@Override
			public void onPlay() {
				heard.add("play");
				session.setPlaybackState(new PlaybackState.Builder().setState(PlaybackState.STATE_PLAYING, 0, 1, 0).build());
			}

			@Override
			public void onSeekTo(long pos) {
				heard.add("seek " + pos);
			}
		}, main);
		session.setActive(true);
		session.setMetadata(new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, "Song").putString(MediaMetadata.METADATA_KEY_ARTIST, "Singer").putLong(MediaMetadata.METADATA_KEY_DURATION, 60000).build());
		MediaController controller = new MediaController(this, session.getSessionToken());
		controller.registerCallback(new MediaController.Callback() {
			@Override
			public void onPlaybackStateChanged(PlaybackState state) {
				heard.add("state " + state.getState());
			}

			@Override
			public void onSessionDestroyed() {
				heard.add("gone");
			}
		}, main);
		controller.getTransportControls().play();
		controller.getTransportControls().seekTo(1234);
		main.postDelayed(() -> {
			check(controller.getPlaybackState() != null && controller.getPlaybackState().getState() == PlaybackState.STATE_PLAYING, "the controller knows it plays");
			check("Song".contentEquals(controller.getMetadata().getDescription().getTitle()) && controller.getMetadata().getLong(MediaMetadata.METADATA_KEY_DURATION) == 60000, "and what it plays");
			session.release();
		}, 300);
	}

	/** stays, for the media keys: see mpris.sh */
	private void desktop() {
		MediaSession session = new MediaSession(this, "desktop");
		long all = PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS | PlaybackState.ACTION_SEEK_TO;
		session.setCallback(new MediaSession.Callback() {
			private void now(int state, long position, String what) {
				Log.i("PROBE", "key: " + what);
				session.setPlaybackState(new PlaybackState.Builder().setState(state, position, 1).setActions(all).build());
			}

			@Override
			public void onPlay() { now(PlaybackState.STATE_PLAYING, 10000, "play"); }

			@Override
			public void onPause() { now(PlaybackState.STATE_PAUSED, 10000, "pause"); }

			@Override
			public void onSkipToNext() { now(PlaybackState.STATE_PAUSED, 0, "next"); }

			@Override
			public void onSkipToPrevious() { now(PlaybackState.STATE_PAUSED, 20000, "previous"); }

			@Override
			public void onSeekTo(long position) { now(PlaybackState.STATE_PAUSED, position, "seek " + position); }
		});
		session.setMetadata(new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, "Song").putString(MediaMetadata.METADATA_KEY_ARTIST, "Singer").putLong(MediaMetadata.METADATA_KEY_DURATION, 60000).build());
		session.setPlaybackState(new PlaybackState.Builder().setState(PlaybackState.STATE_PAUSED, 20000, 1).setActions(all).build());
		NotificationManager notifications = getSystemService(NotificationManager.class);
		notifications.createNotificationChannel(new NotificationChannel("music", "Music", NotificationManager.IMPORTANCE_LOW));
		notifications.notify(1, new Notification.Builder(this, "music").setSmallIcon(android.R.drawable.ic_media_play).setContentTitle("Song")
		    .setStyle(new Notification.MediaStyle().setMediaSession(session.getSessionToken())).build());
	}

	private void pictures() throws Exception {
		Bitmap red = Bitmap.createBitmap(64, 32, Bitmap.Config.ARGB_8888);
		red.eraseColor(Color.RED);
		ByteArrayOutputStream png = new ByteArrayOutputStream();
		red.compress(Bitmap.CompressFormat.PNG, 100, png);
		File file = new File(getCacheDir(), "red.png");
		try (FileOutputStream out = new FileOutputStream(file)) {
			out.write(png.toByteArray());
		}
		String[] told = {""};
		Bitmap half = ImageDecoder.decodeBitmap(ImageDecoder.createSource(file), (decoder, info, source) -> {
			told[0] = info.getSize() + " " + info.getMimeType();
			decoder.setTargetSize(32, 16);
		});
		check(told[0].equals("64x32 image/png"), "a picture's size and type before it is decoded: " + told[0]);
		check(half.getWidth() == 32 && half.getHeight() == 16 && half.getPixel(16, 8) == Color.RED, "decoded at half the size, still red");
		try {
			ImageDecoder.decodeBitmap(ImageDecoder.createSource(ByteBuffer.wrap("not a picture".getBytes())));
			check(false, "what is no picture is refused");
		} catch (java.io.IOException e) {
			check(true, "what is no picture is refused");
		}
	}

	private void drawing() {
		Bitmap b = Bitmap.createBitmap(40, 40, Bitmap.Config.ARGB_8888);
		Canvas canvas = new Canvas(b);
		Path hole = new Path();
		hole.addCircle(20, 20, 10, Path.Direction.CW);
		canvas.save();
		canvas.clipOutPath(hole);
		canvas.drawColor(Color.BLUE);
		canvas.restore();
		check(b.getPixel(20, 20) == 0 && b.getPixel(2, 2) == Color.BLUE, "drawing around a circle leaves the circle empty");
		Bitmap edge = Bitmap.createBitmap(80, 20, Bitmap.Config.ARGB_8888);
		edge.eraseColor(Color.WHITE);
		for (int y = 0; y < 20; y++)
			for (int x = 0; x < 40; x++)
				edge.setPixel(x, y, Color.BLACK);
		RenderScript rs = RenderScript.create(this);
		Allocation in = Allocation.createFromBitmap(rs, edge), out = Allocation.createTyped(rs, in.getType());
		ScriptIntrinsicBlur blur = ScriptIntrinsicBlur.create(rs, Element.U8_4(rs));
		blur.setRadius(10);
		blur.setInput(in);
		blur.forEach(out);
		out.copyTo(edge);
		int left = Color.red(edge.getPixel(2, 10)), near = Color.red(edge.getPixel(36, 10)), mid = Color.red(edge.getPixel(40, 10)), right = Color.red(edge.getPixel(77, 10));
		// a Gaussian of sigma 4.6 has 22% of the light 3.5 pixels before the edge
		check(left == 0 && Math.abs(near - 57) < 10 && Math.abs(mid - 139) < 10 && right == 255 && Color.alpha(edge.getPixel(40, 10)) == 255, "a blurred edge: " + left + " " + near + " " + mid + " " + right);
		LayerDrawable layers = new LayerDrawable(new Drawable[] {new ColorDrawable(Color.RED), new ColorDrawable(Color.GREEN)});
		Drawable blue = new ColorDrawable(Color.BLUE);
		layers.setDrawable(1, blue);
		check(layers.getDrawable(1) == blue, "a layer replaced");
	}

	private void speech() {
		began = android.os.SystemClock.elapsedRealtime();
		tts = new TextToSpeech(this, status -> {
			speech = status;
			if (status != TextToSpeech.SUCCESS)
				return;
			tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
				@Override
				public void onStart(String id) {
					spoken.add("start " + id);
				}

				@Override
				public void onDone(String id) {
					spoken.add("done " + id);
				}

				@Override
				public void onError(String id) {
					spoken.add("error " + id);
				}
			});
			Log.i("PROBE", "     speech ready after " + (android.os.SystemClock.elapsedRealtime() - began) + " ms");
			check(tts.setLanguage(Locale.ENGLISH) >= 0, "speech in English");
			check(tts.speak("one", TextToSpeech.QUEUE_FLUSH, null, "a") == TextToSpeech.SUCCESS, "speech accepted");
			tts.speak("two", TextToSpeech.QUEUE_ADD, null, "b");
		});
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		View view = new View(this), other = new View(this);
		setContentView(view);
		if (getIntent().hasExtra("keys")) {
			desktop();
			return;
		}
		check(view.getUniqueDrawingId() == view.getUniqueDrawingId() && view.getUniqueDrawingId() != other.getUniqueDrawingId(), "every view has its own number");
		part("touch", this::touch);
		part("links", this::links);
		part("edge", this::edge);
		part("fingerprint", this::fingerprint);
		part("intents", this::intents);
		part("padding", this::padding);
		part("touch limits", this::touchLimits);
		part("shortening", this::shortening);
		part("states", this::states);
		part("copies", this::copies);
		part("signs", this::signs);
		part("sorting", this::sorting);
		part("ringtones", this::ringtones);
		part("web", this::web);
		part("music", this::music);
		part("pictures", this::pictures);
		part("drawing", this::drawing);
		part("speech", this::speech);
		part("closed ones", this::closedOnesGo);
		part("prepared", this::prepared);
		part("extras", this::extras);
		part("accounts", () -> AccountManager.get(this).addOnAccountsUpdatedListener(accounts -> heard.add("accounts"), main, true));
		part("heat", () -> getSystemService(PowerManager.class).addThermalStatusListener(status -> heard.add("heat " + status)));
		part("network", () -> {
			ConnectivityManager net = getSystemService(ConnectivityManager.class);
			LinkProperties link = net.getLinkProperties(net.getActiveNetwork());
			Log.i("PROBE", "     name servers: " + (link == null ? "no network" : link.getDnsServers().size()));
		});
		main.postDelayed(() -> {
			for (String want : new String[] {"play", "seek 1234", "state 3", "gone", "accounts", "heat 0"})
				check(heard.contains(want), "told: " + want);
			if (speech == TextToSpeech.SUCCESS)
				check(spoken.equals(java.util.Arrays.asList("start a", "done a", "start b", "done b")) && !tts.isSpeaking(), "speech told in order: " + spoken);
			else
				Log.i("PROBE", "     no speech service here: " + speech);
			tts.shutdown();
			Log.i("PROBE", "DONE");
		}, 14000);
	}
}
