#!/usr/bin/env python3
"""
YouTube Info Viewer (plan.md 범위 + 다운로드)
- URL 입력 → 썸네일, 제목, 조회수 시각적 표시
- 다운로드 버튼: 기본 저장 위치는 OS Downloads 폴더, 진행 상태 표시
- PyQt5 + yt-dlp, QThread 비동기 처리
"""

import sys
from pathlib import Path

import requests
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
import yt_dlp


def get_downloads_dir():
    """운영체제 기본 Downloads 폴더 경로"""
    return Path.home() / "Downloads"


def format_view_count(count):
    """조회수 포맷 (예: 1,234,567회)"""
    if count is None:
        return "0회"
    return f"{count:,}회"


class FetchWorker(QThread):
    """yt-dlp + 썸네일 로드를 별도 스레드에서 수행"""
    finished = pyqtSignal(str, int, bytes)   # title, view_count, thumbnail_bytes
    error = pyqtSignal(str)

    def __init__(self, url: str, parent=None):
        super().__init__(parent)
        self.url = url

    def run(self):
        try:
            opts = {
                "quiet": True,
                "no_warnings": True,
                "extract_flat": False,
                "skip_download": True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
            if not info:
                self.error.emit("영상 정보를 가져올 수 없습니다.")
                return

            title = info.get("title") or ""
            view_count = info.get("view_count") or 0
            thumb_url = info.get("thumbnail")
            if isinstance(thumb_url, list):
                thumb_url = thumb_url[-1] if thumb_url else None
            if not thumb_url:
                self.finished.emit(title, view_count, b"")
                return

            resp = requests.get(thumb_url, timeout=10)
            resp.raise_for_status()
            self.finished.emit(title, view_count, resp.content)
        except requests.RequestException as e:
            self.error.emit(f"네트워크 오류: {e}")
        except yt_dlp.utils.DownloadError as e:
            self.error.emit(f"URL 오류: {e}")
        except Exception as e:
            self.error.emit(str(e))


class DownloadWorker(QThread):
    """yt-dlp로 영상 다운로드, 진행 상태 시그널"""
    progress = pyqtSignal(str)   # 상태 메시지
    finished = pyqtSignal(str)   # 완료 시 저장 경로(폴더) 또는 메시지
    error = pyqtSignal(str)

    def __init__(self, url: str, download_dir: Path, parent=None):
        super().__init__(parent)
        self.url = url
        self.download_dir = Path(download_dir)

    def run(self):
        try:
            self.download_dir.mkdir(parents=True, exist_ok=True)
            outtmpl = str(self.download_dir / "%(title).200s.%(ext)s")

            def progress_hook(d):
                if d.get("status") == "downloading":
                    percent = d.get("_percent_str", "").strip() or d.get("eta_str", "")
                    if percent:
                        self.progress.emit(f"다운로드 중... {percent}")
                    else:
                        self.progress.emit("다운로드 중...")
                elif d.get("status") == "finished":
                    self.progress.emit("저장 중...")

            opts = {
                "outtmpl": outtmpl,
                "progress_hooks": [progress_hook],
                "quiet": True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([self.url])
            self.finished.emit(str(self.download_dir))
        except yt_dlp.utils.DownloadError as e:
            self.error.emit(f"다운로드 오류: {e}")
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube Info Viewer")
        self.resize(560, 520)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # 상단: URL 입력 + 조회 버튼
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("유튜브 링크를 입력하세요")
        layout.addWidget(self.url_edit)

        self.fetch_btn = QPushButton("조회하기")
        self.fetch_btn.clicked.connect(self.on_fetch)
        layout.addWidget(self.fetch_btn)

        self.download_btn = QPushButton("다운로드")
        self.download_btn.clicked.connect(self.on_download)
        layout.addWidget(self.download_btn)

        # 중앙: 썸네일 영역
        self.thumb_label = QLabel()
        self.thumb_label.setMinimumHeight(240)
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setStyleSheet("background: #1a1a1a; color: #888;")
        self.thumb_label.setText("썸네일이 여기에 표시됩니다.")
        layout.addWidget(self.thumb_label)

        # 하단: 제목, 조회수
        self.title_label = QLabel()
        self.title_label.setText("제목: 영상 제목이 여기에 표시됩니다.")
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label)

        self.views_label = QLabel()
        self.views_label.setText("조회수: 0회")
        layout.addWidget(self.views_label)

        # 상태바
        self.statusBar().showMessage("준비")

        self._worker = None
        self._download_worker = None

    def on_fetch(self):
        url = self.url_edit.text().strip()
        if not url:
            self.statusBar().showMessage("URL을 입력하세요.")
            return

        self.fetch_btn.setEnabled(False)
        self.statusBar().showMessage("정보를 가져오는 중...")
        self.thumb_label.setText("불러오는 중...")
        self.title_label.setText("제목: (대기 중)")
        self.views_label.setText("조회수: (대기 중)")

        self._worker = FetchWorker(url)
        self._worker.finished.connect(self.on_fetched)
        self._worker.error.connect(self.on_error)
        self._worker.finished.connect(lambda: self.fetch_btn.setEnabled(True))
        self._worker.error.connect(lambda: self.fetch_btn.setEnabled(True))
        self._worker.start()

    def on_fetched(self, title: str, view_count: int, thumb_bytes: bytes):
        self.fetch_btn.setEnabled(True)
        self.title_label.setText(f"제목: {title or '(제목 없음)'}")
        self.views_label.setText(f"조회수: {format_view_count(view_count)}")

        if thumb_bytes:
            pix = QPixmap()
            pix.loadFromData(thumb_bytes)
            if not pix.isNull():
                self.thumb_label.setPixmap(
                    pix.scaled(480, 270, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
            else:
                self.thumb_label.setText("썸네일을 표시할 수 없습니다.")
                self.thumb_label.setPixmap(QPixmap())
        else:
            self.thumb_label.setText("썸네일 없음")
            self.thumb_label.setPixmap(QPixmap())

        self.statusBar().showMessage("완료")

    def on_error(self, msg: str):
        self.fetch_btn.setEnabled(True)
        self.statusBar().showMessage(msg)
        self.thumb_label.setText("오류")
        self.thumb_label.setPixmap(QPixmap())
        self.title_label.setText("제목: (오류)")
        self.views_label.setText("조회수: (오류)")

    def on_download(self):
        url = self.url_edit.text().strip()
        if not url:
            self.statusBar().showMessage("URL을 입력한 뒤 다운로드하세요.")
            return
        download_dir = get_downloads_dir()
        self.download_btn.setEnabled(False)
        self.statusBar().showMessage("다운로드 준비 중...")

        self._download_worker = DownloadWorker(url, download_dir)
        self._download_worker.progress.connect(self._on_download_progress)
        self._download_worker.finished.connect(self._on_download_finished)
        self._download_worker.error.connect(self._on_download_error)
        self._download_worker.start()

    def _on_download_progress(self, msg: str):
        self.statusBar().showMessage(msg)

    def _on_download_finished(self, path: str):
        self.download_btn.setEnabled(True)
        self.statusBar().showMessage(f"다운로드 완료: {path}")

    def _on_download_error(self, msg: str):
        self.download_btn.setEnabled(True)
        self.statusBar().showMessage(msg)


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
