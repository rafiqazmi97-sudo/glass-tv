# Adds JAKIM prayer times for Sabak Bernam under the Glass TV clock. Run from the repo root.
import pathlib

src = pathlib.Path("launcher/app/src/main/java/com/gathin/tvhome")

java = r'''package com.gathin.tvhome;

import android.app.Activity;
import android.content.SharedPreferences;
import android.view.ViewGroup;
import android.widget.TextView;
import org.json.JSONObject;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.Scanner;

final class Solat {
    private static TextView view;
    private static boolean busy;

    static void show(final Activity a) {
        ViewGroup block = a.findViewById(R.id.leftBlock);
        if (block == null) return;
        if (view == null || view.getParent() != block) {
            view = new TextView(a);
            view.setTextColor(0xFFFFFFFF);
            view.setTextSize(16);
            view.setShadowLayer(6, 0, 1, 0xCC000000);
            view.setPadding(0, 16, 0, 0);
            block.addView(view);
            tick(a, view);
        } else update(a);
    }

    private static void tick(final Activity a, final TextView v) {
        if (v != view || a.isDestroyed()) return;
        update(a);
        v.postDelayed(() -> tick(a, v), 60000);
    }

    private static void update(final Activity a) {
        final String today = new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
        final SharedPreferences p = a.getSharedPreferences("solat", 0);
        boolean fresh = today.equals(p.getString("date", ""));
        view.setText(fresh ? p.getString("text", "") : "Waktu solat: memuatkan...");
        if (fresh || busy) return;
        busy = true;
        // Selangor moves from three zones to one per district on 1 Jan 2027.
        final String zone = today.compareTo("2027-01-01") >= 0 ? "SGR06" : "SGR02";
        new Thread(() -> {
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(
                        "https://www.e-solat.gov.my/index.php?r=esolatApi/takwimsolat&period=today&zone=" + zone).openConnection();
                c.setConnectTimeout(10000);
                c.setReadTimeout(10000);
                String body;
                try (InputStream in = c.getInputStream(); Scanner s = new Scanner(in, "UTF-8")) {
                    body = s.useDelimiter("\\A").next();
                }
                JSONObject t = new JSONObject(body).getJSONArray("prayerTime").getJSONObject(0);
                String text = "Subuh " + hm(t, "fajr") + "   Zohor " + hm(t, "dhuhr") + "   Asar " + hm(t, "asr")
                        + "   Maghrib " + hm(t, "maghrib") + "   Isyak " + hm(t, "isha");
                p.edit().putString("date", today).putString("text", text).apply();
                a.runOnUiThread(() -> view.setText(text));
            } catch (Exception e) {
                android.util.Log.w("TvHome.Solat", e.toString());
            } finally {
                busy = false;
            }
        }).start();
    }

    private static String hm(JSONObject t, String key) throws Exception {
        String[] x = t.getString(key).split(":");
        int h = Integer.parseInt(x[0]) % 12;
        return (h == 0 ? 12 : h) + ":" + x[1];
    }
}
'''

(src / "Solat.java").write_text(java)
main = src / "MainActivity.java"
code = main.read_text()
hook = "super.onResume();\n"
start = code.index("protected void onResume()")
at = code.index(hook, start) + len(hook)
main.write_text(code[:at] + "        Solat.show(this);\n" + code[at:])
print("Waktu solat added")
