package probe.pickers;

import android.app.*;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import java.lang.reflect.Method;

/** Number wheel, date and time pickers and their dialogs. The first line tells what the listeners heard. */
public class MainActivity extends Activity {
	private TextView heard;
	private int count, failed;

	private void hear(String what) {
		heard.setText(++count + ": " + what);
		System.out.println("HEARD " + count + ": " + what);
	}

	private void check(String what, Object got, Object want) {
		boolean ok = String.valueOf(got).equals(String.valueOf(want));
		if (!ok) failed++;
		System.out.println("CHECK " + (ok ? "ok   " : "FAIL ") + what + ": " + got + (ok ? "" : ", expected " + want));
	}

	private static String date(DatePicker p) {
		return p.getYear() + "-" + (p.getMonth() + 1) + "-" + p.getDayOfMonth();
	}

	private void button(LinearLayout to, String text, Runnable run) {
		Button b = new Button(this);
		b.setText(text);
		b.setOnClickListener(v -> run.run());
		to.addView(b, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		LinearLayout all = new LinearLayout(this);
		all.setOrientation(LinearLayout.VERTICAL);
		heard = new TextView(this);
		heard.setText("nothing yet");
		all.addView(heard);

		NumberPicker n = new NumberPicker(this);
		n.setMinValue(1);
		n.setMaxValue(12);
		n.setValue(20);
		check("a value past the end of a wheel that wraps", n.getValue(), 1);
		n.setWrapSelectorWheel(false);
		n.setValue(20);
		check("a value past the end of one that doesn't", n.getValue(), 12);
		n.setValue(5);
		n.setOnValueChangedListener((p, was, is) -> hear("number " + was + " to " + is));

		NumberPicker names = new NumberPicker(this);
		names.setMinValue(0);
		names.setMaxValue(4);
		names.setDisplayedValues(new String[] {"Zero", "One", "Two", "Three", "Four"});
		names.setOnValueChangedListener((p, was, is) -> hear("name " + p.getDisplayedValues()[is]));
		LinearLayout row = new LinearLayout(this);
		row.setGravity(Gravity.CENTER);
		row.addView(n);
		row.addView(names);
		all.addView(row);

		DatePicker d = new DatePicker(new ContextThemeWrapper(this, android.R.style.Theme_Holo_Light));
		d.setCalendarViewShown(false);
		d.init(2028, 1, 29, (p, y, m, day) -> hear("date " + y + "-" + (m + 1) + "-" + day));
		check("29 February in a leap year", date(d), "2028-2-29");
		d.setMaxDate(new java.util.GregorianCalendar(2028, 1, 10).getTimeInMillis());
		check("a date after the last one allowed", date(d), "2028-2-10");
		d.setMaxDate(new java.util.GregorianCalendar(2099, 11, 31).getTimeInMillis());
		d.updateDate(2028, 1, 29);
		View dayWheel = d.findViewById(getResources().getSystem().getIdentifier("day", "id", "android"));
		check("the day wheel can be found by its Android id", dayWheel != null, true);
		all.addView(d);

		TimePicker t = new TimePicker(this);
		t.setIs24HourView(false);
		t.setHour(23);
		t.setMinute(58);
		check("time", t.getHour() + ":" + t.getMinute(), "23:58");
		t.setOnTimeChangedListener((p, h, m) -> hear("time " + h + ":" + m));
		all.addView(t);

		row = new LinearLayout(this);
		button(row, "Date", () -> new DatePickerDialog(this, (p, y, m, day) -> hear("set " + y + "-" + (m + 1) + "-" + day), 2026, 0, 31).show());
		button(row, "Time", () -> new TimePickerDialog(this, (p, h, m) -> hear("set " + h + ":" + m), 7, 5, true).show());
		all.addView(row);

		VelocityTracker v = VelocityTracker.obtain(); // 100 ms at rest, then 1 px a ms
		for (int i = 0; i <= 20; i++) {
			MotionEvent e = MotionEvent.obtain(0, i * 10, i == 0 ? MotionEvent.ACTION_DOWN : MotionEvent.ACTION_MOVE, 0, i < 10 ? 0 : (i - 10) * 10, 0);
			v.addMovement(e);
		}
		v.computeCurrentVelocity(1000);
		check("speed counts only the last tenth of a second", Math.round(v.getYVelocity() / 100), 10);
		System.out.println("CHECKS " + (failed == 0 ? "ALL OK" : failed + " FAILED"));
		setContentView(all);
	}
}
