package probe.drawing;

import android.app.Activity;
import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.Bundle;
import android.util.Log;
import android.view.View;

/** Draws what apps draw with Paint and Drawable, each in a labelled cell, and logs text measurements. */
public class MainActivity extends Activity {
	static final int RED = 0xffff0000, BLUE = 0xff0000ff, GREEN = 0xff00ff00;
	static final Shader.TileMode CLAMP = Shader.TileMode.CLAMP;

	@Override
	protected void onCreate(Bundle state) {
		super.onCreate(state);
		android.widget.FrameLayout all = new android.widget.FrameLayout(this);
		all.addView(new Cells(this));
		// two views at the bottom: 100% and 50%
		Bitmap picture = Bitmap.createBitmap(80, 80, Bitmap.Config.ARGB_8888);
		new Canvas(picture).drawColor(BLUE);
		for (int i = 0; i < 2; i++) {
			android.widget.ImageView image = new android.widget.ImageView(this);
			image.setImageBitmap(picture);
			if (i == 1)
				image.setImageAlpha(128);
			android.widget.FrameLayout.LayoutParams params = new android.widget.FrameLayout.LayoutParams(80, 80);
			params.leftMargin = 10 + 130 * i;
			params.topMargin = 700;
			all.addView(image, params);
		}
		setContentView(all);
		Paint p = new Paint();
		p.setTextSize(20);
		for (String s : new String[] {"iiiiiiiiii", "WWWWWWWWWW", "Hello world", "a b ", ""}) {
			Rect r = new Rect();
			p.getTextBounds(s, 0, s.length(), r);
			float[] widths = new float[s.length()];
			int n = p.getTextWidths(s, 0, s.length(), widths);
			float sum = 0;
			for (float w : widths)
				sum += w;
			Log.i("DRAWING", "measure \"" + s + "\" " + p.measureText(s) + " bounds " + r + " widths " + n + " sum " + sum
			                     + " fits100 " + p.breakText(s, true, 100, null));
		}
		Paint.FontMetrics m = p.getFontMetrics();
		Log.i("DRAWING", "metrics top " + m.top + " ascent " + m.ascent + " descent " + m.descent + " bottom " + m.bottom + " / " + p.ascent() + " " + p.descent());
	}

	static class Cells extends View {
		int n;
		Canvas c;

		Cells(Context context) {
			super(context);
			setBackgroundColor(Color.WHITE);
		}

		void cell(String name) {
			c.restoreToCount(1);
			c.save();
			c.translate(10 + n % 4 * 130, 10 + n / 4 * 130);
			Paint p = new Paint();
			p.setTextSize(13);
			p.setTextAlign(Paint.Align.LEFT);
			c.drawText(name, 0, 114, p);
			n++;
		}

		Paint shader(Shader s) {
			Paint p = new Paint();
			p.setShader(s);
			return p;
		}

		@Override
		protected void onDraw(Canvas canvas) {
			c = canvas;
			n = 0;
			c.save();
			cell("linear red>blue");
			c.drawRect(0, 0, 100, 100, shader(new LinearGradient(0, 0, 100, 0, RED, BLUE, CLAMP)));
			cell("mirror x2");
			c.drawRect(0, 0, 100, 100, shader(new LinearGradient(0, 0, 25, 0, RED, BLUE, Shader.TileMode.MIRROR)));
			cell("repeat x4");
			c.drawRect(0, 0, 100, 100, shader(new LinearGradient(0, 0, 25, 0, RED, BLUE, Shader.TileMode.REPEAT)));
			cell("radial");
			c.drawCircle(50, 50, 50, shader(new RadialGradient(50, 50, 50, new int[] {RED, GREEN, BLUE}, new float[] {0, .5f, 1}, CLAMP)));
			cell("sweep, red at right");
			c.drawCircle(50, 50, 50, shader(new SweepGradient(50, 50, new int[] {RED, GREEN, BLUE}, null)));
			cell("half alpha");
			Paint p = shader(new LinearGradient(0, 0, 0, 100, RED, BLUE, CLAMP));
			p.setAlpha(128);
			c.drawRect(0, 0, 100, 100, p);
			cell("matrix: diagonal");
			Shader s = new LinearGradient(0, 0, 100, 0, RED, BLUE, CLAMP);
			Matrix m = new Matrix();
			m.setRotate(45);
			s.setLocalMatrix(m);
			c.drawRect(0, 0, 100, 100, shader(s));
			cell("path, stroke");
			p = shader(new LinearGradient(0, 0, 100, 0, RED, BLUE, CLAMP));
			p.setStyle(Paint.Style.STROKE);
			p.setStrokeWidth(10);
			Path path = new Path();
			path.moveTo(10, 90);
			path.lineTo(50, 10);
			path.lineTo(90, 90);
			c.drawPath(path, p);
			c.drawLine(0, 50, 100, 50, p);
			cell("text");
			p = shader(new LinearGradient(0, 0, 100, 0, RED, BLUE, CLAMP));
			p.setTextSize(40);
			p.setTextAlign(Paint.Align.LEFT);
			c.drawText("Hello", 0, 60, p);
			cell("rect stroke, on line");
			p = new Paint();
			p.setColor(0xffcccccc);
			c.drawRect(20, 20, 80, 80, p);
			p.setColor(RED);
			p.setStyle(Paint.Style.STROKE);
			p.setStrokeWidth(10);
			c.drawRect(20, 20, 80, 80, p);
			cell("round stroke");
			p.setColor(0xffcccccc);
			p.setStyle(Paint.Style.FILL);
			c.drawRoundRect(20, 20, 80, 80, 20, 20, p);
			p.setColor(RED);
			p.setStyle(Paint.Style.STROKE);
			c.drawRoundRect(20, 20, 80, 80, 20, 20, p);
			cell("xml-like gradient");
			GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[] {RED, BLUE});
			g.setCornerRadius(20);
			g.setStroke(4, 0xff000000);
			g.setBounds(0, 0, 100, 100);
			g.draw(c);
			cell("inset 10,20,30,0");
			InsetDrawable inset = new InsetDrawable(new ColorDrawable(BLUE), 10, 20, 30, 0);
			inset.setBounds(0, 0, 100, 100);
			inset.draw(c);
			cell("clip level 25%");
			ClipDrawable clip = new ClipDrawable(new ColorDrawable(BLUE), android.view.Gravity.LEFT, ClipDrawable.HORIZONTAL);
			clip.setBounds(0, 0, 100, 100);
			clip.setLevel(2500);
			clip.draw(c);
			cell("text box = measured");
			p = new Paint();
			p.setTextSize(22);
			p.setTextAlign(Paint.Align.LEFT);
			String t = "Willing";
			p.setColor(0xffffcc00);
			c.drawRect(0, 40 + p.ascent(), p.measureText(t), 40 + p.descent(), p);
			p.setColor(0xff000000);
			c.drawText(t, 0, 40, p);
			cell("default align left");
			p = new Paint();
			p.setTextSize(22);
			c.drawText("Left", 0, 40, p);
			cell("picture: full, 50%");
			Bitmap picture = Bitmap.createBitmap(40, 80, Bitmap.Config.ARGB_8888);
			new Canvas(picture).drawColor(RED);
			c.drawBitmap(picture, 0, 0, null);
			p = new Paint();
			p.setAlpha(128);
			c.drawBitmap(picture, 50, 0, p);
			cell("drawable: 50%, 0%");
			BitmapDrawable half = new BitmapDrawable(getResources(), picture);
			half.setAlpha(128);
			half.setBounds(0, 0, 40, 80);
			half.draw(c);
			half.setAlpha(0);
			half.setBounds(50, 0, 90, 80);
			half.draw(c);
			c.restoreToCount(1);
		}
	}
}
