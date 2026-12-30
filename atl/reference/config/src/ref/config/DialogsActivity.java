package ref.config;

import android.app.AlertDialog;
import android.app.Dialog;
import android.app.DialogFragment;
import android.content.Context;
import android.os.Bundle;

/** Tests DialogFragment retention/recreation across rotation and clean dismissal on finish. */
public class DialogsActivity extends BaseConfigActivity {
    static final String SCENARIO = "config-dialogs";

    @Override protected String scenario() { return SCENARIO; }
    @Override protected String prefix() { return "A"; }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) {
            new ProbeDialogFragment().show(getFragmentManager(), "dlg");
            ev("dialogShown");
        } else {
            ProbeDialogFragment f = (ProbeDialogFragment) getFragmentManager().findFragmentByTag("dlg");
            ev("dialogAfterRecreate found=" + (f != null));
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        ProbeDialogFragment f = (ProbeDialogFragment) getFragmentManager().findFragmentByTag("dlg");
        boolean showing = f != null && f.getDialog() != null && f.getDialog().isShowing();
        ev("dialogState showing=" + showing);
    }

    public static class ProbeDialogFragment extends DialogFragment {
        private static int nextInst = 1;
        private int inst;
        private String msg = "";

        private void dev(String s) {
            ConfigLog.ev(SCENARIO, "DF:" + s);
        }

        public ProbeDialogFragment() {
            inst = nextInst++;
        }

        @Override
        public void onAttach(Context context) {
            super.onAttach(context);
            dev("onAttach inst=" + inst);
        }

        @Override
        public void onCreate(Bundle savedInstanceState) {
            super.onCreate(savedInstanceState);
            if (savedInstanceState == null) {
                msg = "dlg-state-1";
                dev("onCreate inst=" + inst + " saved=false");
            } else {
                msg = savedInstanceState.getString("msg", "null");
                dev("onCreate inst=" + inst + " saved=true prevInst="
                        + savedInstanceState.getInt("prevInst", -1) + " msg=" + msg);
            }
        }

        @Override
        public Dialog onCreateDialog(Bundle savedInstanceState) {
            dev("onCreateDialog inst=" + inst + " saved=" + (savedInstanceState != null));
            return new AlertDialog.Builder(getActivity())
                    .setTitle("Config Dialog")
                    .setMessage(msg)
                    .setPositiveButton("OK", null)
                    .create();
        }

        @Override
        public void onStart() {
            super.onStart();
            dev("onStart inst=" + inst + " showing=" + (getDialog() != null && getDialog().isShowing()));
        }

        @Override
        public void onResume() {
            super.onResume();
            dev("onResume inst=" + inst);
        }

        @Override
        public void onPause() {
            super.onPause();
            dev("onPause inst=" + inst);
        }

        @Override
        public void onSaveInstanceState(Bundle outState) {
            super.onSaveInstanceState(outState);
            outState.putInt("prevInst", inst);
            outState.putString("msg", msg);
            dev("onSaveInstanceState inst=" + inst);
        }

        @Override
        public void onStop() {
            super.onStop();
            dev("onStop inst=" + inst);
        }

        @Override
        public void onDestroyView() {
            super.onDestroyView();
            dev("onDestroyView inst=" + inst);
        }

        @Override
        public void onDestroy() {
            super.onDestroy();
            dev("onDestroy inst=" + inst);
        }

        @Override
        public void onDetach() {
            super.onDetach();
            dev("onDetach inst=" + inst);
        }
    }
}
