package ref.config;

import android.app.Fragment;
import android.content.Context;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

/**
 * Tests both a normal Fragment (recreated across rotation) and a retained Fragment
 * (setRetainInstance(true): skips onDestroy/onCreate across rotation).
 */
public class FragmentsActivity extends BaseConfigActivity {
    static final String SCENARIO = "config-fragments";

    @Override protected String scenario() { return SCENARIO; }
    @Override protected String prefix() { return "A"; }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) {
            getFragmentManager().beginTransaction()
                    .add(R.id.frag_container, new NormalFragment(), "norm")
                    .add(new RetainedFragment(), "ret")
                    .commit();
            ev("fragmentsAdded");
        } else {
            boolean normFound = getFragmentManager().findFragmentByTag("norm") != null;
            boolean retFound = getFragmentManager().findFragmentByTag("ret") != null;
            ev("fragmentsAfterRecreate normFound=" + normFound + " retFound=" + retFound);
        }
    }

    public static class NormalFragment extends Fragment {
        private static int nextInst = 1;
        private int inst;
        private String tagVal = "";

        private void fev(String msg) {
            ConfigLog.ev(SCENARIO, "F:" + msg);
        }

        public NormalFragment() {
            inst = nextInst++;
        }

        @Override
        public void onAttach(Context context) {
            super.onAttach(context);
            fev("onAttach inst=" + inst);
        }

        @Override
        public void onCreate(Bundle savedInstanceState) {
            super.onCreate(savedInstanceState);
            if (savedInstanceState == null) {
                tagVal = "f-state-1";
                fev("onCreate inst=" + inst + " saved=false");
            } else {
                tagVal = savedInstanceState.getString("tagVal", "null");
                fev("onCreate inst=" + inst + " saved=true prevInst="
                        + savedInstanceState.getInt("prevInst", -1) + " tagVal=" + tagVal);
            }
        }

        @Override
        public View onCreateView(LayoutInflater inflater, ViewGroup container, Bundle savedInstanceState) {
            fev("onCreateView inst=" + inst + " saved=" + (savedInstanceState != null));
            TextView tv = new TextView(getActivity());
            tv.setText("NormalFragment inst=" + inst);
            return tv;
        }

        @Override
        public void onStart() {
            super.onStart();
            fev("onStart inst=" + inst);
        }

        @Override
        public void onResume() {
            super.onResume();
            fev("onResume inst=" + inst);
        }

        @Override
        public void onPause() {
            super.onPause();
            fev("onPause inst=" + inst);
        }

        @Override
        public void onSaveInstanceState(Bundle outState) {
            super.onSaveInstanceState(outState);
            outState.putInt("prevInst", inst);
            outState.putString("tagVal", tagVal);
            fev("onSaveInstanceState inst=" + inst);
        }

        @Override
        public void onStop() {
            super.onStop();
            fev("onStop inst=" + inst);
        }

        @Override
        public void onDestroyView() {
            super.onDestroyView();
            fev("onDestroyView inst=" + inst);
        }

        @Override
        public void onDestroy() {
            super.onDestroy();
            fev("onDestroy inst=" + inst);
        }

        @Override
        public void onDetach() {
            super.onDetach();
            fev("onDetach inst=" + inst);
        }
    }

    public static class RetainedFragment extends Fragment {
        private static int nextInst = 1;
        private int inst;
        private int memCounter;

        private void rev(String msg) {
            ConfigLog.ev(SCENARIO, "RF:" + msg);
        }

        public RetainedFragment() {
            inst = nextInst++;
        }

        @Override
        public void onAttach(Context context) {
            super.onAttach(context);
            rev("onAttach inst=" + inst + " mem=" + memCounter);
        }

        @Override
        public void onCreate(Bundle savedInstanceState) {
            super.onCreate(savedInstanceState);
            setRetainInstance(true);
            memCounter = 42;
            rev("onCreate inst=" + inst + " saved=" + (savedInstanceState != null) + " mem=" + memCounter);
        }

        @Override
        public void onStart() {
            super.onStart();
            rev("onStart inst=" + inst + " mem=" + memCounter);
        }

        @Override
        public void onResume() {
            super.onResume();
            rev("onResume inst=" + inst + " mem=" + memCounter);
        }

        @Override
        public void onPause() {
            super.onPause();
            rev("onPause inst=" + inst);
        }

        @Override
        public void onSaveInstanceState(Bundle outState) {
            super.onSaveInstanceState(outState);
            rev("onSaveInstanceState inst=" + inst);
        }

        @Override
        public void onStop() {
            super.onStop();
            rev("onStop inst=" + inst);
        }

        @Override
        public void onDestroy() {
            super.onDestroy();
            rev("onDestroy inst=" + inst);
        }

        @Override
        public void onDetach() {
            super.onDetach();
            rev("onDetach inst=" + inst);
        }
    }
}
