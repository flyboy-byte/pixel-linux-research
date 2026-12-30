package durability.atl;

import android.app.Activity;
import android.content.ContentValues;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;

import java.io.BufferedOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;

/**
 * Disposable durability test app covering files, SharedPreferences (commit and apply),
 * SQLite (transactions, WAL/DELETE, schema upgrade), and cache separation.
 */
public class MainActivity extends Activity {
    private static final String TAG = "ATLDUR";
    private static final String DB_NAME = "dur.db";
    private static final String PREF_COMMIT = "dur_commit";
    private static final String PREF_APPLY = "dur_apply";
    private static final String PREF_MIXED = "dur_mixed";

    private static void log(String s) {
        Log.i(TAG, s);
        System.out.println(TAG + " " + s);
        System.out.flush();
    }

    private static String safe(String s) {
        if (s == null) return "NULL";
        return s.replace('\n', ' ').replace('\r', ' ').replace(' ', '_');
    }

    private static String readFile(File f) {
        if (!f.exists()) return "MISSING";
        try (FileInputStream in = new FileInputStream(f)) {
            byte[] buf = new byte[4096];
            int n = in.read(buf);
            if (n < 0) return "EMPTY";
            return new String(buf, 0, n, StandardCharsets.UTF_8);
        } catch (Exception e) {
            return "ERR:" + e.getClass().getSimpleName();
        }
    }

    private static boolean writePlain(File f, String content) {
        try {
            File parent = f.getParentFile();
            if (parent != null) parent.mkdirs();
            try (FileOutputStream out = new FileOutputStream(f)) {
                out.write(content.getBytes(StandardCharsets.UTF_8));
                out.flush();
            }
            return true;
        } catch (Exception e) {
            log("WRITE_PLAIN_ERR file=" + f.getName() + " err=" + e);
            return false;
        }
    }

    private static boolean writeSynced(File f, String content) {
        try {
            File parent = f.getParentFile();
            if (parent != null) parent.mkdirs();
            try (FileOutputStream out = new FileOutputStream(f)) {
                out.write(content.getBytes(StandardCharsets.UTF_8));
                out.flush();
                out.getFD().sync();
            }
            return true;
        } catch (Exception e) {
            log("WRITE_SYNCED_ERR file=" + f.getName() + " err=" + e);
            return false;
        }
    }

    private static boolean writeAtomic(File f, String content) {
        File tmp = new File(f.getParentFile(), f.getName() + ".tmp");
        try {
            File parent = f.getParentFile();
            if (parent != null) parent.mkdirs();
            try (FileOutputStream out = new FileOutputStream(tmp)) {
                out.write(content.getBytes(StandardCharsets.UTF_8));
                out.flush();
                out.getFD().sync();
            }
            if (!tmp.renameTo(f)) {
                log("WRITE_ATOMIC_ERR rename_failed");
                return false;
            }
            return true;
        } catch (Exception e) {
            log("WRITE_ATOMIC_ERR file=" + f.getName() + " err=" + e);
            return false;
        }
    }

    private static class DurDbHelper extends SQLiteOpenHelper {
        private final boolean wal;

        DurDbHelper(Context ctx, int version, boolean wal) {
            super(ctx, DB_NAME, null, version);
            this.wal = wal;
        }

        @Override public void onConfigure(SQLiteDatabase db) {
            super.onConfigure(db);
            if (wal) {
                try {
                    db.enableWriteAheadLogging();
                } catch (Exception e) {
                    log("DB_WAL_ERR " + e);
                }
            } else {
                try {
                    db.disableWriteAheadLogging();
                } catch (Exception e) {
                    log("DB_NOWAL_ERR " + e);
                }
            }
        }

        @Override public void onCreate(SQLiteDatabase db) {
            db.execSQL("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)");
            db.execSQL("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, tag TEXT)");
            db.execSQL("CREATE TABLE IF NOT EXISTS migrations (id INTEGER PRIMARY KEY AUTOINCREMENT, from_v INTEGER, to_v INTEGER, rows_seen INTEGER)");
            log("DB_ONCREATE ver=" + AppVersion.CODE);
        }

        @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
            db.execSQL("CREATE TABLE IF NOT EXISTS migrations (id INTEGER PRIMARY KEY AUTOINCREMENT, from_v INTEGER, to_v INTEGER, rows_seen INTEGER)");
            int rows = 0;
            try (Cursor c = db.rawQuery("SELECT COUNT(*) FROM kv", null)) {
                if (c.moveToFirst()) rows = c.getInt(0);
            }
            ContentValues cv = new ContentValues();
            cv.put("from_v", oldVersion);
            cv.put("to_v", newVersion);
            cv.put("rows_seen", rows);
            db.insert("migrations", null, cv);
            log("DB_ONUPGRADE old=" + oldVersion + " new=" + newVersion + " rows=" + rows);
        }
    }

    private static String querySingle(SQLiteDatabase db, String sql, String[] args) {
        try (Cursor c = db.rawQuery(sql, args)) {
            if (c.moveToFirst()) return c.getString(0);
            return "MISSING";
        } catch (Exception e) {
            return "ERR:" + e.getClass().getSimpleName();
        }
    }

    private static void sleepMs(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException ignored) {
        }
    }

    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView tv = new TextView(this);
        tv.setText("ATL durability v" + AppVersion.CODE);
        setContentView(tv);

        String mode = getIntent().getStringExtra("mode");
        String token = getIntent().getStringExtra("token");
        String journal = getIntent().getStringExtra("journal");
        String stayStr = getIntent().getStringExtra("stay");
        String delayFinishStr = getIntent().getStringExtra("finish_delay");
        if (mode == null) mode = "read_all";
        if (token == null) token = "tok";
        boolean wal = "wal".equals(journal);
        long stayMs = stayStr != null ? Long.parseLong(stayStr) : 0;
        long finishDelayMs = delayFinishStr != null ? Long.parseLong(delayFinishStr) : 0;

        log("START mode=" + mode + " ver=" + AppVersion.CODE + " token=" + token + " journal=" + (wal ? "wal" : "delete"));

        try {
            switch (mode) {
                case "paths":
                    runPaths(token);
                    break;
                case "write_all":
                    runWriteAll(token, wal);
                    break;
                case "read_all":
                    runReadAll();
                    break;
                case "upgrade_db":
                    runUpgradeDb(wal);
                    break;
                case "apply_test":
                    runApplyTest(token);
                    break;
                case "tx_uncommitted":
                    runTxUncommitted(token, wal);
                    return; // sleeps for kill -9
                case "tx_stress":
                    runTxStress(token, wal);
                    return; // sleeps/loops for kill -9
                case "file_unclosed":
                    runFileUnclosed(token);
                    return; // sleeps for kill -9
                case "file_trunc_window":
                    runFileTruncWindow(token);
                    return; // sleeps for kill -9
                default:
                    log("UNKNOWN_MODE " + mode);
                    break;
            }
        } catch (Throwable t) {
            log("EXCEPTION " + t.getClass().getName() + ": " + safe(t.getMessage()));
            t.printStackTrace(System.out);
            System.out.flush();
        }

        if (stayMs > 0) {
            log("READY_FOR_KILL mode=" + mode);
            new Thread(() -> {
                sleepMs(stayMs);
                log("STAY_DONE");
                runOnUiThread(this::finish);
            }).start();
            return;
        }
        if (finishDelayMs > 0) {
            tv.postDelayed(this::finish, finishDelayMs);
        } else {
            finish();
        }
    }

    private void runPaths(String token) {
        File files = getFilesDir();
        File cache = getCacheDir();
        File codeCache = getCodeCacheDir();
        File noBackup = getNoBackupFilesDir();
        File dbFile = getDatabasePath(DB_NAME);
        File extFiles = null;
        File extCache = null;
        try { extFiles = getExternalFilesDir(null); } catch (Throwable t) { log("EXT_FILES_ERR " + t); }
        try { extCache = getExternalCacheDir(); } catch (Throwable t) { log("EXT_CACHE_ERR " + t); }

        boolean fOk = writeSynced(new File(files, "f_sentinel"), token + "-files");
        boolean cOk = writeSynced(new File(cache, "c_sentinel"), token + "-cache");
        boolean ccOk = writeSynced(new File(codeCache, "cc_sentinel"), token + "-codecache");
        boolean nbOk = writeSynced(new File(noBackup, "nb_sentinel"), token + "-nobackup");
        boolean pOk = getSharedPreferences(PREF_COMMIT, MODE_PRIVATE).edit().putString("path_tok", token + "-prefs").commit();

        log("PATHS filesDir=" + files.getAbsolutePath()
                + " cacheDir=" + cache.getAbsolutePath()
                + " codeCacheDir=" + codeCache.getAbsolutePath()
                + " noBackupDir=" + noBackup.getAbsolutePath()
                + " dbPath=" + dbFile.getAbsolutePath()
                + " extFiles=" + (extFiles == null ? "NULL" : extFiles.getAbsolutePath())
                + " extCache=" + (extCache == null ? "NULL" : extCache.getAbsolutePath()));
        log("PATHS_WROTE f=" + fOk + " c=" + cOk + " cc=" + ccOk + " nb=" + nbOk + " p=" + pOk);
    }

    private void runWriteAll(String token, boolean wal) {
        boolean fOk = writePlain(new File(getFilesDir(), "data.txt"), token + "-plain-v" + AppVersion.CODE);
        boolean sOk = writeSynced(new File(getFilesDir(), "synced.txt"), token + "-synced-v" + AppVersion.CODE);
        boolean aOk = writeAtomic(new File(getFilesDir(), "atomic.txt"), token + "-atomic-v" + AppVersion.CODE);
        boolean cOk = writePlain(new File(getCacheDir(), "cache.txt"), token + "-cache-v" + AppVersion.CODE);

        boolean pcOk = getSharedPreferences(PREF_COMMIT, MODE_PRIVATE)
                .edit()
                .putString("token", token)
                .putInt("ver", AppVersion.CODE)
                .commit();

        getSharedPreferences(PREF_APPLY, MODE_PRIVATE)
                .edit()
                .putString("token", token)
                .putInt("ver", AppVersion.CODE)
                .apply();

        boolean dbOk = false;
        String jmode = "ERR";
        try (DurDbHelper h = new DurDbHelper(this, AppVersion.CODE, wal)) {
            SQLiteDatabase db = h.getWritableDatabase();
            jmode = querySingle(db, "PRAGMA journal_mode", null);
            db.beginTransaction();
            try {
                ContentValues cv = new ContentValues();
                cv.put("k", "token");
                cv.put("v", token);
                db.insertWithOnConflict("kv", null, cv, SQLiteDatabase.CONFLICT_REPLACE);
                ContentValues cv2 = new ContentValues();
                cv2.put("k", "ver");
                cv2.put("v", String.valueOf(AppVersion.CODE));
                db.insertWithOnConflict("kv", null, cv2, SQLiteDatabase.CONFLICT_REPLACE);
                db.setTransactionSuccessful();
                dbOk = true;
            } finally {
                db.endTransaction();
            }
            db.close();
        } catch (Throwable t) {
            log("DB_WRITE_ERR " + t.getClass().getName() + ": " + safe(t.getMessage()));
        }

        log("WROTE app_ver=" + AppVersion.CODE
                + " file=" + fOk
                + " synced=" + sOk
                + " atomic=" + aOk
                + " cache=" + cOk
                + " pref_commit=" + pcOk
                + " db=" + dbOk
                + " journal_mode=" + safe(jmode));
    }

    private void runUpgradeDb(boolean wal) {
        String jmode = "ERR";
        String mig = "MISSING";
        String tok = "MISSING";
        String integ = "ERR";
        int dbVer = -1;
        try (DurDbHelper h = new DurDbHelper(this, AppVersion.CODE, wal)) {
            SQLiteDatabase db = h.getWritableDatabase();
            dbVer = db.getVersion();
            jmode = querySingle(db, "PRAGMA journal_mode", null);
            integ = querySingle(db, "PRAGMA integrity_check", null);
            tok = querySingle(db, "SELECT v FROM kv WHERE k='token'", null);
            mig = querySingle(db, "SELECT from_v || '->' || to_v || ':' || rows_seen FROM migrations ORDER BY id DESC LIMIT 1", null);
            db.close();
        } catch (Throwable t) {
            log("DB_UPGRADE_ERR " + t.getClass().getName() + ": " + safe(t.getMessage()));
        }
        log("UPGRADED db_ver=" + dbVer + " journal=" + safe(jmode) + " integ=" + safe(integ) + " token=" + safe(tok) + " mig=" + safe(mig));
    }

    private void runReadAll() {
        String fPlain = readFile(new File(getFilesDir(), "data.txt"));
        String fSync = readFile(new File(getFilesDir(), "synced.txt"));
        String fAtom = readFile(new File(getFilesDir(), "atomic.txt"));
        String fCache = readFile(new File(getCacheDir(), "cache.txt"));
        String fUnclosed = readFile(new File(getFilesDir(), "unclosed.txt"));
        String fTrunc = readFile(new File(getFilesDir(), "overwrite_naive.txt"));

        SharedPreferences pc = getSharedPreferences(PREF_COMMIT, MODE_PRIVATE);
        SharedPreferences pa = getSharedPreferences(PREF_APPLY, MODE_PRIVATE);
        SharedPreferences pm = getSharedPreferences(PREF_MIXED, MODE_PRIVATE);

        String pcTok = pc.getString("token", "MISSING");
        int pcVer = pc.getInt("ver", -1);
        String paTok = pa.getString("token", "MISSING");
        int paVer = pa.getInt("ver", -1);
        String pmCommit = pm.getString("committed", "MISSING");
        String pmApply = pm.getString("applied", "MISSING");

        File dbFile = getDatabasePath(DB_NAME);
        String dbState = "MISSING";
        String dbVer = "-1";
        String dbInteg = "MISSING";
        String dbJmode = "MISSING";
        String dbTok = "MISSING";
        String dbAppVer = "MISSING";
        String dbBase = "MISSING";
        String dbUncomm = "MISSING";
        String dbCounter = "MISSING";
        String dbEvents = "MISSING";
        String dbMig = "MISSING";
        String dbRoErr = "NONE";

        if (dbFile.exists()) {
            dbState = "EXISTS:" + dbFile.length();
            SQLiteDatabase db = null;
            try {
                try {
                    db = SQLiteDatabase.openDatabase(dbFile.getAbsolutePath(), null, SQLiteDatabase.OPEN_READONLY);
                } catch (Throwable ro) {
                    dbRoErr = ro.getClass().getSimpleName() + ":" + safe(ro.getMessage());
                    db = SQLiteDatabase.openDatabase(dbFile.getAbsolutePath(), null, SQLiteDatabase.OPEN_READWRITE);
                }
                dbVer = String.valueOf(db.getVersion());
                dbInteg = querySingle(db, "PRAGMA integrity_check", null);
                dbJmode = querySingle(db, "PRAGMA journal_mode", null);
                dbTok = querySingle(db, "SELECT v FROM kv WHERE k='token'", null);
                dbAppVer = querySingle(db, "SELECT v FROM kv WHERE k='ver'", null);
                dbBase = querySingle(db, "SELECT v FROM kv WHERE k='base'", null);
                dbUncomm = querySingle(db, "SELECT v FROM kv WHERE k='uncommitted'", null);
                dbCounter = querySingle(db, "SELECT v FROM kv WHERE k='counter'", null);
                dbEvents = querySingle(db, "SELECT COUNT(*) FROM events", null);
                dbMig = querySingle(db, "SELECT from_v || '->' || to_v || ':' || rows_seen FROM migrations ORDER BY id DESC LIMIT 1", null);
            } catch (Throwable t) {
                dbState = "OPEN_ERR:" + t.getClass().getSimpleName() + ":" + safe(t.getMessage());
            } finally {
                if (db != null) db.close();
            }
        }

        log("READ_FILES plain=" + safe(fPlain) + " synced=" + safe(fSync) + " atomic=" + safe(fAtom)
                + " cache=" + safe(fCache) + " unclosed=" + safe(fUnclosed) + " trunc=" + safe(fTrunc));
        log("READ_PREFS commit_tok=" + safe(pcTok) + " commit_ver=" + pcVer
                + " apply_tok=" + safe(paTok) + " apply_ver=" + paVer
                + " mixed_commit=" + safe(pmCommit) + " mixed_apply=" + safe(pmApply));
        log("READ_DB state=" + safe(dbState) + " ro_err=" + safe(dbRoErr) + " schema_ver=" + dbVer + " integ=" + safe(dbInteg)
                + " journal=" + safe(dbJmode) + " tok=" + safe(dbTok) + " ver=" + safe(dbAppVer)
                + " base=" + safe(dbBase) + " uncomm=" + safe(dbUncomm)
                + " counter=" + safe(dbCounter) + " events=" + safe(dbEvents) + " mig=" + safe(dbMig));
    }

    private void runApplyTest(String token) {
        SharedPreferences pm = getSharedPreferences(PREF_MIXED, MODE_PRIVATE);
        boolean ok = pm.edit().putString("committed", token + "-c").commit();
        pm.edit().putString("applied", token + "-a").apply();
        log("APPLY_CALLED commit_ok=" + ok + " token=" + token);
    }

    private void runTxUncommitted(String token, boolean wal) {
        try (DurDbHelper h = new DurDbHelper(this, AppVersion.CODE, wal)) {
            SQLiteDatabase db = h.getWritableDatabase();
            db.beginTransaction();
            try {
                ContentValues cv = new ContentValues();
                cv.put("k", "base");
                cv.put("v", token + "-base");
                db.insertWithOnConflict("kv", null, cv, SQLiteDatabase.CONFLICT_REPLACE);
                db.setTransactionSuccessful();
            } finally {
                db.endTransaction();
            }
            // Start an uncommitted transaction and hold it open until SIGKILL
            db.beginTransaction();
            ContentValues bad = new ContentValues();
            bad.put("k", "uncommitted");
            bad.put("v", "SHOULD_ROLL_BACK");
            db.insertWithOnConflict("kv", null, bad, SQLiteDatabase.CONFLICT_REPLACE);
            log("READY_FOR_KILL mode=tx_uncommitted jmode=" + safe(querySingle(db, "PRAGMA journal_mode", null)));
            sleepMs(60000);
        } catch (Throwable t) {
            log("TX_UNCOMM_ERR " + t);
        }
    }

    private void runTxStress(String token, boolean wal) {
        new Thread(() -> {
            try (DurDbHelper h = new DurDbHelper(this, AppVersion.CODE, wal)) {
                SQLiteDatabase db = h.getWritableDatabase();
                log("STRESS_START jmode=" + safe(querySingle(db, "PRAGMA journal_mode", null)));
                for (int i = 1; i <= 5000; i++) {
                    db.beginTransaction();
                    try {
                        ContentValues ev = new ContentValues();
                        ev.put("tag", token + "-" + i);
                        db.insert("events", null, ev);
                        ContentValues cv = new ContentValues();
                        cv.put("k", "counter");
                        cv.put("v", String.valueOf(i));
                        db.insertWithOnConflict("kv", null, cv, SQLiteDatabase.CONFLICT_REPLACE);
                        db.setTransactionSuccessful();
                    } finally {
                        db.endTransaction();
                    }
                    writeAtomic(new File(getFilesDir(), "atomic.txt"), "step=" + i);
                    if (i == 5 || i == 20 || i == 50 || i % 100 == 0) {
                        log("STEP " + i);
                    }
                    if (i == 20) {
                        log("READY_FOR_KILL mode=tx_stress step=" + i);
                    }
                    sleepMs(20);
                }
                log("STRESS_DONE");
            } catch (Throwable t) {
                log("STRESS_ERR " + t);
            }
        }).start();
    }

    private void runFileUnclosed(String token) {
        writeSynced(new File(getFilesDir(), "synced.txt"), token + "-base-synced");
        try {
            File f = new File(getFilesDir(), "unclosed.txt");
            BufferedOutputStream out = new BufferedOutputStream(new FileOutputStream(f), 8192);
            out.write((token + "-unclosed").getBytes(StandardCharsets.UTF_8));
            // Intentionally do NOT flush or close before SIGKILL
            log("READY_FOR_KILL mode=file_unclosed");
            sleepMs(60000);
            out.close();
        } catch (Throwable t) {
            log("FILE_UNCLOSED_ERR " + t);
        }
    }

    private void runFileTruncWindow(String token) {
        File f = new File(getFilesDir(), "overwrite_naive.txt");
        writeSynced(f, token + "-old");
        try {
            // Opening FileOutputStream without append truncates existing content to 0 bytes
            FileOutputStream out = new FileOutputStream(f);
            log("READY_FOR_KILL mode=file_trunc_window");
            sleepMs(60000);
            out.write((token + "-new").getBytes(StandardCharsets.UTF_8));
            out.close();
        } catch (Throwable t) {
            log("FILE_TRUNC_ERR " + t);
        }
    }
}
