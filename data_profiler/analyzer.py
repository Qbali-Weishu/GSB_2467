import pandas as pd
import numpy as np
import warnings
from typing import Dict, List, Any, Optional


class DataAnalyzer:
    """数据分析师，对DataFrame进行全面的统计分析"""

    COMMON_DATE_FORMATS = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%d.%m.%Y",
        "%m-%d-%Y",
        "%m/%d/%Y",
        "%m.%d.%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M",
        "%Y年%m月%d日",
        "%Y年%m月%d日 %H:%M:%S",
    ]

    def __init__(self, df: pd.DataFrame, date_format: Optional[str] = None):
        self.df = df
        self._analysis_result = None
        self.date_format = date_format

    def analyze(self) -> Dict[str, Any]:
        """
        执行完整的数据分析
        
        Returns:
            包含完整分析结果的字典
        """
        if self._analysis_result is not None:
            return self._analysis_result

        result = {
            "summary": self._get_overall_summary(),
            "columns": {}
        }

        for col_name in self.df.columns:
            col_data = self.df[col_name]
            result["columns"][col_name] = self._analyze_column(col_name, col_data)

        self._analysis_result = result
        return result

    def _get_overall_summary(self) -> Dict[str, Any]:
        """获取数据集整体统计信息"""
        total_cells = self.df.size
        total_missing = self.df.isna().sum().sum()
        
        # 避免空DataFrame时的除零警告
        missing_ratio = total_missing / total_cells if total_cells > 0 else 0.0
        
        return {
            "total_rows": len(self.df),
            "total_columns": len(self.df.columns),
            "total_cells": total_cells,
            "total_missing_cells": total_missing,
            "missing_ratio": missing_ratio,
            "memory_usage": self.df.memory_usage(deep=True).sum() / (1024 * 1024),
            "dtype_counts": self._get_dtype_distribution()
        }

    def _get_dtype_distribution(self) -> Dict[str, int]:
        """获取数据类型分布"""
        dtype_counts = {}
        for dtype in self.df.dtypes:
            dtype_name = str(dtype)
            dtype_counts[dtype_name] = dtype_counts.get(dtype_name, 0) + 1
        return dtype_counts

    def _analyze_column(self, col_name: str, col_data: pd.Series) -> Dict[str, Any]:
        """
        分析单个列
        
        Args:
            col_name: 列名
            col_data: 列数据
        
        Returns:
            列分析结果字典
        """
        non_na_count = len(col_data) - col_data.isna().sum()
        unique_count = col_data.nunique(dropna=True)
        
        col_analysis = {
            "name": col_name,
            "dtype": str(col_data.dtype),
            "inferred_type": self._infer_column_type(col_data),
            "total_count": len(col_data),
            "non_na_count": non_na_count,
            "missing_count": col_data.isna().sum(),
            "missing_ratio": col_data.isna().sum() / len(col_data),
            "unique_count": unique_count,
            "unique_ratio": unique_count / non_na_count if non_na_count > 0 else 0.0
        }

        # 添加样本值
        col_analysis["sample_values"] = self._get_sample_values(col_data)

        # 根据数据类型添加特定统计
        inferred_type = col_analysis["inferred_type"]
        if inferred_type == "numeric":
            col_analysis["numeric_stats"] = self._get_numeric_stats(col_data)
            col_analysis["outliers"] = self._detect_outliers(col_data)
        elif inferred_type == "categorical":
            col_analysis["categorical_stats"] = self._get_categorical_stats(col_data)
        elif inferred_type == "datetime":
            col_analysis["datetime_stats"] = self._get_datetime_stats(col_data)

        return col_analysis

    def _infer_column_type(self, col_data: pd.Series) -> str:
        """
        推断列的数据类型
        
        Returns:
            'numeric', 'categorical', 'datetime', 'text', 或 'unknown'
        """
        # 检查是否全为空
        if col_data.isna().all():
            return "unknown"

        # 检查是否为日期时间类型
        if pd.api.types.is_datetime64_any_dtype(col_data):
            return "datetime"

        # 检查是否为数值类型
        if pd.api.types.is_numeric_dtype(col_data):
            # 排除布尔值
            if pd.api.types.is_bool_dtype(col_data):
                return "categorical"
            return "numeric"

        # 尝试转换为数值
        non_na_data = col_data.dropna()
        if len(non_na_data) > 0:
            try:
                pd.to_numeric(non_na_data)
                return "numeric"
            except (ValueError, TypeError):
                pass

        # 尝试转换为日期时间
        if self._is_datetime_column(non_na_data):
            return "datetime"

        # 检查是否为分类变量（唯一值比例低且数量不多）
        unique_count = non_na_data.nunique()
        unique_ratio = unique_count / len(non_na_data) if len(non_na_data) > 0 else 0
        
        # 分类判断条件：唯一值比例 < 50% 且 唯一值数量 <= 50
        # 反之，如果唯一值比例 >= 50% 则视为文本
        if unique_ratio < 0.5 and unique_count <= 50:
            return "categorical"

        # 唯一值比例高或数量多，视为文本
        return "text"

    def _is_datetime_column(self, col_data: pd.Series) -> bool:
        """
        判断列是否为日期时间类型，自动识别常用格式，避免警告
        
        Args:
            col_data: 列数据（已删除空值）
        
        Returns:
            是否为日期时间类型
        """
        if len(col_data) == 0:
            return False

        sample_data = col_data.head(100)

        # 如果用户指定了日期格式，尝试使用该格式
        if self.date_format:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    pd.to_datetime(sample_data, format=self.date_format, errors="raise")
                return True
            except (ValueError, TypeError):
                return False

        # 尝试常用日期格式
        for fmt in self.COMMON_DATE_FORMATS:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    pd.to_datetime(sample_data, format=fmt, errors="raise")
                return True
            except (ValueError, TypeError):
                continue

        # 最后尝试通用方式，但抑制警告
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                # 尝试推断格式，但不发出警告
                pd.to_datetime(sample_data, errors="raise", format="mixed")
            return True
        except (ValueError, TypeError, KeyError):
            return False

    def _get_sample_values(self, col_data: pd.Series, max_samples: int = 5) -> List[Any]:
        """获取样本值"""
        non_na_data = col_data.dropna()
        if len(non_na_data) == 0:
            return []
        return list(non_na_data.head(max_samples))

    def _get_numeric_stats(self, col_data: pd.Series) -> Dict[str, Optional[float]]:
        """获取数值列的统计信息"""
        numeric_data = pd.to_numeric(col_data, errors="coerce").dropna()
        
        if len(numeric_data) == 0:
            return {
                "count": 0,
                "mean": None,
                "std": None,
                "min": None,
                "25%": None,
                "50%": None,
                "75%": None,
                "max": None,
                "sum": None,
                "variance": None,
                "skewness": None,
                "kurtosis": None
            }

        stats = {
            "count": len(numeric_data),
            "mean": float(numeric_data.mean()),
            "std": float(numeric_data.std()) if len(numeric_data) > 1 else 0.0,
            "min": float(numeric_data.min()),
            "25%": float(numeric_data.quantile(0.25)),
            "50%": float(numeric_data.median()),
            "75%": float(numeric_data.quantile(0.75)),
            "max": float(numeric_data.max()),
            "sum": float(numeric_data.sum()),
            "variance": float(numeric_data.var()) if len(numeric_data) > 1 else 0.0,
        }

        # 添加偏度和峰度
        if len(numeric_data) > 2:
            stats["skewness"] = float(numeric_data.skew())
            stats["kurtosis"] = float(numeric_data.kurt())
        else:
            stats["skewness"] = None
            stats["kurtosis"] = None

        return stats

    def _detect_outliers(self, col_data: pd.Series, method: str = "iqr") -> Dict[str, Any]:
        """
        检测异常值
        
        Args:
            col_data: 列数据
            method: 检测方法 ('iqr' 或 'zscore')
        
        Returns:
            异常值检测结果
        """
        numeric_data = pd.to_numeric(col_data, errors="coerce").dropna()
        
        result = {
            "method": method,
            "count": 0,
            "ratio": 0.0,
            "values": [],
            "threshold_low": None,
            "threshold_high": None
        }

        if len(numeric_data) < 4:
            return result

        if method == "iqr":
            q25 = numeric_data.quantile(0.25)
            q75 = numeric_data.quantile(0.75)
            iqr = q75 - q25
            lower_bound = q25 - 1.5 * iqr
            upper_bound = q75 + 1.5 * iqr
            
            outliers = numeric_data[(numeric_data < lower_bound) | (numeric_data > upper_bound)]
            
            result["threshold_low"] = float(lower_bound)
            result["threshold_high"] = float(upper_bound)
        else:
            mean = numeric_data.mean()
            std = numeric_data.std()
            if std == 0:
                return result
            
            z_scores = np.abs((numeric_data - mean) / std)
            outliers = numeric_data[z_scores > 3]
            
            result["threshold_low"] = float(mean - 3 * std)
            result["threshold_high"] = float(mean + 3 * std)

        result["count"] = len(outliers)
        result["ratio"] = len(outliers) / len(numeric_data)
        result["values"] = [float(x) for x in outliers.sort_values().unique()]

        return result

    def _get_categorical_stats(self, col_data: pd.Series) -> Dict[str, Any]:
        """获取分类列的统计信息"""
        value_counts = col_data.value_counts(dropna=True)
        
        return {
            "mode": list(value_counts.head(3).index),
            "mode_count": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
            "mode_ratio": float(value_counts.iloc[0] / len(col_data.dropna())) if len(value_counts) > 0 else 0.0,
            "top_values": [
                {"value": str(k), "count": int(v), "ratio": float(v / len(col_data.dropna()))}
                for k, v in value_counts.head(10).items()
            ]
        }

    def _get_datetime_stats(self, col_data: pd.Series) -> Dict[str, Any]:
        """获取日期时间列的统计信息"""
        non_na_data = col_data.dropna()
        if len(non_na_data) == 0:
            return {
                "count": 0,
                "min": None,
                "max": None,
                "range_days": None,
                "frequency": None
            }

        # 尝试使用用户指定的格式或常用格式解析，避免警告
        datetime_data = None
        
        # 尝试用户指定的格式
        if self.date_format:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    datetime_data = pd.to_datetime(non_na_data, format=self.date_format, errors="coerce").dropna()
            except:
                pass
        
        # 尝试常用格式
        if datetime_data is None or len(datetime_data) == 0:
            for fmt in self.COMMON_DATE_FORMATS:
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        temp_data = pd.to_datetime(non_na_data, format=fmt, errors="coerce").dropna()
                    if len(temp_data) == len(non_na_data):
                        datetime_data = temp_data
                        break
                except:
                    continue
        
        # 最后尝试通用方式，但抑制警告
        if datetime_data is None or len(datetime_data) == 0:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    datetime_data = pd.to_datetime(non_na_data, errors="coerce", format="mixed").dropna()
            except:
                datetime_data = pd.Series([])

        if len(datetime_data) == 0:
            return {
                "count": 0,
                "min": None,
                "max": None,
                "range_days": None,
                "frequency": None
            }

        sorted_dates = datetime_data.sort_values()
        date_range = sorted_dates.iloc[-1] - sorted_dates.iloc[0]
        
        # 尝试推断频率
        try:
            freq = pd.infer_freq(datetime_data)
        except:
            freq = None

        return {
            "count": len(datetime_data),
            "min": str(sorted_dates.iloc[0]),
            "max": str(sorted_dates.iloc[-1]),
            "range_days": float(date_range.total_seconds() / (24 * 3600)),
            "frequency": freq
        }
