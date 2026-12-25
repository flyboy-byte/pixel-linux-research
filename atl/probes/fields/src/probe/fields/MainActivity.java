package probe.fields;

import android.app.Activity;
import android.os.Bundle;
import android.text.Editable;
import android.text.InputFilter;
import android.text.InputType;
import android.text.TextWatcher;
import android.text.method.PasswordTransformationMethod;
import android.view.Gravity;
import android.widget.*;

/** Text fields. Every line starting with HEARD or CHECK goes to the log. */
public class MainActivity extends Activity {
	private LinearLayout all;

	private EditText add(String hint, int type) {
		EditText e = new EditText(this);
		e.setHint(hint);
		if (type != 0)
			e.setInputType(type);
		e.addTextChangedListener(new TextWatcher() {
			String old;
			@Override public void beforeTextChanged(CharSequence s, int start, int count, int after) { old = s.toString(); }
			@Override public void onTextChanged(CharSequence s, int start, int before, int count) {
				System.out.println("HEARD " + hint + ": '" + old + "' -> '" + s + "' at " + start + " -" + before + " +" + count);
			}
			@Override public void afterTextChanged(Editable s) {}
		});
		e.setOnFocusChangeListener((v, on) -> System.out.println("HEARD " + hint + " focus " + on));
		e.setOnEditorActionListener((v, action, key) -> { System.out.println("HEARD " + hint + " action " + action); return true; });
		all.addView(e, new LinearLayout.LayoutParams(-1, -2));
		return e;
	}

	private void check(String what, Object is, Object want) {
		System.out.println("CHECK " + (is.equals(want) ? "ok   " : "WRONG ") + what + ": " + is + (is.equals(want) ? "" : ", want " + want));
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		all = new LinearLayout(this);
		all.setOrientation(LinearLayout.VERTICAL);
		all.setPadding(24, 24, 24, 24);
		int text = InputType.TYPE_CLASS_TEXT;
		EditText one = add("One line", text);
		EditText many = add("Many lines", text | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
		EditText secret = add("Password", text | InputType.TYPE_TEXT_VARIATION_PASSWORD);
		EditText shown = add("Password, shown", text | InputType.TYPE_TEXT_VARIATION_PASSWORD);
		EditText big = add("Big and centred", text);
		big.setTextSize(28);
		big.setGravity(Gravity.CENTER);
		EditText five = add("Five at most", text);
		five.setFilters(new InputFilter[] {new InputFilter.LengthFilter(5)});
		EditText box = add("A tall box", 0);
		box.setMinLines(4);
		box.setGravity(Gravity.TOP);

		five.setText("1234567");
		check("filter", five.getText().toString(), "12345");
		one.setText("hello");
		Editable live = one.getText();
		Editable same = live.append(" world");
		check("append", live.toString(), "hello world");
		check("append returns the text", same == live, true);
		live.insert(0, "\uD83D\uDE00 ");
		check("live text", one.getText().toString(), "\uD83D\uDE00 hello world");
		one.setSelection(3, 8);
		check("selection", one.getText().subSequence(one.getSelectionStart(), one.getSelectionEnd()).toString(), "hello");
		one.getText().replace(one.getSelectionStart(), one.getSelectionEnd(), "bye");
		check("replaced", one.getText().toString(), "\uD83D\uDE00 bye world");
		check("cursor", one.getSelectionEnd(), 6);
		one.getText().clear();
		check("cleared", one.length(), 0);
		one.setKeyListener(android.text.method.DigitsKeyListener.getInstance("0123456789,"));
		one.setText("a1,b2");
		check("only digits", one.getText().toString(), "1,2");
		one.setKeyListener(null);
		one.setText("");
		many.setText("first\nsecond\nthird");
		many.append("\nfourth");
		check("appended", many.getText().toString().split("\n").length, 4);
		secret.setText("secret");
		shown.setText("secret");
		shown.setTransformationMethod(null);
		check("hidden", secret.getTransformationMethod() instanceof PasswordTransformationMethod, true);
		check("no error yet", String.valueOf(secret.getError()), "null");
		secret.setError("Wrong password");
		check("error", String.valueOf(secret.getError()), "Wrong password");
		five.setError("Too long");
		five.setError(null); // no mark may stay
		Button button = new Button(this);
		button.setText("Focus me");
		button.setFocusable(true);
		button.setFocusableInTouchMode(true);
		button.setOnFocusChangeListener((v, on) -> System.out.println("HEARD button focus " + on));
		all.addView(button);
		button.postDelayed(() -> button.requestFocus(), 3000);
		button.postDelayed(() -> secret.requestFocus(), 5000);
		ScrollView scroll = new ScrollView(this);
		scroll.addView(all);
		setContentView(scroll);
		one.requestFocus();
	}
}
