package ref.config;

/** Activity declaring orientation|screenSize|smallestScreenSize|keyboardHidden. */
public class HandledActivity extends BaseConfigActivity {
    @Override protected String scenario() { return "config-handled"; }
    @Override protected String prefix() { return "H"; }
}
