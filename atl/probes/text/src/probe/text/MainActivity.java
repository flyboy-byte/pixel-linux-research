package probe.text;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.TextUtils;
import android.view.ViewGroup;
import android.widget.*;

/** What apps set on a TextView or Button from code, one line each; every line says what it should look like. */
public class MainActivity extends Activity {
	static final String LONG = "a text that is far too long for a single line and goes on and on until it has filled three lines or even more of them";
	LinearLayout list;

	TextView line(String text) {
		TextView v = new TextView(this);
		v.setTextColor(Color.BLACK);
		v.setBackgroundColor(list.getChildCount() % 2 == 0 ? 0xffe0f0ff : 0xfffff0d0);
		v.setText(text);
		list.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
		return v;
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		list = new LinearLayout(this);
		list.setOrientation(LinearLayout.VERTICAL);
		list.setBackgroundColor(Color.WHITE);
		line("plain");
		line("DEFAULT_BOLD").setTypeface(Typeface.DEFAULT_BOLD);
		line("bold italic").setTypeface(null, Typeface.BOLD_ITALIC);
		line("monospace iiWW").setTypeface(Typeface.MONOSPACE);
		line("serif").setTypeface(Typeface.SERIF);
		line("sans-serif-light").setTypeface(Typeface.create("sans-serif-light", Typeface.NORMAL));
		line("sans-serif-medium").setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
		TextView v = line("1 line, dots at end: " + LONG);
		v.setSingleLine(true);
		v.setEllipsize(TextUtils.TruncateAt.END);
		v = line("dots in middle: " + LONG);
		v.setSingleLine(true);
		v.setEllipsize(TextUtils.TruncateAt.MIDDLE);
		v = line("2 lines at most: " + LONG + LONG);
		v.setMaxLines(2);
		v.setEllipsize(TextUtils.TruncateAt.END);
		v = line("2 lines at most\nsecond\nthird, must not show");
		v.setMaxLines(2);
		v.setEllipsize(TextUtils.TruncateAt.END);
		line("single line\nwith a break").setSingleLine(true);
		line("3 lines high").setMinLines(3);
		line("line spacing x2, " + LONG).setLineSpacing(0, 2);
		line("l e t t e r s spaced").setLetterSpacing(.2f);
		line("200 px wide at least").setMinWidth(200);
		line("at most 200 px wide, so this wraps").setMaxWidth(200);
		v = line("underlined and struck out");
		v.setPaintFlags(v.getPaintFlags() | Paint.UNDERLINE_TEXT_FLAG | Paint.STRIKE_THRU_TEXT_FLAG);
		v = line("icon at the left, 20 px away");
		v.setCompoundDrawablesWithIntrinsicBounds(new android.graphics.drawable.ColorDrawable(Color.RED) {
			@Override
			public int getIntrinsicWidth() { return 16; }
			@Override
			public int getIntrinsicHeight() { return 16; }
		}, null, null, null);
		v.setCompoundDrawablePadding(20);
		Button b = new Button(this);
		b.setText("plain button in Android's style");
		list.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
		b = new Button(this);
		b.setText("green, size 22, bold, no border");
		b.setTextSize(22);
		b.setTypeface(Typeface.DEFAULT_BOLD);
		b.setTextColor(Color.WHITE);
		GradientDrawable g = new GradientDrawable();
		g.setColor(0xff1f8f4f);
		g.setCornerRadius(12);
		b.setBackground(g);
		list.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
		b = new Button(this);
		b.setText("plain, switched off");
		b.setEnabled(false);
		list.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
		b = new Button(this);
		b.setText("plain, tinted blue");
		b.setBackgroundTintList(ColorStateList.valueOf(0xff1040c0));
		list.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
		int[][] states = {{-android.R.attr.state_enabled}, {}};
		for (int i = 0; i < 2; i++) {
			b = new Button(this);
			b.setText(i == 0 ? "green: enabled color of a list" : "red: disabled color of a list");
			g = new GradientDrawable();
			g.setColor(new ColorStateList(states, new int[] {0xffc02020, 0xff1f8f4f}));
			g.setStroke(3, Color.BLACK);
			b.setBackground(g);
			b.setEnabled(i == 0);
			list.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
		}
		LinearLayout icons = new LinearLayout(this); // untouched, red shape, multiplied, set before and after
		for (int i = 0; i < 5; i++) {
			ImageView image = new ImageView(this);
			if (i == 3)
				image.setColorFilter(0xff1040c0);
			image.setImageResource(getResources().getIdentifier("icon", "drawable", getPackageName()));
			if (i == 1)
				image.setImageTintList(ColorStateList.valueOf(Color.RED));
			if (i == 2)
				image.setColorFilter(0xffff8080, PorterDuff.Mode.MULTIPLY);
			if (i == 4)
				image.getDrawable().setTint(0xff1f8f4f);
			icons.addView(image, new LinearLayout.LayoutParams(80, 80));
		}
		list.addView(icons);
		setContentView(list);
	}
}
