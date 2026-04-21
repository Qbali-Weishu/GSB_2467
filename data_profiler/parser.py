import pandas as pd
import os
from pathlib import Path


class DataParser:
    """数据解析器，支持读取CSV和Excel文件"""

    SUPPORTED_EXTENSIONS = [".csv", ".xlsx", ".xls"]

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self._validate_file()

    def _validate_file(self):
        """验证文件是否存在且格式支持"""
        if not self.file_path.exists():
            raise FileNotFoundError(f"文件不存在: {self.file_path}")
        
        if not self.file_path.is_file():
            raise ValueError(f"路径不是文件: {self.file_path}")
        
        ext = self.file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"不支持的文件格式: {ext}。支持的格式: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )

    def read_data(self, sheet_name: int = 0, encoding: str = "utf-8", **kwargs) -> pd.DataFrame:
        """
        读取数据文件
        
        Args:
            sheet_name: Excel文件的工作表名称或索引
            encoding: CSV文件的编码格式
            **kwargs: 传递给pandas读取方法的额外参数
        
        Returns:
            pandas DataFrame对象
        """
        ext = self.file_path.suffix.lower()
        
        if ext == ".csv":
            return self._read_csv(encoding, **kwargs)
        elif ext in [".xlsx", ".xls"]:
            return self._read_excel(sheet_name, **kwargs)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

    def _read_csv(self, encoding: str, **kwargs) -> pd.DataFrame:
        """读取CSV文件"""
        default_kwargs = {
            "encoding": encoding,
            "low_memory": False
        }
        default_kwargs.update(kwargs)
        
        try:
            return pd.read_csv(self.file_path, **default_kwargs)
        except UnicodeDecodeError:
            # 尝试使用其他编码
            for alt_encoding in ["gbk", "gb2312", "gb18030", "latin1"]:
                try:
                    return pd.read_csv(self.file_path, encoding=alt_encoding, **kwargs)
                except UnicodeDecodeError:
                    continue
            raise UnicodeDecodeError(
                f"无法解码文件 {self.file_path}，尝试了多种编码格式"
            )

    def _read_excel(self, sheet_name: int = 0, **kwargs) -> pd.DataFrame:
        """读取Excel文件"""
        default_kwargs = {
            "sheet_name": sheet_name
        }
        default_kwargs.update(kwargs)
        return pd.read_excel(self.file_path, **default_kwargs)

    def get_sheet_names(self) -> list:
        """获取Excel文件的所有工作表名称"""
        ext = self.file_path.suffix.lower()
        if ext not in [".xlsx", ".xls"]:
            raise ValueError(f"不是Excel文件: {self.file_path}")
        
        excel_file = pd.ExcelFile(self.file_path)
        return excel_file.sheet_names

    def get_file_info(self) -> dict:
        """获取文件基本信息"""
        return {
            "file_name": self.file_path.name,
            "file_path": str(self.file_path),
            "file_size": self.file_path.stat().st_size,
            "file_extension": self.file_path.suffix.lower(),
            "last_modified": self.file_path.stat().st_mtime
        }
