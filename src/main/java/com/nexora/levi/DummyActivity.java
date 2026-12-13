package com.nexora.levi;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

public class DummyActivity extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        TextView t = new TextView(this);
        t.setText("Levi - builds libzeus_debug_dex.so. The .so is injected by the container APK.");
        setContentView(t);
    }
}
