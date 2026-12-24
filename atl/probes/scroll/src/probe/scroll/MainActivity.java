package probe.scroll;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.util.Log;
import android.view.View;
import android.widget.*;

/** Does an app hear of scrolling? Runs by itself; the first line is the verdict. Then scroll by hand: the second line follows. */
public class MainActivity extends Activity {
	private TextView verdict, live;
	private ScrollView down;
	private HorizontalScrollView across;
	private ListView list;
	private final Handler handler = new Handler();
	private final StringBuilder bad = new StringBuilder();
	private int calls, treeCalls, good, middle;

	private void check(String what, boolean ok) {
		Log.i("HEARD", (ok ? "ok " : "WRONG ") + what);
		if (ok) good++; else bad.append(' ').append(what).append(';');
	}

	private void later(int ms, Runnable r) { handler.postDelayed(r, ms); }

	private LinearLayout rows(boolean horizontal, int n) {
		LinearLayout l = new LinearLayout(this);
		l.setOrientation(horizontal ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
		for (int i = 0; i < n; i++) {
			TextView t = new TextView(this);
			t.setText((horizontal ? "column " : "row ") + i);
			t.setPadding(16, 12, 16, 12);
			l.addView(t);
		}
		return l;
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		LinearLayout page = new LinearLayout(this);
		page.setOrientation(LinearLayout.VERTICAL);
		verdict = new TextView(this);
		live = new TextView(this);
		down = new ScrollView(this);
		down.addView(rows(false, 40));
		across = new HorizontalScrollView(this);
		across.addView(rows(true, 30));
		list = new ListView(this);
		String[] items = new String[50];
		for (int i = 0; i < 50; i++) items[i] = "item " + i;
		list.setAdapter(new ArrayAdapter<String>(this, android.R.layout.simple_list_item_multiple_choice, items));
		list.setChoiceMode(ListView.CHOICE_MODE_MULTIPLE);
		list.setItemChecked(21, true);
		page.addView(verdict);
		page.addView(live);
		page.addView(across);
		page.addView(down, new LinearLayout.LayoutParams(-1, 0, 1));
		page.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));
		setContentView(page);
		verdict.setText("testing");
		live.setText("y -");

		down.setOnScrollChangeListener((v, x, y, ox, oy) -> { calls++; live.setText("y " + y + " from " + oy); });
		down.getViewTreeObserver().addOnScrollChangedListener(() -> treeCalls++);

		later(1500, () -> {
			check("starts at the top", down.getScrollY() == 0 && !down.canScrollVertically(-1) && down.canScrollVertically(1));
			down.scrollTo(0, 100);
			check("scrollTo counts at once", down.getScrollY() == 100);
		});
		later(2000, () -> {
			check("listener called", calls >= 1);
			check("view tree told", treeCalls >= 1);
			check("position kept", down.getScrollY() == 100);
			check("can go both ways", down.canScrollVertically(-1) && down.canScrollVertically(1));
			calls = 0;
			down.fullScroll(View.FOCUS_DOWN);
		});
		later(2120, () -> middle = down.getScrollY());
		later(3000, () -> {
			int end = down.getChildAt(0).getHeight() - down.getHeight();
			check("reaches the end", Math.abs(down.getScrollY() - end) <= 1);
			check("in small steps", calls >= 3 && middle > 100 && middle < end);
			check("no further down", !down.canScrollVertically(1));
			across.scrollTo(80, 0);
			list.setSelection(20);
			down.smoothScrollBy(0, -50);
		});
		later(3800, () -> {
			int end = down.getChildAt(0).getHeight() - down.getHeight();
			check("scrolls back by 50", Math.abs(down.getScrollY() - (end - 50)) <= 1);
			check("sideways", across.getScrollX() == 80 && across.canScrollHorizontally(-1));
			check("list can go up", list.canScrollVertically(-1) && list.canScrollVertically(1));
			View row = list.getChildAt(21 - list.getFirstVisiblePosition()), other = list.getChildAt(22 - list.getFirstVisiblePosition());
			check("ticked row", row instanceof Checkable && ((Checkable)row).isChecked() && !((Checkable)other).isChecked());
			check("a text can't scroll", !verdict.canScrollVertically(1) && !verdict.canScrollVertically(-1));
			verdict.setText(bad.length() == 0 ? "SCROLL PASS " + good : "SCROLL FAIL:" + bad);
			Log.i("HEARD", verdict.getText().toString());
		});
	}
}
