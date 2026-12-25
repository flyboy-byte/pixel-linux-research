package probe.network;

import android.app.Activity;
import android.content.*;
import android.net.*;
import android.os.*;
import android.util.Log;
import android.widget.TextView;

/** Writes down what an app hears about the network. run.sh takes the network away and gives it back meanwhile */
public class MainActivity extends Activity {
	private ConnectivityManager manager;

	private static void say(String line) {
		Log.i("PROBE", line);
	}

	private class Listener extends ConnectivityManager.NetworkCallback {
		final String name;
		Listener(String name) { this.name = name; }
		public void onAvailable(Network n) { say(name + " available " + n + (Looper.myLooper() == Looper.getMainLooper() ? " (main thread)" : "")); }
		public void onLost(Network n) { say(name + " lost " + n); }
		public void onUnavailable() { say(name + " unavailable"); }
		public void onCapabilitiesChanged(Network n, NetworkCapabilities c) { say(name + " can " + n + " " + describe(c)); }
	}

	private static String describe(NetworkCapabilities c) {
		return c == null ? "nothing" : (c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) ? "wifi" : c.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) ? "mobile" : "other")
		    + (c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED) ? " checked" : " unchecked") + (c.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED) ? " free" : " metered");
	}

	private void now(String when) {
		NetworkInfo info = manager.getActiveNetworkInfo();
		say(when + ": " + describe(manager.getNetworkCapabilities(manager.getActiveNetwork())) + ", old way " + (info == null ? "none" : info.getTypeName() + " " + info.isConnected()) + ", metered " + manager.isActiveNetworkMetered());
	}

	@Override
	protected void onCreate(Bundle b) {
		super.onCreate(b);
		setContentView(new TextView(this));
		manager = (ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
		now("start");
		manager.registerDefaultNetworkCallback(new Listener("default"));
		final Listener wifi = new Listener("wifi-only");
		manager.registerNetworkCallback(new NetworkRequest.Builder().addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(), wifi);
		manager.registerNetworkCallback(new NetworkRequest.Builder().addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET).addCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED).build(),
		    new Listener("checked"), new Handler(Looper.getMainLooper()));
		manager.requestNetwork(new NetworkRequest.Builder().addCapability(NetworkCapabilities.NET_CAPABILITY_IMS).build(), new Listener("ims"), 1000);
		final Listener gone = new Listener("GONE");
		manager.registerDefaultNetworkCallback(gone);
		manager.unregisterNetworkCallback(gone);
		registerReceiver(new BroadcastReceiver() {
			public void onReceive(Context c, Intent i) {
				say("broadcast " + (i.getBooleanExtra(ConnectivityManager.EXTRA_NO_CONNECTIVITY, false) ? "offline" : "online"));
			}
		}, new IntentFilter(ConnectivityManager.CONNECTIVITY_ACTION));
		for (int s = 5; s <= 20; s += 5) {
			final int at = s;
			new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { public void run() { now("after " + at + " s"); } }, s * 1000);
		}
	}
}
