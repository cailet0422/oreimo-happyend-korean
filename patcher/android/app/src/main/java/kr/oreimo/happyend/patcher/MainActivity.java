package kr.oreimo.happyend.patcher;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ContentResolver;
import android.content.DialogInterface;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.os.PowerManager;
import android.provider.DocumentsContract;
import android.provider.DocumentsContract.Document;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 내 여동생이 이렇게 귀여울 리가 없어. 해피엔드 (PS3, BLJS10238) 한국어 패치:
 * the original game (ISO, or a game folder) -> patched game folder BLJS10238_KO in a folder the user picks.
 */
public class MainActivity extends Activity {
    static final int REQ_ISO = 1, REQ_DIR = 2, REQ_OUT = 3, REQ_KEY = 4;
    static final String OCTET = "application/octet-stream";

    TextView srcView, statusView;
    Button isoBtn, dirBtn, patchBtn;
    ProgressBar bar;
    Uri srcUri;
    boolean srcIsTree;
    byte[] key;
    AlertDialog keyDialog;
    volatile boolean busy;
    final Handler ui = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        int pad = dp(20);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText("내 여동생이 이렇게 귀여울 리가 없어.\n해피엔드 한국어 패치 (PS3)");
        title.setTextSize(21);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.rgb(222, 40, 132));
        root.addView(title);

        TextView desc = new TextView(this);
        desc.setText("일본판 원본(BLJS10238)의 ISO 파일이나 게임 폴더(PS3_GAME이 들어 있는 폴더)를 고른 뒤 [패치]를 누르고, "
                + "패치된 게임 폴더를 만들 위치를 고르세요. 그 안에 " + Core.OUT_NAME + " 폴더가 만들어집니다.\n"
                + "원본은 바뀌지 않습니다. 여유 공간 약 6.5GB가 필요하며, 진행 중에는 앱을 닫지 마세요.");
        desc.setPadding(0, dp(12), 0, dp(16));
        root.addView(desc);

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        isoBtn = new Button(this);
        isoBtn.setText("원본 ISO 선택");
        dirBtn = new Button(this);
        dirBtn.setText("원본 게임 폴더 선택");
        row.addView(isoBtn, new LinearLayout.LayoutParams(0, -2, 1));
        row.addView(dirBtn, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(row);

        srcView = new TextView(this);
        srcView.setText("선택된 원본 없음");
        srcView.setPadding(0, dp(6), 0, dp(14));
        root.addView(srcView);

        patchBtn = new Button(this);
        patchBtn.setText("패치");
        patchBtn.setEnabled(false);
        patchBtn.setTextSize(18);
        root.addView(patchBtn);

        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(1000);
        bar.setPadding(0, dp(16), 0, 0);
        root.addView(bar, new LinearLayout.LayoutParams(-1, -2));

        statusView = new TextView(this);
        statusView.setText("대기 중");
        statusView.setGravity(Gravity.CENTER_HORIZONTAL);
        statusView.setPadding(0, dp(8), 0, dp(20));
        root.addView(statusView);

        TextView note = new TextView(this);
        note.setText("※ 암호화된 Redump ISO는 디스크 키(.dkey)가 필요합니다.\n"
                + "※ 만들어진 " + Core.OUT_NAME + " 폴더를 PS3 에뮬레이터에 게임 폴더로 추가하세요. "
                + "PC의 RPCS3나 PS3 실기(CFW/HEN, /dev_hdd0/GAMES)로 옮겨서 써도 됩니다.\n"
                + "※ PS3 실기에서는 아직 테스트되지 않았습니다.");
        note.setTextSize(13);
        note.setTextColor(Color.GRAY);
        root.addView(note);

        ScrollView sv = new ScrollView(this);
        sv.addView(root);
        setContentView(sv);

        isoBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                startActivityForResult(i, REQ_ISO);
            }
        });
        dirBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE), REQ_DIR);
            }
        });
        patchBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { prepare(); }
        });
    }

    int dp(int v) { return (int) (v * getResources().getDisplayMetrics().density + 0.5f); }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (res != RESULT_OK || data == null || data.getData() == null) return;
        Uri u = data.getData();
        if (req == REQ_ISO || req == REQ_DIR) {
            srcUri = u;
            srcIsTree = req == REQ_DIR;
            key = null;
            srcView.setText(srcIsTree ? "폴더: " + treeName(u) : "ISO: " + displayName(u));
            patchBtn.setEnabled(true);
            statusView.setText("준비됨");
            bar.setProgress(0);
        } else if (req == REQ_KEY) {
            byte[] k = null;
            try {
                InputStream in = getContentResolver().openInputStream(u);
                byte[] b = new byte[128];
                int n = 0, r;
                while (n < b.length && (r = in.read(b, n, b.length - n)) > 0) n += r;
                in.close();
                k = Core.keyFromFile(b, n);
            } catch (IOException ignored) {
            }
            if (keyDialog != null) keyDialog.dismiss();
            if (k == null) dialog("디스크 키", "디스크 키 파일을 읽을 수 없습니다.\n16진수 32자리 또는 16바이트 .dkey 파일이어야 합니다.");
            else checkKey(k);
        } else if (req == REQ_OUT) {
            chooseOut(u);
        }
    }

    String displayName(Uri u) {
        Cursor c = null;
        try {
            c = getContentResolver().query(u, new String[] { OpenableColumns.DISPLAY_NAME }, null, null, null);
            if (c != null && c.moveToFirst()) return c.getString(0);
        } catch (Exception ignored) {
        } finally {
            if (c != null) c.close();
        }
        return u.getLastPathSegment();
    }

    String treeName(Uri tree) {
        return displayName(DocumentsContract.buildDocumentUriUsingTree(tree, DocumentsContract.getTreeDocumentId(tree)));
    }

    void dialog(String t, String m) {
        new AlertDialog.Builder(this).setTitle(t).setMessage(m).setPositiveButton("확인", null).show();
    }

    // ------------------------------------------------------------------ source

    Core.Source openSource() throws IOException {
        if (srcIsTree) return new TreeSource(getContentResolver(), srcUri);
        final ParcelFileDescriptor pfd = getContentResolver().openFileDescriptor(srcUri, "r");
        if (pfd == null) throw new IOException("원본 파일을 열 수 없습니다.");
        final FileInputStream fin = new FileInputStream(pfd.getFileDescriptor());
        Core.IsoSource iso = new Core.IsoSource(fin.getChannel()) {
            @Override
            public void close() throws IOException {
                super.close();
                fin.close();
                pfd.close();
            }
        };
        if (iso.encrypted && key != null && !iso.setKey(key)) key = null;
        return iso;
    }

    /** [패치]: check the source (asking for the disc key of an encrypted ISO), then the output location. */
    void prepare() {
        Core.Source s = null;
        try {
            s = openSource();
            if (s instanceof Core.IsoSource && ((Core.IsoSource) s).encrypted && key == null) {
                askKey(null);
                return;
            }
        } catch (Exception ex) {
            dialog("원본을 열 수 없습니다", ex.getMessage() != null ? ex.getMessage() : ex.toString());
            return;
        } finally {
            closeQuietly(s);
        }
        askOut();
    }

    void askKey(String err) {
        final EditText box = new EditText(this);
        box.setHint("16진수 32자리");
        box.setSingleLine();
        box.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        keyDialog = new AlertDialog.Builder(this)
                .setTitle("디스크 키 필요")
                .setMessage((err != null ? err + "\n\n" : "")
                        + "암호화된 Redump ISO입니다. 디스크 키(.dkey 파일 또는 16진수 32자리)가 필요합니다.")
                .setView(box)
                .setPositiveButton("확인", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int w) {
                        byte[] k = Core.parseKey(box.getText().toString());
                        if (k == null) askKey("키는 16진수 32자리여야 합니다.");
                        else checkKey(k);
                    }
                })
                .setNeutralButton(".dkey 파일", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int w) {
                        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                        i.addCategory(Intent.CATEGORY_OPENABLE);
                        i.setType("*/*");
                        startActivityForResult(i, REQ_KEY);
                    }
                })
                .setNegativeButton("취소", null)
                .show();
    }

    void checkKey(byte[] k) {
        Core.Source s = null;
        try {
            key = k;
            s = openSource();
            if (key == null) {
                askKey("디스크 키가 이 ISO와 맞지 않습니다. 다시 확인하세요.");
                return;
            }
        } catch (Exception ex) {
            dialog("원본을 열 수 없습니다", String.valueOf(ex.getMessage()));
            return;
        } finally {
            closeQuietly(s);
        }
        askOut();
    }

    void askOut() {
        dialog2("저장 위치", "패치된 게임 폴더(" + Core.OUT_NAME + ")를 만들 위치를 고르세요.", new Runnable() {
            public void run() { startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE), REQ_OUT); }
        });
    }

    void dialog2(String t, String m, final Runnable ok) {
        new AlertDialog.Builder(this).setTitle(t).setMessage(m)
                .setPositiveButton("확인", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int w) { ok.run(); }
                })
                .setNegativeButton("취소", null).show();
    }

    static void closeQuietly(Core.Source s) {
        if (s != null) try { s.close(); } catch (Exception ignored) { }
    }

    // ------------------------------------------------------------------ output

    void chooseOut(final Uri tree) {
        try {
            ContentResolver cr = getContentResolver();
            String rootId = DocumentsContract.getTreeDocumentId(tree);
            final String[] existing = child(cr, tree, rootId, Core.OUT_NAME);
            if (existing != null && Document.MIME_TYPE_DIR.equals(existing[1])) {
                dialog2("덮어쓰기", Core.OUT_NAME + " 폴더가 이미 있습니다. 덮어쓸까요?", new Runnable() {
                    public void run() { start(tree, existing[0]); }
                });
                return;
            }
            Uri d = DocumentsContract.createDocument(cr, DocumentsContract.buildDocumentUriUsingTree(tree, rootId),
                    Document.MIME_TYPE_DIR, Core.OUT_NAME);
            if (d == null) throw new IOException("폴더를 만들 수 없습니다.");
            start(tree, DocumentsContract.getDocumentId(d));
        } catch (Exception ex) {
            dialog("저장 위치에 쓸 수 없습니다", String.valueOf(ex.getMessage()));
        }
    }

    /** {document id, mime type} of the child named `name`, or null. */
    static String[] child(ContentResolver cr, Uri tree, String parentId, String name) {
        for (String[] c : children(cr, tree, parentId)) if (c[1].equals(name)) return new String[] { c[0], c[2] };
        return null;
    }

    /** Children of a document: {id, name, mime, size}. */
    static List<String[]> children(ContentResolver cr, Uri tree, String parentId) {
        List<String[]> out = new ArrayList<String[]>();
        Cursor c = cr.query(DocumentsContract.buildChildDocumentsUriUsingTree(tree, parentId),
                new String[] { Document.COLUMN_DOCUMENT_ID, Document.COLUMN_DISPLAY_NAME, Document.COLUMN_MIME_TYPE,
                        Document.COLUMN_SIZE }, null, null, null);
        if (c == null) return out;
        try {
            while (c.moveToNext())
                out.add(new String[] { c.getString(0), c.getString(1), c.getString(2), c.isNull(3) ? "0" : c.getString(3) });
        } finally {
            c.close();
        }
        return out;
    }

    /** Writes the game folder into a document tree, creating folders and files as needed. */
    static class TreeSink implements Core.Sink {
        final ContentResolver cr;
        final Uri tree;
        final Map<String, String> dirs = new HashMap<String, String>();

        TreeSink(ContentResolver cr, Uri tree, String rootId) {
            this.cr = cr;
            this.tree = tree;
            dirs.put("", rootId);
        }

        String dir(String path) throws IOException {
            String id = dirs.get(path);
            if (id != null) return id;
            int s = path.lastIndexOf('/');
            String parent = dir(s < 0 ? "" : path.substring(0, s)), name = path.substring(s + 1);
            String[] c = child(cr, tree, parent, name);
            if (c != null && Document.MIME_TYPE_DIR.equals(c[1])) id = c[0];
            else {
                Uri u = DocumentsContract.createDocument(cr, DocumentsContract.buildDocumentUriUsingTree(tree, parent),
                        Document.MIME_TYPE_DIR, name);
                if (u == null) throw new IOException("폴더를 만들 수 없습니다: " + path);
                id = DocumentsContract.getDocumentId(u);
            }
            dirs.put(path, id);
            return id;
        }

        public OutputStream create(String path) throws IOException {
            int s = path.lastIndexOf('/');
            String parent = dir(s < 0 ? "" : path.substring(0, s)), name = path.substring(s + 1);
            String[] c = child(cr, tree, parent, name);
            Uri u;
            if (c != null && !Document.MIME_TYPE_DIR.equals(c[1])) u = DocumentsContract.buildDocumentUriUsingTree(tree, c[0]);
            else {
                u = DocumentsContract.createDocument(cr, DocumentsContract.buildDocumentUriUsingTree(tree, parent), OCTET, name);
                if (u == null) throw new IOException("파일을 만들 수 없습니다: " + path);
            }
            OutputStream o = cr.openOutputStream(u, "wt");
            if (o == null) throw new IOException("파일에 쓸 수 없습니다: " + path);
            return new BufferedOutputStream(o, 1 << 20);
        }
    }

    /** A game folder picked as a document tree (the folder holding PS3_GAME, or PS3_GAME itself). */
    static class TreeSource extends Core.Source {
        final ContentResolver cr;
        final Uri tree;
        ParcelFileDescriptor pfd;
        FileInputStream fin;
        FileChannel ch;
        Core.Entry cur;

        TreeSource(ContentResolver cr, Uri tree) throws IOException {
            this.cr = cr;
            this.tree = tree;
            String rootId = DocumentsContract.getTreeDocumentId(tree);
            boolean hasGame = false, isGame = false, isUsrdir = false;
            for (String[] c : children(cr, tree, rootId)) {
                if (c[1].equalsIgnoreCase("PS3_GAME")) hasGame = true;
                if (c[1].equalsIgnoreCase("USRDIR")) isGame = true;
                if (c[1].equalsIgnoreCase("EBOOT.BIN")) isUsrdir = true;
            }
            if (isUsrdir) throw new IOException("USRDIR 폴더가 아니라 게임 폴더(PS3_GAME이 들어 있는 폴더)를 선택하세요.");
            walk(rootId, hasGame || !isGame ? "" : "PS3_GAME/");
            if (find("PS3_GAME/USRDIR/EBOOT.BIN") == null)
                throw new IOException("PS3 게임 폴더가 아닙니다.\n게임 폴더(PS3_GAME이 들어 있는 폴더)를 선택하세요.");
        }

        void walk(String id, String path) {
            for (String[] c : children(cr, tree, id)) {
                if (Document.MIME_TYPE_DIR.equals(c[2])) walk(c[0], path + c[1] + "/");
                else {
                    Core.Entry e = new Core.Entry();
                    e.path = path + c[1];
                    e.size = Long.parseLong(c[3]);
                    e.handle = DocumentsContract.buildDocumentUriUsingTree(tree, c[0]);
                    add(e);
                }
            }
        }

        public void readAt(Core.Entry e, long off, byte[] buf, int n) throws IOException {
            if (cur != e) {
                close();
                pfd = cr.openFileDescriptor((Uri) e.handle, "r");
                if (pfd == null) throw new IOException("파일을 열 수 없습니다: " + e.path);
                fin = new FileInputStream(pfd.getFileDescriptor());
                ch = fin.getChannel();
                cur = e;
            }
            ByteBuffer bb = ByteBuffer.wrap(buf, 0, n);
            while (bb.hasRemaining())
                if (ch.read(bb, off + bb.position()) < 0) throw new IOException("파일을 읽을 수 없습니다: " + e.path);
        }

        public void close() throws IOException {
            cur = null;
            if (ch != null) ch.close();
            if (fin != null) fin.close();
            if (pfd != null) pfd.close();
            ch = null;
            fin = null;
            pfd = null;
        }
    }

    // ------------------------------------------------------------------ run

    void start(final Uri tree, final String outId) {
        busy = true;
        isoBtn.setEnabled(false);
        dirBtn.setEnabled(false);
        patchBtn.setEnabled(false);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        final PowerManager.WakeLock wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "oihe:patch");
        wl.acquire(3 * 60 * 60 * 1000L);
        new Thread(new Runnable() {
            public void run() {
                String err = null;
                Core.Source src = null;
                InputStream patch = null;
                try {
                    src = openSource();
                    patch = new BufferedInputStream(getAssets().open(Core.PATCH_NAME), 1 << 16);
                    final int[] last = { -1 };
                    final String[] lastMsg = { "" };
                    Core.run(src, patch, new TreeSink(getContentResolver(), tree, outId), new Core.Report() {
                        public void on(final String msg, final double frac) {
                            final int pm = (int) Math.max(0, Math.min(1000, frac * 1000));
                            if (pm == last[0] && msg.equals(lastMsg[0])) return;
                            last[0] = pm;
                            lastMsg[0] = msg;
                            ui.post(new Runnable() {
                                public void run() {
                                    statusView.setText(msg + " " + pm / 10 + "%");
                                    bar.setProgress(pm);
                                }
                            });
                        }
                    });
                } catch (Throwable t) {
                    err = t.getMessage() != null ? t.getMessage() : t.toString();
                } finally {
                    closeQuietly(src);
                    if (patch != null) try { patch.close(); } catch (IOException ignored) { }
                    if (wl.isHeld()) wl.release();
                }
                final String e = err;
                ui.post(new Runnable() {
                    public void run() {
                        busy = false;
                        isoBtn.setEnabled(true);
                        dirBtn.setEnabled(true);
                        patchBtn.setEnabled(true);
                        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                        if (e == null) {
                            statusView.setText("완료!");
                            dialog("패치 완료", "패치된 게임 폴더 " + Core.OUT_NAME + "가 만들어졌습니다.\n\n"
                                    + "PS3 에뮬레이터에 이 폴더를 게임으로 추가하세요.");
                        } else {
                            statusView.setText("실패");
                            dialog("패치 실패", e);
                        }
                    }
                });
            }
        }).start();
    }

    @Override
    public void onBackPressed() {
        if (busy) {
            dialog("패치 중", "패치가 끝날 때까지 기다려 주세요.");
            return;
        }
        super.onBackPressed();
    }
}
