import os
import sys
import uuid
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLineEdit, QPushButton, QComboBox, QListWidget, QListWidgetItem, 
    QLabel, QProgressBar, QFileDialog, QCheckBox, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QByteArray
from PyQt6.QtGui import QPixmap, QIcon, QFont, QClipboard

from downloader import DownloadWorker

class DownloadItemWidget(QWidget):
    # Signals to communicate cancel/delete actions back to main window
    cancel_requested = pyqtSignal(str)
    delete_requested = pyqtSignal(str)

    def __init__(self, task_id, url, format_type, parent=None):
        super().__init__(parent)
        self.task_id = task_id
        self.url = url
        self.format_type = format_type
        self.status = "queued"  # queued, downloading, finished, error, cancelled

        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # 1. Thumbnail Image (Placeholder initially)
        self.thumb_label = QLabel(self)
        self.thumb_label.setFixedSize(96, 54)
        self.thumb_label.setStyleSheet("background-color: #222228; border-radius: 4px;")
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Load a default visual icon or text
        self.thumb_label.setText("🎥")
        layout.addWidget(self.thumb_label)

        # 2. Main Info Container (VBox)
        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)

        # Title / URL
        self.title_label = QLabel("비디오 정보 로딩 중...", self)
        self.title_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: #ffffff;")
        self.title_label.setWordWrap(False)
        self.title_label.setToolTip(self.url)
        info_layout.addWidget(self.title_label)

        # Progress Bar
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #222228;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #8c52ff, stop:1 #526eff);
                border-radius: 4px;
            }
        """)
        info_layout.addWidget(self.progress_bar)

        # Stats Layout (HBox: Percent, Speed, ETA, Format)
        stats_layout = QHBoxLayout()
        
        self.percent_label = QLabel("0%", self)
        self.percent_label.setStyleSheet("color: #b0bec5; font-size: 11px;")
        
        self.speed_label = QLabel("대기 중", self)
        self.speed_label.setStyleSheet("color: #b0bec5; font-size: 11px;")

        self.eta_label = QLabel("ETA: --:--", self)
        self.eta_label.setStyleSheet("color: #b0bec5; font-size: 11px;")

        self.format_label = QLabel(self.format_type.upper().replace('_', ' '), self)
        self.format_label.setStyleSheet("color: #8c52ff; font-size: 10px; font-weight: bold; background-color: #221a35; padding: 2px 6px; border-radius: 3px;")

        stats_layout.addWidget(self.percent_label)
        stats_layout.addWidget(self.speed_label)
        stats_layout.addWidget(self.eta_label)
        stats_layout.addStretch()
        stats_layout.addWidget(self.format_label)
        
        info_layout.addLayout(stats_layout)
        layout.addLayout(info_layout, stretch=1)

        # 3. Control Buttons Container
        self.btn_action = QPushButton("취소", self)
        self.btn_action.setFixedSize(60, 28)
        self.btn_action.setStyleSheet("""
            QPushButton {
                background-color: #2a2a35;
                color: #ff5252;
                border: 1px solid #ff5252;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff5252;
                color: #ffffff;
            }
        """)
        self.btn_action.clicked.connect(self.on_action_clicked)
        layout.addWidget(self.btn_action)

    def update_info(self, title, thumbnail_data):
        self.title_label.setText(title)
        if thumbnail_data:
            pixmap = QPixmap()
            if pixmap.loadFromData(thumbnail_data):
                self.thumb_label.setText("")  # Remove placeholder emoji
                self.thumb_label.setPixmap(pixmap.scaled(96, 54, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def update_progress(self, data):
        self.status = "downloading"
        percent = data.get('percent', 0)
        self.progress_bar.setValue(percent)
        self.percent_label.setText(f"{percent}%")
        
        if data.get('status') == 'processing':
            self.speed_label.setText("파일 변환/병합 중...")
            self.eta_label.setText("")
        else:
            self.speed_label.setText(data.get('speed_str', '0 B/s'))
            self.eta_label.setText(f"남은 시간: {data.get('eta_str', '--:--')}")

    def set_finished(self, filepath):
        self.status = "finished"
        self.progress_bar.setValue(100)
        self.percent_label.setText("100%")
        self.speed_label.setText("완료됨")
        self.speed_label.setStyleSheet("color: #4caf50; font-size: 11px;")
        self.eta_label.setText("")
        
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #222228;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #4caf50;
                border-radius: 4px;
            }
        """)

        # Change action button to "삭제"
        self.btn_action.setText("삭제")
        self.btn_action.setStyleSheet("""
            QPushButton {
                background-color: #2a2a35;
                color: #b0bec5;
                border: 1px solid #555565;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #b0bec5;
                color: #121214;
            }
        """)

    def set_error(self, error_msg):
        self.status = "error"
        self.title_label.setText(f"[오류] {self.title_label.text()}")
        self.speed_label.setText("오류 발생")
        self.speed_label.setStyleSheet("color: #ff5252; font-size: 11px;")
        self.eta_label.setText("")
        self.title_label.setToolTip(f"{self.url}\n오류 내용: {error_msg}")

        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #222228;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #ff5252;
                border-radius: 4px;
            }
        """)

        # Change action button to "삭제"
        self.btn_action.setText("삭제")
        self.btn_action.setStyleSheet("""
            QPushButton {
                background-color: #2a2a35;
                color: #ff5252;
                border: 1px solid #ff5252;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff5252;
                color: #ffffff;
            }
        """)

    def on_action_clicked(self):
        if self.status in ["queued", "downloading"]:
            self.cancel_requested.emit(self.task_id)
        else:
            self.delete_requested.emit(self.task_id)


class YoutubeDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube Premium Downloader")
        self.resize(750, 600)
        
        # Track active workers and their widgets
        self.workers = {}
        self.task_widgets = {}

        self.init_ui()
        self.init_clipboard()

    def init_ui(self):
        # Apply premium dark stylesheet
        self.setStyleSheet("""
            QMainWindow {
                background-color: #121214;
            }
            QWidget {
                color: #ffffff;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                font-size: 12px;
            }
            QLineEdit {
                background-color: #1a1a24;
                border: 1px solid #323242;
                border-radius: 6px;
                padding: 8px 12px;
                color: #ffffff;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #8c52ff;
            }
            QPushButton {
                background-color: #222232;
                border: 1px solid #323242;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
                font-size: 13px;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #2e2e42;
                border-color: #555575;
            }
            QPushButton:pressed {
                background-color: #1a1a2a;
            }
            QComboBox {
                background-color: #1a1a24;
                border: 1px solid #323242;
                border-radius: 6px;
                padding: 6px 12px;
                color: #ffffff;
                font-size: 12px;
                min-width: 100px;
            }
            QComboBox:hover {
                border-color: #555575;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #1a1a24;
                border: 1px solid #323242;
                selection-background-color: #8c52ff;
                selection-color: #ffffff;
                color: #ffffff;
            }
            QCheckBox {
                font-size: 12px;
                color: #b0bec5;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 1px solid #323242;
                background-color: #1a1a24;
            }
            QCheckBox::indicator:checked {
                background-color: #8c52ff;
                border-color: #8c52ff;
            }
            QListWidget {
                background-color: #16161c;
                border: 1px solid #222232;
                border-radius: 8px;
                outline: none;
                padding: 5px;
            }
            QListWidget::item {
                background-color: #1f1f2a;
                border-radius: 6px;
                margin-bottom: 8px;
            }
            QListWidget::item:hover {
                background-color: #272738;
            }
        """)

        # Main Central Widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # 1. Header Title
        header_label = QLabel("🚀 YOUTUBE PREMIUM DOWNLOADER", self)
        header_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header_label.setStyleSheet("color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8c52ff, stop:1 #00d2ff); letter-spacing: 1px; margin-bottom: 5px;")
        main_layout.addWidget(header_label)

        # 2. Add Task Area (HBox)
        input_container = QFrame(self)
        input_container.setStyleSheet("background-color: #1a1a24; border-radius: 8px;")
        input_layout = QHBoxLayout(input_container)
        input_layout.setContentsMargins(10, 10, 10, 10)
        input_layout.setSpacing(10)

        self.url_input = QLineEdit(self)
        self.url_input.setPlaceholderText("여기에 유튜브 URL을 붙여넣으세요 (예: https://www.youtube.com/watch?v=...)")
        self.url_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        input_layout.addWidget(self.url_input)

        self.btn_add_task = QPushButton("작업 추가", self)
        self.btn_add_task.setStyleSheet("""
            QPushButton {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #8c52ff, stop:1 #526eff);
                border: none;
                border-radius: 6px;
                padding: 10px 24px;
                color: #ffffff;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #9d66ff, stop:1 #6780ff);
            }
        """)
        self.btn_add_task.clicked.connect(self.add_download_task)
        input_layout.addWidget(self.btn_add_task)
        main_layout.addWidget(input_container)

        # 3. Settings Area (Grid / HBox)
        settings_container = QFrame(self)
        settings_container.setStyleSheet("background-color: #1a1a24; border-radius: 8px; padding: 5px;")
        settings_layout = QHBoxLayout(settings_container)
        settings_layout.setContentsMargins(12, 10, 12, 10)
        settings_layout.setSpacing(15)

        # Format selector
        format_vbox = QVBoxLayout()
        format_vbox.setSpacing(4)
        format_label = QLabel("다운로드 형식", self)
        format_label.setStyleSheet("color: #b0bec5; font-size: 11px;")
        self.combo_format = QComboBox(self)
        self.combo_format.addItem("일반 비디오 (MP4)", "mp4_best")
        self.combo_format.addItem("최고 화질 비디오 (Muxed)", "video_hd")
        self.combo_format.addItem("오디오 전용 (MP3)", "mp3_audio")
        self.combo_format.addItem("오디오 전용 (M4A)", "m4a_audio")
        format_vbox.addWidget(format_label)
        format_vbox.addWidget(self.combo_format)
        settings_layout.addLayout(format_vbox)

        # Speed limit
        speed_vbox = QVBoxLayout()
        speed_vbox.setSpacing(4)
        speed_label = QLabel("속도 제한", self)
        speed_label.setStyleSheet("color: #b0bec5; font-size: 11px;")
        self.combo_speed = QComboBox(self)
        self.combo_speed.addItem("제한 없음", None)
        self.combo_speed.addItem("1 MB/s", 1024 * 1024)
        self.combo_speed.addItem("5 MB/s", 5 * 1024 * 1024)
        self.combo_speed.addItem("10 MB/s", 10 * 1024 * 1024)
        speed_vbox.addWidget(speed_label)
        speed_vbox.addWidget(self.combo_speed)
        settings_layout.addLayout(speed_vbox)

        # Download directory selector
        dir_vbox = QVBoxLayout()
        dir_vbox.setSpacing(4)
        dir_label = QLabel("저장 위치", self)
        dir_label.setStyleSheet("color: #b0bec5; font-size: 11px;")
        
        dir_hbox = QHBoxLayout()
        dir_hbox.setSpacing(5)
        
        default_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        self.dir_input = QLineEdit(default_dir, self)
        self.dir_input.setFixedHeight(28)
        self.dir_input.setStyleSheet("padding: 4px 8px; font-size: 11px;")
        
        self.btn_browse = QPushButton("찾아보기...", self)
        self.btn_browse.setFixedHeight(28)
        self.btn_browse.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        self.btn_browse.clicked.connect(self.browse_directory)
        
        dir_hbox.addWidget(self.dir_input)
        dir_hbox.addWidget(self.btn_browse)
        
        dir_vbox.addWidget(dir_label)
        dir_vbox.addLayout(dir_hbox)
        settings_layout.addLayout(dir_vbox, stretch=1)

        main_layout.addWidget(settings_container)

        # 4. Clipboard option & Stats Row
        option_row = QHBoxLayout()
        self.chk_clipboard = QCheckBox("클립보드 감시 (유튜브 URL 감지 시 자동 입력)", self)
        self.chk_clipboard.setChecked(True)
        option_row.addWidget(self.chk_clipboard)
        
        option_row.addStretch()
        
        self.lbl_task_stats = QLabel("작업: 완료 0개 / 대기 0개", self)
        self.lbl_task_stats.setStyleSheet("color: #b0bec5;")
        option_row.addWidget(self.lbl_task_stats)
        main_layout.addLayout(option_row)

        # 5. Task List Area
        self.task_list_widget = QListWidget(self)
        main_layout.addWidget(self.task_list_widget)

    def init_clipboard(self):
        self.clipboard = QApplication.clipboard()
        self.clipboard.dataChanged.connect(self.on_clipboard_changed)
        self.last_clipboard_text = ""

    def on_clipboard_changed(self):
        if not self.chk_clipboard.isChecked():
            return
        
        text = self.clipboard.text().strip()
        if text == self.last_clipboard_text:
            return

        # Simple check for youtube video links
        if "youtube.com/watch" in text or "youtu.be/" in text or "youtube.com/shorts" in text:
            self.last_clipboard_text = text
            self.url_input.setText(text)
            # visual cue: briefly highlight URL input border (optional, simple color focus)
            self.url_input.setFocus()
            self.url_input.selectAll()

    def browse_directory(self):
        selected_dir = QFileDialog.getExistingDirectory(self, "저장할 폴더 선택", self.dir_input.text())
        if selected_dir:
            self.dir_input.setText(selected_dir)

    def add_download_task(self):
        url = self.url_input.text().strip()
        if not url:
            return

        # Clear input field
        self.url_input.clear()

        task_id = str(uuid.uuid4())
        format_type = self.combo_format.currentData()
        limit_speed = self.combo_speed.currentData()
        download_dir = self.dir_input.text()

        # Create Task UI Widget
        task_widget = DownloadItemWidget(task_id, url, format_type)
        task_widget.cancel_requested.connect(self.cancel_task)
        task_widget.delete_requested.connect(self.delete_task)

        # Insert to QListWidget
        item = QListWidgetItem(self.task_list_widget)
        item.setSizeHint(task_widget.sizeHint())
        self.task_list_widget.addItem(item)
        self.task_list_widget.setItemWidget(item, task_widget)

        # Store widget mappings
        self.task_widgets[task_id] = (item, task_widget)

        # Create Worker Thread
        worker = DownloadWorker(task_id, url, download_dir, format_type, limit_speed)
        
        # Connect signals
        worker.info_received.connect(self.on_worker_info)
        worker.progress_updated.connect(self.on_worker_progress)
        worker.finished.connect(self.on_worker_finished)
        worker.error_occurred.connect(self.on_worker_error)
        
        self.workers[task_id] = worker
        
        # Start download thread
        worker.start()
        self.update_task_stats()

    def on_worker_info(self, task_id, info):
        if task_id in self.task_widgets:
            _, widget = self.task_widgets[task_id]
            widget.update_info(info['title'], info['thumbnail_data'])

    def on_worker_progress(self, task_id, progress_data):
        if task_id in self.task_widgets:
            _, widget = self.task_widgets[task_id]
            widget.update_progress(progress_data)

    def on_worker_finished(self, task_id, filepath):
        if task_id in self.task_widgets:
            _, widget = self.task_widgets[task_id]
            widget.set_finished(filepath)
        
        # Clean up worker thread
        self.cleanup_worker(task_id)
        self.update_task_stats()

    def on_worker_error(self, task_id, error_msg):
        if task_id in self.task_widgets:
            _, widget = self.task_widgets[task_id]
            widget.set_error(error_msg)
            
        self.cleanup_worker(task_id)
        self.update_task_stats()

    def cancel_task(self, task_id):
        if task_id in self.workers:
            worker = self.workers[task_id]
            worker.cancel()
            self.cleanup_worker(task_id)
        
        if task_id in self.task_widgets:
            _, widget = self.task_widgets[task_id]
            widget.set_error("취소됨")
            
        self.update_task_stats()

    def delete_task(self, task_id):
        # Cancel if running
        if task_id in self.workers:
            self.cancel_task(task_id)

        # Remove from UI
        if task_id in self.task_widgets:
            item, widget = self.task_widgets[task_id]
            row = self.task_list_widget.row(item)
            self.task_list_widget.takeItem(row)
            del self.task_widgets[task_id]

        self.update_task_stats()

    def cleanup_worker(self, task_id):
        if task_id in self.workers:
            worker = self.workers[task_id]
            # Ensure safe thread exit
            if worker.isRunning():
                worker.quit()
                worker.wait()
            del self.workers[task_id]

    def update_task_stats(self):
        active = len(self.workers)
        completed = 0
        for _, (_, widget) in self.task_widgets.items():
            if widget.status == "finished":
                completed += 1
        
        self.lbl_task_stats.setText(f"작업: 완료 {completed}개 / 진행 중 {active}개")

    def closeEvent(self, event):
        # Terminate all active downloads on application close
        active_ids = list(self.workers.keys())
        for task_id in active_ids:
            self.cancel_task(task_id)
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = YoutubeDownloaderApp()
    window.show()
    sys.exit(app.exec())
