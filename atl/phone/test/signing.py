#!/usr/bin/env python3
"""atl-app's signature check against Google's apksigner, on files made and signed here.
  signing.py [APKSIGNER]      apksigner from the path or an Android SDK; keytool from any JDK
Each case: what apksigner says, then what atl-app says. The same signer, or both refuse; where atl-app refuses a good
file on purpose (a form it can't check) the case says so."""
import importlib.machinery, importlib.util, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader('atl_app', str(here.parent / 'atl-app'))
atl = importlib.util.module_from_spec(importlib.util.spec_from_loader('atl_app', loader)); loader.exec_module(atl)
tools = sorted(Path(os.environ.get('ANDROID_HOME') or Path.home() / 'Android/Sdk').glob('build-tools/*/apksigner'))
APKSIGNER = sys.argv[1] if len(sys.argv) > 1 else shutil.which('apksigner') or (str(tools[-1]) if tools else None)
if not APKSIGNER or not shutil.which('keytool'):
    sys.exit('needs apksigner and keytool')
bad = 0


def run(*a):
    return subprocess.run(a, capture_output=True, text=True)


def key(store, alias, *kind):
    r = run('keytool', '-genkeypair', '-keystore', store, '-storepass', 'fixture', '-keypass', 'fixture', '-alias', alias,
            '-dname', f'CN={alias}', '-validity', '3000', *kind)
    assert r.returncode == 0, r.stderr
    return ['--ks', store, '--ks-key-alias', alias, '--ks-pass', 'pass:fixture']


def sign(out, src, *args, min_sdk=24):
    r = run(APKSIGNER, 'sign', '--min-sdk-version', str(min_sdk), '--out', out, *args, src)
    assert r.returncode == 0, f'{out}: {r.stderr}'
    return out


def google(path):
    r = run(APKSIGNER, 'verify', '--print-certs', '--min-sdk-version', '29', '--max-sdk-version', '34', path)
    if r.returncode:
        return None
    return sorted(set(re.findall(r'certificate SHA-256 digest: ([0-9a-f]{64})', r.stdout)))


def ours(path):
    try:
        return atl.signer(path), ''
    except atl.Problem as e:
        return None, str(e)


def case(name, path, stricter=False):
    global bad
    a, (b, why) = google(path), ours(path)
    if a is None:
        ok, said = b is None, 'both refuse'
    elif b is None:
        ok, said = stricter, f'apksigner accepts, atl-app refuses: {why}'
    else:
        ok, said = b in a and not stricter, 'same signer' if b in a else 'DIFFERENT signer'
    bad += not ok
    print(f"{'ok ' if ok else 'bad'}  {name}: {said}")


with tempfile.TemporaryDirectory() as t:
    os.chdir(t)
    with zipfile.ZipFile('plain.apk', 'w') as z:
        # a manifest apksigner can read its minimum version from is not needed: it is told with --min-sdk-version
        z.writestr('AndroidManifest.xml', b'\x03\x00\x08\x00\x08\x00\x00\x00')
        z.writestr('classes.dex', os.urandom(3 << 20))
        z.writestr('res/a.txt', 'a')
    keys = {n: key(f'{t}/{n}.p12', n, *k) for n, k in {
        'rsa2048': ('-keyalg', 'RSA', '-keysize', '2048'), 'rsa4096': ('-keyalg', 'RSA', '-keysize', '4096'),
        'ec256': ('-keyalg', 'EC', '-groupname', 'secp256r1'), 'ec384': ('-keyalg', 'EC', '-groupname', 'secp384r1'),
        'dsa': ('-keyalg', 'DSA', '-keysize', '2048'), 'other': ('-keyalg', 'RSA', '-keysize', '2048')}.items()}
    v = lambda one, two, three: ['--v1-signing-enabled', str(one).lower(), '--v2-signing-enabled', str(two).lower(),
                                 '--v3-signing-enabled', str(three).lower(), '--v4-signing-enabled', 'false']
    for n in ('rsa2048', 'rsa4096', 'ec256', 'ec384', 'dsa'):
        case(f'{n}, v2 and v3', sign(f'{n}.apk', 'plain.apk', *keys[n], *v(True, True, True)))
    case('v2 only', sign('v2.apk', 'plain.apk', *keys['rsa2048'], *v(False, True, False)))
    case('v3 only', sign('v3.apk', 'plain.apk', *keys['rsa2048'], *v(False, False, True), min_sdk=28))
    case('v1 only (too old a scheme for us)', sign('v1.apk', 'plain.apk', *keys['rsa2048'], *v(True, False, False)), stricter=True)
    case('two signers', sign('two.apk', 'plain.apk', *keys['rsa2048'], '--next-signer', *keys['other'], *v(True, True, False)), stricter=True)
    r = run(APKSIGNER, 'rotate', '--out', 'lineage', '--old-signer', *keys['rsa2048'], '--new-signer', *keys['other'])
    assert r.returncode == 0, r.stderr
    both = [*keys['rsa2048'], '--next-signer', *keys['other'], '--lineage', 'lineage', *v(True, True, True)]
    case('changed key, v3', sign('rot.apk', 'plain.apk', *both, '--rotation-min-sdk-version', '28'))
    case('changed key, v3.1 (not checked by us)', sign('rot31.apk', 'plain.apk', *both, '--rotation-min-sdk-version', '33'), stricter=True)
    good = Path('rsa2048.apk').read_bytes()
    directory = good.rfind(b'PK\x01\x02', 0, good.rfind(b'PK\x05\x06'))
    eocd = good.rfind(b'PK\x05\x06')
    cd = int.from_bytes(good[eocd + 16:eocd + 20], 'little')
    start = cd - int.from_bytes(good[cd - 24:cd - 16], 'little') - 8  # the signing block
    for name, at in (('a byte changed in a file', 1000), ('a byte changed in the directory', directory + 20),
                     ('a byte changed in the end record', len(good) - 3)):
        b = bytearray(good); b[at] ^= 1; Path('broken.apk').write_bytes(b); case(name, 'broken.apk')
    pairs, at = [], start + 8
    while at < cd - 24:
        n = int.from_bytes(good[at:at + 8], 'little')
        pairs.append(good[at:at + 8 + n]); at += 8 + n
    kept = b''.join(p for p in pairs if int.from_bytes(p[8:12], 'little') != 0xf05368c0)
    v3 = good.index(next(p for p in pairs if int.from_bytes(p[8:12], 'little') == 0xf05368c0))
    b = bytearray(good); b[v3 + 60] ^= 1; Path('broken.apk').write_bytes(b)
    case('a byte changed in the v3 signed data', 'broken.apk')
    size = (len(kept) + 24).to_bytes(8, 'little')
    block = size + kept + size + b'APK Sig Block 42'
    end = bytearray(good[eocd:]); end[16:20] = (start + len(block)).to_bytes(4, 'little')
    Path('broken.apk').write_bytes(good[:start] + block + good[cd:eocd] + bytes(end))
    case('the v3 signature cut out, leaving v2', 'broken.apk')
    Path('broken.apk').write_bytes(good + b'x'); case('a byte added at the end', 'broken.apk')
    Path('broken.apk').write_bytes(good[:len(good) // 2]); case('cut in half', 'broken.apk')
    case('unsigned', 'plain.apk')
sys.exit(1 if bad else 0)
