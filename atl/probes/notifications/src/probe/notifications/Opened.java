package probe.notifications;

import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;

/** What a tapped notification opens */
public class Opened extends Activity {
	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		setContentView(new TextView(this));
		Log.i("PROBE", "ok   tapped, opened with " + getIntent().getIntExtra("number", 0));
	}
}
