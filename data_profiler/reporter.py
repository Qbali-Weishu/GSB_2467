from typing import Dict, Any, Optional
from datetime import datetime


class ReportGenerator:
    """报告生成器，将分析结果转换为可读的报告格式"""

    MAX_VALUE_LENGTH = 50

    def __init__(self, analysis_result: Dict[str, Any], file_info: Optional[Dict[str, Any]] = None):
        self.analysis = analysis_result
        self.file_info = file_info or {}

    def _truncate_value(self, value: Any, max_length: int = 50) -> str:
        """
        截断长值，超过指定长度则添加省略号
        
        Args:
            value: 要截断的值
            max_length: 最大长度
        
        Returns:
            截断后的字符串
        """
        if value is None:
            return "None"
        
        s = str(value)
        if len(s) <= max_length:
            return s
        
        return s[:max_length] + "..."

    def generate(self, format_type: str = "markdown") -> str:
        """
        生成报告
        
        Args:
            format_type: 报告格式 ('markdown' 或 'text')
        
        Returns:
            报告内容字符串
        """
        if format_type.lower() == "markdown":
            return self._generate_markdown()
        else:
            return self._generate_text()

    def save_to_file(self, file_path: str, format_type: str = "markdown"):
        """
        保存报告到文件
        
        Args:
            file_path: 输出文件路径
            format_type: 报告格式 ('markdown' 或 'text')
        """
        content = self.generate(format_type)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

    def _generate_markdown(self) -> str:
        """生成Markdown格式报告"""
        lines = []
        
        lines.append("# 数据画像报告")
        lines.append("")
        
        if self.file_info:
            lines.append("## 文件信息")
            lines.append("")
            lines.append(f"- **文件名**: {self.file_info.get('file_name', 'N/A')}")
            lines.append(f"- **文件路径**: {self.file_info.get('file_path', 'N/A')}")
            lines.append(f"- **文件大小**: {self._format_file_size(self.file_info.get('file_size', 0))}")
            lines.append(f"- **分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append("")

        lines.append("## 数据集概览")
        lines.append("")
        
        summary = self.analysis.get("summary", {})
        lines.append("| 指标 | 数值 |")
        lines.append("|------|------|")
        lines.append(f"| 总行数 | {summary.get('total_rows', 0):,} |")
        lines.append(f"| 总列数 | {summary.get('total_columns', 0)} |")
        lines.append(f"| 总单元格数 | {summary.get('total_cells', 0):,} |")
        lines.append(f"| 缺失单元格数 | {summary.get('total_missing_cells', 0):,} |")
        lines.append(f"| 缺失比例 | {self._format_percent(summary.get('missing_ratio', 0))} |")
        lines.append(f"| 内存占用 | {self._format_memory_usage(summary.get('memory_usage', 0))} |")
        lines.append("")

        dtype_counts = summary.get("dtype_counts", {})
        if dtype_counts:
            lines.append("### 数据类型分布")
            lines.append("")
            lines.append("| 数据类型 | 列数 |")
            lines.append("|----------|------|")
            for dtype, count in dtype_counts.items():
                lines.append(f"| {dtype} | {count} |")
            lines.append("")

        lines.append("---")
        lines.append("")

        lines.append("## 列级统计")
        lines.append("")

        columns = self.analysis.get("columns", {})
        
        for col_name, col_info in columns.items():
            lines.append(f"### 列: `{col_name}`")
            lines.append("")
            
            if col_info.get("is_empty", False):
                lines.append("⚠️ **空列**（全为空值）")
                lines.append("")
                lines.append("---")
                lines.append("")
                continue
            
            lines.append("#### 基本信息")
            lines.append("")
            lines.append("| 属性 | 数值 |")
            lines.append("|------|------|")
            lines.append(f"| 数据类型 | {col_info.get('dtype', 'N/A')} |")
            lines.append(f"| 推断类型 | {self._format_inferred_type(col_info.get('inferred_type', 'unknown'))} |")
            lines.append(f"| 总行数 | {col_info.get('total_count', 0):,} |")
            lines.append(f"| 非空行数 | {col_info.get('non_na_count', 0):,} |")
            lines.append(f"| 缺失值数 | {col_info.get('missing_count', 0):,} |")
            lines.append(f"| 缺失比例 | {self._format_percent(col_info.get('missing_ratio', 0))} |")
            lines.append(f"| 唯一值数 | {col_info.get('unique_count', 0):,} |")
            lines.append(f"| 唯一值比例（基于非空） | {self._format_percent(col_info.get('unique_ratio', 0))} |")
            lines.append("")

            sample_values = col_info.get("sample_values", [])
            if sample_values:
                truncated_values = [self._truncate_value(v) for v in sample_values[:5]]
                lines.append(f"**样本值**: {', '.join(truncated_values)}")
                lines.append("")

            inferred_type = col_info.get("inferred_type")
            
            if inferred_type == "numeric":
                lines.append("#### 数值统计")
                lines.append("")
                numeric_stats = col_info.get("numeric_stats", {})
                if numeric_stats.get("count", 0) > 0:
                    lines.append("| 统计量 | 数值 |")
                    lines.append("|--------|------|")
                    lines.append(f"| 非空计数 | {numeric_stats.get('count', 0):,} |")
                    lines.append(f"| 均值 | {self._format_number(numeric_stats.get('mean'))} |")
                    lines.append(f"| 标准差 | {self._format_number(numeric_stats.get('std'))} |")
                    lines.append(f"| 最小值 | {self._format_number(numeric_stats.get('min'))} |")
                    lines.append(f"| 25% 分位数 | {self._format_number(numeric_stats.get('25%'))} |")
                    lines.append(f"| 中位数 (50%) | {self._format_number(numeric_stats.get('50%'))} |")
                    lines.append(f"| 75% 分位数 | {self._format_number(numeric_stats.get('75%'))} |")
                    lines.append(f"| 最大值 | {self._format_number(numeric_stats.get('max'))} |")
                    lines.append(f"| 总和 | {self._format_number(numeric_stats.get('sum'))} |")
                    lines.append(f"| 方差 | {self._format_number(numeric_stats.get('variance'))} |")
                    if numeric_stats.get("skewness") is not None:
                        lines.append(f"| 偏度 | {numeric_stats.get('skewness'):.4f} |")
                    if numeric_stats.get("kurtosis") is not None:
                        lines.append(f"| 峰度 | {numeric_stats.get('kurtosis'):.4f} |")
                    lines.append("")

                outliers = col_info.get("outliers", {})
                if outliers and outliers.get("count", 0) > 0:
                    lines.append("#### ⚠️ 异常值检测")
                    lines.append("")
                    lines.append(f"- **检测方法**: {outliers.get('method', 'N/A').upper()}")
                    lines.append(f"- **异常值数量**: {outliers.get('count', 0):,}")
                    lines.append(f"- **异常值比例**: {self._format_percent(outliers.get('ratio', 0))}")
                    lines.append(f"- **下限阈值**: {self._format_number(outliers.get('threshold_low'))}")
                    lines.append(f"- **上限阈值**: {self._format_number(outliers.get('threshold_high'))}")
                    
                    outlier_values = outliers.get("values", [])
                    if outlier_values:
                        if len(outlier_values) <= 10:
                            lines.append(f"- **异常值**: {', '.join(str(v) for v in outlier_values)}")
                        else:
                            lines.append(f"- **异常值**: {', '.join(str(v) for v in outlier_values[:10])} ... (共 {len(outlier_values)} 个唯一值)")
                    lines.append("")

            elif inferred_type == "categorical":
                lines.append("#### 分类统计")
                lines.append("")
                categorical_stats = col_info.get("categorical_stats", {})
                mode = categorical_stats.get("mode", [])
                if mode:
                    lines.append(f"- **众数**: {', '.join(str(m) for m in mode[:3])}")
                    lines.append(f"- **众数计数**: {categorical_stats.get('mode_count', 0):,}")
                    lines.append(f"- **众数比例**: {self._format_percent(categorical_stats.get('mode_ratio', 0))}")
                lines.append("")

                top_values = categorical_stats.get("top_values", [])
                if top_values:
                    lines.append("**Top 值分布**:")
                    lines.append("")
                    lines.append("| 值 | 计数 | 比例 |")
                    lines.append("|---|------|------|")
                    for item in top_values:
                        lines.append(f"| {item.get('value', 'N/A')} | {item.get('count', 0):,} | {self._format_percent(item.get('ratio', 0))} |")
                    lines.append("")

            elif inferred_type == "datetime":
                lines.append("#### 日期时间统计")
                lines.append("")
                datetime_stats = col_info.get("datetime_stats", {})
                lines.append("| 统计量 | 数值 |")
                lines.append("|--------|------|")
                lines.append(f"| 非空计数 | {datetime_stats.get('count', 0):,} |")
                lines.append(f"| 最早日期 | {datetime_stats.get('min', 'N/A')} |")
                lines.append(f"| 最晚日期 | {datetime_stats.get('max', 'N/A')} |")
                if datetime_stats.get("range_days") is not None:
                    lines.append(f"| 时间跨度 | {datetime_stats.get('range_days', 0):.1f} 天 |")
                if datetime_stats.get("frequency"):
                    lines.append(f"| 推断频率 | {datetime_stats.get('frequency', 'N/A')} |")
                
                is_mixed = datetime_stats.get("is_mixed_format", False)
                detected_format = datetime_stats.get("detected_format")
                detected_formats = datetime_stats.get("detected_formats", {})
                
                if is_mixed:
                    lines.append(f"| 格式类型 | 混合格式 |")
                elif detected_format:
                    lines.append(f"| 检测格式 | `{detected_format}` |")
                
                if detected_formats and len(detected_formats) > 0:
                    lines.append("")
                    lines.append("**检测到的格式分布**:")
                    lines.append("")
                    lines.append("| 格式 | 成功解析数 |")
                    lines.append("|------|------------|")
                    sorted_formats = sorted(
                        [(k, v) for k, v in detected_formats.items() if k not in ["auto", "dayfirst"]],
                        key=lambda x: x[1],
                        reverse=True
                    )
                    for fmt, count in sorted_formats:
                        lines.append(f"| `{fmt}` | {count:,} |")
                    
                    for fmt in ["auto", "dayfirst"]:
                        if fmt in detected_formats:
                            fmt_label = "自动推断" if fmt == "auto" else "日期优先模式"
                            lines.append(f"| {fmt_label} | {detected_formats[fmt]:,} |")
                
                lines.append("")

            elif inferred_type == "text":
                lines.append("#### 文本统计")
                lines.append("")
                text_stats = col_info.get("text_stats", {})
                if text_stats.get("count", 0) > 0:
                    lines.append("| 统计量 | 数值 |")
                    lines.append("|--------|------|")
                    lines.append(f"| 非空计数 | {text_stats.get('count', 0):,} |")
                    lines.append(f"| 最短长度 | {text_stats.get('min_length', 0):,} |")
                    lines.append(f"| 最长长度 | {text_stats.get('max_length', 0):,} |")
                    lines.append(f"| 平均长度 | {text_stats.get('mean_length', 0):.2f} |")
                    lines.append(f"| 中位数长度 | {text_stats.get('median_length', 0):.1f} |")
                    lines.append("")

            lines.append("---")
            lines.append("")

        lines.append("## 报告说明")
        lines.append("")
        lines.append("- **推断类型说明**:")
        lines.append("  - `numeric`: 数值型数据")
        lines.append("  - `categorical`: 分类型数据（唯一值比例 < 50% 且唯一值数 <= 50）")
        lines.append("  - `datetime`: 日期时间型数据")
        lines.append("  - `text`: 文本型数据（唯一值比例 >= 50% 或唯一值数 > 50）")
        lines.append("  - `unknown`: 未知类型（可能全为空）")
        lines.append("")
        lines.append("- **异常值检测方法**:")
        lines.append("  - `IQR`方法: 使用四分位距（Q3-Q1），超出 1.5*IQR 范围视为异常值")
        lines.append("  - `Z-SCORE`方法: 使用标准分数，超出 ±3 标准差范围视为异常值")
        lines.append("")

        return "\n".join(lines)

    def _generate_text(self) -> str:
        """生成纯文本格式报告"""
        lines = []
        
        lines.append("=" * 60)
        lines.append("数据画像报告")
        lines.append("=" * 60)
        lines.append("")

        if self.file_info:
            lines.append("-" * 40)
            lines.append("文件信息")
            lines.append("-" * 40)
            lines.append(f"文件名: {self.file_info.get('file_name', 'N/A')}")
            lines.append(f"文件路径: {self.file_info.get('file_path', 'N/A')}")
            lines.append(f"文件大小: {self._format_file_size(self.file_info.get('file_size', 0))}")
            lines.append(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append("")

        lines.append("-" * 40)
        lines.append("数据集概览")
        lines.append("-" * 40)
        
        summary = self.analysis.get("summary", {})
        lines.append(f"总行数:          {summary.get('total_rows', 0):,}")
        lines.append(f"总列数:          {summary.get('total_columns', 0)}")
        lines.append(f"总单元格数:      {summary.get('total_cells', 0):,}")
        lines.append(f"缺失单元格数:    {summary.get('total_missing_cells', 0):,}")
        lines.append(f"缺失比例:        {self._format_percent(summary.get('missing_ratio', 0))}")
        lines.append(f"内存占用:        {self._format_memory_usage(summary.get('memory_usage', 0))}")
        lines.append("")

        dtype_counts = summary.get("dtype_counts", {})
        if dtype_counts:
            lines.append("数据类型分布:")
            for dtype, count in dtype_counts.items():
                lines.append(f"  {dtype}: {count} 列")
            lines.append("")

        lines.append("=" * 60)
        lines.append("列级统计")
        lines.append("=" * 60)
        lines.append("")

        columns = self.analysis.get("columns", {})
        
        for col_name, col_info in columns.items():
            lines.append("-" * 60)
            lines.append(f"列: {col_name}")
            lines.append("-" * 60)
            lines.append("")
            
            if col_info.get("is_empty", False):
                lines.append("⚠️  空列（全为空值）")
                lines.append("")
                continue
            
            lines.append("基本信息:")
            lines.append(f"  数据类型:     {col_info.get('dtype', 'N/A')}")
            lines.append(f"  推断类型:     {self._format_inferred_type(col_info.get('inferred_type', 'unknown'))}")
            lines.append(f"  总行数:       {col_info.get('total_count', 0):,}")
            lines.append(f"  非空行数:     {col_info.get('non_na_count', 0):,}")
            lines.append(f"  缺失值数:     {col_info.get('missing_count', 0):,}")
            lines.append(f"  缺失比例:     {self._format_percent(col_info.get('missing_ratio', 0))}")
            lines.append(f"  唯一值数:     {col_info.get('unique_count', 0):,}")
            lines.append(f"  唯一值比例:   {self._format_percent(col_info.get('unique_ratio', 0))} (基于非空)")
            lines.append("")

            sample_values = col_info.get("sample_values", [])
            if sample_values:
                truncated_values = [self._truncate_value(v) for v in sample_values[:5]]
                lines.append(f"样本值: {', '.join(truncated_values)}")
                lines.append("")

            inferred_type = col_info.get("inferred_type")
            
            if inferred_type == "numeric":
                lines.append("数值统计:")
                numeric_stats = col_info.get("numeric_stats", {})
                if numeric_stats.get("count", 0) > 0:
                    lines.append(f"  非空计数:    {numeric_stats.get('count', 0):,}")
                    lines.append(f"  均值:        {self._format_number(numeric_stats.get('mean'))}")
                    lines.append(f"  标准差:      {self._format_number(numeric_stats.get('std'))}")
                    lines.append(f"  最小值:      {self._format_number(numeric_stats.get('min'))}")
                    lines.append(f"  25% 分位数:  {self._format_number(numeric_stats.get('25%'))}")
                    lines.append(f"  中位数:      {self._format_number(numeric_stats.get('50%'))}")
                    lines.append(f"  75% 分位数:  {self._format_number(numeric_stats.get('75%'))}")
                    lines.append(f"  最大值:      {self._format_number(numeric_stats.get('max'))}")
                    lines.append(f"  总和:        {self._format_number(numeric_stats.get('sum'))}")
                    lines.append(f"  方差:        {self._format_number(numeric_stats.get('variance'))}")
                    if numeric_stats.get("skewness") is not None:
                        lines.append(f"  偏度:        {numeric_stats.get('skewness'):.4f}")
                    if numeric_stats.get("kurtosis") is not None:
                        lines.append(f"  峰度:        {numeric_stats.get('kurtosis'):.4f}")
                lines.append("")

                outliers = col_info.get("outliers", {})
                if outliers and outliers.get("count", 0) > 0:
                    lines.append("⚠️  异常值检测:")
                    lines.append(f"  检测方法:    {outliers.get('method', 'N/A').upper()}")
                    lines.append(f"  异常值数量:  {outliers.get('count', 0):,}")
                    lines.append(f"  异常值比例:  {self._format_percent(outliers.get('ratio', 0))}")
                    lines.append(f"  下限阈值:    {self._format_number(outliers.get('threshold_low'))}")
                    lines.append(f"  上限阈值:    {self._format_number(outliers.get('threshold_high'))}")
                    
                    outlier_values = outliers.get("values", [])
                    if outlier_values:
                        if len(outlier_values) <= 10:
                            lines.append(f"  异常值:      {', '.join(str(v) for v in outlier_values)}")
                        else:
                            lines.append(f"  异常值:      {', '.join(str(v) for v in outlier_values[:10])} ... (共 {len(outlier_values)} 个唯一值)")
                    lines.append("")

            elif inferred_type == "categorical":
                lines.append("分类统计:")
                categorical_stats = col_info.get("categorical_stats", {})
                mode = categorical_stats.get("mode", [])
                if mode:
                    lines.append(f"  众数:        {', '.join(str(m) for m in mode[:3])}")
                    lines.append(f"  众数计数:    {categorical_stats.get('mode_count', 0):,}")
                    lines.append(f"  众数比例:    {self._format_percent(categorical_stats.get('mode_ratio', 0))}")
                lines.append("")

                top_values = categorical_stats.get("top_values", [])
                if top_values:
                    lines.append("Top 值分布:")
                    for item in top_values:
                        lines.append(f"  {item.get('value', 'N/A')}: {item.get('count', 0):,} ({self._format_percent(item.get('ratio', 0))})")
                lines.append("")

            elif inferred_type == "datetime":
                lines.append("日期时间统计:")
                datetime_stats = col_info.get("datetime_stats", {})
                lines.append(f"  非空计数:    {datetime_stats.get('count', 0):,}")
                lines.append(f"  最早日期:    {datetime_stats.get('min', 'N/A')}")
                lines.append(f"  最晚日期:    {datetime_stats.get('max', 'N/A')}")
                if datetime_stats.get("range_days") is not None:
                    lines.append(f"  时间跨度:    {datetime_stats.get('range_days', 0):.1f} 天")
                if datetime_stats.get("frequency"):
                    lines.append(f"  推断频率:    {datetime_stats.get('frequency', 'N/A')}")
                
                is_mixed = datetime_stats.get("is_mixed_format", False)
                detected_format = datetime_stats.get("detected_format")
                detected_formats = datetime_stats.get("detected_formats", {})
                
                if is_mixed:
                    lines.append(f"  格式类型:    混合格式")
                elif detected_format:
                    lines.append(f"  检测格式:    {detected_format}")
                
                if detected_formats and len(detected_formats) > 0:
                    lines.append("")
                    lines.append("  检测到的格式分布:")
                    sorted_formats = sorted(
                        [(k, v) for k, v in detected_formats.items() if k not in ["auto", "dayfirst"]],
                        key=lambda x: x[1],
                        reverse=True
                    )
                    for fmt, count in sorted_formats:
                        lines.append(f"    {fmt}: {count:,} 条")
                    
                    for fmt in ["auto", "dayfirst"]:
                        if fmt in detected_formats:
                            fmt_label = "自动推断" if fmt == "auto" else "日期优先模式"
                            lines.append(f"    {fmt_label}: {detected_formats[fmt]:,} 条")
                
                lines.append("")

            elif inferred_type == "text":
                lines.append("文本统计:")
                text_stats = col_info.get("text_stats", {})
                if text_stats.get("count", 0) > 0:
                    lines.append(f"  非空计数:    {text_stats.get('count', 0):,}")
                    lines.append(f"  最短长度:    {text_stats.get('min_length', 0):,}")
                    lines.append(f"  最长长度:    {text_stats.get('max_length', 0):,}")
                    lines.append(f"  平均长度:    {text_stats.get('mean_length', 0):.2f}")
                    lines.append(f"  中位数长度:  {text_stats.get('median_length', 0):.1f}")
                lines.append("")

            lines.append("")

        lines.append("=" * 60)
        lines.append("报告说明")
        lines.append("=" * 60)
        lines.append("")
        lines.append("推断类型说明:")
        lines.append("  numeric:     数值型数据")
        lines.append("  categorical: 分类型数据（唯一值比例 < 50% 且唯一值数 <= 50）")
        lines.append("  datetime:    日期时间型数据")
        lines.append("  text:        文本型数据（唯一值比例 >= 50% 或唯一值数 > 50）")
        lines.append("  unknown:     未知类型（可能全为空）")
        lines.append("")
        lines.append("异常值检测方法:")
        lines.append("  IQR方法:     使用四分位距（Q3-Q1），超出 1.5*IQR 范围视为异常值")
        lines.append("  Z-SCORE方法: 使用标准分数，超出 ±3 标准差范围视为异常值")

        return "\n".join(lines)

    def _format_percent(self, value: float) -> str:
        """格式化百分比"""
        if value is None:
            return "N/A"
        return f"{value * 100:.2f}%"

    def _format_memory_usage(self, value_mb: float) -> str:
        """
        格式化内存占用，动态调整小数位数
        
        Args:
            value_mb: 内存占用（MB）
        
        Returns:
            格式化后的字符串
        """
        if value_mb is None or value_mb == 0:
            return "0.00 MB"
        
        if value_mb < 0.001:
            value_kb = value_mb * 1024
            if value_kb < 0.001:
                value_bytes = value_kb * 1024
                return f"{value_bytes:.2f} B"
            return f"{value_kb:.4f} KB"
        elif value_mb < 0.01:
            return f"{value_mb:.4f} MB"
        elif value_mb < 0.1:
            return f"{value_mb:.3f} MB"
        elif value_mb < 1000:
            return f"{value_mb:.2f} MB"
        else:
            value_gb = value_mb / 1024
            return f"{value_gb:.2f} GB"

    def _format_number(self, value: Any) -> str:
        """
        格式化数字，统一风格
        
        规则：
        - None -> N/A
        - 整数 -> 千分位格式（如 1,234）
        - 浮点数 -> 千分位格式，保留4位小数（如 1,234.5678）
        - 极大/极小值 -> 用科学计数法，但统一6位有效数字
        """
        if value is None:
            return "N/A"
        try:
            num = float(value)
            
            if num == 0:
                return "0.0000"
            
            if isinstance(value, int) or (isinstance(value, float) and num.is_integer()):
                return f"{int(num):,}"
            
            if abs(num) >= 1e9 or (abs(num) < 1e-6 and num != 0):
                return f"{num:.6e}"
            
            return f"{num:,.4f}"
        except (TypeError, ValueError):
            return str(value)

    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes is None or size_bytes == 0:
            return "0 B"
        
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    def _format_inferred_type(self, inferred_type: str) -> str:
        """格式化推断类型"""
        type_map = {
            "numeric": "数值型",
            "categorical": "分类型",
            "datetime": "日期时间型",
            "text": "文本型",
            "unknown": "未知"
        }
        return type_map.get(inferred_type, inferred_type)
