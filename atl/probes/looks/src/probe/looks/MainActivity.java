package probe.looks;

import android.app.*;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.fonts.*;
import android.os.Bundle;
import android.view.*;
import android.widget.*;

/** Fonts of the app, foregrounds, icons in fields and alerts, key listeners. Lines with CHECK or HEARD go to the log. */
public class MainActivity extends Activity {
	private void check(String what, Object is, Object want) {
		System.out.println("CHECK " + (is.equals(want) ? "ok   " : "WRONG ") + what + ": " + is + (is.equals(want) ? "" : ", want " + want));
	}

	private int id(String type, String name) { return getResources().getIdentifier(name, type, getPackageName()); }

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		setContentView(id("layout", "main"));
		try {
			Typeface family = getResources().getFont(id("font", "family"));
			check("family is regular", family.isBold(), false);
			check("its bold", Typeface.create(family, Typeface.BOLD).isBold(), true);
			((TextView)findViewById(android.R.id.text1)).setTypeface(family);
			// the way androidx does it
			Font regular = new Font.Builder(getResources(), id("font", "regular")).setWeight(400).setSlant(0).build();
			Font heavy = new Font.Builder(getResources(), id("font", "heavy")).setWeight(700).setSlant(0).build();
			check("weight kept", heavy.getStyle().getWeight(), 700);
			FontFamily built = new FontFamily.Builder(regular).addFont(heavy).build();
			check("fonts", built.getSize(), 2);
			((TextView)findViewById(android.R.id.text2)).setTypeface(new Typeface.CustomFallbackBuilder(built).setStyle(new FontStyle(700, 0)).build());
		} catch (Exception e) {
			System.out.println("CHECK WRONG fonts: " + e);
		}
		View tinted = findViewById(android.R.id.custom);
		check("foreground", tinted.getForeground() instanceof ColorDrawable, true);
		findViewById(android.R.id.empty).setEnabled(false); // its foreground turns red
		EditText start = findViewById(android.R.id.input), end = findViewById(android.R.id.edit);
		check("start icon", start.getCompoundDrawables()[0] != null, true);
		check("room for it", start.getCompoundPaddingLeft() - start.getPaddingLeft(), Math.round(36 * getResources().getDisplayMetrics().density));
		start.setOnKeyListener((v, code, event) -> {
			System.out.println("HEARD start " + KeyEvent.keyCodeToString(code) + " " + (event.getAction() == KeyEvent.ACTION_DOWN ? "down" : "up"));
			return code == KeyEvent.KEYCODE_X; // never reaches the text
		});
		findViewById(android.R.id.content).setOnKeyListener((v, code, event) -> { System.out.println("HEARD CHECK WRONG parent got " + code); return true; });
		start.requestFocus();
		start.postDelayed(() -> check("x was taken", start.getText().toString(), "abc"), 9000);
		start.postDelayed(() -> {
			new AlertDialog.Builder(this).setIcon(id("drawable", "lens")).setTitle("With an icon").setMessage("Back is taken once.")
				.setOnKeyListener(new android.content.DialogInterface.OnKeyListener() {
					boolean once;
					@Override public boolean onKey(android.content.DialogInterface d, int code, KeyEvent event) {
						System.out.println("HEARD dialog key " + code + " " + event.getAction());
						boolean take = !once;
						once |= event.getAction() == KeyEvent.ACTION_UP;
						return take;
					}
				}).setOnDismissListener(d -> System.out.println("HEARD dialog closed")).setPositiveButton("OK", null).show();
		}, 11000);
		start.postDelayed(() -> {
			AlertDialog plain = new AlertDialog.Builder(this).setMessage("OK without a listener").setPositiveButton("OK", null)
				.setOnDismissListener(d -> System.out.println("CHECK ok   dismiss listener")).show();
			start.postDelayed(() -> plain.getButton(AlertDialog.BUTTON_POSITIVE).performClick(), 1000);
			start.postDelayed(() -> check("OK closes it", plain.isShowing(), false), 1500);
		}, 17000);
		start.postDelayed(() -> check("current focus", getCurrentFocus() == start, true), 8000);
		ProgressBar bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
		bar.setMin(50);
		check("minimum", bar.getProgress(), 50);
		addContentView(bar, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
		bar.setProgress(75); // half
		check("no hint", String.valueOf(new TextView(this).getHint()), "null");
		ImageView image = new ImageView(this);
		image.setImageResource(id("drawable", "lens"));
		image.setMaxWidth(10);
		image.measure(View.MeasureSpec.makeMeasureSpec(300, View.MeasureSpec.AT_MOST), 0);
		check("widest", image.getMeasuredWidth(), 10);
	}
}
