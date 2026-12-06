// Android SPP peer used for Phase C2b.
//
// Launch with adb (output: adb logcat -s WCPSPP):
//   am start -S -n de.wcp.spptest/.Main -e mode pair    -e addr <Golf>
//   am start -S -n de.wcp.spptest/.Main -e mode sdp     -e addr <Golf>
//   am start -S -n de.wcp.spptest/.Main -e mode connect -e addr <Golf>
//            [-e uuid iap2|spp|<uuid> | -e channel N] [-e secure 0|1] [-e seconds S] [-e send none|<hex>]
//
// connect opens RFCOMM, logs received bytes as hex, and sends at 3 s and 10 s.
// Default payload: ASCII "WCP-AND-TEST\n". No further payload is sent.
package de.wcp.spptest;

import android.app.Activity;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothSocket;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Bundle;
import android.os.Handler;
import android.os.ParcelUuid;
import android.os.Parcelable;
import android.util.Log;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.Method;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.UUID;

public class Main extends Activity {
    static final String TAG = "WCPSPP";
    static final UUID IAP2 = UUID.fromString("00000000-deca-fade-deca-deafdecacaff");
    static final UUID SPP = UUID.fromString("00001101-0000-1000-8000-00805f9b34fb");

    TextView view;
    Handler ui;
    final SimpleDateFormat fmt = new SimpleDateFormat("HH:mm:ss.SSS", Locale.ROOT);

    void log(final String s) {
        Log.i(TAG, s);
        final String line = fmt.format(new Date()) + " " + s + "\n";
        ui.post(new Append(view, line));
    }

    static String hex(byte[] b, int n) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < n; i++) sb.append(String.format("%02X ", b[i] & 0xff));
        return sb.toString().trim();
    }

    static String ascii(byte[] b, int n) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < n; i++) { int c = b[i] & 0xff; sb.append(c >= 0x20 && c < 0x7f ? (char) c : '.'); }
        return sb.toString();
    }

    static byte[] parseHex(String s) {
        s = s.replace(" ", "").replace(":", "");
        byte[] out = new byte[s.length() / 2];
        for (int i = 0; i < out.length; i++) out[i] = (byte) Integer.parseInt(s.substring(2 * i, 2 * i + 2), 16);
        return out;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        ui = new Handler();
        view = new TextView(this);
        view.setTextSize(11);
        ScrollView sv = new ScrollView(this);
        sv.addView(view);
        setContentView(sv);
        final Intent in = getIntent();
        new Thread(new Worker(this, in)).start();
    }

    String extra(Intent in, String k, String d) { String v = in.getStringExtra(k); return v == null ? d : v; }

    void work(Intent in) throws Exception {
        String mode = extra(in, "mode", "connect");
        String addr = extra(in, "addr", "").toUpperCase(Locale.ROOT);
        BluetoothAdapter ad = BluetoothAdapter.getDefaultAdapter();
        if (ad == null) { log("Bluetooth unavailable"); return; }
        if (!ad.isEnabled()) {
            log("Enabling Bluetooth");
            ad.enable();
            for (int i = 0; i < 100 && !ad.isEnabled(); i++) Thread.sleep(100);
        }
        log("Adapter " + ad.getAddress() + " enabled=" + ad.isEnabled() + " mode " + mode);
        if (!BluetoothAdapter.checkBluetoothAddress(addr)) { log("Missing or invalid address: " + addr); return; }
        ad.cancelDiscovery();
        BluetoothDevice dev = ad.getRemoteDevice(addr);
        log("Device " + addr + " Name " + dev.getName() + " bond state " + dev.getBondState() + " (10=none, 11=bonding, 12=bonded)");
        if (mode.equals("pair")) pair(dev);
        else if (mode.equals("sdp")) sdp(dev);
        else connect(in, dev);
    }

    void pair(BluetoothDevice dev) throws Exception {
        if (dev.getBondState() == BluetoothDevice.BOND_BONDED) { log("Already bonded"); return; }
        log("createBond " + dev.createBond());
        for (int i = 0; i < 600 && dev.getBondState() != BluetoothDevice.BOND_BONDED; i++) {
            Thread.sleep(100);
            if (i % 50 == 0) log("Bond state " + dev.getBondState());
        }
        log("Bonding finished " + dev.getBondState());
    }

    void sdp(final BluetoothDevice dev) throws Exception {
        UuidReceiver r = new UuidReceiver(this, dev.getAddress());
        registerReceiver(r, new IntentFilter(BluetoothDevice.ACTION_UUID));
        log("fetchUuidsWithSdp " + dev.fetchUuidsWithSdp());
        synchronized (r) { if (!r.done) r.wait(30000); }
        unregisterReceiver(r);
        if (!r.done) log("No SDP response in 30 s");
    }

    // Named classes avoid invokedynamic on Android 19.
    // The historical javac 21/d8 combination rejected anonymous classes here.
    static final class Append implements Runnable {
        final TextView v; final String s;
        Append(TextView v, String s) { this.v = v; this.s = s; }
        public void run() { v.append(s); }
    }

    static final class Worker implements Runnable {
        final Main m; final Intent in;
        Worker(Main m, Intent in) { this.m = m; this.in = in; }
        public void run() {
            try { m.work(in); } catch (Throwable t) { m.log("ERROR: " + t); }
            m.log("Finished");
        }
    }

    static final class Reader implements Runnable {
        final Main m; final InputStream is; final int[] rx;
        Reader(Main m, InputStream is, int[] rx) { this.m = m; this.is = is; this.rx = rx; }
        public void run() {
            byte[] buf = new byte[1024];
            try {
                int n;
                while ((n = is.read(buf)) >= 0) {
                    rx[0]++; rx[1] += n;
                    m.log("RX #" + rx[0] + " " + n + " bytes: " + hex(buf, n) + "  |" + ascii(buf, n) + "|");
                }
                m.log("RX ended (peer closed)");
            } catch (Exception e) { m.log("RX stopped: " + e.getMessage()); }
        }
    }

    static final class UuidReceiver extends BroadcastReceiver {
        final Main m;
        final String addr;
        boolean done;
        UuidReceiver(Main m, String addr) { this.m = m; this.addr = addr; }
        @Override
        public void onReceive(Context c, Intent i) {
            BluetoothDevice d = i.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
            if (d == null || !d.getAddress().equals(addr)) return;
            Parcelable[] u = i.getParcelableArrayExtra(BluetoothDevice.EXTRA_UUID);
            m.log("SDP: " + (u == null ? 0 : u.length) + " UUIDs");
            if (u != null) for (Parcelable p : u) m.log("  " + ((ParcelUuid) p).getUuid());
            synchronized (this) { done = true; notifyAll(); }
        }
    }

    void connect(Intent in, BluetoothDevice dev) throws Exception {
        String u = extra(in, "uuid", "iap2");
        String ch = in.getStringExtra("channel");
        boolean secure = !extra(in, "secure", "1").equals("0");
        int seconds = Integer.parseInt(extra(in, "seconds", "60"));
        String send = extra(in, "send", "");
        byte[] payload = send.equals("none") ? new byte[0] : send.isEmpty() ? "WCP-AND-TEST\n".getBytes("US-ASCII") : parseHex(send);
        BluetoothSocket s;
        if (ch != null) {
            String m = secure ? "createRfcommSocket" : "createInsecureRfcommSocket";
            Method meth = dev.getClass().getMethod(m, int.class);
            s = (BluetoothSocket) meth.invoke(dev, Integer.parseInt(ch));
            log("Socket on channel " + ch + " (" + (secure ? "secure" : "insecure") + ")");
        } else {
            UUID uuid = u.equals("iap2") ? IAP2 : u.equals("spp") ? SPP : UUID.fromString(u);
            s = secure ? dev.createRfcommSocketToServiceRecord(uuid) : dev.createInsecureRfcommSocketToServiceRecord(uuid);
            log("Socket for UUID " + uuid + " (" + (secure ? "secure" : "insecure") + ")");
        }
        log("Connecting...");
        s.connect();
        log("RFCOMM connected");
        final InputStream is = s.getInputStream();
        final OutputStream os = s.getOutputStream();
        final int[] rx = {0, 0};
        Thread reader = new Thread(new Reader(this, is, rx));
        reader.start();
        long t0 = System.currentTimeMillis();
        int sent = 0;
        if (payload.length > 0) {
            for (long at : new long[] {3000, 10000}) {
                long w = t0 + at - System.currentTimeMillis();
                if (w > 0) reader.join(w);
                if (!reader.isAlive()) break;
                os.write(payload);
                os.flush();
                sent++;
                log("TX #" + sent + " " + payload.length + " bytes: " + hex(payload, payload.length));
            }
        }
        long rest = t0 + seconds * 1000L - System.currentTimeMillis();
        if (rest > 0) reader.join(rest);
        s.close();
        reader.join(2000);
        log("Connection ended: RX " + rx[0] + " packets/" + rx[1] + " bytes, TX " + sent);
    }
}
