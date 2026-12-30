package ref.config;

import android.app.AlertDialog;
import android.os.Bundle;

/**
 * Contrasts a plain AlertDialog (not in a DialogFragment) across rotation:
 * it is NOT automatically re-shown by the framework and must be dismissed in onDestroy
 * to avoid WindowLeaked.
 */
public class AlertDialogActivity extends BaseConfigActivity {
    private AlertDialog dialog;

    @Override protected String scenario() { return "config-alertdialog"; }
    @Override protected String prefix() { return "A"; }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) {
            dialog = new AlertDialog.Builder(this)
                    .setTitle("Plain AlertDialog")
                    .setMessage("only-on-first-create")
                    .setPositiveButton("OK", null)
                    .show();
            ev("AD:show showing=" + dialog.isShowing());
        } else {
            ev("AD:afterRecreate showing=false");
        }
    }

    @Override
    protected void onDestroy() {
        if (dialog != null) {
            boolean wasShowing = dialog.isShowing();
            if (wasShowing) {
                dialog.dismiss();
            }
            ev("AD:onDestroy wasShowing=" + wasShowing + " dismissed=" + wasShowing);
            dialog = null;
        }
        super.onDestroy();
    }
}
