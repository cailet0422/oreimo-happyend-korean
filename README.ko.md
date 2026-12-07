<div align="center">

[![English](https://img.shields.io/badge/README-English-lightgrey?style=for-the-badge)](README.md)
[![한국어](https://img.shields.io/badge/README-한국어-blue?style=for-the-badge)](README.ko.md)

# 내 여동생이 이렇게 귀여울 리가 없어. 해피엔드 한국어 패치

**Ore no Imouto ga Konnani Kawaii Wake ga Nai. Happy End — Korean Translation Patch** · PS3 · BLJS10238

[![Release](https://img.shields.io/github/v/release/cailet0422/oreimo-happyend-korean?style=flat-square&label=최신%20버전)](https://github.com/cailet0422/oreimo-happyend-korean/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
![Platform](https://img.shields.io/badge/지원-RPCS3%20%7C%20PS3%20(CFW%2FHEN)-e62387?style=flat-square)
[![Star on GitHub](https://img.shields.io/github/stars/cailet0422/oreimo-happyend-korean?style=social&label=Star)](https://github.com/cailet0422/oreimo-happyend-korean)

**💗 다운로드 페이지: https://cailet0422.github.io/oreimo-happyend-korean/**

<img src="docs/images/title.jpg" width="45%"> <img src="docs/images/sns.jpg" width="45%">

⭐ 패치가 마음에 드셨다면 이 페이지 오른쪽 위의 **Star**를 눌러 주세요!

</div>

일본에서만 발매된 PS3 게임 **내 여동생이 이렇게 귀여울 리가 없어. 해피엔드**
(俺の妹がこんなに可愛いわけがない ハッピーエンド, 반다이남코, 2013)의 한국어 패치입니다.
본편 대사 전체와 메뉴·시스템 텍스트, 트윗, 월간 코멘트, 타이틀 로고와 각종 글자 텍스처를 한국어로 옮겼습니다.
인물명과 용어는 PSP판 「내여귀 포터블이 계속될 리가 없어」 한국어 패치(Disc 1·2)에 맞췄습니다.

> [!IMPORTANT]
> 이 저장소에는 게임이 **포함되어 있지 않습니다.** 직접 소유한 일본판 디스크(BLJS10238)를 덤프한
> ISO 또는 게임 폴더가 필요하며, 게임 업데이트가 적용되지 않은 원본에만 적용됩니다.

> [!NOTE]
> **PS3 실기에서는 아직 테스트하지 못했습니다** (RPCS3에서만 확인). 실기에서 해 보셨다면 잘 되든 안 되든
> [Issues](https://github.com/cailet0422/oreimo-happyend-korean/issues)에 결과를 알려 주세요. 큰 도움이 됩니다!

---

## 목차

- [스크린샷](#스크린샷)
- [번역 범위](#번역-범위)
- [다운로드](#다운로드)
- [시작하기 전에: 원본 준비](#시작하기-전에-원본-준비)
- [1단계 — 패치 적용](#1단계--패치-적용)
  - [Windows](#windows-oreimokopatcherexe)
  - [안드로이드](#안드로이드-oreimokopatcherapk)
  - [macOS / 리눅스 (xdelta)](#macos--리눅스-xdelta)
- [2단계 — 게임 실행](#2단계--게임-실행)
  - [RPCS3 (Windows / macOS / 리눅스)](#rpcs3-windows--macos--리눅스)
  - [PS3 실기 (CFW / HEN)](#ps3-실기-cfw--hen)
  - [안드로이드 PS3 에뮬레이터](#안드로이드-ps3-에뮬레이터)
- [세이브 데이터](#세이브-데이터)
- [문제 해결 / 자주 묻는 질문](#문제-해결--자주-묻는-질문)
- [저장소 구성](#저장소-구성)
- [크레딧](#크레딧)
- [라이선스](#라이선스)
- [면책 조항](#면책-조항)

---

## 스크린샷

| | |
|:-:|:-:|
| <img src="docs/images/title_menu.jpg" width="420"> | <img src="docs/images/sns.jpg" width="420"> |
| 타이틀 메뉴 | SNS 화면과 튜토리얼 |
| <img src="docs/images/photo.jpg" width="420"> | <img src="docs/images/levelup.jpg" width="420"> |
| 촬영 | 레벨 업 |
| <img src="docs/images/album.jpg" width="420"> | <img src="docs/images/option.jpg" width="420"> |
| 앨범 저장 | 옵션 |

## 번역 범위

- 본편 대사 전체 (시나리오·이벤트 스크립트 약 2만 7천 줄), 선택지, 시스템 메시지, 튜토리얼
- 메뉴·화면 텍스트, 트윗(SNS), 월간 코멘트, 씬 리스트 TIPS, 촬영 의상·장소 이름, 화자 이름표
- 타이틀 로고(손글씨 새로 제작), 메뉴·버튼 이미지, NOW LOADING, 경고 화면 등 글자 텍스처
- XMB 아이콘과 게임 제목 (RPCS3 게임 목록에도 한국어 제목이 표시됩니다)
- 날짜 표시(8월 26일 등)도 한국어로 나옵니다.

**번역하지 않은 부분**

- 오프닝/엔딩 동영상 안에 그려진 글자 (오프닝의 타이틀 로고 등)
- 트로피 이름과 설명

## 다운로드

[**최신 릴리스**](https://github.com/cailet0422/oreimo-happyend-korean/releases/latest)에서 받으세요.

| 파일 | 대상 | 비고 |
|---|---|---|
| `OreImoKoPatcher.exe` | Windows 7 이상 | 클릭 몇 번으로 끝나는 자동 패치 프로그램 (패치 데이터 내장) |
| `OreImoKoPatcher.apk` | 안드로이드 5.0 이상 | 휴대폰에서 바로 패치 |
| `oreimo_happyend_ko_xdelta.zip` | macOS · 리눅스 | 파일별 xdelta3 패치 + 적용 스크립트 |

세 가지 모두 완전히 같은 게임 폴더를 만듭니다. 이 중 **하나만** 받으면 됩니다.

## 시작하기 전에: 원본 준비

일본판 디스크 **BLJS10238**을 덤프한 것이면 다음 형태 중 무엇이든 됩니다.

| 형태 | Windows | 안드로이드 | xdelta |
|---|:-:|:-:|:-:|
| 복호화된 ISO | ✅ | ✅ | 풀어서 사용 |
| 암호화된 Redump ISO + 디스크 키(`.dkey`) | ✅ | ✅ | ❌ |
| 게임 폴더 (`PS3_GAME` 폴더가 들어 있는 폴더, PS3 Disc Dumper 등) | ✅ | ✅ | ✅ |

- **게임 업데이트가 적용되지 않은 원본**이어야 합니다. 디스크의 `PS3_UPDATE`(시스템 업데이트)는 필요 없습니다.
- 패처는 바뀌는 39개 파일의 SHA-1로 원본을 확인합니다. 다른 버전이나 손상된 덤프는 패치되지 않습니다.
- 암호화된 ISO의 디스크 키는 덤프할 때 함께 만들어지는 `.dkey` 파일(16진수 32자리)입니다.
  Windows 패처는 ISO와 같은 폴더의 `.dkey`를 자동으로 찾습니다.

결과물은 **`BLJS10238_KO`** 게임 폴더(`PS3_DISC.SFB` + `PS3_GAME`, 약 6.3GB)입니다. 원본은 바뀌지 않습니다.

## 1단계 — 패치 적용

결과 폴더를 만들 여유 공간 **약 6.5GB**가 필요합니다.

### Windows (`OreImoKoPatcher.exe`)

1. `OreImoKoPatcher.exe`를 받아 아무 폴더에나 둡니다.
2. 실행합니다. *“Windows의 PC 보호”* 창이 뜨면 **추가 정보 → 실행**을 누르세요 (코드 서명이 없어서 나오는 경고입니다).
3. **[ISO 선택...]** 또는 **[폴더 선택...]** 으로 원본을 고르거나, ISO/폴더를 **창에 끌어다 놓습니다.**
4. **[패치]** 를 누르면 원본 확인 → 복사 → 패치 → 결과 검증이 자동으로 진행됩니다.
5. **완료!** 가 표시되면 원본 옆에 `BLJS10238_KO` 폴더가 만들어져 있습니다.

.NET Framework 4가 필요합니다 (Windows 8 이상은 기본 설치).

### 안드로이드 (`OreImoKoPatcher.apk`)

1. 휴대폰에서 `OreImoKoPatcher.apk`를 받아 설치합니다 (**출처를 알 수 없는 앱 설치** 허용 필요).
2. 원본 ISO 또는 게임 폴더를 휴대폰에 복사해 둡니다.
3. **내여귀 해피엔드 한국어 패치** 앱에서 **[원본 ISO 선택]** 또는 **[원본 게임 폴더 선택]** 을 누릅니다.
   암호화된 ISO라면 [패치]를 누를 때 디스크 키를 묻습니다 (`.dkey` 파일 선택 또는 직접 입력).
4. **[패치]** 를 누르고 결과를 만들 위치(폴더)를 고릅니다. 그 안에 `BLJS10238_KO` 폴더가 만들어집니다.
   - 안드로이드 정책상 저장소 최상위와 `Download` 폴더 자체는 고를 수 없습니다. `Documents` 등을 고르세요.
5. **완료!** 가 뜰 때까지 기다립니다. **진행 중에는 앱을 닫지 마세요.**

### macOS / 리눅스 (xdelta)

`oreimo_happyend_ko_xdelta.zip`에는 바뀌는 39개 파일의 xdelta3 패치와 적용 스크립트가 들어 있습니다.

```bash
# macOS:  brew install xdelta      데비안/우분투:  sudo apt install xdelta3
unzip oreimo_happyend_ko_xdelta.zip -d oreimo_ko
sh oreimo_ko/apply_xdelta.sh "원본 게임 폴더"        # → 원본 옆에 BLJS10238_KO 생성
```

ISO만 있다면 먼저 풀어 주세요 (예: `7z x "원본.iso" -o"원본폴더"`). 암호화된 ISO는 이 방법으로 풀 수 없으니
Windows/안드로이드 패처를 쓰거나 복호화된 덤프를 사용하세요. 스크립트 없이 직접 적용하는 방법은 zip 안의 `README.txt`에 있습니다.

## 2단계 — 게임 실행

### RPCS3 (Windows / macOS / 리눅스)

1. [rpcs3.net](https://rpcs3.net/download)에서 RPCS3를 설치하고 PS3 펌웨어를 설치합니다 (RPCS3 안내 참고).
2. **File → Add Games** 로 `BLJS10238_KO` 폴더를 추가합니다.
   (또는 **File → Boot Game** 으로 `BLJS10238_KO/PS3_GAME/USRDIR/EBOOT.BIN`을 고릅니다.)
3. 게임 목록에 한국어 제목과 아이콘으로 표시됩니다. 더블클릭해 실행하세요.

개발과 테스트는 RPCS3 v0.0.24에서 진행했습니다. 기본 설정 그대로 동작합니다.

### PS3 실기 (CFW / HEN)

> [!WARNING]
> 실기에서는 아직 테스트하지 못했습니다. 아래는 일반적인 JB 폴더 실행 방법입니다.

1. `BLJS10238_KO` 폴더를 PS3의 **`/dev_hdd0/GAMES/`** 에 복사합니다.
   - FTP(webMAN MOD 등)로 보내거나, FAT32 USB 메모리에 담아 multiMAN/파일 관리자로 복사합니다
     (가장 큰 파일이 약 2.2GB라 FAT32의 4GB 제한에 걸리지 않습니다).
2. **webMAN MOD** 또는 **multiMAN**으로 게임을 마운트하고 XMB에서 실행합니다.
3. 결과를 [Issues](https://github.com/cailet0422/oreimo-happyend-korean/issues)에 알려 주시면 이 문서에 반영하겠습니다.

### 안드로이드 PS3 에뮬레이터

안드로이드용 PS3 에뮬레이터에서 게임 폴더를 불러올 수 있다면 `BLJS10238_KO` 폴더를 그대로 쓰면 됩니다.
다만 안드로이드 에뮬레이터에서의 동작은 확인하지 않았습니다.

## 세이브 데이터

**새 게임으로 시작하는 것을 권장합니다.** 세이브에는 글자 일부가 그대로 저장되기 때문에,
일본어판에서 만든 세이브를 불러오면 불러오기 화면 등의 일부 글자가 깨져 보일 수 있습니다.

## 문제 해결 / 자주 묻는 질문

<details>
<summary><b>“원본 게임 파일과 내용이 다릅니다”라고 나와요</b></summary>

필요한 일본판 원본이 아닙니다. 게임 업데이트가 덮어씌워진 폴더, 다른 버전, 손상된 덤프일 수 있습니다.
원본 디스크에서 다시 덤프해 보세요.
</details>

<details>
<summary><b>“이미 한국어 패치가 적용된 게임입니다”라고 나와요</b></summary>

이미 패치된 `BLJS10238_KO` 폴더를 고른 것입니다. 일본어 원본을 골라 주세요.
</details>

<details>
<summary><b>디스크 키(.dkey)를 물어봐요</b></summary>

암호화된(Redump 형식) ISO입니다. 덤프할 때 함께 만들어진 `.dkey` 파일을 고르거나 16진수 32자리 키를 입력하세요.
복호화된 ISO나 게임 폴더를 쓰면 키가 필요 없습니다.
</details>

<details>
<summary><b>아직 일본어로 나오는 부분이 있어요</b></summary>

동영상 안에 그려진 글자와 트로피는 번역하지 않았습니다. 그 밖의 부분을 발견하면 스크린샷과 함께 이슈로 알려 주세요.
</details>

<details>
<summary><b>RPCS3에 이미 일본어판 게임 업데이트를 설치해 두었어요</b></summary>

업데이트 데이터가 디스크 파일을 덮어쓰면 한국어가 제대로 나오지 않을 수 있습니다.
문제가 생기면 RPCS3에서 이 게임의 업데이트(`dev_hdd0/game/BLJS10238`)를 빼고 실행해 보세요.
</details>

## 저장소 구성

이 저장소에는 패치 제작에 쓴 도구와 한국어 번역 데이터가 들어 있으며, 참고용으로 공개합니다.
직접 빌드하려면 원본 게임이 필요하고, 게임 내용이 담긴 파일(원문 텍스트 덤프, 추출한 파일, ISO)은 포함하지 않았습니다.

| 경로 | 내용 |
|---|---|
| `translation/` | 한국어 번역 (`ko/` 스크립트, `csv_ko/` 표 데이터, `env_ko/` 화면 텍스트)과 [용어집](translation/GLOSSARY.md) |
| `tools/` | 파이썬 빌드 파이프라인: GPDA 아카이브, 스크립트 삽입, 줄바꿈, 폰트·문자표, PhyreEngine 텍스처, PARAM.SFO, 패치 생성 |
| `tables/` | 한글↔한자 문자표 고정 목록 (세이브 호환을 위해 빌드마다 같은 배치 유지) |
| `assets/` | 한글 글꼴(OFL), 손글씨 타이틀·이름표, 붓 질감 |
| `patcher/` | Windows GUI 패처(C#, .NET Framework 4), 안드로이드 패처(Java), xdelta 적용 스크립트 |
| `docs/` | 다운로드 페이지 (GitHub Pages) |

주요 진입점: `tools/build_patch.py` (한국어 게임 폴더 빌드), `tools/mkpatch.py` (패치 데이터 생성), `tools/release.py` (EXE·APK·xdelta 생성)

## 크레딧

- 한글 글꼴: [나눔스퀘어라운드](https://hangeul.naver.com/font) — 네이버, SIL Open Font License 1.1 (`assets/fonts/OFL.txt`)
- 타이틀 손글씨: Codex 이미지 생성으로 새로 그렸습니다.
- 용어·표기: PSP판 「내여귀 포터블이 계속될 리가 없어」 한국어 패치 제작자분들께 감사드립니다.

## 라이선스

이 저장소의 도구, 패처 소스 코드, 한국어 번역은 [MIT 라이선스](LICENSE)로 공개합니다 (글꼴은 OFL).
*내 여동생이 이렇게 귀여울 리가 없어* 및 원본 게임의 모든 내용은 각 권리자에게 있으며 이 라이선스의 대상이 **아닙니다.**

## 면책 조항

이 패치는 개인적인 즐거움을 위해 만든 비공식 팬 번역입니다. 원작자, 반다이남코 등 어떤 권리자와도 관계가 없으며 승인받지 않았습니다.
게임 데이터는 배포하지 않습니다. 원본 게임을 정품으로 소유해 주세요. 사용에 따른 책임은 사용자에게 있습니다.
