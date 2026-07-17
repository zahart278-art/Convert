import sys
import os
import subprocess
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import re

class AudioConverter(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.source_folder = ""
        self.output_folder = ""
        self.convert_to = "ogg"
        self.rename_enabled = True
        self.continue_numbering = True
        self.max_workers = 3
        self.is_converting = False
        
        self.formats = {
            "ogg": {"codec": "libvorbis", "ext": ".ogg"},
            "wav": {"codec": "pcm_s16le", "ext": ".wav"},
            "flac": {"codec": "flac", "ext": ".flac"},
            "aac": {"codec": "aac", "ext": ".aac"},
            "m4a": {"codec": "aac", "ext": ".m4a"},
            "opus": {"codec": "libopus", "ext": ".opus"},
            "mp3": {"codec": "libmp3lame", "ext": ".mp3"}
        }
        
        self.ffmpeg_path = self.find_ffmpeg()
        
        self.processed_count = 0
        self.total_files = 0
        self.lock = threading.Lock()
        
        self.initUI()
        
    def find_ffmpeg(self):
        if os.path.exists("ffmpeg.exe"):
            return "ffmpeg.exe"
        if os.path.exists("ffmpeg"):
            return "ffmpeg"
            
        try:
            result = subprocess.run(['where', 'ffmpeg'], capture_output=True, text=True)
            if result.returncode == 0:
                return 'ffmpeg'
        except:
            pass
            
        return None
        
    def get_next_track_number(self, output_folder, extension):
        if not os.path.exists(output_folder):
            return 1
            
        pattern = re.compile(r'^track(\d+)' + re.escape(extension) + r'$', re.IGNORECASE)
        max_number = 0
        
        for filename in os.listdir(output_folder):
            match = pattern.match(filename)
            if match:
                number = int(match.group(1))
                if number > max_number:
                    max_number = number
                    
        return max_number + 1
        
    def initUI(self):
        self.setWindowTitle("🎵 Аудио Конвертер (Многопоточный)")
        self.setGeometry(100, 100, 750, 580)
        self.setMinimumWidth(650)
        
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
            }
            QGroupBox {
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                font-weight: bold;
                background-color: #3c3c3c;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit {
                background-color: #4a4a4a;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px;
            }
            QLineEdit:disabled {
                background-color: #3a3a3a;
                color: #888;
            }
            QPushButton {
                background-color: #4a4a4a;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px 10px;
            }
            QPushButton:hover {
                background-color: #5a5a5a;
                border: 1px solid #777;
            }
            QPushButton:pressed {
                background-color: #3a3a3a;
            }
            QPushButton:disabled {
                background-color: #3a3a3a;
                color: #666;
            }
            QComboBox {
                background-color: #4a4a4a;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 3px;
            }
            QComboBox:hover {
                border: 1px solid #777;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #ffffff;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: #4a4a4a;
                color: #ffffff;
                border: 1px solid #555;
                selection-background-color: #5a5a5a;
            }
            QCheckBox {
                color: #ffffff;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                background-color: #4a4a4a;
                border: 1px solid #555;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background-color: #4CAF50;
                border: 1px solid #4CAF50;
            }
            QCheckBox::indicator:hover {
                border: 1px solid #777;
            }
            QSpinBox {
                background-color: #4a4a4a;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 3px;
            }
            QSpinBox:hover {
                border: 1px solid #777;
            }
            QListWidget {
                background-color: #3a3a3a;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 3px;
            }
            QListWidget::item:selected {
                background-color: #4a6a8a;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #00ff00;
                border: 1px solid #555;
                border-radius: 3px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 11px;
            }
            QTextEdit:disabled {
                background-color: #2a2a2a;
                color: #666;
            }
            QStatusBar {
                color: #ffffff;
                background-color: #2b2b2b;
            }
            QProgressBar {
                background-color: #3a3a3a;
                border: 1px solid #555;
                border-radius: 3px;
                text-align: center;
                color: #ffffff;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
            QScrollBar:vertical {
                background-color: #3a3a3a;
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background-color: #5a5a5a;
                border-radius: 6px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #6a6a6a;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        
        title = QLabel("🎵 Конвертер аудио файлов (Многопоточный)")
        title.setStyleSheet("""
            font-size: 20px; 
            font-weight: bold; 
            color: #ffffff;
            padding: 5px;
        """)
        layout.addWidget(title)
        
        source_group = QGroupBox("📁 Исходная папка (с MP3 файлами)")
        source_layout = QVBoxLayout()
        
        source_edit_layout = QHBoxLayout()
        self.source_path_edit = QLineEdit()
        self.source_path_edit.setPlaceholderText("Выберите папку с MP3 файлами...")
        self.source_path_edit.setReadOnly(True)
        
        source_browse_btn = QPushButton("Обзор...")
        source_browse_btn.clicked.connect(self.browse_source_folder)
        
        source_edit_layout.addWidget(self.source_path_edit)
        source_edit_layout.addWidget(source_browse_btn)
        source_layout.addLayout(source_edit_layout)
        
        source_group.setLayout(source_layout)
        layout.addWidget(source_group)
        
        output_group = QGroupBox("📁 Папка назначения (куда сохранять)")
        output_layout = QVBoxLayout()
        
        output_edit_layout = QHBoxLayout()
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setPlaceholderText("Выберите папку для сохранения...")
        self.output_path_edit.setReadOnly(True)
        
        output_browse_btn = QPushButton("Обзор...")
        output_browse_btn.clicked.connect(self.browse_output_folder)
        
        output_edit_layout.addWidget(self.output_path_edit)
        output_edit_layout.addWidget(output_browse_btn)
        output_layout.addLayout(output_edit_layout)
        
        output_group.setLayout(output_layout)
        layout.addWidget(output_group)
        
        settings_group = QGroupBox("⚙️ Настройки конвертации")
        settings_layout = QGridLayout()
        
        settings_layout.addWidget(QLabel("Формат:"), 0, 0)
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(self.formats.keys()))
        self.format_combo.setCurrentText("ogg")
        self.format_combo.currentTextChanged.connect(self.on_format_changed)
        settings_layout.addWidget(self.format_combo, 0, 1)
        
        self.rename_checkbox = QCheckBox("Переименовывать в trackN")
        self.rename_checkbox.setChecked(True)
        self.rename_checkbox.toggled.connect(self.on_rename_toggled)
        settings_layout.addWidget(self.rename_checkbox, 0, 2)
        
        self.continue_checkbox = QCheckBox("Продолжить нумерацию (trackN)")
        self.continue_checkbox.setChecked(True)
        self.continue_checkbox.setToolTip("Если включено, будет искать существующие trackN файлы и продолжать нумерацию")
        settings_layout.addWidget(self.continue_checkbox, 1, 0, 1, 2)
        
        settings_layout.addWidget(QLabel("Потоков:"), 2, 0)
        self.thread_spinbox = QSpinBox()
        self.thread_spinbox.setRange(1, 10)
        self.thread_spinbox.setValue(3)
        self.thread_spinbox.setToolTip("Количество одновременно конвертируемых файлов")
        settings_layout.addWidget(self.thread_spinbox, 2, 1)
        
        self.bitrate_label = QLabel("Битрейт: 192k (по умолчанию)")
        self.bitrate_label.setStyleSheet("color: #aaa; font-size: 11px;")
        settings_layout.addWidget(self.bitrate_label, 3, 0, 1, 3)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        ffmpeg_group = QGroupBox("🔧 Статус FFmpeg")
        ffmpeg_layout = QHBoxLayout()
        
        self.ffmpeg_status = QLabel()
        if self.ffmpeg_path:
            self.ffmpeg_status.setText(f"✅ FFmpeg найден: {self.ffmpeg_path}")
            self.ffmpeg_status.setStyleSheet("color: #4CAF50;")
        else:
            self.ffmpeg_status.setText("❌ FFmpeg не найден! Поместите ffmpeg.exe в папку программы")
            self.ffmpeg_status.setStyleSheet("color: #ff6b6b;")
        
        ffmpeg_layout.addWidget(self.ffmpeg_status)
        ffmpeg_group.setLayout(ffmpeg_layout)
        layout.addWidget(ffmpeg_group)
        
        info_group = QGroupBox("📊 Информация")
        info_layout = QVBoxLayout()
        
        self.files_count_label = QLabel("Найдено файлов: 0")
        self.files_list = QListWidget()
        self.files_list.setMaximumHeight(80)
        
        info_layout.addWidget(self.files_count_label)
        info_layout.addWidget(self.files_list)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        self.convert_btn = QPushButton("🚀 Начать конвертацию")
        self.convert_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QPushButton:disabled {
                background-color: #3a3a3a;
                color: #666;
                border: 1px solid #555;
            }
        """)
        self.convert_btn.clicked.connect(self.convert_audio)
        self.convert_btn.setEnabled(False)
        layout.addWidget(self.convert_btn)
        
        self.stop_btn = QPushButton("⏹️ Остановить")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:pressed {
                background-color: #b71c1c;
            }
            QPushButton:disabled {
                background-color: #3a3a3a;
                color: #666;
                border: 1px solid #555;
            }
        """)
        self.stop_btn.clicked.connect(self.stop_conversion)
        self.stop_btn.setEnabled(False)
        layout.addWidget(self.stop_btn)
        
        log_group = QGroupBox("📝 Лог конвертации")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(120)
        self.log_text.setStyleSheet("""
            background-color: #1e1e1e;
            color: #00ff00;
            border: 1px solid #555;
            border-radius: 3px;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 11px;
        """)
        
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        clear_log_btn = QPushButton("🗑️ Очистить лог")
        clear_log_btn.clicked.connect(self.clear_log)
        layout.addWidget(clear_log_btn)
        
        self.statusBar().showMessage("Готов к работе")
        
    def browse_source_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку с MP3 файлами")
        if folder:
            self.source_folder = folder
            self.source_path_edit.setText(folder)
            self.update_files_list()
            self.check_ready()
            
    def browse_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку для сохранения")
        if folder:
            self.output_folder = folder
            self.output_path_edit.setText(folder)
            self.check_ready()
            
    def on_format_changed(self, format_name):
        self.convert_to = format_name
        self.log_message(f"Выбран формат: {format_name}")
        self.check_ready()
        
    def on_rename_toggled(self, checked):
        self.rename_enabled = checked
        self.continue_checkbox.setEnabled(checked)  # Отключаем продолжение нумерации если переименование выключено
        self.log_message(f"Переименование: {'включено' if checked else 'выключено'}")
        
    def update_files_list(self):
        self.files_list.clear()
        if self.source_folder and os.path.exists(self.source_folder):
            mp3_files = [f for f in os.listdir(self.source_folder) 
                        if f.lower().endswith('.mp3')]
            mp3_files.sort()
            
            for file in mp3_files:
                self.files_list.addItem(file)
                
            self.files_count_label.setText(f"Найдено файлов: {len(mp3_files)}")
            
            if len(mp3_files) > 0:
                self.statusBar().showMessage(f"Найдено {len(mp3_files)} MP3 файлов")
            else:
                self.statusBar().showMessage("MP3 файлы не найдены в выбранной папке")
                
    def check_ready(self):
        ready = True
        
        if not self.source_folder or not os.path.exists(self.source_folder):
            ready = False
        elif not self.output_folder or not os.path.exists(self.output_folder):
            ready = False
        elif not self.ffmpeg_path:
            ready = False
        else:
            mp3_files = [f for f in os.listdir(self.source_folder) 
                        if f.lower().endswith('.mp3')]
            if len(mp3_files) == 0:
                ready = False
        
        self.convert_btn.setEnabled(ready and not self.is_converting)
        self.stop_btn.setEnabled(self.is_converting)
        
    def log_message(self, message):
        self.log_text.append(message)
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
    def clear_log(self):
        self.log_text.clear()
        
    def stop_conversion(self):
        self.is_converting = False
        self.log_message("⏹️ Остановка конвертации...")
        self.statusBar().showMessage("⏹️ Конвертация остановлена пользователем")
        self.convert_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        
    def convert_audio(self):
        if not self.source_folder or not self.output_folder:
            QMessageBox.warning(self, "Ошибка", "Выберите исходную и целевую папки")
            return
            
        mp3_files = [f for f in os.listdir(self.source_folder) 
                    if f.lower().endswith('.mp3')]
        
        if not mp3_files:
            QMessageBox.warning(self, "Ошибка", "В выбранной папке нет MP3 файлов")
            return
            
        mp3_files.sort()
        
        self.is_converting = True
        self.processed_count = 0
        self.total_files = len(mp3_files)
        
        self.convert_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximum(self.total_files)
        
        self.max_workers = self.thread_spinbox.value()
        
        start_number = 1
        if self.rename_enabled and self.continue_checkbox.isChecked():
            ext = self.formats[self.convert_to]['ext']
            start_number = self.get_next_track_number(self.output_folder, ext)
            self.log_message(f"🔄 Продолжение нумерации с track{start_number}")
        
        self.log_message(f"🚀 Запуск многопоточной конвертации ({self.max_workers} потоков)")
        self.log_message(f"📊 Всего файлов: {self.total_files}")
        
        self.conversion_thread = ConversionThread(
            self.source_folder,
            self.output_folder,
            mp3_files,
            self.convert_to,
            self.rename_enabled,
            self.formats[self.convert_to],
            self.ffmpeg_path,
            self.max_workers,
            start_number,
            self.continue_checkbox.isChecked()
        )
        self.conversion_thread.progress.connect(self.on_conversion_progress)
        self.conversion_thread.finished.connect(self.on_conversion_finished)
        self.conversion_thread.error.connect(self.on_conversion_error)
        self.conversion_thread.file_done.connect(self.on_file_done)
        self.conversion_thread.start()
        
    def on_file_done(self, filename, success):
        with self.lock:
            self.processed_count += 1
            self.progress_bar.setValue(self.processed_count)
            if success:
                self.statusBar().showMessage(f"✅ [{self.processed_count}/{self.total_files}] {filename}")
            else:
                self.statusBar().showMessage(f"❌ [{self.processed_count}/{self.total_files}] Ошибка: {filename}")
        
    def on_conversion_progress(self, message):
        self.log_message(message)
        
    def on_conversion_finished(self):
        self.is_converting = False
        self.convert_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage("✅ Конвертация завершена!")
        QMessageBox.information(self, "Успех", "Конвертация успешно завершена!")
        
    def on_conversion_error(self, error_message):
        self.is_converting = False
        self.log_message(f"❌ Ошибка: {error_message}")
        self.statusBar().showMessage("❌ Ошибка конвертации")
        self.convert_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        QMessageBox.critical(self, "Ошибка", f"Произошла ошибка:\n{error_message}")

class ConversionThread(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)
    file_done = pyqtSignal(str, bool)
    
    def __init__(self, source_folder, output_folder, files, format_name, rename_enabled, format_info, ffmpeg_path, max_workers, start_number, continue_numbering):
        super().__init__()
        self.source_folder = source_folder
        self.output_folder = output_folder
        self.files = files
        self.format_name = format_name
        self.rename_enabled = rename_enabled
        self.format_info = format_info
        self.ffmpeg_path = ffmpeg_path
        self.max_workers = max_workers
        self.start_number = start_number
        self.continue_numbering = continue_numbering
        self.stop_flag = False
        self.counter_lock = threading.Lock()
        self.current_number = start_number
        
    def get_next_number(self):
        with self.counter_lock:
            num = self.current_number
            self.current_number += 1
            return num
        
    def stop(self):
        self.stop_flag = True
        
    def convert_single_file(self, filename):
        if self.stop_flag:
            return filename, False, "Остановлено пользователем"
            
        try:
            input_path = os.path.join(self.source_folder, filename)
            
            if self.rename_enabled:
                track_num = self.get_next_number()
                output_filename = f"track{track_num}{self.format_info['ext']}"
            else:
                name_without_ext = os.path.splitext(filename)[0]
                output_filename = f"{name_without_ext}{self.format_info['ext']}"
            
            output_path = os.path.join(self.output_folder, output_filename)
            
            cmd = [
                self.ffmpeg_path,
                '-i', input_path,
                '-acodec', self.format_info['codec'],
                '-y'
            ]
            
            if self.format_name in ['ogg', 'mp3', 'aac']:
                cmd.extend(['-b:a', '192k'])
            elif self.format_name == 'opus':
                cmd.extend(['-b:a', '128k'])
                
            cmd.append(output_path)
            
            self.progress.emit(f"🎵 Конвертирую: {filename} -> {output_filename}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                return filename, False, result.stderr
            
            return filename, True, f"Успешно -> {output_filename}"
            
        except Exception as e:
            return filename, False, str(e)
        
    def run(self):
        try:
            if not self.ffmpeg_path:
                self.error.emit("FFmpeg не найден! Поместите ffmpeg.exe в папку программы")
                return
                
            if not os.path.exists(self.ffmpeg_path):
                self.error.emit(f"FFmpeg не найден по пути: {self.ffmpeg_path}")
                return
            
            if self.rename_enabled and self.continue_numbering:
                self.progress.emit(f"🔄 Нумерация начинается с track{self.start_number}")
            
            self.progress.emit(f"🔄 Запуск {self.max_workers} потоков...")
            
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {}
                for filename in self.files:
                    if self.stop_flag:
                        break
                    future = executor.submit(self.convert_single_file, filename)
                    futures[future] = filename
                
                for future in as_completed(futures):
                    if self.stop_flag:
                        break
                    filename = futures[future]
                    try:
                        result_filename, success, message = future.result()
                        self.file_done.emit(result_filename, success)
                        if success:
                            self.progress.emit(f"✅ {message}")
                        else:
                            self.progress.emit(f"❌ Ошибка: {result_filename} - {message}")
                    except Exception as e:
                        self.progress.emit(f"❌ Ошибка при обработке {filename}: {str(e)}")
                        self.file_done.emit(filename, False)
            
            if self.stop_flag:
                self.progress.emit("⏹️ Конвертация остановлена")
            else:
                self.progress.emit("✅ Все файлы обработаны!")
                
            self.finished.emit()
            
        except Exception as e:
            self.error.emit(str(e))

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(43, 43, 43))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Base, QColor(30, 30, 30))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(43, 43, 43))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Text, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Button, QColor(58, 58, 58))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(74, 106, 138))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)
    
    window = AudioConverter()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
