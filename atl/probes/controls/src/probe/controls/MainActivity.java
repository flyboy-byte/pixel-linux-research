package probe.controls;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Dialog;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.*;

/** Check boxes, radio buttons, switches and dialogs. The last line tells what the listeners heard. */
public class MainActivity extends Activity {
	private TextView heard;
	private int count;

	private void hear(String what) {
		heard.setText(++count + ": " + what);
		System.out.println("HEARD " + count + ": " + what);
	}

	private <T extends CompoundButton> T add(LinearLayout to, T button, String text, boolean checked) {
		button.setText(text);
		button.setChecked(checked);
		button.setOnCheckedChangeListener((b, on) -> hear(b.getText() + " " + on));
		to.addView(button);
		return button;
	}

	private void dialogButton(LinearLayout to, String text, Runnable show) {
		Button b = new Button(this);
		b.setText(text);
		b.setOnClickListener(v -> show.run());
		to.addView(b, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		LinearLayout all = new LinearLayout(this);
		all.setOrientation(LinearLayout.VERTICAL);
		all.setPadding(24, 24, 24, 24);
		add(all, new CheckBox(this), "Check", false);
		add(all, new CheckBox(this), "Checked", true);
		add(all, new CheckBox(this), "Magenta", true).setButtonTintList(ColorStateList.valueOf(Color.MAGENTA));
		add(all, new CheckBox(this), "Disabled", true).setEnabled(false);
		CheckBox clicked = add(all, new CheckBox(this), "Clicked", false);
		clicked.setOnClickListener(v -> hear("click, checked " + clicked.isChecked()));

		RadioGroup group = new RadioGroup(this);
		for (String name : new String[] {"One", "Two", "Three"}) {
			RadioButton r = new RadioButton(this);
			r.setText(name);
			group.addView(r);
		}
		group.setOnCheckedChangeListener((g, id) -> hear("group " + ((RadioButton)g.findViewById(id)).getText()));
		all.addView(group);

		add(all, new Switch(this), "Switch", false);
		add(all, new Switch(this), "Switched", true);
		add(all, new Switch(this), "A long text that needs more than one line and must stay clear of the switch itself", true);
		add(all, new ToggleButton(this), "Toggle", true);

		LinearLayout row = new LinearLayout(this);
		dialogButton(row, "Alert", () -> new AlertDialog.Builder(this).setTitle("Title").setMessage("A message.")
			.setPositiveButton("Yes", (d, w) -> hear("yes")).setNegativeButton("No", (d, w) -> hear("no")).setOnCancelListener(d -> hear("cancelled")).show());
		dialogButton(row, "List", () -> {
			String[] items = new String[40];
			for (int i = 0; i < items.length; i++) items[i] = "Entry " + i;
			new AlertDialog.Builder(this).setTitle("Forty").setItems(items, (d, w) -> { hear("entry " + w); d.dismiss(); }).show();
		});
		dialogButton(row, "Fixed", () -> new AlertDialog.Builder(this).setMessage("Not cancelable").setCancelable(false).setPositiveButton("Close", (d, w) -> hear("closed")).show());
		dialogButton(row, "Top", () -> {
			Dialog d = new Dialog(this);
			d.requestWindowFeature(Window.FEATURE_NO_TITLE);
			EditText e = new EditText(this);
			e.setHint("Type here");
			d.setContentView(e);
			d.getWindow().setGravity(Gravity.TOP);
			d.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
			d.setOnCancelListener(x -> hear("top cancelled, typed " + e.getText()));
			d.show();
		});
		all.addView(row);
		heard = new TextView(this);
		heard.setText("nothing yet");
		all.addView(heard);
		ScrollView scroll = new ScrollView(this);
		scroll.addView(all);
		setContentView(scroll);
	}
}
