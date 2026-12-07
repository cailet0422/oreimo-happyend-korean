"""Release files, in release/:

  OreImoKoPatcher.exe             Windows GUI patcher (the patch embedded)
  OreImoKoPatcher.apk             Android patcher (the patch as an asset)
  oreimo_happyend_ko_xdelta.zip   per-file xdelta3 patches + apply_xdelta.sh (macOS / Linux)
  README_KR.txt                   offline guide (patcher/README_KR.txt)

  python tools/release.py [--no-patch] [exe] [apk] [xdelta]

Without --no-patch the block patch (patcher/oihe_ko.patch) is rebuilt from the ISO and the
build first (tools/mkpatch.py). With no target named, all three are made.
"""
import glob
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkpatch
import ps3disc

ROOT = mkpatch.ROOT
PATCHER = os.path.join(ROOT, 'patcher')
REL = os.path.join(ROOT, 'release')
PATCH = mkpatch.OUT
CSC = r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
JAVA_HOME = r'C:\Program Files\Java\jdk-21'
GRADLE_VER = '9.9.1'
XDELTA_ZIP = 'oreimo_happyend_ko_xdelta.zip'


def sha1(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def build_exe():
    subprocess.run([CSC, '-nologo', '-target:winexe', '-codepage:65001', '-optimize+',
                    '-resource:oihe_ko.patch,oihe_ko.patch', '-out:OreImoKoPatcher.exe', 'OreImoKoPatcher.cs'],
                   cwd=PATCHER, check=True)
    shutil.copy(os.path.join(PATCHER, 'OreImoKoPatcher.exe'), os.path.join(REL, 'OreImoKoPatcher.exe'))
    print('OreImoKoPatcher.exe', os.path.getsize(os.path.join(REL, 'OreImoKoPatcher.exe')), 'bytes')


def build_apk():
    """Gradle refuses a project path with non-ASCII characters on Windows: build a copy in %TEMP%.
    Needs patcher/android/local.properties (sdk.dir with build-tools 36) and, for a signed APK,
    keystore.properties + the keystore (both kept out of git)."""
    d = os.path.join(PATCHER, 'android')
    shutil.copy(PATCH, os.path.join(d, 'app', 'src', 'main', 'assets', 'oihe_ko.patch'))
    gradle = glob.glob(os.path.join(os.path.expanduser('~'), '.gradle', 'wrapper', 'dists', f'gradle-{GRADLE_VER}-bin',
                                    '*', f'gradle-{GRADLE_VER}', 'bin', 'gradle.bat'))[0]
    env = dict(os.environ, JAVA_HOME=JAVA_HOME)
    tmp = tempfile.mkdtemp(prefix='oihe_apk_')
    try:
        shutil.copytree(os.path.join(d, 'app'), os.path.join(tmp, 'app'), ignore=shutil.ignore_patterns('build'))
        for f in os.listdir(d):
            if os.path.isfile(os.path.join(d, f)):
                shutil.copy(os.path.join(d, f), tmp)
        subprocess.run([gradle, '--offline', '--no-daemon', '-q', 'assembleRelease'], cwd=tmp, env=env, check=True)
        apk = os.path.join(tmp, 'app', 'build', 'outputs', 'apk', 'release', 'app-release.apk')
        if not os.path.exists(apk):
            raise SystemExit('no signed APK: patcher/android/keystore.properties missing?')
        shutil.copy(apk, os.path.join(REL, 'OreImoKoPatcher.apk'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('OreImoKoPatcher.apk', os.path.getsize(os.path.join(REL, 'OreImoKoPatcher.apk')), 'bytes')


def build_xdelta():
    """One xdelta3 patch per changed file (original file from the ISO -> file of the build),
    files.txt (path, original size, original SHA-1, patched SHA-1) and the apply script."""
    import pyxdelta
    with open(PATCH, 'rb') as p:
        _, files = mkpatch.read_patch(p)
    src = ps3disc.Iso(mkpatch.ORIG)
    tmp = tempfile.mkdtemp(prefix='oihe_xd_')
    out = os.path.join(REL, XDELTA_ZIP)
    try:
        manifest = []
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for path, osz, osha, nsz, nsha, ops in files:
                orig = os.path.join(tmp, 'orig')
                with open(orig, 'wb') as o:
                    for b in src.open(path):
                        o.write(b)
                new = os.path.join(tmp, 'new')          # pyxdelta needs ASCII paths
                shutil.copy(os.path.join(mkpatch.NEW, path), new)
                xd = os.path.join(tmp, 'patch.xdelta')
                assert pyxdelta.run(orig, new, xd), path
                chk = os.path.join(tmp, 'check')
                assert pyxdelta.decode(orig, xd, chk), path
                assert sha1(chk) == nsha.hex(), f'xdelta verification failed: {path}'
                z.write(xd, f'xdelta/{path}.xdelta', zipfile.ZIP_STORED)
                manifest.append(f'{path}\t{osz}\t{osha.hex()}\t{nsha.hex()}\n')
                print(f'xdelta {path}: {os.path.getsize(xd):,} bytes')
            z.writestr('files.txt', ''.join(manifest))
            for f in ('apply_xdelta.sh', 'README.txt'):
                info = zipfile.ZipInfo(f, (2026, 1, 1, 0, 0, 0))
                info.external_attr = (0o755 if f.endswith('.sh') else 0o644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, open(os.path.join(PATCHER, 'xdelta', f), 'rb').read())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(XDELTA_ZIP, os.path.getsize(out), 'bytes')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    targets = args or ['exe', 'apk', 'xdelta']
    os.makedirs(REL, exist_ok=True)
    if '--no-patch' not in sys.argv:
        mkpatch.main()
    for t in targets:
        {'exe': build_exe, 'apk': build_apk, 'xdelta': build_xdelta}[t]()
    shutil.copy(os.path.join(PATCHER, 'README_KR.txt'), os.path.join(REL, 'README_KR.txt'))
    print()
    for f in sorted(os.listdir(REL)):
        p = os.path.join(REL, f)
        print(f'{f}: {os.path.getsize(p):,} bytes  SHA-1 {sha1(p)}')


if __name__ == '__main__':
    main()
