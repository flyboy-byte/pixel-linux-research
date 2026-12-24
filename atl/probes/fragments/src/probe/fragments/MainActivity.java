package probe.fragments;

import android.app.*;
import android.content.Intent;
import android.graphics.Color;
import android.os.*;
import android.view.*;
import android.widget.*;

/** Fragments of the platform: from a layout, added, replaced and brought back, hidden, inside each other, as a dialog, and results. */
public class MainActivity extends Activity {
	static StringBuilder log = new StringBuilder();
	static void check(String what, Object is, Object want) {
		System.out.println("CHECK " + (String.valueOf(is).equals(String.valueOf(want)) ? "ok    " + what + ": " + is : "WRONG " + what + ": " + is + ", want " + want));
	}
	static String heard() {
		String s = log.toString().trim();
		log.setLength(0);
		return s;
	}

	public static class Part extends Fragment {
		String name() { return getArguments() != null ? getArguments().getString("name") : getTag(); }
		void say(String s) { log.append(name()).append(s).append(' '); }
		@Override public void onAttach(Activity a) { super.onAttach(a); say("+attach"); }
		@Override public void onCreate(Bundle b) { super.onCreate(b); say("+create"); }
		@Override public View onCreateView(LayoutInflater i, ViewGroup c, Bundle b) {
			say("+view");
			FrameLayout f = new FrameLayout(getActivity());
			TextView t = new TextView(getActivity());
			t.setText("fragment " + name());
			f.addView(t);
			f.setId(77);
			f.setBackgroundColor(name().equals("one") ? 0xffffdddd : 0xffddffdd);
			return f;
		}
		@Override public void onStart() { super.onStart(); say("+start"); }
		@Override public void onResume() { super.onResume(); say("+resume"); }
		@Override public void onPause() { super.onPause(); say("-pause"); }
		@Override public void onStop() { super.onStop(); say("-stop"); }
		@Override public void onDestroyView() { super.onDestroyView(); say("-view"); }
		@Override public void onDestroy() { super.onDestroy(); say("-destroy"); }
		@Override public void onDetach() { super.onDetach(); say("-detach"); }
		@Override public void onHiddenChanged(boolean h) { say(h ? "hidden" : "shown"); }
		@Override public void onActivityResult(int q, int r, Intent d) { check("result to the fragment", q + "," + r, "5,0"); }
		@Override public void onRequestPermissionsResult(int q, String[] p, int[] r) { check("permission answer", q + "," + p.length + "," + r[0], "6,1,0"); }
	}
	static Part part(String name) {
		Part p = new Part();
		Bundle b = new Bundle();
		b.putString("name", name);
		p.setArguments(b);
		return p;
	}
	public static class Ask extends DialogFragment {
		@Override public Dialog onCreateDialog(Bundle b) { return new AlertDialog.Builder(getActivity()).setTitle("A dialog fragment").setMessage("made by onCreateDialog").setPositiveButton("OK", null).create(); }
	}
	public static class Own extends DialogFragment {
		@Override public View onCreateView(LayoutInflater i, ViewGroup c, Bundle b) { TextView t = new TextView(getActivity()); t.setText("its own view"); return t; }
		@Override public void onDismiss(android.content.DialogInterface d) { super.onDismiss(d); log.append("dismissed "); }
	}

	@Override protected void onCreate(Bundle b) {
		super.onCreate(b);
		try { setContentView(R.layout.main); } catch (Exception e) { throw new RuntimeException(e); }
		check("from the layout", heard(), "fixed+attach fixed+create fixed+view");
		getFragmentManager().beginTransaction().add(R.id.place, part("one"), "one").commit();
		check("commit waits", heard(), "");
		new Handler().postDelayed(new Runnable() { public void run() { steps(); } }, 1500);
	}

	void steps() {
		final FragmentManager m = getFragmentManager();
		check("both start", heard(), "one+attach one+create one+view fixed+start one+start fixed+resume one+resume");
		m.beginTransaction().replace(R.id.place, part("two"), "two").addToBackStack("x").commit();
		m.executePendingTransactions();
		check("replaced", heard(), "one-pause one-stop one-view two+attach two+create two+view two+start two+resume");
		check("one is kept", m.findFragmentByTag("one").isAdded() + " " + m.getBackStackEntryCount(), "false 1");
		onBackPressed();
		check("back", heard() + " " + isFinishing(), "one+view one+start one+resume two-pause two-stop two-view two-destroy two-detach false");
		Fragment one = m.findFragmentByTag("one");
		m.beginTransaction().hide(one).commitNow();
		check("hide", heard() + " " + one.getView().getVisibility(), "onehidden 8");
		m.beginTransaction().show(one).commitNow();
		check("show", heard() + " " + one.isVisible(), "oneshown true");
		one.getChildFragmentManager().beginTransaction().add(77, part("child")).commit();
		one.getChildFragmentManager().executePendingTransactions();
		check("a child", heard(), "child+attach child+create child+view child+start child+resume");
		one.startActivityForResult(new Intent("nobody.does.this"), 5);
		one.requestPermissions(new String[] {"android.permission.READ_EXTERNAL_STORAGE"}, 6);
		m.beginTransaction().remove(m.findFragmentById(R.id.fixed)).commitNow();
		check("removed", heard() + " " + m.findFragmentByTag("fixed"), "fixed-pause fixed-stop fixed-view fixed-destroy fixed-detach null");
		final Own own = new Own();
		own.show(m, "own");
		new Handler().postDelayed(new Runnable() { public void run() {
			check("dialog shows", own.getDialog().isShowing(), true);
			own.dismiss();
			new Handler().postDelayed(new Runnable() { public void run() {
				check("dialog goes", heard() + " " + m.findFragmentByTag("own"), "dismissed null");
				new Ask().show(m, "ask");
			} }, 500);
		} }, 500);
	}
}
