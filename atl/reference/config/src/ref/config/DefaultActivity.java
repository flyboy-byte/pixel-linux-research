package ref.config;

/** Activity without android:configChanges. */
public class DefaultActivity extends BaseConfigActivity {
    @Override protected String scenario() { return "config-default"; }
    @Override protected String prefix() { return "C"; }
}
