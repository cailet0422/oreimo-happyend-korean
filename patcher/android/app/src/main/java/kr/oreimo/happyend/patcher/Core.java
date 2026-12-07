package kr.oreimo.happyend.patcher;

import java.io.Closeable;
import java.io.DataInputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.FileChannel;
import java.nio.charset.Charset;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.zip.Inflater;
import java.util.zip.InflaterInputStream;

import javax.crypto.Cipher;
import javax.crypto.spec.SecretKeySpec;

/**
 * The patcher without its user interface (plain Java: used by the app and by the desktop test).
 * Same steps as patcher/OreImoKoPatcher.cs; the patch format is described in tools/mkpatch.py.
 */
public final class Core {
    public static final String PATCH_NAME = "oihe_ko.patch";
    public static final String OUT_NAME = "BLJS10238_KO";
    static final String MAGIC = "OIHEKO01";
    static final Charset UTF8 = Charset.forName("UTF-8");

    public interface Report { void on(String msg, double frac); }

    /** Where the patched game folder goes: creates the file (and its folders) for a path like PS3_GAME/USRDIR/x. */
    public interface Sink { OutputStream create(String path) throws IOException; }

    public static class Entry {
        public String path;
        public long size;
        public final List<long[]> extents = new ArrayList<long[]>();
        public Object handle;          // the source's own reference (a file, a document uri)
    }

    /** A game: a disc image or a game folder. */
    public abstract static class Source implements Closeable {
        public final Map<String, Entry> files = new HashMap<String, Entry>();
        public final List<Entry> order = new ArrayList<Entry>();

        public abstract void readAt(Entry e, long off, byte[] buf, int n) throws IOException;

        protected void add(Entry e) {
            String k = e.path.toLowerCase(Locale.ROOT);
            Entry old = files.get(k);
            if (old != null) { old.size += e.size; old.extents.addAll(e.extents); return; }
            files.put(k, e);
            order.add(e);
        }

        public Entry find(String path) { return files.get(path.toLowerCase(Locale.ROOT)); }

        public void close() throws IOException { }
    }

    /** PS3 disc ISO: Joliet tree; a Redump image is AES-128-CBC per sector outside its plain regions. */
    public static class IsoSource extends Source {
        static final int S = 2048;
        final FileChannel ch;
        final List<long[]> plain = new ArrayList<long[]>();
        Cipher ecb;
        public final boolean encrypted;

        public IsoSource(FileChannel ch) throws IOException {
            this.ch = ch;
            byte[] hdr = raw(0, 1);
            int n = be32(hdr, 0);
            if (n < 1 || n > 64) throw new IOException("PS3 디스크 이미지가 아닙니다.");
            for (int i = 0; i < n; i++)
                plain.add(new long[] { be32(hdr, 8 + 8 * i) & 0xffffffffL, be32(hdr, 12 + 8 * i) & 0xffffffffL });
            byte[] svd = raw(17, 1);
            if (!(svd[0] == 2 && new String(svd, 1, 5, "US-ASCII").equals("CD001") && svd[88] == '%' && svd[89] == '/'))
                throw new IOException("PS3 디스크 이미지가 아닙니다 (Joliet 정보 없음).");
            walk(le32(svd, 156 + 2), le32(svd, 156 + 10), "");
            Entry eboot = find("PS3_GAME/USRDIR/EBOOT.BIN");
            if (eboot == null) throw new IOException("PS3 게임 디스크 이미지가 아닙니다.");
            encrypted = !isSce(raw(eboot.extents.get(0)[0], 1));
        }

        static boolean isSce(byte[] b) { return b[0] == 'S' && b[1] == 'C' && b[2] == 'E' && b[3] == 0; }

        static int be32(byte[] b, int o) { return ((b[o] & 255) << 24) | ((b[o + 1] & 255) << 16) | ((b[o + 2] & 255) << 8) | (b[o + 3] & 255); }

        static long le32(byte[] b, int o) {
            return ((b[o] & 255L) | ((b[o + 1] & 255L) << 8) | ((b[o + 2] & 255L) << 16) | ((b[o + 3] & 255L) << 24));
        }

        /** Set the disc key; false if it does not decrypt this image. */
        public boolean setKey(byte[] key) throws IOException {
            try {
                ecb = Cipher.getInstance("AES/ECB/NoPadding");
                ecb.init(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"));
            } catch (Exception ex) {
                throw new IOException("AES를 사용할 수 없습니다: " + ex);
            }
            byte[] b = new byte[S];
            readAt(find("PS3_GAME/USRDIR/EBOOT.BIN"), 0, b, S);
            if (isSce(b)) return true;
            ecb = null;
            return false;
        }

        byte[] raw(long lba, int n) throws IOException {
            byte[] b = new byte[n * S];
            readFully(lba * S, b, n * S);
            return b;
        }

        void readFully(long pos, byte[] b, int n) throws IOException {
            ByteBuffer bb = ByteBuffer.wrap(b, 0, n);
            while (bb.hasRemaining()) {
                int r = ch.read(bb, pos + bb.position());
                if (r < 0) throw new IOException("디스크 이미지를 읽을 수 없습니다 (파일이 잘렸거나 손상됨).");
            }
        }

        void walk(long lba, long size, String path) throws IOException {
            byte[] d = raw(lba, (int) ((size + S - 1) / S));
            int i = 0;
            while (i < size) {
                int l = d[i] & 255;
                if (l == 0) { i = (i / S + 1) * S; continue; }
                long elba = le32(d, i + 2), esz = le32(d, i + 10);
                int flags = d[i + 25] & 255, nl = d[i + 32] & 255;
                if (!(nl == 1 && (d[i + 33] == 0 || d[i + 33] == 1))) {
                    String name = new String(d, i + 33, nl, "UTF-16BE");
                    int semi = name.indexOf(';');
                    if (semi >= 0) name = name.substring(0, semi);
                    String p = path.length() > 0 ? path + "/" + name : name;
                    if ((flags & 2) != 0) walk(elba, esz, p);
                    else {
                        Entry e = new Entry();
                        e.path = p;
                        e.size = esz;
                        e.extents.add(new long[] { elba, esz });
                        add(e);
                    }
                }
                i += l;
            }
        }

        boolean isPlain(long lba) {
            for (long[] r : plain) if (lba >= r[0] && lba <= r[1]) return true;
            return false;
        }

        byte[] sec = new byte[0], dec = new byte[0];

        public void readAt(Entry e, long off, byte[] buf, int n) throws IOException {
            int done = 0;
            long base = 0;
            for (long[] x : e.extents) {
                long lba = x[0], esz = x[1];
                while (done < n && off < base + esz) {
                    long o = off - base;
                    int k = (int) Math.min(n - done, esz - o);
                    long s0 = o / S;
                    int skip = (int) (o - s0 * S);
                    int cnt = (skip + k + S - 1) / S;
                    sectors(lba + s0, cnt);
                    System.arraycopy(sec, skip, buf, done, k);
                    done += k;
                    off += k;
                }
                base += esz;
            }
            if (done != n) throw new IOException("디스크 이미지를 읽을 수 없습니다 (파일 손상).");
        }

        void sectors(long lba, int cnt) throws IOException {
            int len = cnt * S;
            if (sec.length < len) { sec = new byte[len]; dec = new byte[len]; }
            readFully(lba * S, sec, len);
            if (ecb == null) return;
            // AES-128-CBC per sector, IV = sector number (big endian): ECB-decrypt, then chain by hand
            try {
                ecb.doFinal(sec, 0, len, dec, 0);
            } catch (Exception ex) {
                throw new IOException("복호화 오류: " + ex);
            }
            for (int k = 0; k < cnt; k++) {
                long s = lba + k;
                if (isPlain(s)) continue;
                int b0 = k * S;
                for (int j = 8; j < 16; j++) dec[b0 + j] ^= (byte) (s >> (8 * (15 - j)));
                for (int j = 16; j < S; j++) dec[b0 + j] ^= sec[b0 + j - 16];
                System.arraycopy(dec, b0, sec, b0, S);
            }
        }

        public void close() throws IOException { ch.close(); }
    }

    // ------------------------------------------------------------------ patch

    public static class PFile {
        public String path;
        public long osize, nsize;
        public byte[] osha, nsha;
        public int[] kind, count, arg;
    }

    public static class Header {
        public int blk;
        public final List<PFile> files = new ArrayList<PFile>();
    }

    static ByteBuffer le(DataInputStream in, int n) throws IOException {
        byte[] b = new byte[n];
        in.readFully(b);
        return ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN);
    }

    /** Reads the header and leaves `in` at the start of the deflate data. */
    public static Header readHeader(InputStream raw) throws IOException {
        DataInputStream in = new DataInputStream(raw);
        byte[] m = new byte[8];
        in.readFully(m);
        if (!new String(m, "US-ASCII").equals(MAGIC)) throw new IOException("패치 데이터가 손상되었습니다.");
        Header h = new Header();
        ByteBuffer b = le(in, 8);
        h.blk = b.getInt();
        int n = b.getInt();
        for (int i = 0; i < n; i++) {
            PFile f = new PFile();
            int ln = le(in, 2).getShort() & 0xffff;
            byte[] p = new byte[ln];
            in.readFully(p);
            f.path = new String(p, UTF8);
            f.osize = le(in, 8).getLong();
            f.osha = new byte[20]; in.readFully(f.osha);
            f.nsize = le(in, 8).getLong();
            f.nsha = new byte[20]; in.readFully(f.nsha);
            int k = le(in, 4).getInt();
            ByteBuffer ob = le(in, k * 9);
            f.kind = new int[k]; f.count = new int[k]; f.arg = new int[k];
            for (int j = 0; j < k; j++) { f.kind[j] = ob.get() & 255; f.count[j] = ob.getInt(); f.arg[j] = ob.getInt(); }
            h.files.add(f);
        }
        return h;
    }

    static boolean skip(String path) { return path.toUpperCase(Locale.ROOT).startsWith("PS3_UPDATE/"); }

    static String base(String p) { return p.substring(p.lastIndexOf('/') + 1); }

    static Set<String> patchedSet(Header h) {
        Set<String> s = new HashSet<String>();
        for (PFile f : h.files) s.add(f.path.toLowerCase(Locale.ROOT));
        return s;
    }

    /** Bytes the patched game folder takes. */
    public static long neededBytes(Source src, Header h) {
        Set<String> patched = patchedSet(h);
        long need = 0;
        for (PFile f : h.files) need += f.nsize;
        for (Entry e : src.order) if (!skip(e.path) && !patched.contains(e.path.toLowerCase(Locale.ROOT))) need += e.size;
        return need;
    }

    static void readFully(InputStream in, byte[] b, int n) throws IOException {
        int got = 0;
        while (got < n) {
            int k = in.read(b, got, n - got);
            if (k < 0) throw new EOFException("패치 데이터를 읽을 수 없습니다 (손상).");
            got += k;
        }
    }

    static MessageDigest sha1() throws IOException {
        try { return MessageDigest.getInstance("SHA-1"); } catch (Exception ex) { throw new IOException(ex.toString()); }
    }

    /** Check the originals, copy the other files, rebuild the patched ones (patch: positioned at the start). */
    public static void run(Source src, InputStream patch, Sink sink, Report report) throws IOException {
        Header h = readHeader(patch);
        Set<String> patched = patchedSet(h);
        long total = 0, done = 0;
        for (PFile f : h.files) total += f.osize + f.nsize;
        for (Entry e : src.order) if (!skip(e.path) && !patched.contains(e.path.toLowerCase(Locale.ROOT))) total += e.size;
        byte[] buf = new byte[1 << 22];
        int lastPc = -1;

        // 1) the original files
        for (PFile f : h.files) {
            Entry e = src.find(f.path);
            if (e == null) throw new IOException("원본 게임 파일이 없습니다: " + f.path);
            MessageDigest sha = sha1();
            for (long off = 0; off < e.size; ) {
                int n = (int) Math.min(buf.length, e.size - off);
                src.readAt(e, off, buf, n);
                sha.update(buf, 0, n);
                off += n;
                done += n;
                report.on("원본 확인 중... " + base(f.path), (double) done / total);
            }
            byte[] d = sha.digest();
            if (e.size == f.nsize && Arrays.equals(d, f.nsha))
                throw new IOException("이미 한국어 패치가 적용된 게임입니다.\n일본어 원본 게임을 선택하세요.");
            if (e.size != f.osize || !Arrays.equals(d, f.osha))
                throw new IOException("원본 게임 파일과 내용이 다릅니다: " + e.path
                        + "\n\n일본판 원본(BLJS10238, 게임 업데이트 미적용) 덤프가 필요합니다.\n파일이 손상되었거나 다른 버전일 수 있습니다.");
            done += f.osize - e.size;
        }

        // 2) copy everything else
        for (Entry e : src.order) {
            if (skip(e.path) || patched.contains(e.path.toLowerCase(Locale.ROOT))) continue;
            OutputStream o = sink.create(e.path);
            try {
                for (long off = 0; off < e.size; ) {
                    int n = (int) Math.min(buf.length, e.size - off);
                    src.readAt(e, off, buf, n);
                    o.write(buf, 0, n);
                    off += n;
                    done += n;
                    report.on("복사 중... " + base(e.path), (double) done / total);
                }
            } finally {
                o.close();
            }
        }

        // 3) rebuild the patched files
        InflaterInputStream data = new InflaterInputStream(patch, new Inflater(true), 1 << 16);
        for (PFile f : h.files) {
            Entry e = src.find(f.path);
            long written = 0;
            MessageDigest sha = sha1();
            OutputStream o = sink.create(e.path);
            try {
                for (int i = 0; i < f.kind.length; i++) {
                    long left = Math.min((long) f.count[i] * h.blk, f.nsize - written);
                    long off = (long) f.arg[i] * h.blk;
                    while (left > 0) {
                        int n = (int) Math.min(left, buf.length);
                        if (f.kind[i] == 0) { src.readAt(e, off, buf, n); off += n; }
                        else if (f.kind[i] == 1) readFully(data, buf, n);
                        else Arrays.fill(buf, 0, n, (byte) 0);
                        o.write(buf, 0, n);
                        sha.update(buf, 0, n);
                        written += n;
                        left -= n;
                        done += n;
                        report.on("패치 적용 중... " + base(f.path), (double) done / total);
                    }
                }
            } finally {
                o.close();
            }
            if (written != f.nsize || !Arrays.equals(sha.digest(), f.nsha))
                throw new IOException("결과 파일 검증에 실패했습니다: " + f.path);
        }
        report.on("완료!", 1);
    }

    // ------------------------------------------------------------------ disc key

    /** Disc key from text: 32 hex digits (spaces allowed); null if it is not one. */
    public static byte[] parseKey(String s) {
        if (s == null) return null;
        s = s.replaceAll("[\\s:-]", "");
        if (s.length() != 32) return null;
        byte[] k = new byte[16];
        for (int i = 0; i < 16; i++) {
            int hi = Character.digit(s.charAt(2 * i), 16), lo = Character.digit(s.charAt(2 * i + 1), 16);
            if (hi < 0 || lo < 0) return null;
            k[i] = (byte) (hi * 16 + lo);
        }
        return k;
    }

    /** Disc key from the bytes of a .dkey file: 16 raw bytes or 32 hex digits. */
    public static byte[] keyFromFile(byte[] b, int n) {
        if (n == 16) return Arrays.copyOf(b, 16);
        return parseKey(new String(b, 0, n, Charset.forName("US-ASCII")).trim());
    }
}
