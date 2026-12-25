#!/usr/bin/env python3
"""Which Android system services do these apps' code refer to, and how much of each does ATL have?

  services.py app.apk...        reads the code only; a reference does not mean that the app needs it to start
"""
import collections, re, sys, zipfile
AREAS = { # area: text that shows up in an app's code when it uses it
 'notifications': 'Landroid/app/NotificationManager;', 'alarms': 'Landroid/app/AlarmManager;', 'background jobs': 'Landroid/app/job/JobScheduler;',
 'clipboard': 'Landroid/content/ClipboardManager;', 'vibration': 'Landroid/os/Vibrator;', 'battery': 'Landroid/os/BatteryManager;', 'keep awake (wake locks)': 'Landroid/os/PowerManager$WakeLock;',
 'network state': 'Landroid/net/ConnectivityManager;', 'network callbacks': 'Landroid/net/ConnectivityManager$NetworkCallback;', 'motion sensors': 'Landroid/hardware/SensorManager;', 'location': 'Landroid/location/LocationManager;',
 'camera (new)': 'Landroid/hardware/camera2/CameraManager;', 'camera (old)': 'Landroid/hardware/Camera;', 'microphone': 'Landroid/media/AudioRecord;', 'audio focus and volume': 'Landroid/media/AudioManager;',
 'media controls': 'Landroid/media/session/MediaSession;', 'phone and SIM': 'Landroid/telephony/TelephonyManager;', 'contacts': 'Landroid/provider/ContactsContract', 'calendar': 'Landroid/provider/CalendarContract',
 'biometrics': 'Landroid/hardware/biometrics/BiometricPrompt;', 'key store': 'Landroid/security/keystore/KeyGenParameterSpec', 'bluetooth': 'Landroid/bluetooth/BluetoothAdapter;', 'NFC': 'Landroid/nfc/NfcAdapter;',
 'file picker (storage access)': 'android.intent.action.OPEN_DOCUMENT', 'share to other apps': 'android.intent.action.SEND', 'app shortcuts': 'Landroid/content/pm/ShortcutManager;', 'home screen widgets': 'Landroid/appwidget/AppWidgetManager;',
 'speech out': 'Landroid/speech/tts/TextToSpeech;', 'printing': 'Landroid/print/PrintManager;', 'web view': 'Landroid/webkit/WebView;', 'do not disturb': 'Landroid/app/NotificationManager$Policy;', 'VPN': 'Landroid/net/VpnService;',
 'Play: any': 'Lcom/google/android/gms/', 'Play: push (FCM)': 'com.google.firebase.MESSAGING_EVENT', 'Play: location': 'com.google.android.gms.location.internal', 'Play: maps': 'com.google.android.gms.maps', 'Play: sign-in': 'com.google.android.gms.auth.api.signin', 'UnifiedPush': 'org.unifiedpush.android'}
use = collections.defaultdict(list)
for a in sys.argv[1:]:
    z = zipfile.ZipFile(a); code = b''.join(z.read(n) for n in z.namelist() if re.fullmatch(r'classes\d*\.dex', n))
    man = z.read('AndroidManifest.xml'); man = man + man.replace(b'\0', b'')
    for k, t in AREAS.items():
        if t.encode() in code or t.encode() in man: use[k].append(re.split(r'[/]', a)[-1][:-4])
for k in sorted(AREAS, key=lambda k: -len(use[k])): print(f'{len(use[k]):3d}  {k:30s} {" ".join(sorted(use[k]))[:150]}')
