package probe.atl;

import android.app.Activity;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.util.Log;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Counter, text field, Save. Both values must survive closing the process. */
public class MainActivity extends Activity {
    private int count;
    private TextView countView, savedView;
    private EditText text;

    private static void log(String s) {
        Log.i("ATLPROBE", s);
        System.out.println("ATLPROBE " + s);
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        SharedPreferences p = getSharedPreferences("probe", MODE_PRIVATE);
        count = p.getInt("count", 0);
        String saved = p.getString("text", "");
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        countView = new TextView(this);
        savedView = new TextView(this);
        text = new EditText(this);
        text.setText(saved);
        Button add = new Button(this);
        add.setText("Add one");
        add.setOnClickListener(v -> { count++; show(); log("add count=" + count); });
        Button save = new Button(this);
        save.setText("Save");
        save.setOnClickListener(v -> {
            String s = text.getText().toString();
            boolean ok = p.edit().putInt("count", count).putString("text", s).commit();
            savedView.setText("Saved: " + s + " / " + count);
            log("save ok=" + ok + " text=" + s + " count=" + count);
        });
        savedView.setText("Loaded: " + saved + " / " + count);
        for (android.view.View v : new android.view.View[] {countView, text, add, save, savedView}) box.addView(v);
        show();
        setContentView(box);
        log("create loaded text=" + saved + " count=" + count);
        // Self-test: "-e auto=TEXT" fills the box and presses the real buttons. It skips keyboard and touch input
        String auto = getIntent().getStringExtra("auto");
        if (auto != null) text.postDelayed(() -> {
            text.setText(auto);
            add.performClick();
            add.performClick();
            save.performClick();
            finish();
        }, 2000);
    }

    private void show() { countView.setText("Count: " + count); }

    @Override protected void onResume() { super.onResume(); log("resume"); }
    @Override protected void onPause() { super.onPause(); log("pause"); }
    @Override protected void onStop() { super.onStop(); log("stop"); }
    @Override protected void onDestroy() { super.onDestroy(); log("destroy"); }
}
