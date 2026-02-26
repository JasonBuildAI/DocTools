from pathlib import Path
from typing import List, Callable, Optional, Tuple
from .logger import LogManager
from .utils import get_output_path, ensure_dir, is_valid_file, get_files_from_dir, get_unique_path


class DocumentTool:
    def __init__(self):
        self.logger = LogManager()
        self._init_libs()

    def _init_libs(self):
        self.docx2pdf_available = False
        self.pdf2docx_available = False

        try:
            from docx2pdf import convert
            self.docx2pdf_convert = convert
            self.docx2pdf_available = True
            self.logger.info("docx2pdf 加载成功")
        except ImportError:
            self.logger.warning("docx2pdf 未安装，DOCX→PDF功能不可用")

        try:
            from pdf2docx import Converter
            self.pdf2docx_converter = Converter
            self.pdf2docx_available = True
            self.logger.info("pdf2docx 加载成功")
        except ImportError:
            self.logger.warning("pdf2docx 未安装，PDF→DOCX功能不可用")

    def docx_to_pdf(self, docx_path, output_path=None, progress_callback=None):
        try:
            if not self.docx2pdf_available:
                return False, "请先安装: pip install docx2pdf"

            docx_path = Path(docx_path)
            if not is_valid_file(docx_path, ['.docx']):
                return False, f"文件不存在或格式错误: {docx_path}"

            if output_path is None:
                output_path = get_output_path(docx_path, new_ext=".pdf")
            else:
                output_path = Path(output_path)
                output_path = get_unique_path(output_path)

            self.logger.info(f"正在转换: {docx_path.name}")
            self.logger.info(f"输出路径: {output_path}")
            
            if progress_callback:
                progress_callback(10)

            self.docx2pdf_convert(str(docx_path), str(output_path))

            if progress_callback:
                progress_callback(100)

            if output_path.exists():
                self.logger.success(f"转换成功: {output_path.name}")
                return True, str(output_path)
            else:
                return False, "输出文件未生成"

        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"转换失败: {error_msg}")
            return False, error_msg

    def batch_docx_to_pdf(self, file_list, output_dir=None, progress_callback=None, file_callback=None):
        success_count = 0
        fail_count = 0
        total_files = len(file_list)

        if output_dir:
            output_dir = ensure_dir(output_dir)

        for index, file_path in enumerate(file_list):
            try:
                file_path = Path(file_path)
                
                if output_dir:
                    out_path = output_dir / f"{file_path.stem}.pdf"
                    out_path = get_unique_path(out_path)
                else:
                    out_path = None

                def file_progress(p):
                    if progress_callback:
                        overall = int((index * 100 + p) / total_files)
                        progress_callback(overall)

                success, _ = self.docx_to_pdf(file_path, out_path, file_progress)

                if success:
                    success_count += 1
                    if file_callback:
                        file_callback(file_path, True)
                else:
                    fail_count += 1
                    if file_callback:
                        file_callback(file_path, False)

            except Exception as e:
                fail_count += 1
                self.logger.error(f"处理失败: {file_path} - {str(e)}")
                if file_callback:
                    file_callback(Path(file_path), False)

        if progress_callback:
            progress_callback(100)

        return success_count, fail_count

    def pdf_to_docx(self, pdf_path, output_path=None, progress_callback=None):
        try:
            if not self.pdf2docx_available:
                return False, "请先安装: pip install pdf2docx"

            pdf_path = Path(pdf_path)
            if not is_valid_file(pdf_path, ['.pdf']):
                return False, f"文件不存在或格式错误: {pdf_path}"

            if output_path is None:
                output_path = get_output_path(pdf_path, new_ext=".docx")
            else:
                output_path = Path(output_path)
                output_path = get_unique_path(output_path)

            self.logger.info(f"正在转换: {pdf_path.name}")
            self.logger.info(f"输出路径: {output_path}")
            
            if progress_callback:
                progress_callback(10)

            cv = self.pdf2docx_converter(str(pdf_path))
            cv.convert(str(output_path), start=0, end=None)
            cv.close()

            if progress_callback:
                progress_callback(100)

            if output_path.exists():
                self.logger.success(f"转换成功: {output_path.name}")
                return True, str(output_path)
            else:
                return False, "输出文件未生成"

        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"转换失败: {error_msg}")
            return False, error_msg

    def batch_pdf_to_docx(self, file_list, output_dir=None, progress_callback=None, file_callback=None):
        success_count = 0
        fail_count = 0
        total_files = len(file_list)

        if output_dir:
            output_dir = ensure_dir(output_dir)

        for index, file_path in enumerate(file_list):
            try:
                file_path = Path(file_path)
                
                if output_dir:
                    out_path = output_dir / f"{file_path.stem}.docx"
                    out_path = get_unique_path(out_path)
                else:
                    out_path = None

                def file_progress(p):
                    if progress_callback:
                        overall = int((index * 100 + p) / total_files)
                        progress_callback(overall)

                success, _ = self.pdf_to_docx(file_path, out_path, file_progress)

                if success:
                    success_count += 1
                    if file_callback:
                        file_callback(file_path, True)
                else:
                    fail_count += 1
                    if file_callback:
                        file_callback(file_path, False)

            except Exception as e:
                fail_count += 1
                self.logger.error(f"处理失败: {file_path} - {str(e)}")
                if file_callback:
                    file_callback(Path(file_path), False)

        if progress_callback:
            progress_callback(100)

        return success_count, fail_count
