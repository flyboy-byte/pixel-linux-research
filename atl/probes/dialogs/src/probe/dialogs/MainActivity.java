package probe.dialogs;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.View;
import android.widget.TextView;
import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;

/** Opens and closes dialogs and counts the ones that stay in memory. The last one stays open: the garbage collector must leave it alone. */
public class MainActivity extends Activity {
	private static final int COUNT = 20;
	private final Handler main = new Handler(Looper.getMainLooper());
	private final List<WeakReference<Object>> made = new ArrayList<>();
	private int closed;

	private AlertDialog open(boolean list) {
		TextView text = new TextView(this);
		text.setText("closing soon");
		AlertDialog[] self = {null}; // as apps do: the listeners know the dialog
		AlertDialog.Builder builder = new AlertDialog.Builder(this).setTitle("probe").setPositiveButton("ok", (d, which) -> self[0].dismiss());
		if (list)
			builder.setItems(new String[] {"one", "two"}, (d, which) -> self[0].dismiss());
		else
			builder.setView(text);
		self[0] = builder.create();
		self[0].setOnDismissListener(d -> { closed++; self[0].getWindow(); });
		self[0].show();
		return self[0];
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		setContentView(new View(this));
		for (int i = 0; i < COUNT; i++) {
			boolean list = i % 2 == 1;
			main.postDelayed(() -> {
				AlertDialog dialog = open(list);
				made.add(new WeakReference<>(dialog));
				main.postDelayed(dialog::dismiss, 150);
			}, 1000 + i * 250);
		}
		WeakReference<?>[] last = {null};
		main.postDelayed(() -> last[0] = new WeakReference<>(open(false)), 6600);
		for (int t = 7000; t <= 9000; t += 400)
			main.postDelayed(() -> { System.gc(); System.runFinalization(); }, t);
		main.postDelayed(() -> {
			int left = 0;
			for (WeakReference<Object> one : made)
				left += one.get() != null ? 1 : 0;
			AlertDialog open = (AlertDialog)last[0].get();
			Log.i("PROBE", closed + " of " + COUNT + " closed, " + left + " still in memory; the open one " + (open != null && open.isShowing() ? "is still there" : "IS GONE"));
		}, 9600);
	}
}
