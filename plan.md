고화질 다운로드 기능을 추가하여 업데이트된 plan.md와 이를 구현한 전체 파이썬 코드를 작성해 드립니다.

1. 업데이트된 plan.md
📝 YouTube Info Viewer & Downloader — Implementation Plan
1. 개요 및 환경 설정

목적: 유튜브 영상 정보 조회 및 고화질(Video+Audio 병합) 다운로드 도구.

개발 환경: Python 3.9+, venv, ffmpeg 설치 필수.

주요 라이브러리: PyQt5, yt-dlp, requests, Pillow.

2. 추가된 기술 스택 (Download 로직)

Format: 'bestvideo+bestaudio/best' (최고 화질 비디오와 오디오 병합).

Post-processor: ffmpeg를 이용한 자동 머징 (mp4 권장).

Progress Tracking: progress_hooks를 통해 다운로드 퍼센트, 속도, 남은 시간을 실시간 파악.

3. UI/UX 확장

추가 위젯:

QPushButton: "다운로드 시작" (조회 성공 후 활성화).

QProgressBar: 다운로드 진행률 표시.

QLabel (Status): "다운로드 중... (15.5%)" 등 상세 상태 표시.

4. 개발 단계 (Milestones)

Step 1~4: 기존 조회 및 썸네일 표시 기능 (완료).

Step 6: 고화질 다운로드 구현

yt-dlp 다운로드 옵션 설정 (ffmpeg 연동).

별도 스레드에서 다운로드 실행 (UI 프리징 방지).

진행률(Hook) 데이터를 UI ProgressBar에 바인딩.

다운로드 완료 후 파일 저장 경로 열기 또는 알림.

2. 구현 코드 (PyQt5 + yt-dlp)

이 코드는 조회 기능과 고화질 다운로드 기능을 모두 포함하고 있습니다.

code
Python
download
content_copy
expand_less
import sys
import os
import requests
from io import BytesIO
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLineEdit, QPushButton, QLabel, QProgressBar, QMessageBox)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import QThread, pyqtSignal, Qt
import yt_dlp

# 1. 작업 처리를 위한 스레드 클래스
class YouTubeWorker(QThread):
    info_fetched = pyqtSignal(dict)      # 정보 조회 완료 시그널
    progress_updated = pyqtSignal(dict)  # 다운로드 진행률 시그널
    finished = pyqtSignal(str)           # 모든 작업 종료 시그널
    error_occurred = pyqtSignal(str)     # 에러 발생 시그널

    def __init__(self, url, mode="info"):
        super().__init__()
        self.url = url
        self.mode = mode

    def run(self):
        try:
            if self.mode == "info":
                # 정보 조회 모드
                ydl_opts = {'quiet': True, 'noplaylist': True}
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(self.url, download=False)
                    self.info_fetched.emit(info)
            
            elif self.mode == "download":
                # 다운로드 모드 (bestvideo+bestaudio)
                ydl_opts = {
                    'format': 'bestvideo+bestaudio/best',
                    'merge_output_format': 'mp4',
                    'outtmpl': '%(title)s.%(ext)s',
                    'progress_hooks': [self.progress_hook],
                    'noplaylist': True,
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([self.url])
                self.finished.emit("다운로드가 완료되었습니다!")

        except Exception as e:
            self.error_occurred.emit(str(e))

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            # 진행률 데이터 전달
            self.progress_updated.emit(d)

# 2. 메인 GUI 클래스
class YouTubeDownloader(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('YouTube High-Quality Downloader')
        self.setFixedWidth(500)

        # 레이아웃 구성
        layout = QVBoxLayout()

        # URL 입력창
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("유튜브 URL을 입력하세요...")
        
        # 버튼 영역
        btn_layout = QHBoxLayout()
        self.search_btn = QPushButton("조회하기")
        self.search_btn.clicked.connect(self.fetch_info)
        self.download_btn = QPushButton("다운로드")
        self.download_btn.setEnabled(False) # 처음에는 비활성화
        self.download_btn.clicked.connect(self.start_download)
        
        btn_layout.addWidget(self.search_btn)
        btn_layout.addWidget(self.download_btn)

        # 정보 표시 영역
        self.thumb_label = QLabel("썸네일이 여기에 표시됩니다.")
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setFixedSize(480, 270)
        self.thumb_label.setStyleSheet("border: 1px solid #ccc;")

        self.title_label = QLabel("제목: -")
        self.title_label.setWordWrap(True)
        self.view_label = QLabel("조회수: -")

        # 진행바 및 상태창
        self.progress_bar = QProgressBar()
        self.status_label = QLabel("상태: 대기 중")

        # 위젯 배치
        layout.addWidget(self.url_input)
        layout.addLayout(btn_layout)
        layout.addWidget(self.thumb_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.view_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)

        self.setLayout(layout)

    # 정보 조회 시작
    def fetch_info(self):
        url = self.url_input.text().strip()
        if not url:
            return QMessageBox.warning(self, "경고", "URL을 입력해주세요.")

        self.status_label.setText("상태: 영상 정보를 불러오는 중...")
        self.search_btn.setEnabled(False)
        
        self.worker = YouTubeWorker(url, mode="info")
        self.worker.info_fetched.connect(self.display_info)
        self.worker.error_occurred.connect(self.on_error)
        self.worker.start()

    # 정보 화면 표시
    def display_info(self, info):
        self.search_btn.setEnabled(True)
        self.download_btn.setEnabled(True)
        self.status_label.setText("상태: 조회 완료")

        # 텍스트 정보
        self.title_label.setText(f"제목: {info.get('title')}")
        views = info.get('view_count', 0)
        self.view_label.setText(f"조회수: {views:,}회")

        # 썸네일 이미지 로드
        thumb_url = info.get('thumbnail')
        if thumb_url:
            res = requests.get(thumb_url)
            pixmap = QPixmap()
            pixmap.loadFromData(BytesIO(res.content).read())
            self.thumb_label.setPixmap(pixmap.scaled(480, 270, Qt.KeepAspectRatio))

    # 다운로드 시작
    def start_download(self):
        url = self.url_input.text().strip()
        self.download_btn.setEnabled(False)
        self.status_label.setText("상태: 다운로드 준비 중...")
        
        self.worker = YouTubeWorker(url, mode="download")
        self.worker.progress_updated.connect(self.update_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.error_occurred.connect(self.on_error)
        self.worker.start()

    # 다운로드 진행 상황 업데이트
    def update_progress(self, d):
        # yt-dlp에서 전달받은 퍼센트 문자열 처리
        p = d.get('_percent_str', '0%').replace('%','')
        try:
            val = float(p)
            self.progress_bar.setValue(int(val))
            speed = d.get('_speed_str', 'N/A')
            eta = d.get('_eta_str', 'N/A')
            self.status_label.setText(f"상태: 다운로드 중... ({p}%) | 속도: {speed} | 남은 시간: {eta}")
        except:
            pass

    def on_finished(self, msg):
        self.status_label.setText(f"상태: {msg}")
        self.download_btn.setEnabled(True)
        QMessageBox.information(self, "완료", msg)

    def on_error(self, err_msg):
        self.status_label.setText("상태: 에러 발생")
        self.search_btn.setEnabled(True)
        self.download_btn.setEnabled(False)
        QMessageBox.critical(self, "에러", f"오류가 발생했습니다:\n{err_msg}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = YouTubeDownloader()
    ex.show()
    sys.exit(app.exec_())
3. 주요 특징 설명

고화질 병합: format: 'bestvideo+bestaudio/best' 옵션을 통해 현존하는 최고 화질을 가져오며, 비디오와 오디오가 분리된 경우 ffmpeg가 자동으로 병합합니다.

비동기 스레딩: QThread를 사용하여 조회와 다운로드 중에 프로그램 창이 멈추지(Not Responding) 않도록 설계했습니다.

진행 상황 피드백: progress_hooks를 통해 받은 데이터를 파싱하여 진행바(ProgressBar)와 상태 라벨에 실시간 속도 및 남은 시간을 표시합니다.

폴더 저장: 기본적으로 코드가 실행되는 위치에 영상 제목으로 저장됩니다.

실행 전 주의사항:

시스템에 ffmpeg가 설치되어 있고 환경 변수(Path)에 등록되어 있어야 합니다. (터미널에서 ffmpeg -version 확인 가능해야 함)