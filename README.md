# Hitomi-Downloader (All-in-One Media Downloader)

Windows 기반의 강력한 데스크톱 미디어 다운로드 유틸리티입니다. 이 프로젝트는 사용자 중심의 편리한 GUI 환경에서 웹 브라우저의 다양한 미디어를 멀티스레드 기반으로 고속 다운로드할 수 있도록 지원합니다.

본 프로젝트의 상세 사양은 [HITOMI_DOWNLOADER_PRD.md](file:///D:/my-youtube-downloader/HITOMI_DOWNLOADER_PRD.md) 파일에서 정의하고 있습니다.

---

## 🚀 주요 기능 (Core Features)

1. **멀티스레드 기반 고속 다운로드**
   * 대용량 파일이나 이미지 묶음 다운로드 시, 스레드 풀(Pool)을 활용하여 다운로드 속도를 극대화합니다.
2. **다양한 미디어 플랫폼 및 형식 지원**
   * **이미지/갤러리:** 일러스트 및 이미지 허브 사이트 지원.
   * **동영상/오디오:** 유튜브(YouTube), Bilibili, 소셜 미디어 등 주요 사이트 지원.
   * **yt-dlp 통합:** 안정적인 미디어 스트림 파싱 및 다운로드를 위해 [downloader.py](file:///D:/my-youtube-downloader/downloader.py)에서 `yt-dlp` 모듈을 통합 연동합니다.
   * **스트리밍 병합:** FFmpeg 연동을 통한 M3U8/MPD 스트리밍 포맷 자동 병합 및 인코딩.
3. **지능형 클립보드 모니터링 (Auto-Clipboard Monitor)**
   * 백그라운드에서 클립보드를 실시간 모니터링하여 지원하는 URL이 감지되면 자동으로 입력창에 채워 넣습니다.
4. **다운로드 관리 및 커스텀 제어**
   * 다운로드 속도 제한 설정을 통해 네트워크 대역폭 독점을 방지합니다.
   * 저장 폴더 선택 기능 및 다운로드 진행 상황(퍼센트, 속도, ETA)의 실시간 대시보드 시각화.

---

## 🛠️ 기술 스택 (Tech Stack)

* **언어:** Python 3.x
* **GUI 프레임워크:** PyQt6 (이벤트 루프 기반 네이티브 렌더링 및 모던 다크 테마 구현)
* **다운로드 백엔드:** `yt-dlp` (비디오 및 오디오 스트림 추출)
* **미디어 병합 유틸리티:** `FFmpeg` (필요에 따라 오디오 변환 및 비디오 병합 가속화)
* **패키징:** PyInstaller (독립 실행형 무설치 포터블 `.exe` 빌드 지원)

---

## 📐 시스템 아키텍처 (System Architecture)

프로그램은 GUI 스레드와 다운로드 작업을 처리하는 백그라운드 Worker 스레드로 분리되어 구동되며, 시그널(Signals)을 통해 실시간 데이터를 동기화합니다.

```mermaid
graph TD
    A[PyQt GUI Layer - View] -->|User Interaction / URL Input| B[Controller / Application Loop]
    B -->|Task Dispatch| C[Download Manager & Thread Pool]
    C -->|Image/Text Scraping| D[Custom Python Parsers]
    C -->|Video/Audio Extraction| E[yt-dlp Wrapper]
    C -->|P2P Downloads| F[Torrent Engine]
    C -->|Network Stream Merge| G[FFmpeg Utility]
    D -->|Write Files| H[Local Storage]
    E -->|Write Files| H
    F -->|Write Files| H
    G -->|Assemble Video| H
```

---

## 💻 실행 및 설치 방법 (Installation & Usage)

### 1. 사전 요구사항 (Prerequisites)
* Python 3.10 이상 설치 권장
* FFmpeg 설치 (시스템 PATH에 추가되어 있어야 고화질 머징 및 오디오 변환이 원활히 동작합니다)

### 2. 프로젝트 설정 및 의존성 설치
가상환경(.venv)이 구축된 상태에서 아래 명령어를 실행하여 필요한 패키지를 설치합니다.

```bash
# 가상환경 활성화 (Windows PowerShell 기준)
.\.venv\Scripts\Activate.ps1

# 의존성 패키지 설치
pip install PyQt6 yt-dlp
```

### 3. 프로그램 실행
* **콘솔 없이 실행 (추천):** 프로젝트 폴더에 있는 [run.bat](file:///D:/my-youtube-downloader/run.bat) 파일을 실행하면 가상환경의 파이썬 인터프리터(`pythonw.exe`)를 통해 GUI가 즉시 실행됩니다.
* **콘솔과 함께 실행:**
  ```bash
  python main.py
  ```

---

## 📦 패키징 및 빌드 방법 (Packaging)

사용자에게 배포하기 위해 단일 포터블 실행 파일(`.exe`)로 패키징할 수 있습니다.

```bash
pip install pyinstaller
pyinstaller --noconsole --onefile main.py
```
빌드가 완료되면 `dist/` 폴더 내에 `main.exe` 파일이 생성됩니다.

---

## 📂 주요 소스 코드 구조

* **[main.py](file:///D:/my-youtube-downloader/main.py):** PyQt6 기반의 메인 UI 레이아웃, 클립보드 모니터링 이벤트 처리, 작업 리스트 모델 관리 등을 구현한 진입점 파일입니다.
  * [DownloadItemWidget](file:///D:/my-youtube-downloader/main.py#L14-L215): 개별 다운로드 항목의 상태와 게이지바 및 동작 버튼을 관리하는 커스텀 위젯 클래스입니다.
  * [YoutubeDownloaderApp](file:///D:/my-youtube-downloader/main.py#L216-L597): 애플리케이션의 메인 윈도우 및 컨트롤러 역할을 담당하는 메인 클래스입니다.
* **[downloader.py](file:///D:/my-youtube-downloader/downloader.py):** 백그라운드 다운로드 로직을 담당하는 파일입니다.
  * [DownloadWorker](file:///D:/my-youtube-downloader/downloader.py#L5-L163): GUI 스레드 블로킹을 방지하기 위해 `QThread`를 상속받아 비동기로 `yt-dlp`를 실행하고 실시간 진행 상태 시그널을 전송합니다.
* **[run.bat](file:///D:/my-youtube-downloader/run.bat):** Windows 사용자가 손쉽게 GUI를 바로 켤 수 있게 도와주는 무설치 구동 스크립트입니다.

---

## ⚖️ 라이선스 및 리스크 고지 (Disclaimer)

* **대상 사이트 변경 대응:** 웹서비스의 API 혹은 마크업 규격 변경 시 다운로드 기능이 원활하지 않을 수 있습니다. 
* **법적 면책 조항:** 본 프로그램은 개인 소장 및 공정 이용(Fair Use) 목적으로만 사용하여야 하며, 저작권이 있는 미디어를 무단 배포하거나 상업적으로 재이용하여 발생하는 법적 책임은 전적으로 실행한 사용자에게 있습니다.
