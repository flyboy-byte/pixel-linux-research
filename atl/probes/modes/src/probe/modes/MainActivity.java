package probe.modes;

import android.app.Activity;
import android.content.Context;
import android.graphics.*;
import android.os.Bundle;
import android.util.Log;
import android.view.View;

/** The Porter-Duff modes: half blue drawn over red in a bitmap, compared with the formulas; and holes in a view. */
public class MainActivity extends Activity {
	int good, bad;

	void check(String what, int want, int got) {
		boolean same = true;
		for (int shift = 0; shift < 32; shift += 8)
			same &= Math.abs((want >>> shift & 255) - (got >>> shift & 255)) <= 3 || (want >>> 24 == 0 && got >>> 24 == 0);
		if (same)
			good++;
		else
			bad++;
		Log.i("MODES", (same ? "ok   " : "WRONG ") + what + " want " + Integer.toHexString(want) + " got " + Integer.toHexString(got));
	}

	/** what the mode makes of one pixel, unpremultiplied in and out */
	static int formula(PorterDuff.Mode mode, int src, int dst) {
		float sa = Color.alpha(src) / 255f, da = Color.alpha(dst) / 255f, fs, fd;
		switch (mode) {
			case CLEAR: fs = 0; fd = 0; break;
			case SRC: fs = 1; fd = 0; break;
			case DST: fs = 0; fd = 1; break;
			case SRC_OVER: fs = 1; fd = 1 - sa; break;
			case DST_OVER: fs = 1 - da; fd = 1; break;
			case SRC_IN: fs = da; fd = 0; break;
			case DST_IN: fs = 0; fd = sa; break;
			case SRC_OUT: fs = 1 - da; fd = 0; break;
			case DST_OUT: fs = 0; fd = 1 - sa; break;
			case SRC_ATOP: fs = da; fd = 1 - sa; break;
			case DST_ATOP: fs = 1 - da; fd = sa; break;
			default: fs = 1 - da; fd = 1 - sa; break; // XOR
		}
		float a = sa * fs + da * fd;
		if (a <= 0)
			return 0;
		return Color.argb(Math.round(a * 255), Math.round((Color.red(src) * sa * fs + Color.red(dst) * da * fd) / a), Math.round((Color.green(src) * sa * fs + Color.green(dst) * da * fd) / a),
		                  Math.round((Color.blue(src) * sa * fs + Color.blue(dst) * da * fd) / a));
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		int dst = 0xffff0000, src = 0x800000ff;
		PorterDuff.Mode[] modes = {PorterDuff.Mode.CLEAR, PorterDuff.Mode.SRC, PorterDuff.Mode.DST, PorterDuff.Mode.SRC_OVER, PorterDuff.Mode.DST_OVER, PorterDuff.Mode.SRC_IN,
		                           PorterDuff.Mode.DST_IN, PorterDuff.Mode.SRC_OUT, PorterDuff.Mode.DST_OUT, PorterDuff.Mode.SRC_ATOP, PorterDuff.Mode.DST_ATOP, PorterDuff.Mode.XOR};
		Bitmap blue = Bitmap.createBitmap(20, 20, Bitmap.Config.ARGB_8888);
		blue.eraseColor(src);
		for (PorterDuff.Mode mode : modes) {
			for (int kind = 0; kind < 3; kind++) {
				Bitmap b = Bitmap.createBitmap(30, 20, Bitmap.Config.ARGB_8888);
				Canvas c = new Canvas(b);
				Paint p = new Paint();
				p.setColor(dst);
				c.drawRect(0, 0, 20, 20, p);
				p = new Paint();
				p.setXfermode(new PorterDuffXfermode(mode));
				if (kind == 0) {
					p.setColor(src);
					c.drawRect(10, 0, 30, 20, p);
				} else if (kind == 1) {
					c.drawBitmap(blue, 10, 0, p);
				} else {
					int layer = c.saveLayer(null, null); // nothing under it in the layer
					p.setColor(src);
					c.drawRect(10, 0, 30, 20, p);
					c.restoreToCount(layer);
				}
				String name = mode + (kind == 0 ? " rect" : kind == 1 ? " bitmap" : " in a layer");
				check(name + " beside", dst, b.getPixel(5, 10));
				if (kind < 2) {
					check(name + " both", formula(mode, src, dst), b.getPixel(15, 10));
					check(name + " alone", formula(mode, src, 0), b.getPixel(25, 10));
				} else {
					int inLayer = formula(mode, src, 0);
					check(name + " both", formula(PorterDuff.Mode.SRC_OVER, inLayer, dst), b.getPixel(15, 10));
					check(name + " alone", inLayer, b.getPixel(25, 10));
				}
			}
		}
		// a round picture, the way many apps make one
		Bitmap round = Bitmap.createBitmap(40, 40, Bitmap.Config.ARGB_8888);
		Canvas c = new Canvas(round);
		Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
		p.setColor(Color.WHITE);
		c.drawCircle(20, 20, 20, p);
		p.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.SRC_IN));
		Bitmap green = Bitmap.createBitmap(40, 40, Bitmap.Config.ARGB_8888);
		green.eraseColor(Color.GREEN);
		c.drawBitmap(green, 0, 0, p);
		check("round picture, middle", Color.GREEN, round.getPixel(20, 20));
		check("round picture, corner", 0, round.getPixel(1, 1));
		// a rectangle with a hole: the inner shape goes the other way round
		for (int ccw = 0; ccw < 2; ccw++) {
			Bitmap b = Bitmap.createBitmap(40, 40, Bitmap.Config.ARGB_8888);
			Path path = new Path();
			path.addOval(5, 5, 35, 35, Path.Direction.CW);
			path.addRect(0, 0, 40, 40, ccw == 1 ? Path.Direction.CCW : Path.Direction.CW);
			p = new Paint();
			p.setColor(Color.BLUE);
			new Canvas(b).drawPath(path, p);
			check((ccw == 1 ? "opposite" : "same") + " direction, middle", ccw == 1 ? 0 : Color.BLUE, b.getPixel(20, 20));
			check((ccw == 1 ? "opposite" : "same") + " direction, corner", Color.BLUE, b.getPixel(1, 1));
		}
		// emptying a part of a bitmap leaves the rest
		Bitmap b = Bitmap.createBitmap(20, 20, Bitmap.Config.ARGB_8888);
		c = new Canvas(b);
		c.drawColor(dst);
		p = new Paint();
		p.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.CLEAR));
		c.drawRect(0, 0, 10, 20, p);
		check("clear a half, there", 0, b.getPixel(5, 10));
		check("clear a half, rest", dst, b.getPixel(15, 10));
		c.drawColor(0, PorterDuff.Mode.CLEAR);
		check("clear all", 0, b.getPixel(15, 10));
		Log.i("MODES", "RESULT " + good + " right, " + bad + " wrong");
		setContentView(new Holes(this));
	}

	/** green window; a red view with a round hole; the same without a layer; a layer inside the drawing */
	static class Holes extends android.widget.LinearLayout {
		Holes(Context context) {
			super(context);
			setBackgroundColor(Color.GREEN);
			for (int i = 0; i < 3; i++) {
				final int kind = i;
				View v = new View(context) {
					@Override
					protected void onDraw(Canvas c) {
						if (kind == 2)
							c.saveLayer(null, null);
						Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
						p.setColor(Color.RED);
						c.drawRect(0, 0, getWidth(), getHeight(), p);
						p.setColor(Color.WHITE);
						p.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_OUT));
						c.drawCircle(getWidth() / 2, getHeight() / 2, 40, p);
						if (kind == 2)
							c.restore();
					}
				};
				if (kind == 0)
					v.setLayerType(LAYER_TYPE_HARDWARE, null);
				LayoutParams params = new LayoutParams(120, 120);
				params.setMargins(20, 20, 20, 20);
				addView(v, params);
			}
		}
	}
}
