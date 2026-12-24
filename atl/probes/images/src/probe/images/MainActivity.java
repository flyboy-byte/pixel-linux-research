package probe.images;

import android.app.Activity;
import android.graphics.*;
import android.os.Bundle;
import android.view.View;
import android.widget.*;

/** Every way an ImageView can place its picture. The picture is red with a blue top left quarter. CHECK lines go to the log. */
public class MainActivity extends Activity {
	private FrameLayout all;

	static Bitmap picture(int w, int h) {
		Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
		Canvas c = new Canvas(b);
		c.drawColor(Color.RED);
		Paint p = new Paint();
		p.setColor(Color.BLUE);
		c.drawRect(0, 0, w / 2, h / 2, p);
		return b;
	}

	private void place(View v, String name, int col, int row) {
		v.setBackgroundColor(0xffdddddd);
		FrameLayout.LayoutParams at = new FrameLayout.LayoutParams(100, 100);
		at.leftMargin = 15 + col * 130;
		at.topMargin = 10 + row * 130;
		all.addView(v, at);
		TextView t = new TextView(this);
		t.setText(name);
		t.setTextSize(11);
		at = new FrameLayout.LayoutParams(125, -2);
		at.leftMargin = 15 + col * 130;
		at.topMargin = 112 + row * 130;
		all.addView(t, at);
	}

	private void check(String what, String is, String want) {
		System.out.println("CHECK " + (is.equals(want) ? "ok   " : "WRONG ") + what + ": " + is + (is.equals(want) ? "" : ", want " + want));
	}

	private String measured(ImageView v, int widthSpec, int heightSpec) {
		v.measure(widthSpec, heightSpec);
		return v.getMeasuredWidth() + "x" + v.getMeasuredHeight();
	}

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		all = new FrameLayout(this);
		all.setBackgroundColor(Color.WHITE);
		int n = 0;
		for (Bitmap b : new Bitmap[] {picture(60, 30), picture(200, 100)}) {
			for (ImageView.ScaleType type : ImageView.ScaleType.values()) {
				ImageView v = new ImageView(this);
				v.setImageBitmap(b);
				v.setScaleType(type);
				place(v, type.toString(), n % 4, n / 4);
				n++;
			}
		}
		Matrix m = new Matrix();
		m.setRotate(45, 30, 15);
		m.postTranslate(20, 35);
		ImageView turned = new ImageView(this);
		turned.setImageBitmap(picture(60, 30));
		turned.setScaleType(ImageView.ScaleType.MATRIX);
		turned.setImageMatrix(m);
		place(turned, "turned 45", 0, 4);
		ImageView padded = new ImageView(this);
		padded.setImageBitmap(picture(60, 30));
		padded.setScaleType(ImageView.ScaleType.FIT_XY);
		padded.setPadding(10, 20, 30, 40);
		place(padded, "pad 10 20 30 40", 1, 4);
		ImageButton button = new ImageButton(this);
		button.setImageBitmap(picture(60, 30));
		button.setScaleType(ImageView.ScaleType.FIT_END);
		button.setPadding(0, 0, 0, 0);
		place(button, "button FIT_END", 2, 4);
		place(new ImageButton(this), "empty button", 3, 4);
		setContentView(all);

		int free = View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED);
		int most = View.MeasureSpec.makeMeasureSpec(300, View.MeasureSpec.AT_MOST);
		int is120 = View.MeasureSpec.makeMeasureSpec(120, View.MeasureSpec.EXACTLY);
		ImageView v = new ImageView(this);
		v.setImageBitmap(picture(60, 30));
		check("own size", measured(v, free, free), "60x30");
		check("at most", measured(v, most, most), "60x30");
		check("width 120", measured(v, is120, free), "120x30");
		v.setPadding(1, 2, 3, 4);
		check("with padding", measured(v, free, free), "64x36");
		v.setPadding(0, 0, 0, 0);
		v.setAdjustViewBounds(true);
		check("adjusted to width 120", measured(v, is120, free), "120x60");
		check("adjusted to height 120", measured(v, free, is120), "240x120");
	}
}
