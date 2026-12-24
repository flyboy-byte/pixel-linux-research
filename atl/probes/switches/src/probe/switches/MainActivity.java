package probe.switches;

import android.app.Activity;
import android.graphics.drawable.ShapeDrawable;
import android.graphics.drawable.shapes.OvalShape;
import android.os.Bundle;
import android.view.*;
import android.widget.*;

/**
 * Switches in a list that scrolls, each 540 wide and 100 high, and a menu that shows its icons. The test drags and taps;
 * every change of a switch is logged as SWITCH name state.
 */
public class MainActivity extends Activity {
	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		LinearLayout all = new LinearLayout(this);
		all.setOrientation(LinearLayout.VERTICAL);
		for (final String name : new String[] {"tapped", "dragged_on", "dragged_half_back", "dragged_off", "disabled"}) {
			Switch s = new Switch(this);
			s.setText(name);
			s.setPadding(20, 0, 20, 0);
			s.setChecked(name.equals("dragged_off"));
			s.setEnabled(!name.equals("disabled"));
			s.setOnCheckedChangeListener(new CompoundButton.OnCheckedChangeListener() {
				public void onCheckedChanged(CompoundButton b, boolean on) { System.out.println("SWITCH " + name + " " + (on ? "on" : "off")); }
			});
			all.addView(s, new LinearLayout.LayoutParams(-1, 100));
		}
		final Button menu = new Button(this);
		menu.setText("menu");
		menu.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
			PopupMenu m = new PopupMenu(MainActivity.this, menu);
			ShapeDrawable dot = new ShapeDrawable(new OvalShape());
			dot.getPaint().setColor(0xffcc3366);
			m.getMenu().add("With a dot").setIcon(dot);
			m.getMenu().add("Without");
			m.setForceShowIcon(true);
			m.show();
		} });
		all.addView(menu, new LinearLayout.LayoutParams(-1, 100));
		for (int i = 0; i < 10; i++) {
			TextView t = new TextView(this);
			t.setText("row " + i);
			all.addView(t, new LinearLayout.LayoutParams(-1, 100));
		}
		ScrollView scroll = new ScrollView(this);
		scroll.addView(all);
		setContentView(scroll);
	}
}
