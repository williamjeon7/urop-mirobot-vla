# W7 D405 설치와 촬영 준비

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

Windows에서 D405를 인식시키고 RGB 촬영 조건을 확인했다.

## 목차

- [W7 D405 영상 촬영 진행](#doc-checklist)
- [D405 Windows에서 RealSense Viewer 설치와 실행](#doc-setup-d405-windows)

---

<a name="doc-checklist"></a>

## W7 D405 영상 촬영 진행


> **기록** · 확인 2026-10-12 · 기준 Windows 노트북, RealSense D405
> D405 컬러 영상 확인과 첫 MP4 촬영의 작업 상태·설정·결과를 기록한다.


<a name="doc-checklist--이번-작업"></a>

### 이번 작업

D405를 노트북에 연결한 상태에서 컬러 영상을 먼저 확인하고, 짧은 MP4 시험 영상을 저장한다. 설치·녹화 절차는 [SETUP_D405_WINDOWS.md](#doc-setup-d405-windows)에 정리한다.


<a name="doc-checklist--작업-상태"></a>

### 작업 상태

| 작업 | 상태 | 확인 내용 |
|---|---|---|
| D405 노트북 연결 | 확인 완료 | Windows 장치 목록에서 D405 확인, 장치 상태 OK |
| Viewer 설치·실행 안내 정리 | 완료 | W7 폴더의 절차 문서 작성 |
| Viewer 다운로드·실행 | 완료 | 공식 RealSense Viewer v2.59.1.11053 다운로드 및 실행 |
| Viewer에서 D405 인식 | 확인 완료 | 왼쪽 장치 목록에 RealSense D405, USB 3.2 표시 |
| 컬러 영상 스트리밍 | 확인 완료 | 2D 화면에서 Color RGB8, 848×480, 30 FPS 설정으로 실제 영상 및 장면 변화 확인 |
| 첫 MP4 촬영·재생 | 미확인 | 약 10초 화면 녹화 후 저장 파일 재생 확인 필요 |


<a name="doc-checklist--다음-진행"></a>

### 다음 진행

1. 실행 중인 Viewer에서 카메라 위치와 촬영 대상을 맞춘다.
2. 약 10초를 녹화하고 저장된 MP4를 재생한다.
3. 아래 촬영 기록에 녹화 설정과 결과를 채운다.


<a name="doc-checklist--촬영-기록"></a>

### 촬영 기록

아래 값은 촬영 후 기록한다. 확인하지 않은 항목은 추정해서 채우지 않는다.

| 항목 | 값 |
|---|---|
| 촬영 날짜 | 미확인 |
| Viewer 버전 | v2.59.1.11053 |
| 컬러 스트림 해상도 / FPS | 848×480 / 30 FPS 설정, RGB8 |
| 촬영 대상 / 조명 / 카메라 위치 | 미확인 |
| 저장된 MP4 경로 | 미확인 |
| 녹화 길이 | 미확인 |
| 재생 결과 / 끊김 여부 | 미확인 |


<a name="doc-checklist--진행-기록"></a>

### 진행 기록

- **2026-10-12**: D405 노트북 연결을 사용자 메시지로 확인. 컬러 영상만 먼저 촬영하기로 함. Viewer 설치·화면 녹화 안내를 작성하고 W7 폴더에서 진행 내용을 관리하기로 함.
- **2026-10-12 실제 실행**: `<USER_PATH>\Downloads\RealSense.Viewer-v2.59.1.exe`를 실행해 D405 인식과 컬러 스트리밍을 확인했다. Depth를 해제하고 Color를 선택한 뒤 2D 화면에서 Stereo Module을 켰다. 여러 시점의 화면에서 장면이 바뀌는 것을 확인했으며, Viewer는 스트리밍 중인 상태로 유지했다. 펌웨어는 변경하지 않았다. MP4 녹화·재생은 아직 실행하지 않았다.


<a name="doc-checklist--관련-문서"></a>

### 관련 문서

- [SETUP_D405_WINDOWS.md](#doc-setup-d405-windows) — Viewer 다운로드·실행과 MP4 시험 녹화 절차
- [W5/D405_LIBERO_CAMERA.md](../W5/README.md#doc-d405-libero-camera) — D405와 LIBERO RGB 영상 비교

---

<a name="doc-setup-d405-windows"></a>

## D405 Windows에서 RealSense Viewer 설치와 실행


> **절차** · 확인 2026-10-12 · 기준 Windows 10/11, RealSense D405, Viewer v2.59.1
> Viewer를 다운로드하고 실행한 뒤, D405의 컬러 영상을 화면에서 확인하는 방법.


<a name="doc-setup-d405-windows--1-준비"></a>

### 1. 준비

- RealSense D405와 데이터 전송이 가능한 USB 케이블
- Windows 노트북의 USB 3.x 포트
- [RealSense SDK 공식 다운로드 페이지](https://github.com/realsenseai/librealsense/releases/latest)

D405를 노트북에 연결한다. 다른 카메라 사용 프로그램이 실행 중이면 종료한다.


<a name="doc-setup-d405-windows--2-viewer-다운로드"></a>

### 2. Viewer 다운로드

1. 공식 다운로드 페이지를 연다.
2. 페이지 아래 **Assets**를 펼친다. 목록이 접혀 있으면 **Show all assets**를 누른다.
3. **`RealSense.Viewer.exe`**를 다운로드한다. v2.59.1 릴리스의 파일명은 이것이며, 이전 릴리스에서는 **`Intel.RealSense.Viewer.exe`**라는 이름을 사용한다.
4. 다운로드한 파일은 찾기 쉬운 폴더에 둔다. 이 노트북에서는 `Downloads`에 `RealSense.Viewer-v2.59.1.exe`라는 이름으로 저장했다.

**Viewer 실행 파일을 받는 방식은 별도의 설치 마법사 없이 실행하는 방식이다.** 카메라 영상 확인만 할 때는 전체 SDK 설치나 Python 패키지 설치가 필요하지 않다.

SDK 개발 환경까지 필요하다면 릴리스의 **`RealSense.SDK.exe`** 설치 프로그램을 사용한다. SDK 설치에는 Viewer도 포함된다.

`latest` 링크가 가리키는 버전은 바뀔 수 있다. 다운로드할 때 릴리스 제목의 버전과 파일명을 확인한다.

[v2.59.1 공식 릴리스](https://github.com/realsenseai/librealsense/releases/tag/v2.59.1), [공식 Windows 배포 안내](https://github.com/realsenseai/librealsense/blob/master/doc/distribution_windows.md)


<a name="doc-setup-d405-windows--3-viewer-실행"></a>

### 3. Viewer 실행

1. 파일 탐색기에서 다운로드한 Viewer 실행 파일을 찾는다.
2. 파일을 **더블클릭**한다.
3. Viewer 창이 열리면 왼쪽 장치 목록에서 **RealSense D405**를 확인한다.
4. 연결 표시가 **USB 3.x**인지 확인한다. 이 노트북의 실행 기록에서는 USB 3.2로 표시됐다.

다음 실행 때도 같은 파일을 더블클릭한다. 편하게 실행하려면 해당 파일의 바로가기를 만들어 사용한다.


<a name="doc-setup-d405-windows--4-d405-컬러-영상-켜기"></a>

### 4. D405 컬러 영상 켜기

이 노트북에서 확인한 설정 순서다. 다른 Viewer 버전에서는 버튼 위치와 이름이 조금 다를 수 있다.

1. 상단에서 **2D** 화면을 선택한다.
2. 왼쪽 **RealSense D405 → Stereo Module**을 펼친다.
3. 컬러 영상만 보려면 **Depth 체크를 해제**하고 **Color를 선택**한다.
4. 지원되는 설정에서 **RGB8 / 848×480 / 30 FPS**를 선택한다. 설정을 바꾸려면 스트리밍을 먼저 끈다.
5. **Stereo Module의 On/Off 스위치를 On**으로 켠다.
6. 오른쪽에 실제 장면의 컬러 영상이 표시되는지 확인한다.
7. 카메라 앞에서 물체를 움직여 영상이 실시간으로 갱신되는지 확인한다.

D405의 Color는 Stereo Module 안에서 선택한다. 별도의 RGB Camera 항목을 찾을 필요는 없다. 센서 구조와 LIBERO 영상 비교는 [D405_LIBERO_CAMERA.md](../W5/README.md#doc-d405-libero-camera)를 참고한다.

확인이 끝나면 Stereo Module을 **Off**로 끄고 Viewer를 종료한다.

[공식 시작 안내](https://www.realsenseai.com/get-started-depth-camera/)


<a name="doc-setup-d405-windows--5-실행이-안-되거나-영상이-안-보일-때"></a>

### 5. 실행이 안 되거나 영상이 안 보일 때

| 증상 | 확인 순서 |
|---|---|
| D405가 장치 목록에 없음 | 케이블 재연결 → 다른 USB 포트 사용 → 데이터 전송 지원 케이블 확인 → 다른 카메라 사용 프로그램 종료 → Viewer 다시 실행 |
| Depth 영상만 표시됨 | Stereo Module을 Off로 끄고 Depth를 해제한 뒤 Color를 선택해 다시 On으로 켠다. |
| 설정을 바꿀 수 없음 | 스트리밍을 Off로 끈 뒤 해상도·FPS·포맷을 변경한다. |
| 영상이 멈추거나 시작되지 않음 | 다른 카메라 사용 프로그램을 닫고, USB 연결을 확인한 다음 Viewer를 다시 실행한다. 오류 메시지가 나오면 내용을 기록한다. |


<a name="doc-setup-d405-windows--6-선택--mp4-시험-영상-저장"></a>

### 6. 선택 — MP4 시험 영상 저장

컬러 영상 확인 후 간단히 MP4가 필요하면 **Viewer 창을 화면 녹화**한다. Viewer 메뉴와 표시 요소도 함께 저장된다.

1. 컬러 영상이 나오는 Viewer 창을 클릭한다.
2. **`Windows + Alt + R`**을 눌러 녹화를 시작한다.
3. 약 10초 후 같은 단축키로 종료한다.
4. **동영상 → Captures**에서 MP4를 찾아 재생한다. 저장 위치를 변경했다면 **`Windows + G` → 갤러리**에서 파일을 확인한다.

단축키가 동작하지 않으면 `Windows + G`의 캡처 패널에서 녹화 버튼과 안내 메시지를 확인한다.

[Microsoft 공식 화면 녹화 안내](https://support.microsoft.com/en-gb/accessibility/windows/use-a-screen-reader-to-record-your-screen-with-xbox-game-bar)

Viewer의 **Record to File…**는 SDK 버전에 따라 `.bag` 또는 `.db3`로 카메라 데이터를 기록한다. 일반 MP4가 필요하면 위 화면 녹화 절차를 사용한다. [공식 SDK 녹화 안내](https://github.com/realsenseai/librealsense/blob/master/doc/record-and-playback.md)


<a name="doc-setup-d405-windows--7-실행-확인-기록"></a>

### 7. 실행 확인 기록

이 노트북에서 Viewer v2.59.1.11053 실행, D405 인식, RGB8 / 848×480 / 30 FPS 설정의 컬러 스트리밍을 확인한 기록이 있다. 실행 결과와 다음 촬영 작업은 [CHECKLIST.md](#doc-checklist)에서 관리한다. MP4 저장·재생은 아직 미확인 상태다.
