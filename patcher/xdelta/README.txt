내 여동생이 이렇게 귀여울 리가 없어. 해피엔드 (PS3, BLJS10238) 한국어 패치 — xdelta 판
==========================================================================

macOS / Linux용입니다. (Windows는 OreImoKoPatcher.exe, 안드로이드는 OreImoKoPatcher.apk가 편합니다.)

준비
  - xdelta3: macOS는 brew install xdelta, Debian·Ubuntu는 sudo apt install xdelta3
  - 일본판 원본 게임 폴더(PS3_GAME 폴더가 들어 있는 폴더).
    ISO만 있다면 먼저 풀어 주세요: 7z x "원본.iso" -o"원본폴더"
    (암호화된 Redump ISO는 이 방법으로 풀 수 없습니다. 복호화된 ISO나 게임 폴더를 쓰세요.)

적용
  sh apply_xdelta.sh "원본 게임 폴더" ["결과 폴더"]

  원본을 확인(SHA-1)한 뒤, 바뀌지 않는 파일은 복사하고 바뀌는 39개 파일은
  xdelta/ 안의 패치로 만들어 결과 폴더(기본: 원본 옆의 BLJS10238_KO)에 넣습니다.
  원본은 바뀌지 않습니다. 여유 공간 약 6.5GB가 필요합니다.

직접 적용하려면
  files.txt 의 각 줄(경로, 원본 크기, 원본 SHA-1, 결과 SHA-1)마다
    xdelta3 -d -s "원본/경로" "xdelta/경로.xdelta" "결과/경로"
  를 실행하고, 나머지 파일(PS3_UPDATE 제외)은 그대로 복사하면 됩니다.
