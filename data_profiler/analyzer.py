import pandas as pd
import numpy as np
import warnings
from typing import Dict, List, Any, Optional, Tuple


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

    def __init__(
        self, 
        df: pd.DataFrame, 
        date_format: Optional[str] = None,
        outlier_method: str = "iqr"
    ):
        self.df = df
        self._analysis_result = None
        self.date_format = date_format
        self.outlier_method = outlier_method
        self._detected_date_format: Optional[str] = None
        self._detected_date_formats: Dict[str, int] = {}
        self._is_mixed_date_format: bool = False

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
        is_all_na = col_data.isna().all()
        
        col_analysis = {
            "name": col_name,
            "dtype": str(col_data.dtype),
            "inferred_type": "unknown" if is_all_na else self._infer_column_type(col_data),
            "total_count": len(col_data),
        }
        
        if is_all_na:
            col_analysis["is_empty"] = True
            return col_analysis
        
        non_na_count = len(col_data) - col_data.isna().sum()
        unique_count = col_data.nunique(dropna=True)
        
        col_analysis.update({
            "non_na_count": non_na_count,
            "missing_count": col_data.isna().sum(),
            "missing_ratio": col_data.isna().sum() / len(col_data),
            "unique_count": unique_count,
            "unique_ratio": unique_count / non_na_count if non_na_count > 0 else 0.0,
            "is_empty": False
        })

        col_analysis["sample_values"] = self._get_sample_values(col_data)

        inferred_type = col_analysis["inferred_type"]
        if inferred_type == "numeric":
            col_analysis["numeric_stats"] = self._get_numeric_stats(col_data)
            col_analysis["outliers"] = self._detect_outliers(col_data, method=self.outlier_method)
        elif inferred_type == "categorical":
            col_analysis["categorical_stats"] = self._get_categorical_stats(col_data)
        elif inferred_type == "datetime":
            col_analysis["datetime_stats"] = self._get_datetime_stats(col_data)
        elif inferred_type == "text":
            col_analysis["text_stats"] = self._get_text_stats(col_data)

        return col_analysis

    def _infer_column_type(self, col_data: pd.Series) -> str:
        """
        推断列的数据类型
        
        Returns:
            'numeric', 'categorical', 'datetime', 'text', 或 'unknown'
        """
        if col_data.isna().all():
            return "unknown"

        if pd.api.types.is_datetime64_any_dtype(col_data):
            return "datetime"

        if pd.api.types.is_numeric_dtype(col_data):
            if pd.api.types.is_bool_dtype(col_data):
                return "categorical"
            return "numeric"

        non_na_data = col_data.dropna()
        if len(non_na_data) > 0:
            try:
                pd.to_numeric(non_na_data)
                return "numeric"
            except (ValueError, TypeError):
                pass

        if self._is_datetime_column(non_na_data):
            return "datetime"

        unique_count = non_na_data.nunique()
        unique_ratio = unique_count / len(non_na_data) if len(non_na_data) > 0 else 0
        
        if unique_ratio < 0.5 and unique_count <= 50:
            return "categorical"

        return "text"

    def _parse_dates_multi_format(self, col_data: pd.Series, track_formats: bool = False) -> pd.Series:
        """
        使用多种格式尝试解析日期
        
        Args:
            col_data: 列数据（已删除空值）
            track_formats: 是否跟踪解析格式
        
        Returns:
            解析后的日期时间 Series，未解析成功的为 NaT
        """
        if len(col_data) == 0:
            return pd.Series([], dtype='datetime64[ns]')
        
        total_count = len(col_data)
        result = pd.Series([pd.NaT] * total_count, index=col_data.index)
        
        if track_formats:
            self._detected_date_formats = {}
            self._detected_date_format = None
            self._is_mixed_date_format = False
        
        if self.date_format:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(col_data, format=self.date_format, errors="coerce")
                not_na_mask = parsed.notna()
                success_count = not_na_mask.sum()
                if success_count > 0:
                    result.loc[not_na_mask] = parsed.loc[not_na_mask]
                    if track_formats:
                        self._detected_date_formats[self.date_format] = success_count
            except (ValueError, TypeError):
                pass
        
        unparsed_mask = result.isna()
        if not unparsed_mask.any():
            if track_formats and len(self._detected_date_formats) == 1:
                self._detected_date_format = next(iter(self._detected_date_formats.keys()))
            return result.dropna()
        
        remaining_indices = col_data.index[unparsed_mask]
        remaining_data = col_data.loc[remaining_indices]
        
        for fmt in self.COMMON_DATE_FORMATS:
            if not unparsed_mask.any():
                break
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(remaining_data, format=fmt, errors="coerce")
                
                newly_parsed = parsed.notna()
                success_count = newly_parsed.sum()
                if success_count > 0:
                    result.loc[remaining_indices[newly_parsed]] = parsed.loc[newly_parsed]
                    if track_formats:
                        self._detected_date_formats[fmt] = self._detected_date_formats.get(fmt, 0) + success_count
                
                unparsed_mask = result.isna()
                if not unparsed_mask.any():
                    break
                
                remaining_indices = col_data.index[unparsed_mask]
                remaining_data = col_data.loc[remaining_indices]
                    
            except (ValueError, TypeError):
                continue
        
        unparsed_mask = result.isna()
        if unparsed_mask.any():
            remaining_indices = col_data.index[unparsed_mask]
            remaining_data = col_data.loc[remaining_indices]
            
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(remaining_data, errors="coerce")
                
                newly_parsed = parsed.notna()
                success_count = newly_parsed.sum()
                if success_count > 0:
                    result.loc[remaining_indices[newly_parsed]] = parsed.loc[newly_parsed]
                    if track_formats:
                        self._detected_date_formats["auto"] = self._detected_date_formats.get("auto", 0) + success_count
            except (ValueError, TypeError):
                pass
        
        unparsed_mask = result.isna()
        if unparsed_mask.any():
            remaining_indices = col_data.index[unparsed_mask]
            remaining_data = col_data.loc[remaining_indices]
            
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(remaining_data, dayfirst=True, errors="coerce")
                
                newly_parsed = parsed.notna()
                success_count = newly_parsed.sum()
                if success_count > 0:
                    result.loc[remaining_indices[newly_parsed]] = parsed.loc[newly_parsed]
                    if track_formats:
                        self._detected_date_formats["dayfirst"] = self._detected_date_formats.get("dayfirst", 0) + success_count
            except (ValueError, TypeError):
                pass
        
        if track_formats and self._detected_date_formats:
            formats_used = [k for k in self._detected_date_formats.keys() if k not in ["auto", "dayfirst"]]
            if len(formats_used) == 1:
                self._detected_date_format = formats_used[0]
                self._is_mixed_date_format = False
            elif len(formats_used) > 1:
                sorted_formats = sorted(
                    [(k, v) for k, v in self._detected_date_formats.items() if k not in ["auto", "dayfirst"]],
                    key=lambda x: x[1],
                    reverse=True
                )
                if sorted_formats:
                    self._detected_date_format = sorted_formats[0][0]
                self._is_mixed_date_format = True
        
        return result.dropna()

    def _is_datetime_column(self, col_data: pd.Series) -> bool:
        """
        判断列是否为日期时间类型
        
        使用 _parse_dates_multi_format 方法尝试多种格式解析日期，
        累计成功比例 >= 80% 则判定为日期列，支持混合格式。
        
        Args:
            col_data: 列数据（已删除空值）
        
        Returns:
            是否为日期时间类型
        """
        if len(col_data) == 0:
            return False

        sample_data = col_data.head(100)
        total_count = len(sample_data)
        
        if total_count == 0:
            return False
        
        parsed = self._parse_dates_multi_format(sample_data, track_formats=True)
        success_count = len(parsed)
        success_ratio = success_count / total_count
        
        if success_ratio >= 0.8:
            return True
        
        return False

    def _get_sample_values(self, col_data: pd.Series, max_samples: int = 5) -> List[Any]:
        """获取样本值"""
        non_na_data = col_data.dropna()
        if len(non_na_data) == 0:
            return []
        return list(non_na_data.head(max_samples))

    def _get_text_stats(self, col_data: pd.Series) -> Dict[str, Any]:
        """
        获取文本列的统计信息
        
        Args:
            col_data: 列数据
        
        Returns:
            包含长度统计的字典
        """
        non_na_data = col_data.dropna()
        
        if len(non_na_data) == 0:
            return {
                "count": 0,
                "min_length": None,
                "max_length": None,
                "mean_length": None,
                "median_length": None
            }
        
        lengths = non_na_data.astype(str).str.len()
        
        return {
            "count": len(lengths),
            "min_length": int(lengths.min()),
            "max_length": int(lengths.max()),
            "mean_length": float(lengths.mean()),
            "median_length": float(lengths.median())
        }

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
                "frequency": None,
                "detected_format": self._detected_date_format,
                "is_mixed_format": self._is_mixed_date_format,
                "detected_formats": self._detected_date_formats.copy() if self._detected_date_formats else {}
            }

        datetime_data = self._parse_dates_multi_format(non_na_data, track_formats=True)

        if len(datetime_data) == 0:
            return {
                "count": 0,
                "min": None,
                "max": None,
                "range_days": None,
                "frequency": None,
                "detected_format": self._detected_date_format,
                "is_mixed_format": self._is_mixed_date_format,
                "detected_formats": self._detected_date_formats.copy() if self._detected_date_formats else {}
            }

        sorted_dates = datetime_data.sort_values()
        date_range = sorted_dates.iloc[-1] - sorted_dates.iloc[0]
        
        try:
            freq = pd.infer_freq(datetime_data)
        except:
            freq = None

        return {
            "count": len(datetime_data),
            "min": str(sorted_dates.iloc[0]),
            "max": str(sorted_dates.iloc[-1]),
            "range_days": float(date_range.total_seconds() / (24 * 3600)),
            "frequency": freq,
            "detected_format": self._detected_date_format,
            "is_mixed_format": self._is_mixed_date_format,
            "detected_formats": self._detected_date_formats.copy() if self._detected_date_formats else {}
        }
