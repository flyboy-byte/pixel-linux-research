package probe.clipboard;

import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.os.*;
import android.util.Log;
import android.widget.EditText;

/** Copies text, reads it back, then waits for what another program copies. run.sh is that program */
public class MainActivity extends Activity {
	private ClipboardManager clipboard;
	private int changes;
	private final Handler main = new Handler(Looper.getMainLooper());

	private static void check(boolean ok, String what) {
		Log.i("PROBE", (ok ? "ok   " : "bad  ") + what);
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		EditText field = new EditText(this);
		setContentView(field);
		field.requestFocus();
		clipboard = (ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
		main.postDelayed(new Runnable() { public void run() { own(); } }, 2000);
	}

	private void own() {
		clipboard.addPrimaryClipChangedListener(new ClipboardManager.OnPrimaryClipChangedListener() {
			public void onPrimaryClipChanged() {
				changes++;
				ClipData now = clipboard.getPrimaryClip();
				Log.i("PROBE", "changed: " + (now == null ? "empty" : now.getItemAt(0).getText() + " " + now.getDescription().getMimeType(0)));
			}
		});
		clipboard.setPrimaryClip(ClipData.newHtmlText("a label", "grün €🙂", "<b>grün</b>"));
		check(clipboard.hasPrimaryClip() && "grün €🙂".contentEquals(clipboard.getPrimaryClip().getItemAt(0).getText()), "read back at once");
		main.postDelayed(new Runnable() { public void run() {
			ClipData clip = clipboard.getPrimaryClip();
			check(changes == 1, "one change heard: " + changes);
			check(clip != null && "a label".contentEquals(clip.getDescription().getLabel()) && "<b>grün</b>".equals(clip.getItemAt(0).getHtmlText()), "label and HTML kept");
			check(clipboard.getPrimaryClipDescription().hasMimeType("text/*"), "says it is text");
			ClipData link = ClipData.newRawUri(null, Uri.parse("https://example.org/"));
			clipboard.setPrimaryClip(link);
			check("https://example.org/".contentEquals(clipboard.getText()), "a link is text for others");
			clipboard.setPrimaryClip(ClipData.newHtmlText("a label", "grün €🙂", "<b>grün</b>"));
			Log.i("PROBE", "READY");
		} }, 1000);
	}
}
