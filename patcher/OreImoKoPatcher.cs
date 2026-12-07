// 내 여동생이 이렇게 귀여울 리가 없어 해피엔드 (PS3, BLJS10238) 한국어 패치 - GUI patcher
// Build: csc /target:winexe /codepage:65001 /resource:oihe_ko.patch,oihe_ko.patch /out:OreImoKoPatcher.exe OreImoKoPatcher.cs
//
// Input : the original game as a disc ISO (decrypted, or Redump with its .dkey disc key) or an
//         extracted game folder (the folder holding PS3_GAME).
// Output: a patched game folder BLJS10238_KO next to the input (PS3_UPDATE is left out).
// Patch format: see tools/mkpatch.py.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

abstract class GameSource : IDisposable
{
    public class Entry { public string Path; public long Size; public List<long[]> Extents = new List<long[]>(); public string Full; }
    public readonly Dictionary<string, Entry> Files = new Dictionary<string, Entry>();
    public readonly List<Entry> Order = new List<Entry>();
    public abstract void ReadAt(Entry e, long off, byte[] buf, int n);
    public virtual void Dispose() { }

    protected void Add(Entry e)
    {
        Entry old;
        if (Files.TryGetValue(e.Path.ToLowerInvariant(), out old)) { old.Size += e.Size; old.Extents.AddRange(e.Extents); return; }
        Files[e.Path.ToLowerInvariant()] = e;
        Order.Add(e);
    }

    public Entry Find(string path) { Entry e; return Files.TryGetValue(path.ToLowerInvariant(), out e) ? e : null; }
}

class FolderSource : GameSource
{
    FileStream cur; Entry curE;

    public FolderSource(string root)
    {
        if (!Directory.Exists(Path.Combine(root, "PS3_GAME"))) throw new Exception("PS3_GAME 폴더가 없습니다.");
        root = Path.GetFullPath(root).TrimEnd('\\', '/');
        foreach (var f in Directory.GetFiles(root, "*", SearchOption.AllDirectories))
        {
            var e = new Entry { Path = f.Substring(root.Length + 1).Replace('\\', '/'), Size = new FileInfo(f).Length, Full = f };
            Add(e);
        }
    }

    public override void ReadAt(Entry e, long off, byte[] buf, int n)
    {
        if (curE != e) { if (cur != null) cur.Dispose(); cur = new FileStream(e.Full, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16); curE = e; }
        cur.Position = off;
        Patcher.ReadFull(cur, buf, 0, n);
    }

    public override void Dispose() { if (cur != null) cur.Dispose(); }
}

class IsoSource : GameSource
{
    const int S = 2048;
    readonly FileStream f;
    readonly List<long[]> plain = new List<long[]>();
    ICryptoTransform ecb;
    public bool Encrypted;

    public IsoSource(string path)
    {
        f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16);
        var hdr = Raw(0, 1);
        int n = BE32(hdr, 0);
        if (n < 1 || n > 64) throw new Exception("PS3 디스크 이미지가 아닙니다.");
        for (int i = 0; i < n; i++) plain.Add(new long[] { (uint)BE32(hdr, 8 + 8 * i), (uint)BE32(hdr, 12 + 8 * i) });
        var svd = Raw(17, 1);
        if (!(svd[0] == 2 && Encoding.ASCII.GetString(svd, 1, 5) == "CD001" && svd[88] == '%' && svd[89] == '/'))
            throw new Exception("PS3 디스크 이미지가 아닙니다 (Joliet 정보 없음).");
        Walk(LE32(svd, 156 + 2), LE32(svd, 156 + 10), "");
        var eboot = Find("PS3_GAME/USRDIR/EBOOT.BIN");
        if (eboot == null) throw new Exception("PS3 게임 디스크 이미지가 아닙니다.");
        Encrypted = !IsSce(Raw(eboot.Extents[0][0], 1));
    }

    static bool IsSce(byte[] b) { return b[0] == 'S' && b[1] == 'C' && b[2] == 'E' && b[3] == 0; }

    /// <summary>Set the disc key; false if it does not decrypt the image.</summary>
    public bool SetKey(byte[] key)
    {
        var aes = new AesCryptoServiceProvider { Mode = CipherMode.ECB, Padding = PaddingMode.None, Key = key };
        ecb = aes.CreateDecryptor();
        var e = Find("PS3_GAME/USRDIR/EBOOT.BIN");
        var b = new byte[S];
        ReadAt(e, 0, b, S);
        if (IsSce(b)) return true;
        ecb = null;
        return false;
    }

    static int BE32(byte[] b, int o) { return (b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]; }
    static long LE32(byte[] b, int o) { return (uint)(b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)); }

    byte[] Raw(long lba, int n)
    {
        var b = new byte[n * S];
        f.Position = lba * S;
        Patcher.ReadFull(f, b, 0, b.Length);
        return b;
    }

    void Walk(long lba, long size, string path)
    {
        var d = Raw(lba, (int)((size + S - 1) / S));
        int i = 0;
        while (i < size)
        {
            int l = d[i];
            if (l == 0) { i = (i / S + 1) * S; continue; }
            long elba = LE32(d, i + 2), esz = LE32(d, i + 10);
            int flags = d[i + 25], nl = d[i + 32];
            if (!(nl == 1 && (d[i + 33] == 0 || d[i + 33] == 1)))
            {
                string name = Encoding.BigEndianUnicode.GetString(d, i + 33, nl);
                int semi = name.IndexOf(';'); if (semi >= 0) name = name.Substring(0, semi);
                string p = path.Length > 0 ? path + "/" + name : name;
                if ((flags & 2) != 0) Walk(elba, esz, p);
                else { var e = new Entry { Path = p, Size = esz }; e.Extents.Add(new long[] { elba, esz }); Add(e); }
            }
            i += l;
        }
    }

    bool IsPlain(long lba) { foreach (var r in plain) if (lba >= r[0] && lba <= r[1]) return true; return false; }

    byte[] sec = new byte[0], dec = new byte[0];

    /// <summary>n bytes from the file at off (a whole multiple of sectors except at the end).</summary>
    public override void ReadAt(Entry e, long off, byte[] buf, int n)
    {
        int done = 0;
        long baseOff = 0;
        foreach (var x in e.Extents)
        {
            long lba = x[0], esz = x[1];
            while (done < n && off < baseOff + esz)
            {
                long o = off - baseOff;
                int k = (int)Math.Min(n - done, esz - o);
                long s0 = o / S;
                int skip = (int)(o - s0 * S);
                int cnt = (int)((skip + k + S - 1) / S);
                ReadSectors(lba + s0, cnt);
                Buffer.BlockCopy(sec, skip, buf, done, k);
                done += k; off += k;
            }
            baseOff += esz;
        }
        if (done != n) throw new Exception("디스크 이미지를 읽을 수 없습니다(파일 손상).");
    }

    void ReadSectors(long lba, int cnt)
    {
        int len = cnt * S;
        if (sec.Length < len) { sec = new byte[len]; dec = new byte[len]; }
        f.Position = lba * S;
        Patcher.ReadFull(f, sec, 0, len);
        if (ecb == null) return;
        // AES-128-CBC per sector, IV = sector number (big endian): ECB-decrypt, then chain by hand
        ecb.TransformBlock(sec, 0, len, dec, 0);
        for (int k = 0; k < cnt; k++)
        {
            long s = lba + k;
            if (IsPlain(s)) continue;
            int b0 = k * S;
            for (int j = 0; j < 16; j++) dec[b0 + j] ^= j < 8 ? (byte)0 : (byte)(s >> (8 * (15 - j)));
            for (int j = 16; j < S; j++) dec[b0 + j] ^= sec[b0 + j - 16];
            Buffer.BlockCopy(dec, b0, sec, b0, S);
        }
    }

    public override void Dispose() { f.Dispose(); }
}

static class Patcher
{
    public const string ResName = "oihe_ko.patch";
    public const string OutName = "BLJS10238_KO";
    const string Magic = "OIHEKO01";

    public class PFile { public string Path; public long OSize, NSize; public byte[] OSha, NSha; public List<int[]> Ops = new List<int[]>(); }

    public static void ReadFull(Stream s, byte[] b, int off, int n)
    {
        int got = 0;
        while (got < n)
        {
            int k = s.Read(b, off + got, n - got);
            if (k <= 0) throw new Exception("데이터를 읽을 수 없습니다(파일 손상).");
            got += k;
        }
    }

    public static string Hex(byte[] b) { var s = new StringBuilder(); foreach (var x in b) s.Append(x.ToString("x2")); return s.ToString(); }

    public static Stream OpenPatch()
    {
        string side = Path.Combine(Path.GetDirectoryName(Application.ExecutablePath), ResName);
        if (File.Exists(side)) return File.OpenRead(side);
        var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(ResName);
        if (s == null) throw new Exception("패치 데이터(" + ResName + ")를 찾을 수 없습니다.");
        return s;
    }

    public static List<PFile> ReadHeader(Stream p, out int blk)
    {
        var r = new BinaryReader(p);
        if (Encoding.ASCII.GetString(r.ReadBytes(8)) != Magic) throw new Exception("패치 데이터가 손상되었습니다.");
        blk = r.ReadInt32();
        int n = r.ReadInt32();
        var files = new List<PFile>();
        for (int i = 0; i < n; i++)
        {
            var f = new PFile();
            int ln = r.ReadUInt16();
            f.Path = Encoding.UTF8.GetString(r.ReadBytes(ln));
            f.OSize = r.ReadInt64(); f.OSha = r.ReadBytes(20);
            f.NSize = r.ReadInt64(); f.NSha = r.ReadBytes(20);
            int k = r.ReadInt32();
            for (int j = 0; j < k; j++) f.Ops.Add(new int[] { r.ReadByte(), r.ReadInt32(), r.ReadInt32() });
            files.Add(f);
        }
        return files;
    }

    static bool Skip(string path) { return path.StartsWith("PS3_UPDATE/", StringComparison.OrdinalIgnoreCase); }

    public static long NeededBytes(GameSource src)
    {
        int blk;
        List<PFile> files;
        using (var p = OpenPatch()) files = ReadHeader(p, out blk);
        var patched = new HashSet<string>();
        long need = 0;
        foreach (var f in files) { patched.Add(f.Path.ToLowerInvariant()); need += f.NSize; }
        foreach (var e in src.Order) if (!Skip(e.Path) && !patched.Contains(e.Path.ToLowerInvariant())) need += e.Size;
        return need;
    }

    /// <summary>Check the originals, copy the other files, rebuild the patched ones.</summary>
    public static void Run(GameSource src, string outDir, Action<string, double> report)
    {
        using (var p = OpenPatch())
        {
            int blk;
            var files = ReadHeader(p, out blk);
            var patched = new HashSet<string>();
            long total = 0, done = 0;
            foreach (var f in files) { patched.Add(f.Path.ToLowerInvariant()); total += f.OSize + f.NSize; }
            foreach (var e in src.Order) if (!Skip(e.Path) && !patched.Contains(e.Path.ToLowerInvariant())) total += e.Size;
            var buf = new byte[1 << 22];

            // 1) the original files
            foreach (var f in files)
            {
                var e = src.Find(f.Path);
                if (e == null) throw new Exception("원본 게임 파일이 없습니다: " + f.Path);
                using (var sha = SHA1.Create())
                {
                    for (long off = 0; off < e.Size; )
                    {
                        int n = (int)Math.Min(buf.Length, e.Size - off);
                        src.ReadAt(e, off, buf, n);
                        sha.TransformBlock(buf, 0, n, null, 0);
                        off += n; done += n;
                        report("원본 확인 중... " + f.Path.Substring(f.Path.LastIndexOf('/') + 1), (double)done / total);
                    }
                    sha.TransformFinalBlock(buf, 0, 0);
                    if (e.Size == f.NSize && Hex(sha.Hash) == Hex(f.NSha))
                        throw new Exception("이미 한국어 패치가 적용된 게임입니다.\n일본어 원본 게임을 선택하세요.");
                    if (e.Size != f.OSize || Hex(sha.Hash) != Hex(f.OSha))
                        throw new Exception("원본 게임 파일과 내용이 다릅니다: " + e.Path +
                            "\n\n일본판 원본(BLJS10238, 게임 업데이트 미적용) 덤프가 필요합니다.\n파일이 손상되었거나 다른 버전일 수 있습니다.");
                }
                done -= e.Size; done += f.OSize;
            }

            // 2) copy everything else
            foreach (var e in src.Order)
            {
                if (Skip(e.Path) || patched.Contains(e.Path.ToLowerInvariant())) continue;
                string dst = Path.Combine(outDir, e.Path.Replace('/', '\\'));
                Directory.CreateDirectory(Path.GetDirectoryName(dst));
                using (var o = new FileStream(dst, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
                    for (long off = 0; off < e.Size; )
                    {
                        int n = (int)Math.Min(buf.Length, e.Size - off);
                        src.ReadAt(e, off, buf, n);
                        o.Write(buf, 0, n);
                        off += n; done += n;
                        report("복사 중... " + e.Path.Substring(e.Path.LastIndexOf('/') + 1), (double)done / total);
                    }
            }

            // 3) rebuild the patched files
            using (var data = new DeflateStream(p, CompressionMode.Decompress))
                foreach (var f in files)
                {
                    var e = src.Find(f.Path);
                    string dst = Path.Combine(outDir, e.Path.Replace('/', '\\'));
                    Directory.CreateDirectory(Path.GetDirectoryName(dst));
                    long written = 0;
                    using (var o = new FileStream(dst, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
                    using (var sha = SHA1.Create())
                    {
                        foreach (var op in f.Ops)
                        {
                            long left = Math.Min((long)op[1] * blk, f.NSize - written);
                            long off = (long)op[2] * blk;
                            while (left > 0)
                            {
                                int n = (int)Math.Min(left, buf.Length);
                                if (op[0] == 0) { src.ReadAt(e, off, buf, n); off += n; }
                                else if (op[0] == 1) ReadFull(data, buf, 0, n);
                                else Array.Clear(buf, 0, n);
                                o.Write(buf, 0, n);
                                sha.TransformBlock(buf, 0, n, null, 0);
                                written += n; left -= n; done += n;
                                report("패치 적용 중... " + f.Path.Substring(f.Path.LastIndexOf('/') + 1), (double)done / total);
                            }
                        }
                        sha.TransformFinalBlock(buf, 0, 0);
                        if (written != f.NSize || Hex(sha.Hash) != Hex(f.NSha))
                            throw new Exception("결과 파일 검증에 실패했습니다: " + f.Path);
                    }
                }
            report("완료!", 1);
        }
    }

    /// <summary>Disc key from a .dkey file: 32 hex digits, or 16 raw bytes.</summary>
    public static byte[] ReadKey(string path)
    {
        var b = File.ReadAllBytes(path);
        if (b.Length == 16) return b;
        return ParseKey(Encoding.ASCII.GetString(b));
    }

    public static byte[] ParseKey(string s)
    {
        var hex = new StringBuilder();
        foreach (char c in s) if (Uri.IsHexDigit(c)) hex.Append(c);
        if (hex.Length != 32) return null;
        var k = new byte[16];
        for (int i = 0; i < 16; i++) k[i] = Convert.ToByte(hex.ToString(2 * i, 2), 16);
        return k;
    }

    /// <summary>Open the input; for an encrypted ISO the key comes from askKey (null = cancel).</summary>
    public static GameSource Open(string path, Func<IsoSource, byte[]> askKey)
    {
        if (Directory.Exists(path))
        {
            string root = path;
            string name = Path.GetFileName(path.TrimEnd('\\', '/'));
            if (name.Equals("PS3_GAME", StringComparison.OrdinalIgnoreCase)) root = Path.GetDirectoryName(path.TrimEnd('\\', '/'));
            else if (name.Equals("USRDIR", StringComparison.OrdinalIgnoreCase)) root = Path.GetDirectoryName(Path.GetDirectoryName(path.TrimEnd('\\', '/')));
            return new FolderSource(root);
        }
        var iso = new IsoSource(path);
        if (iso.Encrypted)
        {
            // a Redump image: its disc key, from a .dkey file next to it or from the user
            string dir = Path.GetDirectoryName(Path.GetFullPath(path));
            var cands = new List<string> { Path.ChangeExtension(path, ".dkey") };
            cands.AddRange(Directory.GetFiles(dir, "*.dkey"));
            foreach (var c in cands)
            {
                if (!File.Exists(c)) continue;
                var k = ReadKey(c);
                if (k != null && iso.SetKey(k)) return iso;
            }
            while (true)
            {
                var k = askKey(iso);
                if (k == null) { iso.Dispose(); return null; }
                if (iso.SetKey(k)) return iso;
            }
        }
        return iso;
    }

    public static string OutDirFor(string input)
    {
        string p = Path.GetFullPath(input).TrimEnd('\\', '/');
        string name = Path.GetFileName(p);
        if (Directory.Exists(p))
        {
            if (name.Equals("PS3_GAME", StringComparison.OrdinalIgnoreCase)) p = Path.GetDirectoryName(p);
            else if (name.Equals("USRDIR", StringComparison.OrdinalIgnoreCase)) p = Path.GetDirectoryName(Path.GetDirectoryName(p));
        }
        return Path.Combine(Path.GetDirectoryName(p), OutName);
    }
}

class KeyForm : Form
{
    public byte[] Key;
    public KeyForm(string iso)
    {
        Text = "디스크 키 필요";
        Font = new Font("Malgun Gothic", 9.5f);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        ClientSize = new Size(470, 170);
        var msg = new Label { Left = 14, Top = 12, Width = 445, Height = 54,
            Text = "암호화된 Redump ISO입니다. 디스크 키(.dkey 파일, 16진수 32자리)가 필요합니다.\n.dkey 파일을 고르거나 키를 직접 입력하세요." };
        var box = new TextBox { Left = 14, Top = 72, Width = 350 };
        var file = new Button { Text = ".dkey 파일...", Left = 370, Top = 70, Width = 88, Height = 27 };
        var ok = new Button { Text = "확인", Left = 280, Top = 120, Width = 85, Height = 30 };
        var cancel = new Button { Text = "취소", Left = 373, Top = 120, Width = 85, Height = 30, DialogResult = DialogResult.Cancel };
        Controls.AddRange(new Control[] { msg, box, file, ok, cancel });
        AcceptButton = ok; CancelButton = cancel;
        file.Click += delegate {
            using (var d = new OpenFileDialog { Filter = "디스크 키 (*.dkey;*.key;*.txt)|*.dkey;*.key;*.txt|모든 파일 (*.*)|*.*",
                                                InitialDirectory = Path.GetDirectoryName(Path.GetFullPath(iso)) })
                if (d.ShowDialog(this) == DialogResult.OK) { Key = Patcher.ReadKey(d.FileName); if (Key != null) { DialogResult = DialogResult.OK; Close(); } }
        };
        ok.Click += delegate {
            Key = Patcher.ParseKey(box.Text);
            if (Key == null) { MessageBox.Show(this, "키는 16진수 32자리여야 합니다.", Text); return; }
            DialogResult = DialogResult.OK; Close();
        };
    }
}

class PatcherForm : Form
{
    TextBox srcBox;
    Button isoBtn, dirBtn, patchBtn;
    ProgressBar bar;
    Label status;
    volatile bool busy;
    const string Title = "내 여동생이 이렇게 귀여울 리가 없어 해피엔드 한국어 패치";

    PatcherForm()
    {
        Text = Title;
        Font = new Font("Malgun Gothic", 9.5f);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        ClientSize = new Size(560, 236);
        StartPosition = FormStartPosition.CenterScreen;
        AllowDrop = true;

        var title = new Label { Text = "내 여동생이 이렇게 귀여울 리가 없어 해피엔드 (PS3, BLJS10238) 한국어 패치", Left = 16, Top = 14, Width = 530, Height = 22,
                                Font = new Font("Malgun Gothic", 10.5f, FontStyle.Bold) };
        var hint = new Label { Text = "일본판 원본 ISO 또는 게임 폴더(PS3_GAME이 든 폴더)를 고르거나 이 창에 끌어다 놓은 뒤\n[패치]를 누르세요. 원본은 바뀌지 않고, 옆에 " + Patcher.OutName + " 폴더가 만들어집니다.",
                               Left = 16, Top = 40, Width = 530, Height = 36 };
        srcBox = new TextBox { Left = 16, Top = 84, Width = 344, ReadOnly = true };
        isoBtn = new Button { Text = "ISO 선택...", Left = 366, Top = 82, Width = 88, Height = 27 };
        dirBtn = new Button { Text = "폴더 선택...", Left = 458, Top = 82, Width = 88, Height = 27 };
        patchBtn = new Button { Text = "패치", Left = 16, Top = 120, Width = 530, Height = 34, Enabled = false,
                                Font = new Font("Malgun Gothic", 10.5f, FontStyle.Bold) };
        bar = new ProgressBar { Left = 16, Top = 166, Width = 530, Height = 18, Maximum = 1000 };
        status = new Label { Left = 16, Top = 194, Width = 530, Height = 36, Text = "대기 중" };
        Controls.AddRange(new Control[] { title, hint, srcBox, isoBtn, dirBtn, patchBtn, bar, status });

        isoBtn.Click += delegate {
            using (var d = new OpenFileDialog { Filter = "PS3 ISO (*.iso)|*.iso|모든 파일 (*.*)|*.*", Title = "원본 ISO 선택" })
                if (d.ShowDialog(this) == DialogResult.OK) SetSource(d.FileName);
        };
        dirBtn.Click += delegate {
            using (var d = new FolderBrowserDialog { Description = "원본 게임 폴더(PS3_GAME 폴더가 들어 있는 폴더)를 선택하세요." })
                if (d.ShowDialog(this) == DialogResult.OK) SetSource(d.SelectedPath);
        };
        DragEnter += (s, e) => { if (e.Data.GetDataPresent(DataFormats.FileDrop)) e.Effect = DragDropEffects.Copy; };
        DragDrop += (s, e) => { var f = (string[])e.Data.GetData(DataFormats.FileDrop); if (f.Length > 0) SetSource(f[0]); };
        patchBtn.Click += delegate { Start(); };
        FormClosing += (s, e) => { if (busy && MessageBox.Show(this, "패치 중입니다. 정말 종료할까요?", Text, MessageBoxButtons.YesNo) != DialogResult.Yes) e.Cancel = true; };
    }

    public void SetSource(string path)
    {
        if (busy) return;
        srcBox.Text = path;
        patchBtn.Enabled = File.Exists(path) || Directory.Exists(path);
        status.Text = "준비됨";
        bar.Value = 0;
    }

    void Ui(Action a) { if (IsHandleCreated) BeginInvoke(a); }
    void Report(string msg, double frac) { Ui(() => { status.Text = msg; bar.Value = Math.Max(0, Math.Min(1000, (int)(frac * 1000))); }); }

    void Start()
    {
        string input = srcBox.Text;
        GameSource src;
        try
        {
            int tries = 0;
            src = Patcher.Open(input, iso => {
                if (tries++ > 0)
                    MessageBox.Show(this, "디스크 키가 이 ISO와 맞지 않습니다. 다시 확인하세요.", Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                using (var k = new KeyForm(input)) return k.ShowDialog(this) == DialogResult.OK ? k.Key : null;
            });
        }
        catch (Exception ex) { MessageBox.Show(this, ex.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error); return; }
        if (src == null) return;
        string outDir = Patcher.OutDirFor(input);
        if (Directory.Exists(outDir) && Directory.GetFileSystemEntries(outDir).Length > 0 &&
            MessageBox.Show(this, outDir + "\n폴더가 이미 있습니다. 덮어쓸까요?", Text, MessageBoxButtons.YesNo, MessageBoxIcon.Warning) != DialogResult.Yes)
        { src.Dispose(); return; }
        try
        {
            long need = Patcher.NeededBytes(src);
            var drive = new DriveInfo(Path.GetPathRoot(outDir));
            if (drive.AvailableFreeSpace < need &&
                MessageBox.Show(this, "저장 공간이 부족할 수 있습니다.\n필요: 약 " + (need >> 20).ToString("N0") + " MB, 남은 공간: " +
                                (drive.AvailableFreeSpace >> 20).ToString("N0") + " MB\n\n계속할까요?", Text, MessageBoxButtons.YesNo) != DialogResult.Yes)
            { src.Dispose(); return; }
        }
        catch (Exception) { }
        busy = true;
        patchBtn.Enabled = isoBtn.Enabled = dirBtn.Enabled = false;
        var t = new Thread(() =>
        {
            string err = null;
            try { Patcher.Run(src, outDir, Report); }
            catch (Exception ex) { err = ex.Message; }
            finally { src.Dispose(); }
            Ui(() =>
            {
                busy = false;
                patchBtn.Enabled = isoBtn.Enabled = dirBtn.Enabled = true;
                if (err == null)
                {
                    status.Text = "완료!";
                    MessageBox.Show(this, "패치가 완료되었습니다.\n\n" + outDir +
                        "\n\n· RPCS3: [File] → [Add Games]로 이 폴더를 추가하세요.\n· PS3 실기: 폴더를 /dev_hdd0/GAMES/ 에 복사해 webMAN/multiMAN으로 실행하세요.",
                        Text, MessageBoxButtons.OK, MessageBoxIcon.Information);
                }
                else
                {
                    status.Text = "실패";
                    MessageBox.Show(this, err, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
            });
        });
        t.IsBackground = true;
        t.Start();
    }

    [DllImport("kernel32.dll")] static extern bool AttachConsole(int pid);

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length >= 2 && args[0] == "--cli")
        {
            // test mode: OreImoKoPatcher.exe --cli <iso or folder> [out folder] [key hex]
            AttachConsole(-1);
            try
            {
                string key = args.Length > 3 ? args[3] : null;
                bool asked = false;      // the key on the command line is tried once
                var src = Patcher.Open(args[1], iso => { if (asked || key == null) return null; asked = true; return Patcher.ParseKey(key); });
                if (src == null) { Console.WriteLine("key needed"); return 2; }
                string outDir = args.Length > 2 && args[2] != "-" ? args[2] : Patcher.OutDirFor(args[1]);
                int last = -1;
                using (src)
                    Patcher.Run(src, outDir, (m, f) => { int pc = (int)(f * 100); if (pc != last) { last = pc; Console.WriteLine(pc + "% " + m); } });
                Console.WriteLine("OK " + outDir);
                return 0;
            }
            catch (Exception ex) { Console.WriteLine("ERROR " + ex.Message); return 1; }
        }
        Application.EnableVisualStyles();
        var form = new PatcherForm();
        if (args.Length > 0) form.Shown += delegate { form.SetSource(args[0]); };
        Application.Run(form);
        return 0;
    }
}
