import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.stream.*;

import kr.oreimo.happyend.patcher.Core;

/**
 * Desktop check of the app's patch code (Core.java, unchanged):
 *   java CoreTest <iso | game folder> <patch> <out folder> [key hex]
 */
public class CoreTest {
    static class FolderSource extends Core.Source {
        RandomAccessFile cur; Core.Entry curE;

        FolderSource(File root) throws IOException {
            Path r = root.toPath();
            try (Stream<Path> s = Files.walk(r)) {
                for (Path p : (Iterable<Path>) s.filter(Files::isRegularFile).sorted()::iterator) {
                    Core.Entry e = new Core.Entry();
                    e.path = r.relativize(p).toString().replace('\\', '/');
                    e.size = Files.size(p);
                    e.handle = p.toFile();
                    add(e);
                }
            }
        }

        public void readAt(Core.Entry e, long off, byte[] buf, int n) throws IOException {
            if (curE != e) { if (cur != null) cur.close(); cur = new RandomAccessFile((File) e.handle, "r"); curE = e; }
            cur.seek(off);
            cur.readFully(buf, 0, n);
        }

        public void close() throws IOException { if (cur != null) cur.close(); }
    }

    public static void main(String[] a) throws Exception {
        File in = new File(a[0]);
        Core.Source src;
        if (in.isDirectory()) src = new FolderSource(in);
        else {
            Core.IsoSource iso = new Core.IsoSource(FileChannel.open(in.toPath()));
            if (iso.encrypted) {
                byte[] k = a.length > 3 ? Core.parseKey(a[3]) : null;
                if (k == null || !iso.setKey(k)) { System.out.println("KEY"); System.exit(2); }
            }
            src = iso;
        }
        final File out = new File(a[2]);
        long t = System.currentTimeMillis();
        final int[] last = { -1 };
        try (InputStream p = new BufferedInputStream(new FileInputStream(a[1]), 1 << 16)) {
            Core.run(src, p, path -> {
                File f = new File(out, path);
                f.getParentFile().mkdirs();
                return new BufferedOutputStream(new FileOutputStream(f), 1 << 20);
            }, (m, f) -> { int pc = (int) (f * 10); if (pc != last[0]) { last[0] = pc; System.out.println(pc * 10 + "% " + m); } });
        } catch (IOException ex) {
            System.out.println("ERROR " + ex.getMessage());
            System.exit(1);
        } finally {
            src.close();
        }
        System.out.println("OK in " + (System.currentTimeMillis() - t) / 1000 + "s");
    }
}
