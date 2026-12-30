package repro.audiorouting;

import android.app.Activity;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRouting;
import android.media.AudioTrack;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.TextView;

public class MainActivity extends Activity {
    private static final String TAG = "AudioRoutingRepro";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView tv = new TextView(this);
        tv.setTextSize(18);

        String result;
        AudioTrack track = null;
        try {
            track = new AudioTrack(
                AudioManager.STREAM_MUSIC,
                44100,
                AudioFormat.CHANNEL_OUT_STEREO,
                AudioFormat.ENCODING_PCM_16BIT,
                44100,
                AudioTrack.MODE_STREAM
            );
            AudioRouting.OnRoutingChangedListener listener =
                new AudioRouting.OnRoutingChangedListener() {
                    @Override
                    public void onRoutingChanged(AudioRouting router) {}
                };
            Handler handler = new Handler(Looper.getMainLooper());
            // Matches AndroidX Media3 / ExoPlayer AudioTrackAudioOutput$OnRoutingChangedListenerApi24
            track.addOnRoutingChangedListener(listener, handler);
            track.removeOnRoutingChangedListener(listener);
            result = "PASS: AudioTrack.addOnRoutingChangedListener succeeded";
            Log.i(TAG, result);
        } catch (Throwable t) {
            result = "FAIL: " + t.getClass().getName() + ": " + t.getMessage();
            Log.e(TAG, result, t);
        } finally {
            if (track != null) {
                try { track.release(); } catch (Throwable ignored) {}
            }
        }

        tv.setText(result);
        setContentView(tv);
    }
}
