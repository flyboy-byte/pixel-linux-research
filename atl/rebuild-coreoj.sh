#!/bin/bash
# Adds our changed classes of the Java library (../../atl-src/art_standalone/libcore, the TLS protocol methods of Android 10) to a copy
# of ART's core-oj, for tests without building all of ART. rebuild-patched.sh puts the result in the image. The jar is the same on the phone.
set -euo pipefail
src=$(cd "$(dirname "$0")/../../atl-src" && pwd); out=$src/coreoj-out; w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}; bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1); jar=$(ls -d "$sdk"/platforms/android-3[0-9] | sort -V | tail -1)/android.jar
s=$src/art_standalone/libcore/ojluni/src/main/java/javax/net/ssl; dir=$out/usr/lib/java/dex/art; mkdir -p "$dir" "$w/c" "$w/j"
docker run --rm --network none -u "$(id -u)" -v "$s:/s:ro" -v "$w:/w" -v "$jar:/android.jar:ro" atl-dev /usr/lib/jvm/java-17-openjdk/bin/javac -nowarn -source 8 -target 8 \
  -bootclasspath /android.jar -d /w/c /s/SSLParameters.java /s/SSLSocket.java /s/SSLEngine.java 2>&1 | grep -A3 error: || true
"$bt/d8" --min-api 29 --lib "$jar" --output "$w/j" "$w"/c/javax/net/ssl/*.class
docker run --rm --network none atl-test cat /usr/lib/java/dex/art/core-oj-hostdex.jar > "$w/old.jar"
# A class may be there only once, so the old ones are taken out of the old file's class list
python3 -I - "$w" "$dir/core-oj-hostdex.jar" <<'P'
import sys,zipfile,struct,zlib,hashlib
def without(dex,names):
    d=bytearray(dex); u=lambda o:struct.unpack_from('<I',d,o)[0]
    strings,types,size,defs=u(0x3c),u(0x44),u(0x60),u(0x64)
    def name(c):
        o=u(strings+4*u(types+4*u(defs+32*c)))
        while d[o]&0x80: o+=1
        return bytes(d[o+1:d.index(0,o+1)]).decode()
    def uleb(o):
        v=n=0
        while True:
            b=d[o]; v|=(b&0x7f)<<n; o+=1; n+=7
            if b<0x80: return v,o
    # the member lists of the classes that go become empty ones (four zeros, padded to fill the room)
    extra=0
    for c in range(size):
        if name(c) in names:
            start=o=u(defs+32*c+24); n=[]
            for _ in range(4): v,o=uleb(o); n.append(v)
            for _ in range(2*(n[0]+n[1])+3*(n[2]+n[3])): _,o=uleb(o)
            room=o-start; zeros=[1]*(room//4*4); extra+=room//4-1
            for k in range(room%4): zeros[k]+=1
            d[start:o]=b''.join(b'\x80'*(z-1)+b'\0' for z in zeros)
    keep=[bytes(d[defs+32*c:defs+32*c+32]) for c in range(size) if name(c) not in names]
    assert size-len(keep)==len(names),'classes not found'
    d[defs:defs+32*size]=b''.join(keep)+bytes(32*(size-len(keep))); struct.pack_into('<I',d,0x60,len(keep))
    m=u(0x34)
    for k in range(u(m)):
        if struct.unpack_from('<H',d,m+4+12*k)[0]==6: struct.pack_into('<I',d,m+4+12*k+4,len(keep))
        if struct.unpack_from('<H',d,m+4+12*k)[0]==0x2000: struct.pack_into('<I',d,m+4+12*k+4,u(m+4+12*k+4)+extra)
    d[12:32]=hashlib.sha1(d[32:]).digest(); struct.pack_into('<I',d,8,zlib.adler32(d[12:])); return bytes(d)
w,out=sys.argv[1:]; old=zipfile.ZipFile(w+'/old.jar'); new=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED)
assert [i for i in old.namelist() if i.endswith('.dex')]==['classes.dex']
for i in old.namelist():
    new.writestr(i,without(old.read(i),['Ljavax/net/ssl/%s;'%c for c in ('SSLParameters','SSLSocket','SSLEngine')]) if i=='classes.dex' else old.read(i))
new.write(w+'/j/classes.dex','classes2.dex'); new.close(); print('core-oj: 3 classes replaced')
P
