from pathlib import Path
from typing import List, Callable, Optional, Tuple
from .logger import LogManager
from .utils import get_output_path, ensure_dir, is_valid_file, get_unique_path


class PdfTool:
    def __init__(self):
        self.logger = LogManager()
        self._init_libs()

    def _init_libs(self):
        self.pypdf2_available = False
        self.pdfplumber_available = False

        try:
            from PyPDF2 import PdfReader, PdfWriter
            self.pypdf2_reader = PdfReader
            self.pypdf2_writer = PdfWriter
            self.pypdf2_available = True
            self.logger.info("PyPDF2 加载成功")
        except ImportError:
            self.logger.warning("PyPDF2 未安装，PDF合并/拆分功能不可用")

        try:
            import pdfplumber
            self.pdfplumber = pdfplumber
            self.pdfplumber_available = True
            self.logger.info("pdfplumber 加载成功")
        except ImportError:
            self.logger.warning("pdfplumber 未安装，提取文本功能不可用")

    def merge_pdfs(self, pdf_files: List[str | Path], output_path: str | Path,
                   progress_callback: Optional[Callable[[int], None]] = None) -> Tuple[bool, str]:
        try:
            if not self.pypdf2_available:
                return False, "请先安装: pip install PyPDF2"

            if len(pdf_files) < 2:
                return False, "至少需要2个PDF文件"

            valid_files = []
            for f in pdf_files:
                if is_valid_file(f, ['.pdf']):
                    valid_files.append(Path(f))
                else:
                    self.logger.warning(f"跳过无效文件: {f}")

            if len(valid_files) < 2:
                return False, "有效的PDF文件不足2个"

            output_path = Path(output_path)
            self.logger.info(f"正在合并 {len(valid_files)} 个PDF文件")

            writer = self.pypdf2_writer()
            total_files = len(valid_files)

            for index, pdf_path in enumerate(valid_files):
                try:
                    reader = self.pypdf2_reader(str(pdf_path))
                    for page in reader.pages:
                        writer.add_page(page)
                    
                    self.logger.info(f"已添加: {pdf_path.name}")
                    
                    if progress_callback:
                        progress = int((index + 1) / total_files * 80)
                        progress_callback(progress)
                except Exception as e:
                    self.logger.error(f"读取失败: {pdf_path.name} - {str(e)}")
                    continue

            if len(writer.pages) == 0:
                return False, "没有可合并的页面"

            output_path = get_unique_path(output_path)
            
            with open(output_path, 'wb') as f:
                writer.write(f)

            if progress_callback:
                progress_callback(100)

            if output_path.exists():
                self.logger.success(f"合并成功: {output_path.name}")
                return True, str(output_path)
            else:
                return False, "输出文件未生成"

        except Exception as e:
            self.logger.error(f"合并失败: {str(e)}")
            return False, str(e)

    def split_pdf(self, pdf_path: str | Path, output_dir: str | Path,
                  mode: str = "single", custom_ranges: Optional[List[str]] = None,
                  progress_callback: Optional[Callable[[int], None]] = None) -> Tuple[int, int, str]:
        try:
            if not self.pypdf2_available:
                return 0, 0, "请先安装: pip install PyPDF2"

            pdf_path = Path(pdf_path)
            if not is_valid_file(pdf_path, ['.pdf']):
                return 0, 0, f"文件不存在或格式错误: {pdf_path}"

            output_dir = ensure_dir(output_dir)
            base_name = pdf_path.stem

            reader = self.pypdf2_reader(str(pdf_path))
            total_pages = len(reader.pages)
            
            self.logger.info(f"PDF共 {total_pages} 页")

            success_count = 0
            fail_count = 0

            if mode == "single":
                for i in range(total_pages):
                    try:
                        writer = self.pypdf2_writer()
                        writer.add_page(reader.pages[i])
                        
                        output_path = output_dir / f"{base_name}_page_{i + 1}.pdf"
                        output_path = get_unique_path(output_path)
                        
                        with open(output_path, 'wb') as f:
                            writer.write(f)
                        
                        success_count += 1
                        
                        if progress_callback:
                            progress = int((i + 1) / total_pages * 100)
                            progress_callback(progress)
                    except Exception as e:
                        fail_count += 1
                        self.logger.error(f"拆分第 {i + 1} 页失败: {str(e)}")

            elif mode == "range" and custom_ranges:
                for idx, page_range in enumerate(custom_ranges):
                    try:
                        start, end = map(int, page_range.split('-'))
                        start = max(1, start)
                        end = min(total_pages, end)
                        
                        writer = self.pypdf2_writer()
                        for i in range(start - 1, end):
                            writer.add_page(reader.pages[i])
                        
                        output_path = output_dir / f"{base_name}_pages_{start}-{end}.pdf"
                        output_path = get_unique_path(output_path)
                        
                        with open(output_path, 'wb') as f:
                            writer.write(f)
                        
                        success_count += 1
                        self.logger.info(f"已拆分 {start}-{end} 页")
                        
                        if progress_callback:
                            progress = int((idx + 1) / len(custom_ranges) * 100)
                            progress_callback(progress)
                    except Exception as e:
                        fail_count += 1
                        self.logger.error(f"拆分范围 {page_range} 失败: {str(e)}")

            self.logger.success(f"拆分完成 - 成功: {success_count}, 失败: {fail_count}")
            return success_count, fail_count, ""

        except Exception as e:
            self.logger.error(f"拆分失败: {str(e)}")
            return 0, 0, str(e)

    def extract_text(self, pdf_path: str | Path, output_path: Optional[str | Path] = None,
                     progress_callback: Optional[Callable[[int], None]] = None) -> Tuple[bool, str, str]:
        try:
            if not self.pdfplumber_available:
                return False, "请先安装: pip install pdfplumber", ""

            pdf_path = Path(pdf_path)
            if not is_valid_file(pdf_path, ['.pdf']):
                return False, f"文件不存在或格式错误: {pdf_path}", ""

            self.logger.info(f"正在提取文本: {pdf_path.name}")
            
            all_text = ""
            with self.pdfplumber.open(str(pdf_path)) as pdf:
                total_pages = len(pdf.pages)
                
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text()
                    if text:
                        all_text += f"\n{'=' * 50}\n"
                        all_text += f"第 {i + 1} 页\n"
                        all_text += f"{'=' * 50}\n"
                        all_text += text
                    
                    if progress_callback:
                        progress = int((i + 1) / total_pages * 100)
                        progress_callback(progress)

            if all_text and output_path:
                output_path = Path(output_path)
                output_path = get_unique_path(output_path)
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(all_text)
                
                self.logger.success(f"文本提取成功: {output_path.name}")
                return True, str(output_path), all_text

            return True, "", all_text

        except Exception as e:
            self.logger.error(f"提取文本失败: {str(e)}")
            return False, str(e), ""
