package probe.isolation;

import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;

/** Writes a private sentinel, then reports whether a named path is readable. */
public class MainActivity extends Activity {
    private static void log(String s) {
        Log.i("ATLISOLATE", s);
        System.out.println("ATLISOLATE " + s);
    }

    private static String read(File file) throws Exception {
        try (FileInputStream in = new FileInputStream(file)) {
            byte[] buf = new byte[256];
            int n = in.read(buf);
            if (n < 0) return "";
            return new String(buf, 0, n, StandardCharsets.UTF_8);
        }
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        String token = getIntent().getStringExtra("token");
        String sibling = getIntent().getStringExtra("sibling");
        if (token == null) token = "missing";
        File own = new File(getFilesDir(), "sentinel");
        String wrote;
        try (FileOutputStream out = new FileOutputStream(own)) {
            out.write(token.getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
            wrote = token.equals(read(own)) ? token : "mismatch";
        } catch (Exception e) {
            wrote = "failed";
            log("write-failed " + e);
        }
        String seen = "none";
        if (sibling != null) {
            try {
                seen = read(new File(sibling));
            } catch (Exception e) {
                seen = "unreadable";
            }
        }
        log("wrote=" + wrote + " sibling=" + seen + " files=" + getFilesDir());
        TextView view = new TextView(this);
        view.setText("wrote " + wrote + " sibling " + seen);
        setContentView(view);
        finish();
    }
}
