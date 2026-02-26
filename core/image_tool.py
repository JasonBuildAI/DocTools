from pathlib import Path
from typing import List, Callable, Optional, Tuple
from .logger import LogManager
from .utils import get_output_path, ensure_dir, is_valid_file, get_files_from_dir, get_unique_path


class ImageTool:
    def __init__(self):
        self.logger = LogManager()
        self._init_libs()

    def _init_libs(self):
        self.pillow_available = False
        self.tesseract_available = False

        try:
            from PIL import Image
            self.pillow_image = Image
            self.pillow_available = True
            self.logger.info("Pillow 加载成功")
        except ImportError:
            self.logger.warning("Pillow 未安装，图片功能不可用")

        try:
            import pytesseract
            self.tesseract = pytesseract
            self.tesseract_available = True
            self.logger.info("pytesseract 加载成功")
        except ImportError:
            self.logger.warning("pytesseract 未安装，OCR功能不可用")

    IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp']

    def images_to_pdf(self, image_files: List[str | Path], output_path: str | Path,
                      progress_callback: Optional[Callable[[int], None]] = None) -> Tuple[bool, str]:
        try:
            if not self.pillow_available:
                return False, "请先安装: pip install Pillow"

            valid_files = []
            for f in image_files:
                if is_valid_file(f, self.IMAGE_EXTENSIONS):
                    valid_files.append(Path(f))
                else:
                    self.logger.warning(f"跳过无效文件: {f}")

            if not valid_files:
                return False, "没有有效的图片文件"

            output_path = Path(output_path)
            self.logger.info(f"正在转换 {len(valid_files)} 张图片")

            images = []
            first_image = None

            for index, img_path in enumerate(valid_files):
                try:
                    img = self.pillow_image.open(str(img_path))
                    
                    if img.mode == 'RGBA':
                        img = img.convert('RGB')
                    elif img.mode != 'RGB':
                        img = img.convert('RGB')

                    if first_image is None:
                        first_image = img
                    else:
                        images.append(img)

                    self.logger.info(f"已加载: {img_path.name}")
                    
                    if progress_callback:
                        progress = int((index + 1) / len(valid_files) * 70)
                        progress_callback(progress)
                except Exception as e:
                    self.logger.error(f"加载失败: {img_path.name} - {str(e)}")
                    continue

            if first_image is None:
                return False, "没有成功加载的图片"

            output_path = get_unique_path(output_path)
            first_image.save(str(output_path), save_all=True, append_images=images)

            if progress_callback:
                progress_callback(100)

            if output_path.exists():
                self.logger.success(f"转换成功: {output_path.name}")
                return True, str(output_path)
            else:
                return False, "输出文件未生成"

        except Exception as e:
            self.logger.error(f"转换失败: {str(e)}")
            return False, str(e)

    def ocr_image(self, image_path: str | Path, output_path: Optional[str | Path] = None,
                  lang: str = 'chi_sim+eng',
                  progress_callback: Optional[Callable[[int], None]] = None) -> Tuple[bool, str, str]:
        try:
            if not self.tesseract_available:
                return False, "请先安装: pip install pytesseract", ""
            
            if not self.pillow_available:
                return False, "请先安装: pip install Pillow", ""

            image_path = Path(image_path)
            if not is_valid_file(image_path, self.IMAGE_EXTENSIONS):
                return False, f"文件不存在或格式错误: {image_path}", ""

            self.logger.info(f"正在识别: {image_path.name}")
            
            if progress_callback:
                progress_callback(20)

            img = self.pillow_image.open(str(image_path))
            
            if progress_callback:
                progress_callback(50)

            text = self.tesseract.image_to_string(img, lang=lang)
            
            if progress_callback:
                progress_callback(80)

            if text and output_path:
                output_path = Path(output_path)
                output_path = get_unique_path(output_path)
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                
                self.logger.success(f"识别成功: {output_path.name}")
                
                if progress_callback:
                    progress_callback(100)
                
                return True, str(output_path), text

            if progress_callback:
                progress_callback(100)

            return True, "", text

        except Exception as e:
            self.logger.error(f"识别失败: {str(e)}")
            return False, str(e), ""

    def batch_ocr(self, image_files: List[str | Path], output_dir: Optional[str | Path] = None,
                  lang: str = 'chi_sim+eng',
                  progress_callback: Optional[Callable[[int], None]] = None,
                  file_callback: Optional[Callable[[Path, bool], None]] = None) -> Tuple[int, int]:
        success_count = 0
        fail_count = 0
        total_files = len(image_files)

        if output_dir:
            output_dir = ensure_dir(output_dir)

        for index, file_path in enumerate(image_files):
            try:
                file_path = Path(file_path)
                
                if output_dir:
                    out_path = output_dir / f"{file_path.stem}.txt"
                else:
                    out_path = get_output_path(file_path, new_ext=".txt")

                def file_progress(p):
                    if progress_callback:
                        overall = int((index * 100 + p) / total_files)
                        progress_callback(overall)

                success, _, _ = self.ocr_image(file_path, out_path, lang, file_progress)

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
