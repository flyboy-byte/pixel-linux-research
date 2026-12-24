package probe.widgets;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.view.Gravity;
import android.view.Menu;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;

/** Lists, spinners, sliders, progress bars, menus and toasts. The last line tells what the listeners heard. */
public class MainActivity extends Activity {
	private TextView heard;
	private int count;

	private void hear(String what) {
		heard.setText(++count + ": " + what);
		System.out.println("HEARD " + count + ": " + what);
	}

	private void button(LinearLayout to, String text, Runnable run) {
		Button b = new Button(this);
		b.setText(text);
		b.setOnClickListener(v -> run.run());
		to.addView(b, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
	}

	private void notice(String text) {
		new AlertDialog.Builder(this).setTitle("Notice").setMessage(text).setPositiveButton("Understood", (d, w) -> hear("understood"))
			.setNegativeButton("Not now", (d, w) -> hear("not now")).setNeutralButton("Details", (d, w) -> hear("details")).show();
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		LinearLayout all = new LinearLayout(this);
		all.setOrientation(LinearLayout.VERTICAL);
		all.setPadding(24, 24, 24, 24);
		heard = new TextView(this);
		heard.setText("nothing yet");
		all.addView(heard);

		String[] names = {"Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta"};
		Spinner spinner = new Spinner(this);
		ArrayAdapter<String> choices = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, names);
		choices.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
		spinner.setAdapter(choices);
		spinner.setSelection(1);
		spinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
			@Override public void onItemSelected(AdapterView<?> parent, View view, int position, long id) { hear("spinner " + names[position]); }
			@Override public void onNothingSelected(AdapterView<?> parent) {}
		});
		all.addView(spinner, new LinearLayout.LayoutParams(-1, -2));

		SeekBar seek = new SeekBar(this);
		seek.setMax(100);
		seek.setProgress(30);
		seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
			@Override public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) { hear("seek " + progress + (fromUser ? " by hand" : "")); }
			@Override public void onStartTrackingTouch(SeekBar bar) { System.out.println("HEARD seek start"); }
			@Override public void onStopTrackingTouch(SeekBar bar) { System.out.println("HEARD seek stop"); }
		});
		all.addView(seek, new LinearLayout.LayoutParams(-1, -2));

		ProgressBar bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
		bar.setMax(100);
		bar.setProgress(60);
		all.addView(bar, new LinearLayout.LayoutParams(-1, -2));
		all.addView(new ProgressBar(this), new LinearLayout.LayoutParams(-2, -2));
		RatingBar stars = new RatingBar(this);
		stars.setNumStars(5);
		stars.setRating(3);
		all.addView(stars, new LinearLayout.LayoutParams(-2, -2));

		LinearLayout row = new LinearLayout(this);
		button(row, "Toast", () -> Toast.makeText(this, "A toast", Toast.LENGTH_LONG).show());
		Button menu = new Button(this);
		menu.setText("Menu");
		menu.setOnClickListener(v -> {
			PopupMenu popup = new PopupMenu(this, menu);
			popup.getMenu().add(Menu.NONE, 1, 0, "Copy");
			popup.getMenu().add(Menu.NONE, 2, 1, "Paste");
			popup.getMenu().add(Menu.NONE, 3, 2, "Off").setEnabled(false);
			popup.setOnMenuItemClickListener(item -> { hear("menu " + item.getTitle()); return true; });
			popup.show();
		});
		row.addView(menu, new LinearLayout.LayoutParams(0, -2, 1));
		button(row, "One of", () -> new AlertDialog.Builder(this).setTitle("One of").setSingleChoiceItems(names, 2, (d, w) -> { hear("chose " + names[w]); d.dismiss(); }).show());
		button(row, "Some of", () -> new AlertDialog.Builder(this).setTitle("Some of")
			.setMultiChoiceItems(names, new boolean[] {true, false, true, false, false, false, false, false}, (d, w, on) -> hear(names[w] + " " + on)).setPositiveButton("Done", (d, w) -> hear("done")).show());
		all.addView(row);

		LinearLayout notices = new LinearLayout(this);
		String line = "A notice with more text than fits on one line, and three buttons that may not fit beside each other. ";
		button(notices, "Notice", () -> notice(line));
		button(notices, "Long", () -> notice(new String(new char[25]).replace("\0", line + "\n\n")));
		all.addView(notices);

		ListView list = new ListView(this);
		list.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, names));
		list.setOnItemClickListener((parent, view, position, id) -> hear("list " + names[position]));
		all.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));
		setContentView(all);
	}
}
