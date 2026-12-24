package probe.turned;

import android.app.Activity;
import android.content.Context;
import android.graphics.*;
import android.os.Bundle;
import android.os.Handler;
import android.view.*;
import android.widget.*;

/**
 * Views that are moved, turned and scaled. Each has a yellow corner at 10,10 of its own, away from where the view would
 * be without its transform. The test taps the yellow corners; the view must get the tap at its own 10,10. CHECK lines go to the log.
 */
public class MainActivity extends Activity {
	private FrameLayout all;

	private void check(String what, String is, String want) {
		System.out.println("CHECK " + (is.equals(want) ? "ok   " : "WRONG ") + what + ": " + is + (is.equals(want) ? "" : ", want " + want));
	}

	static class Card extends View {
		final Paint paint = new Paint();
		String name;
		int layouts;
		Card(Context c, String name) { super(c); this.name = name; setBackgroundColor(0xff3366cc); }
		@Override protected void onLayout(boolean changed, int l, int t, int r, int b) { layouts++; }
		@Override protected void onDraw(Canvas c) {
			paint.setColor(Color.YELLOW);
			c.drawRect(0, 0, 20, 20, paint);
		}
	}

	private boolean near(float a, float b) { return Math.abs(a - b) <= 3; }

	private Card card(ViewGroup into, final String name, int x, int y) {
		final Card v = new Card(this, name);
		FrameLayout.LayoutParams at = new FrameLayout.LayoutParams(100, 60);
		at.leftMargin = x;
		at.topMargin = y;
		into.addView(v, at);
		v.setOnTouchListener(new View.OnTouchListener() {
			public boolean onTouch(View view, MotionEvent e) {
				if (e.getActionMasked() == MotionEvent.ACTION_DOWN)
					check("tap " + name, near(e.getX(), 10) && near(e.getY(), 10) ? "corner" : e.getX() + "," + e.getY(), "corner");
				return true;
			}
		});
		return v;
	}

	/** where the test has to tap, in the window: the view's 10,10, worked out here and not by the view system */
	private void aim(Card v, int x, int y) { System.out.println("AIM " + v.name + " " + x + "," + y); }

	private String where(View v) {
		int[] at = new int[2], base = new int[2];
		v.getLocationOnScreen(at);
		all.getLocationOnScreen(base);
		return (at[0] - base[0]) + "," + (at[1] - base[1]);
	}

	/** passes touches on by itself, which takes ATL's other route for them */
	static class Router extends FrameLayout {
		Router(Context c) { super(c); }
		@Override public boolean dispatchTouchEvent(MotionEvent e) { return super.dispatchTouchEvent(e); }
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		all = new FrameLayout(this);
		all.setBackgroundColor(Color.WHITE);
		final Card moved = card(all, "moved", 20, 20);
		moved.setTranslationX(150);
		moved.setTranslationY(30);
		final Card half = card(all, "half_turn", 20, 150);
		half.setRotation(180);
		final Card quarter = card(all, "quarter_turn", 180, 150);
		quarter.setRotation(90);
		final Card big = card(all, "scaled", 60, 280);
		big.setPivotX(0);
		big.setPivotY(0);
		big.setScaleX(2);
		big.setScaleY(1.5f);
		final Card none = card(all, "scaled_to_nothing", 20, 400);
		none.setScaleX(0);
		Router router = new Router(this);
		FrameLayout.LayoutParams at = new FrameLayout.LayoutParams(300, 100);
		at.topMargin = 480;
		all.addView(router, at);
		final Card routed = card(router, "half_turn_in_a_router", 20, 20);
		routed.setRotation(180);
		final Card later = card(all, "turned_later", 20, 600);
		final Card flip = card(all, "flipped", 180, 600);
		flip.setRotationY(50);
		setContentView(all);
		new Handler().postDelayed(new Runnable() { public void run() {
			later.layouts = 0;
			for (int i = 1; i <= 180; i++) // an animation's many small steps
				later.setRotation(i);
			later.setTranslationX(20);
			new Handler().postDelayed(new Runnable() { public void run() {
				check("layouts for 181 steps", "" + later.layouts, "0");
				check("where moved", where(moved), "170,50");
				check("where half", where(half), "120,210");
				check("where quarter", where(quarter), "260,130");
				check("where big", where(big), "60,280");
				check("where later", where(later), "140,660");
				Rect r = new Rect();
				quarter.getHitRect(r);
				check("hit rect quarter", r.toShortString(), "[200,130][260,230]");
				quarter.getGlobalVisibleRect(r);
				check("visible size quarter", r.width() + "x" + r.height(), "60x100");
				check("plain matrix", "" + all.getMatrix().isIdentity(), "true");
				int[] base = new int[2];
				all.getLocationOnScreen(base);
				System.out.println("BASE " + base[0] + "," + base[1]);
				aim(moved, 180, 60); aim(half, 110, 200); aim(quarter, 250, 140); aim(big, 80, 295);
				aim(routed, 110, 550); aim(later, 130, 650);
			} }, 1000);
		} }, 1500);
	}
}
