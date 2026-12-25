package probe.system;

import android.app.Activity;
import android.os.Bundle;

/** opens for its own addresses only */
public class OtherActivity extends Activity {
	static volatile String openedWith;

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		openedWith = String.valueOf(getIntent().getData());
		finish();
	}
}
