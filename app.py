import sys
import os
from pathlib import Path
from typing import List, Optional, Any, Tuple
try:
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QLabel, QListWidget, QProgressBar, QTextEdit,
        QFileDialog, QTabWidget, QGroupBox, QLineEdit, QComboBox,
        QSplitter, QMessageBox, QStatusBar, QFrame, QScrollArea,
        QGridLayout, QSizePolicy
    )
    from PySide6.QtCore import Qt, QThread, Signal, QSize, QMutex, QMutexLocker
    from PySide6.QtGui import QFont, QIcon, QColor, QPalette
    PYSIDE6 = True
except ImportError:
    from PyQt5.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QLabel, QListWidget, QProgressBar, QTextEdit,
        QFileDialog, QTabWidget, QGroupBox, QLineEdit, QComboBox,
        QSplitter, QMessageBox, QStatusBar, QFrame, QScrollArea,
        QGridLayout, QSizePolicy
    )
    from PyQt5.QtCore import Qt, QThread, pyqtSignal as Signal, QSize, QMutex, QMutexLocker
    from PyQt5.QtGui import QFont, QIcon, QColor, QPalette
    PYSIDE6 = False

from core.logger import LogManager
from core.document_tool import DocumentTool
from core.pdf_tool import PdfTool
from core.image_tool import ImageTool
from core.utils import is_valid_file, get_unique_path


class BaseWorker(QThread):
    progress_signal = Signal(int)
    log_signal = Signal(str, str)
    finished_signal = Signal(bool, str, Any)
    
    def __init__(self):
        super().__init__()
        self._is_running = True
        self.mutex = QMutex()
    
    def stop(self):
        with QMutexLocker(self.mutex):
            self._is_running = False
    
    def is_running(self):
        with QMutexLocker(self.mutex):
            return self._is_running


class DocxToPdfWorker(BaseWorker):
    def __init__(self, doc_tool, files, output_dir):
        super().__init__()
        self.doc_tool = doc_tool
        self.files = files
        self.output_dir = output_dir
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, fail = self.doc_tool.batch_docx_to_pdf(
                self.files, self.output_dir, progress
            )
            
            if self.is_running():
                self.finished_signal.emit(True, f"成功: {success}, 失败: {fail}", (success, fail))
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class PdfToDocxWorker(BaseWorker):
    def __init__(self, doc_tool, files, output_dir):
        super().__init__()
        self.doc_tool = doc_tool
        self.files = files
        self.output_dir = output_dir
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, fail = self.doc_tool.batch_pdf_to_docx(
                self.files, self.output_dir, progress
            )
            
            if self.is_running():
                self.finished_signal.emit(True, f"成功: {success}, 失败: {fail}", (success, fail))
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class ImageToPdfWorker(BaseWorker):
    def __init__(self, image_tool, files, output_path):
        super().__init__()
        self.image_tool = image_tool
        self.files = files
        self.output_path = output_path
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, msg = self.image_tool.images_to_pdf(
                self.files, self.output_path, progress
            )
            
            if self.is_running():
                self.finished_signal.emit(success, msg, None)
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class PdfMergeWorker(BaseWorker):
    def __init__(self, pdf_tool, files, output_path):
        super().__init__()
        self.pdf_tool = pdf_tool
        self.files = files
        self.output_path = output_path
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, msg = self.pdf_tool.merge_pdfs(
                self.files, self.output_path, progress
            )
            
            if self.is_running():
                self.finished_signal.emit(success, msg, None)
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class PdfSplitWorker(BaseWorker):
    def __init__(self, pdf_tool, pdf_path, output_dir, mode, ranges):
        super().__init__()
        self.pdf_tool = pdf_tool
        self.pdf_path = pdf_path
        self.output_dir = output_dir
        self.mode = mode
        self.ranges = ranges
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, fail, msg = self.pdf_tool.split_pdf(
                self.pdf_path, self.output_dir, self.mode, self.ranges, progress
            )
            
            if self.is_running():
                if msg:
                    self.finished_signal.emit(False, msg, None)
                else:
                    self.finished_signal.emit(True, f"成功: {success}, 失败: {fail}", (success, fail))
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class OcrWorker(BaseWorker):
    def __init__(self, image_tool, files, output_dir, lang):
        super().__init__()
        self.image_tool = image_tool
        self.files = files
        self.output_dir = output_dir
        self.lang = lang
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, fail = self.image_tool.batch_ocr(
                self.files, self.output_dir, self.lang, progress
            )
            
            if self.is_running():
                self.finished_signal.emit(True, f"成功: {success}, 失败: {fail}", (success, fail))
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class ExtractTextWorker(BaseWorker):
    def __init__(self, pdf_tool, pdf_path, output_path):
        super().__init__()
        self.pdf_tool = pdf_tool
        self.pdf_path = pdf_path
        self.output_path = output_path
    
    def run(self):
        try:
            def progress(p):
                if self.is_running():
                    self.progress_signal.emit(p)
            
            success, msg, text = self.pdf_tool.extract_text(
                self.pdf_path, self.output_path, progress
            )
            
            if self.is_running():
                self.finished_signal.emit(success, msg, text)
        except Exception as e:
            if self.is_running():
                self.finished_signal.emit(False, str(e), None)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.logger = LogManager()
        self.doc_tool = DocumentTool()
        self.pdf_tool = PdfTool()
        self.image_tool = ImageTool()
        self.selected_files: List[Path] = []
        self.current_worker: Optional[BaseWorker] = None
        self.init_ui()
        self.init_style()
        self.setup_connections()

    def init_ui(self):
        self.setWindowTitle("智能文件助手")
        self.setGeometry(100, 100, 1100, 750)
        self.setAcceptDrops(True)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)

        title = QLabel("智能文件助手")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        splitter = QSplitter(Qt.Vertical)

        top = QWidget()
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(0, 0, 0, 0)

        left_panel = self._create_file_panel()
        right_panel = self._create_tool_panel()

        top_splitter = QSplitter(Qt.Horizontal)
        top_splitter.addWidget(left_panel)
        top_splitter.addWidget(right_panel)
        top_splitter.setStretchFactor(0, 1)
        top_splitter.setStretchFactor(1, 2)
        top_layout.addWidget(top_splitter)

        bottom_panel = self._create_log_panel()

        splitter.addWidget(top_splitter)
        splitter.addWidget(bottom_panel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        main_layout.addWidget(splitter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 - 请添加文件开始使用")

    def _create_file_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(8)

        btn_group = QGroupBox("文件管理")
        btn_layout = QVBoxLayout(btn_group)
        btn_layout.setSpacing(6)
        
        add_btn = QPushButton("添加文件")
        add_btn.setMinimumHeight(35)
        add_btn.clicked.connect(self.add_files)
        btn_layout.addWidget(add_btn)

        add_folder_btn = QPushButton("添加文件夹")
        add_folder_btn.setMinimumHeight(35)
        add_folder_btn.clicked.connect(self.add_folder)
        btn_layout.addWidget(add_folder_btn)

        clear_btn = QPushButton("清空列表")
        clear_btn.setMinimumHeight(35)
        clear_btn.clicked.connect(self.clear_files)
        btn_layout.addWidget(clear_btn)

        layout.addWidget(btn_group)

        list_group = QGroupBox("已选择的文件")
        list_layout = QVBoxLayout(list_group)
        self.file_list = QListWidget()
        list_layout.addWidget(self.file_list)
        self.file_count_label = QLabel("已选择 0 个文件")
        list_layout.addWidget(self.file_count_label)
        layout.addWidget(list_group)

        return panel

    def _create_tool_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.North)

        self._create_docx_tab()
        self._create_pdf_to_docx_tab()
        self._create_image_pdf_tab()
        self._create_pdf_merge_tab()
        self._create_pdf_split_tab()
        self._create_ocr_tab()
        self._create_extract_tab()

        layout.addWidget(self.tab_widget)
        return panel

    def _create_docx_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("DOCX 转 PDF")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("将Word文档转换为PDF格式，支持批量转换")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        btn = QPushButton("开始转换")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_docx_to_pdf)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "DOCX→PDF")

    def _create_pdf_to_docx_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("PDF 转 DOCX")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("将PDF文档转换为Word文档格式")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        btn = QPushButton("开始转换")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_pdf_to_docx)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "PDF→DOCX")

    def _create_image_pdf_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("图片转 PDF")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("将图片文件转换为PDF文档")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        path_layout = QHBoxLayout()
        path_layout.addWidget(QLabel("输出文件:"))
        self.image_output = QLineEdit()
        path_layout.addWidget(self.image_output)
        browse_btn = QPushButton("浏览")
        browse_btn.setMaximumWidth(60)
        browse_btn.clicked.connect(self.browse_image_output)
        path_layout.addWidget(browse_btn)
        group_layout.addLayout(path_layout)

        btn = QPushButton("开始转换")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_image_to_pdf)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "图片→PDF")

    def _create_pdf_merge_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("PDF 合并")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("将多个PDF文件合并为一个PDF")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        path_layout = QHBoxLayout()
        path_layout.addWidget(QLabel("输出文件:"))
        self.merge_output = QLineEdit()
        path_layout.addWidget(self.merge_output)
        browse_btn = QPushButton("浏览")
        browse_btn.setMaximumWidth(60)
        browse_btn.clicked.connect(self.browse_merge_output)
        path_layout.addWidget(browse_btn)
        group_layout.addLayout(path_layout)

        btn = QPushButton("开始合并")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_pdf_merge)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "PDF合并")

    def _create_pdf_split_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("PDF 拆分")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("将PDF文件拆分为多个文件")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("拆分模式:"))
        self.split_mode = QComboBox()
        self.split_mode.addItems(["单页拆分", "按范围拆分"])
        mode_layout.addWidget(self.split_mode)
        group_layout.addLayout(mode_layout)

        range_layout = QHBoxLayout()
        range_layout.addWidget(QLabel("自定义范围:"))
        self.split_ranges = QLineEdit()
        self.split_ranges.setPlaceholderText("例如: 1-5,6-10")
        range_layout.addWidget(self.split_ranges)
        group_layout.addLayout(range_layout)

        dir_layout = QHBoxLayout()
        dir_layout.addWidget(QLabel("输出目录:"))
        self.split_output_dir = QLineEdit()
        dir_layout.addWidget(self.split_output_dir)
        browse_btn = QPushButton("浏览")
        browse_btn.setMaximumWidth(60)
        browse_btn.clicked.connect(self.browse_split_output)
        dir_layout.addWidget(browse_btn)
        group_layout.addLayout(dir_layout)

        btn = QPushButton("开始拆分")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_pdf_split)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "PDF拆分")

    def _create_ocr_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("OCR 文字识别")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("识别图片中的文字内容（需要安装Tesseract）")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        lang_layout = QHBoxLayout()
        lang_layout.addWidget(QLabel("识别语言:"))
        self.ocr_lang = QComboBox()
        self.ocr_lang.addItems(["中英文混合", "简体中文", "英文"])
        lang_layout.addWidget(self.ocr_lang)
        group_layout.addLayout(lang_layout)

        dir_layout = QHBoxLayout()
        dir_layout.addWidget(QLabel("输出目录:"))
        self.ocr_output_dir = QLineEdit()
        dir_layout.addWidget(self.ocr_output_dir)
        browse_btn = QPushButton("浏览")
        browse_btn.setMaximumWidth(60)
        browse_btn.clicked.connect(self.browse_ocr_output)
        dir_layout.addWidget(browse_btn)
        group_layout.addLayout(dir_layout)

        btn = QPushButton("开始识别")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_ocr)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "OCR识别")

    def _create_extract_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("提取PDF文本")
        group_layout = QVBoxLayout(group)
        
        desc = QLabel("提取PDF文档中的文字内容")
        desc.setWordWrap(True)
        group_layout.addWidget(desc)

        path_layout = QHBoxLayout()
        path_layout.addWidget(QLabel("输出文件:"))
        self.extract_output = QLineEdit()
        path_layout.addWidget(self.extract_output)
        browse_btn = QPushButton("浏览")
        browse_btn.setMaximumWidth(60)
        browse_btn.clicked.connect(self.browse_extract_output)
        path_layout.addWidget(browse_btn)
        group_layout.addLayout(path_layout)

        btn = QPushButton("开始提取")
        btn.setMinimumHeight(40)
        btn.clicked.connect(self.on_extract_text)
        group_layout.addWidget(btn)

        layout.addWidget(group)
        layout.addStretch()

        self.tab_widget.addTab(tab, "提取文本")

    def _create_log_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        group = QGroupBox("操作日志")
        group_layout = QVBoxLayout(group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Microsoft YaHei", 9))
        group_layout.addWidget(self.log_text)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(22)
        self.progress_bar.setTextVisible(True)
        group_layout.addWidget(self.progress_bar)

        layout.addWidget(group)
        return panel

    def init_style(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ccc;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 8px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #333;
            }
            QTabWidget::pane {
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: #ffffff;
            }
            QTabBar::tab {
                background-color: #e8e8e8;
                color: #333;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                border-bottom: 2px solid #2196F3;
            }
            QTabBar::tab:hover:!selected {
                background-color: #d0d0d0;
            }
            QListWidget {
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: #ffffff;
                padding: 4px;
            }
            QListWidget::item {
                padding: 4px;
                color: #333;
            }
            QListWidget::item:selected {
                background-color: #bbdefb;
                color: #333;
            }
            QLineEdit {
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 6px;
                background-color: #ffffff;
                color: #333;
            }
            QLineEdit:focus {
                border-color: #2196F3;
            }
            QComboBox {
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 5px;
                background-color: #ffffff;
                color: #333;
            }
            QTextEdit {
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: #ffffff;
                color: #333;
            }
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 3px;
                text-align: center;
                background-color: #e8e8e8;
                color: #333;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 2px;
            }
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
            QPushButton:disabled {
                background-color: #bdbdbd;
            }
            QLabel {
                color: #333;
            }
            QStatusBar {
                background-color: #37474F;
                color: white;
            }
            QSplitter::handle {
                background-color: #ccc;
            }
        """)

    def setup_connections(self):
        self.logger.log_signal.connect(self.append_log)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        for file in files:
            path = Path(file)
            if path.is_file():
                self.selected_files.append(path)
                self.file_list.addItem(str(path))
            elif path.is_dir():
                self.add_folder_files(path)
        self.update_file_count()

    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择文件")
        if files:
            for f in files:
                path = Path(f)
                self.selected_files.append(path)
                self.file_list.addItem(str(path))
            self.update_file_count()

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if folder:
            self.add_folder_files(Path(folder))

    def add_folder_files(self, folder: Path):
        from core.utils import get_files_from_dir
        files = get_files_from_dir(folder)
        self.selected_files.extend(files)
        for f in files:
            self.file_list.addItem(str(f))
        self.update_file_count()

    def clear_files(self):
        self.selected_files.clear()
        self.file_list.clear()
        self.update_file_count()

    def update_file_count(self):
        self.file_count_label.setText(f"已选择 {len(self.selected_files)} 个文件")

    def append_log(self, time: str, message: str):
        self.log_text.append(f"[{time}] {message}")

    def browse_image_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存文件", "", "PDF Files (*.pdf)")
        if path:
            self.image_output.setText(path)

    def browse_merge_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存文件", "", "PDF Files (*.pdf)")
        if path:
            self.merge_output.setText(path)

    def browse_split_output(self):
        path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if path:
            self.split_output_dir.setText(path)

    def browse_ocr_output(self):
        path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if path:
            self.ocr_output_dir.setText(path)

    def browse_extract_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存文件", "", "Text Files (*.txt)")
        if path:
            self.extract_output.setText(path)

    def set_ui_enabled(self, enabled: bool):
        self.tab_widget.setEnabled(enabled)
        self.file_list.setEnabled(enabled)

    def start_worker(self, worker: BaseWorker):
        if self.current_worker and self.current_worker.isRunning():
            QMessageBox.warning(self, "提示", "请等待当前操作完成")
            return
        
        self.current_worker = worker
        self.current_worker.progress_signal.connect(self.progress_bar.setValue)
        self.current_worker.finished_signal.connect(self.on_worker_finished)
        
        self.set_ui_enabled(False)
        self.progress_bar.setValue(0)
        self.status_bar.showMessage("处理中...")
        
        self.current_worker.start()

    def on_worker_finished(self, success: bool, message: str, data: Any):
        self.set_ui_enabled(True)
        
        if success:
            self.status_bar.showMessage(f"完成 - {message}")
            QMessageBox.information(self, "完成", message)
        else:
            self.status_bar.showMessage(f"失败 - {message}")
            if "Permission denied" in message:
                QMessageBox.warning(self, "错误", f"操作失败: 文件被占用或没有权限\n\n请关闭正在使用该文件的程序后重试")
            else:
                QMessageBox.warning(self, "错误", f"操作失败: {message}")
        
        self.current_worker = None

    def on_docx_to_pdf(self):
        if not self.selected_files:
            QMessageBox.warning(self, "提示", "请先添加文件")
            return
        
        docx_files = [f for f in self.selected_files if f.suffix.lower() == '.docx']
        if not docx_files:
            QMessageBox.warning(self, "提示", "请选择 DOCX 文件")
            return

        output_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if not output_dir:
            return

        worker = DocxToPdfWorker(self.doc_tool, docx_files, output_dir)
        self.start_worker(worker)

    def on_pdf_to_docx(self):
        if not self.selected_files:
            QMessageBox.warning(self, "提示", "请先添加文件")
            return
        
        pdf_files = [f for f in self.selected_files if f.suffix.lower() == '.pdf']
        if not pdf_files:
            QMessageBox.warning(self, "提示", "请选择 PDF 文件")
            return

        output_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if not output_dir:
            return

        worker = PdfToDocxWorker(self.doc_tool, pdf_files, output_dir)
        self.start_worker(worker)

    def on_image_to_pdf(self):
        if not self.selected_files:
            QMessageBox.warning(self, "提示", "请先添加文件")
            return

        output_path = self.image_output.text()
        if not output_path:
            output_path, _ = QFileDialog.getSaveFileName(self, "保存文件", "", "PDF Files (*.pdf)")
            if not output_path:
                return
            self.image_output.setText(output_path)

        worker = ImageToPdfWorker(self.image_tool, self.selected_files, output_path)
        self.start_worker(worker)

    def on_pdf_merge(self):
        if len(self.selected_files) < 2:
            QMessageBox.warning(self, "提示", "请至少选择2个PDF文件")
            return
        
        pdf_files = [f for f in self.selected_files if f.suffix.lower() == '.pdf']
        if len(pdf_files) < 2:
            QMessageBox.warning(self, "提示", "请选择至少2个PDF文件")
            return

        output_path = self.merge_output.text()
        if not output_path:
            output_path, _ = QFileDialog.getSaveFileName(self, "保存文件", "", "PDF Files (*.pdf)")
            if not output_path:
                return
            self.merge_output.setText(output_path)

        worker = PdfMergeWorker(self.pdf_tool, pdf_files, output_path)
        self.start_worker(worker)

    def on_pdf_split(self):
        if not self.selected_files:
            QMessageBox.warning(self, "提示", "请先添加文件")
            return
        
        pdf_files = [f for f in self.selected_files if f.suffix.lower() == '.pdf']
        if not pdf_files:
            QMessageBox.warning(self, "提示", "请选择 PDF 文件")
            return

        output_dir = self.split_output_dir.text()
        if not output_dir:
            output_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
            if not output_dir:
                return
            self.split_output_dir.setText(output_dir)

        mode = "single" if self.split_mode.currentIndex() == 0 else "range"
        ranges = None
        if mode == "range":
            range_text = self.split_ranges.text()
            if not range_text:
                QMessageBox.warning(self, "提示", "请输入拆分范围")
                return
            ranges = range_text.split(',')

        worker = PdfSplitWorker(self.pdf_tool, pdf_files[0], output_dir, mode, ranges)
        self.start_worker(worker)

    def on_ocr(self):
        if not self.selected_files:
            QMessageBox.warning(self, "提示", "请先添加文件")
            return

        output_dir = self.ocr_output_dir.text()
        if not output_dir:
            output_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
            if not output_dir:
                return
            self.ocr_output_dir.setText(output_dir)

        lang_map = {"中英文混合": "chi_sim+eng", "简体中文": "chi_sim", "英文": "eng"}
        lang = lang_map.get(self.ocr_lang.currentText(), "chi_sim+eng")

        worker = OcrWorker(self.image_tool, self.selected_files, output_dir, lang)
        self.start_worker(worker)

    def on_extract_text(self):
        if not self.selected_files:
            QMessageBox.warning(self, "提示", "请先添加文件")
            return
        
        pdf_files = [f for f in self.selected_files if f.suffix.lower() == '.pdf']
        if not pdf_files:
            QMessageBox.warning(self, "提示", "请选择 PDF 文件")
            return

        output_path = self.extract_output.text()
        if not output_path:
            output_path, _ = QFileDialog.getSaveFileName(self, "保存文件", "", "Text Files (*.txt)")
            if not output_path:
                return
            self.extract_output.setText(output_path)

        worker = ExtractTextWorker(self.pdf_tool, pdf_files[0], output_path)
        self.start_worker(worker)

    def closeEvent(self, event):
        if self.current_worker and self.current_worker.isRunning():
            reply = QMessageBox.question(
                self, "确认退出",
                "任务正在进行中，确定要退出吗？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.current_worker.stop()
                self.current_worker.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    try:
        if PYSIDE6:
            sys.exit(app.exec())
        else:
            sys.exit(app.exec_())
    except (AttributeError, TypeError):
        try:
            sys.exit(app.exec_())
        except:
            sys.exit(app.exec())


if __name__ == "__main__":
    main()
