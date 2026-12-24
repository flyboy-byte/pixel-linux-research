package probe.fragments;

import android.app.Activity;
import android.app.Fragment;
import android.os.Bundle;
import android.util.Log;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Two-argument replace, then tagged replace, lookup identity and old-tag removal. */
public class MainActivity extends Activity {
    static final int CONTAINER = 17;
    static final StringBuilder TRACE = new StringBuilder();
    static boolean activityCreateReturned;
    TextView status;
    FrameLayout container;
    Pane first;
    Pane second;
    Pane held;
    Pane tagged;

    static void log(String s) {
        if (TRACE.length() > 0) TRACE.append('>');
        TRACE.append(s);
        Log.i("ATLFRAG", s);
        System.out.println("ATLFRAG " + s);
    }

    static int count(String token) {
        String trace = TRACE.toString();
        int n = 0;
        int start = 0;
        while (start <= trace.length()) {
            int end = trace.indexOf('>', start);
            if (end < 0) end = trace.length();
            String part = trace.substring(start, end);
            // create is a prefix of createView; match a whole callback token only.
            if (part.equals(token) || part.startsWith(token + " ")) n++;
            if (end == trace.length()) break;
            start = end + 1;
        }
        return n;
    }

    public static class Pane extends Fragment {
        final String name;
        public Pane() { this.name = "empty"; }
        public Pane(String name) { this.name = name; }

        @Override public void onAttach(Activity activity) {
            super.onAttach(activity);
            log(name + ".attach");
        }
        @Override public void onCreate(Bundle state) {
            super.onCreate(state);
            log(name + ".create");
        }
        @Override public View onCreateView(LayoutInflater inflater, ViewGroup container, Bundle state) {
            log(name + ".createView");
            TextView view = new TextView(getActivity());
            view.setText(name);
            return view;
        }
        @Override public void onViewCreated(View view, Bundle state) {
            super.onViewCreated(view, state);
            log(name + ".viewCreated");
        }
        @Override public void onActivityCreated(Bundle state) {
            super.onActivityCreated(state);
            log(name + ".activityCreated afterReturn=" + activityCreateReturned);
        }
        @Override public void onDestroyView() {
            super.onDestroyView();
            log(name + ".destroyView");
        }
        @Override public void onDestroy() {
            super.onDestroy();
            log(name + ".destroy");
        }
        @Override public void onDetach() {
            super.onDetach();
            log(name + ".detach");
        }
    }

    String visible() {
        if (container.getChildCount() != 1) return "children=" + container.getChildCount();
        View child = container.getChildAt(0);
        return child instanceof TextView ? ((TextView) child).getText().toString() : child.getClass().getName();
    }

    boolean once(String name) {
        return count(name + ".attach") == 1
            && count(name + ".create") == 1
            && count(name + ".createView") == 1
            && count(name + ".viewCreated") == 1
            && count(name + ".activityCreated") == 1;
    }

    boolean removedOnce(String name) {
        return count(name + ".destroyView") == 1
            && count(name + ".destroy") == 1
            && count(name + ".detach") == 1;
    }

    void fail(String reason) {
        log("RESULT fail " + reason);
        status.setText("RESULT fail " + reason);
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        log("activity.onCreate");
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        status = new TextView(this);
        container = new FrameLayout(this);
        container.setId(CONTAINER);
        box.addView(status);
        box.addView(container);
        setContentView(box);
        first = new Pane("first");
        getFragmentManager().beginTransaction().replace(CONTAINER, first).commit();
        boolean firstCreated = TRACE.toString().contains("first.activityCreated");
        log("activity.onCreate.returning firstCreated=" + firstCreated);
        activityCreateReturned = true;
        if (firstCreated) {
            fail("timing first.activityCreated before onCreate returned");
            return;
        }
        if (!"first".equals(visible())) {
            fail("visible=" + visible());
            return;
        }
        status.setText(TRACE.toString());
        status.postDelayed(this::replaceSecond, 400);
    }

    private void replaceSecond() {
        log("replace.second");
        second = new Pane("second");
        getFragmentManager().beginTransaction().replace(CONTAINER, second).commit();
        if (!"second".equals(visible()) || !removedOnce("first") || !once("second")) {
            fail("two-arg replace visible=" + visible());
            return;
        }
        status.setText(TRACE.toString());
        status.postDelayed(this::replaceHeld, 400);
    }

    private void replaceHeld() {
        log("replace.held");
        held = new Pane("held");
        // Missing on the timing-only JAR. A filled JAR can hide this as a no-op.
        getFragmentManager().beginTransaction().replace(CONTAINER, held, "held").commit();
        boolean heldSame = getFragmentManager().findFragmentByTag("held") == held;
        String heldTag = held.getTag();
        String shown = visible();
        log("held.lookup same=" + heldSame + " tag=" + heldTag + " visible=" + shown);
        if (!heldSame || !"held".equals(heldTag) || !"held".equals(shown) || !removedOnce("second") || !once("held")) {
            fail("held lookup");
            return;
        }
        status.postDelayed(this::replaceTagged, 400);
    }

    private void replaceTagged() {
        log("replace.tagged");
        tagged = new Pane("tagged");
        getFragmentManager().beginTransaction().replace(CONTAINER, tagged, "tagged").commit();
        boolean firstGone = getFragmentManager().findFragmentByTag("first") == null;
        boolean heldGone = getFragmentManager().findFragmentByTag("held") == null;
        boolean taggedSame = getFragmentManager().findFragmentByTag("tagged") == tagged;
        String taggedValue = tagged.getTag();
        String shown = visible();
        log("lookup firstGone=" + firstGone
            + " heldGone=" + heldGone
            + " taggedSame=" + taggedSame
            + " taggedTag=" + taggedValue
            + " visible=" + shown);
        boolean callbacks = once("first") && once("second") && once("held") && once("tagged")
            && removedOnce("first") && removedOnce("second") && removedOnce("held")
            && count("tagged.destroy") == 0
            && count("first.activityCreated afterReturn=true") == 1
            && count("second.activityCreated afterReturn=true") == 1
            && count("held.activityCreated afterReturn=true") == 1
            && count("tagged.activityCreated afterReturn=true") == 1;
        if (!"tagged".equals(shown)) fail("visible=" + shown);
        else if (!firstGone || !heldGone || !taggedSame || !"tagged".equals(taggedValue))
            fail("lookup");
        else if (!callbacks) fail("callbacks " + TRACE);
        else {
            log("RESULT pass visible=tagged taggedSame=true heldGone=true");
            status.setText("RESULT pass");
        }
    }
}
