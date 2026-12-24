package probe.modern;

import android.app.Activity;
import android.content.Context;
import android.graphics.*;
import android.graphics.RenderNode;
import android.os.Bundle;
import android.view.*;
import android.view.animation.*;
import android.widget.*;

/** The render node of Android 10 (Jetpack Compose draws with it), animation curves, and the platform's Toolbar. CHECK lines go to the log. */
public class MainActivity extends Activity {
	private void check(String what, String is, String want) {
		System.out.println("CHECK " + (is.equals(want) ? "ok   " : "WRONG ") + what + ": " + is + (is.equals(want) ? "" : ", want " + want));
	}
	private void curve(String what, android.view.animation.Interpolator i, float at, float want) {
		float is = i.getInterpolation(at);
		check(what + " at " + at, Math.abs(is - want) < 0.004f ? "" + want : "" + is, "" + want);
	}

	/** a row of red cards with a blue corner, 80x80, each shown in its own way */
	static class Nodes extends View {
		final RenderNode[] cards = new RenderNode[7];
		final RenderNode row = new RenderNode("row");
		Nodes(Context c) {
			super(c);
			Paint red = new Paint(), blue = new Paint();
			red.setColor(0xffcc3333);
			blue.setColor(0xff3333cc);
			for (int i = 0; i < cards.length; i++) {
				RenderNode n = cards[i] = new RenderNode("card");
				n.setPosition(20 + (i % 4) * 125, 30 + (i / 4) * 130, 100 + (i % 4) * 125, 110 + (i / 4) * 130);
				Canvas canvas = n.beginRecording();
				canvas.drawRect(-20, 0, 80, 80, red); // 20 to the left of its bounds, to be cut off
				canvas.drawRect(0, 0, 30, 30, blue);
				n.endRecording();
			}
			cards[1].setAlpha(0.3f);
			cards[2].setRotationZ(45);
			cards[3].setScaleX(0.5f);
			cards[3].setTranslationX(20);
			Outline round = new Outline();
			round.setRoundRect(0, 0, 80, 80, 20);
			round.setAlpha(1);
			cards[4].setOutline(round);
			cards[4].setClipToOutline(true);
			cards[4].setElevation(12);
			cards[5].setClipToBounds(false);
			row.setPosition(0, 0, 540, 300);
			Canvas canvas = row.beginRecording();
			for (RenderNode n : cards) {
				canvas.save();
				Path all = new Path();
				all.addRect(0, 0, 540, 300, Path.Direction.CW);
				canvas.clipPath(all);
				canvas.drawRenderNode(n);
				canvas.restore();
			}
			row.endRecording();
			cards[6].setRotationY(60); // after the row was recorded, and it must still show
		}
		@Override protected void onDraw(Canvas canvas) {
			System.out.println("CHECK " + (canvas.isHardwareAccelerated() ? "ok   " : "WRONG ") + "hardware canvas");
			canvas.drawRenderNode(row);
		}
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		curve("path", new PathInterpolator(0.4f, 0, 0.2f, 1), 0.5f, 0.775f);
		curve("path from XML", AnimationUtils.loadInterpolator(this, R.anim.curve), 0.25f, 0.237f);
		curve("path of lines from XML", AnimationUtils.loadInterpolator(this, R.anim.drawn), 0.25f, 0.1f);
		curve("one control point", new PathInterpolator(0.5f, 0), 0.5f, 0.25f);
		curve("Android's own fast_out_slow_in", AnimationUtils.loadInterpolator(this, android.R.interpolator.fast_out_slow_in), 0.5f, 0.775f);
		curve("accelerate and decelerate", new AccelerateDecelerateInterpolator(), 0.25f, 0.146f);
		curve("bounce", new BounceInterpolator(), 1, 1);

		LinearLayout all = new LinearLayout(this);
		all.setOrientation(LinearLayout.VERTICAL);
		all.setBackgroundColor(Color.WHITE);
		Toolbar bar = new Toolbar(this);
		bar.setBackgroundColor(0xffddddee);
		bar.setTitle("A title");
		bar.setSubtitle("and a subtitle");
		bar.setNavigationIcon(android.R.drawable.ic_menu_revert);
		bar.setNavigationOnClickListener(new View.OnClickListener() { public void onClick(View v) { System.out.println("HEARD navigation"); } });
		bar.inflateMenu(R.menu.bar);
		bar.setOnMenuItemClickListener(new Toolbar.OnMenuItemClickListener() { public boolean onMenuItemClick(MenuItem item) { System.out.println("HEARD " + item.getTitle()); return true; } });
		all.addView(bar, new LinearLayout.LayoutParams(-1, 56));
		all.addView(new Nodes(this), new LinearLayout.LayoutParams(-1, 300));
		setContentView(all);
	}
}
