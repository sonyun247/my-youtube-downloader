import os
import yt_dlp
from PyQt6.QtCore import QThread, pyqtSignal

class DownloadWorker(QThread):
    # Signals for communicating with the main GUI thread
    info_received = pyqtSignal(str, dict)     # task_id, video_info
    progress_updated = pyqtSignal(str, dict)  # task_id, progress_info
    finished = pyqtSignal(str, str)          # task_id, filepath
    error_occurred = pyqtSignal(str, str)     # task_id, error_msg

    def __init__(self, task_id, url, download_dir, format_type='mp4_best', limit_speed=None):
        super().__init__()
        self.task_id = task_id
        self.url = url
        self.download_dir = download_dir
        self.format_type = format_type
        self.limit_speed = limit_speed  # Speed in bytes/sec or None
        self._is_cancelled = False

    def run(self):
        try:
            # 1. Fetch Video Info first (non-download step)
            import urllib.request
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                info_dict = ydl.extract_info(self.url, download=False)
                video_title = info_dict.get('title', 'Unknown Title')
                thumbnail_url = info_dict.get('thumbnail', '')
                duration = info_dict.get('duration', 0)
                
                thumbnail_data = None
                if thumbnail_url:
                    try:
                        # Fetch thumbnail bytes
                        req = urllib.request.Request(
                            thumbnail_url, 
                            headers={'User-Agent': 'Mozilla/5.0'}
                        )
                        with urllib.request.urlopen(req, timeout=5) as response:
                            thumbnail_data = response.read()
                    except Exception as img_err:
                        print(f"Failed to fetch thumbnail: {img_err}")

                # Emit info to UI so it can display the title and thumbnail
                self.info_received.emit(self.task_id, {
                    'title': video_title,
                    'thumbnail_data': thumbnail_data,
                    'duration': duration,
                })

            if self._is_cancelled:
                self.error_occurred.emit(self.task_id, "Cancelled by user")
                return

            # 2. Setup download options based on format_type
            # If ffmpeg is not installed, 'best' format will work without merging.
            # 'bestvideo+bestaudio' requires ffmpeg. We will use 'best' as a safe default for video.
            ydl_opts = {
                'outtmpl': os.path.join(self.download_dir, '%(title)s.%(ext)s'),
                'progress_hooks': [self._progress_hook],
                'noprogress': True,
                'quiet': True,
            }

            if self.format_type == 'mp4_best':
                # Safe option: get the best format that contains both video and audio
                ydl_opts['format'] = 'best[ext=mp4]/best'
            elif self.format_type == 'video_hd':
                # HD option: merges best video and best audio (requires ffmpeg)
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            elif self.format_type == 'mp3_audio':
                # Audio only option
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            elif self.format_type == 'm4a_audio':
                # M4A Audio (often doesn't require ffmpeg transcoding if source is m4a)
                ydl_opts['format'] = 'bestaudio[ext=m4a]/best'

            # Apply speed limit if set
            if self.limit_speed:
                # yt-dlp expects ratelimit in bytes/sec
                ydl_opts['ratelimit'] = self.limit_speed

            # 3. Perform download
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.info_dict = ydl.extract_info(self.url, download=True)
                # Get the final file path if available
                filepath = ydl.prepare_filename(self.info_dict)
                # If converted to mp3, extension changes
                if self.format_type == 'mp3_audio':
                    base, _ = os.path.splitext(filepath)
                    filepath = base + '.mp3'
                
                if not self._is_cancelled:
                    self.finished.emit(self.task_id, filepath)

        except Exception as e:
            if self._is_cancelled:
                self.error_occurred.emit(self.task_id, "Cancelled by user")
            else:
                self.error_occurred.emit(self.task_id, str(e))

    def cancel(self):
        self._is_cancelled = True
        # Terminate the thread if it's running
        self.terminate()
        self.wait()

    def _progress_hook(self, d):
        if self._is_cancelled:
            raise Exception("Download cancelled")

        if d['status'] == 'downloading':
            downloaded = d.get('downloaded_bytes', 0)
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            speed = d.get('speed', 0)
            eta = d.get('eta', 0)

            percent = 0
            if total > 0:
                percent = int((downloaded / total) * 100)

            # Format speed and ETA to user-friendly strings
            speed_str = self._format_speed(speed)
            eta_str = self._format_eta(eta)

            self.progress_updated.emit(self.task_id, {
                'percent': percent,
                'downloaded': downloaded,
                'total': total,
                'speed_str': speed_str,
                'eta_str': eta_str,
                'status': 'downloading'
            })
        elif d['status'] == 'finished':
            self.progress_updated.emit(self.task_id, {
                'percent': 100,
                'speed_str': '0 B/s',
                'eta_str': '00:00',
                'status': 'processing' # Merging video/audio or post-processing
            })

    def _format_speed(self, speed):
        if speed is None or speed == 0:
            return "0 B/s"
        for unit in ['B/s', 'KB/s', 'MB/s', 'GB/s']:
            if speed < 1024.0:
                return f"{speed:.1f} {unit}"
            speed /= 1024.0
        return f"{speed:.1f} TB/s"

    def _format_eta(self, eta):
        if eta is None or eta == 0:
            return "--:--"
        mins, secs = divmod(eta, 60)
        hours, mins = divmod(mins, 60)
        if hours > 0:
            return f"{hours:02d}:{mins:02d}:{secs:02d}"
        return f"{mins:02d}:{secs:02d}"
