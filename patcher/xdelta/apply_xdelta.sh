#!/bin/sh
# 내 여동생이 이렇게 귀여울 리가 없어. 해피엔드 (PS3, BLJS10238) 한국어 패치 — xdelta 적용 (macOS / Linux)
#
#   sh apply_xdelta.sh <원본 게임 폴더> [결과 폴더]
#
# <원본 게임 폴더>: PS3_GAME 폴더가 들어 있는 일본판 원본 폴더 (ISO는 먼저 풀어 주세요: 7z x 원본.iso -o원본폴더)
# [결과 폴더]    : 생략하면 원본 폴더 옆에 BLJS10238_KO 를 만듭니다. 원본은 바뀌지 않습니다.
# 필요한 것: xdelta3 (macOS: brew install xdelta / Debian·Ubuntu: sudo apt install xdelta3)
set -e

here=$(cd "$(dirname "$0")" && pwd)
if [ $# -lt 1 ]; then
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
fi
src=$(cd "$1" && pwd)
if [ -d "$src/PS3_GAME" ]; then :
elif [ "$(basename "$src")" = "PS3_GAME" ]; then src=$(dirname "$src")
else
    echo "오류: PS3_GAME 폴더가 없습니다. PS3_GAME이 들어 있는 게임 폴더를 지정하세요." >&2
    exit 1
fi
out=${2:-$(dirname "$src")/BLJS10238_KO}
command -v xdelta3 >/dev/null 2>&1 || {
    echo "오류: xdelta3 가 필요합니다 (macOS: brew install xdelta / Debian·Ubuntu: sudo apt install xdelta3)" >&2
    exit 1
}
if command -v sha1sum >/dev/null 2>&1; then sha1() { sha1sum "$1" | cut -c1-40; }
else sha1() { shasum -a 1 "$1" | cut -c1-40; }
fi
# the original file for a path of files.txt, matched case-insensitively
# (relative to $src: a folder name with [ ] would be read as a pattern)
orig() { (cd "$src" && find . -ipath "./$1" -type f | head -n 1); }

# 1) check the originals
echo "원본 확인 중..."
while IFS='	' read -r path osize osha nsha; do
    f=$(orig "$path")
    [ -n "$f" ] || { echo "오류: 원본 게임 파일이 없습니다: $path" >&2; exit 1; }
    h=$(sha1 "$src/${f#./}")
    if [ "$h" = "$nsha" ]; then
        echo "오류: 이미 한국어 패치가 적용된 게임입니다. 일본어 원본 게임을 지정하세요." >&2; exit 1
    fi
    if [ "$h" != "$osha" ]; then
        echo "오류: 원본 게임 파일과 내용이 다릅니다: $path" >&2
        echo "      일본판 원본(BLJS10238, 게임 업데이트 미적용)이 필요합니다." >&2; exit 1
    fi
done < "$here/files.txt"

mkdir -p "$out"
out=$(cd "$out" && pwd)
case "$out/" in "$src"/*) echo "오류: 결과 폴더가 원본 폴더 안에 있습니다." >&2; exit 1 ;; esac

# 2) copy the other files (PS3_UPDATE is not needed)
echo "복사 중... ($out)"
(cd "$src" && find . -type f) | while IFS= read -r f; do
    rel=${f#./}
    case "$(echo "$rel" | tr '[:lower:]' '[:upper:]')" in PS3_UPDATE/*) continue ;; esac
    if cut -f1 "$here/files.txt" | tr '[:lower:]' '[:upper:]' | grep -qxF "$(echo "$rel" | tr '[:lower:]' '[:upper:]')"; then continue; fi
    mkdir -p "$out/$(dirname "$rel")"
    cp "$src/$rel" "$out/$rel"
done

# 3) patch
while IFS='	' read -r path osize osha nsha; do
    rel=$(orig "$path")
    rel=${rel#./}
    echo "패치 중... $rel"
    mkdir -p "$out/$(dirname "$rel")"
    xdelta3 -d -f -s "$src/$rel" "$here/xdelta/$path.xdelta" "$out/$rel"
    [ "$(sha1 "$out/$rel")" = "$nsha" ] || { echo "오류: 결과 파일 검증에 실패했습니다: $rel" >&2; exit 1; }
done < "$here/files.txt"

echo
echo "완료: $out"
echo "RPCS3: [File] → [Add Games]로 이 폴더를 추가하세요."
echo "PS3 실기(CFW/HEN): 폴더를 /dev_hdd0/GAMES/ 에 복사해 webMAN/multiMAN으로 실행하세요."
