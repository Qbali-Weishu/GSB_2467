import argparse
import sys
from pathlib import Path
from typing import Optional

from .parser import DataParser
from .analyzer import DataAnalyzer
from .reporter import ReportGenerator


def main():
    """命令行入口函数"""
    parser = argparse.ArgumentParser(
        prog="data-profiler",
        description="数据画像工具 - 快速分析CSV或Excel数据文件的概貌",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  data-profiler data.csv
  data-profiler data.xlsx --format markdown --sheet 0
  data-profiler data.csv --output report.md
  data-profiler data.csv --encoding gbk
        """
    )

    parser.add_argument(
        "file_path",
        help="数据文件路径（支持 .csv, .xlsx, .xls 格式）"
    )

    parser.add_argument(
        "-f", "--format",
        choices=["text", "markdown"],
        default="text",
        help="输出报告格式（默认: text）"
    )

    parser.add_argument(
        "-o", "--output",
        help="输出文件路径（不指定则输出到标准输出）"
    )

    parser.add_argument(
        "-s", "--sheet",
        default=0,
        help="Excel文件的工作表名称或索引（默认: 0，即第一个工作表）"
    )

    parser.add_argument(
        "-e", "--encoding",
        default="utf-8",
        help="CSV文件的编码格式（默认: utf-8）"
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    args = parser.parse_args()

    try:
        run_profiler(
            file_path=args.file_path,
            format_type=args.format,
            output_path=args.output,
            sheet_name=args.sheet,
            encoding=args.encoding
        )
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


def run_profiler(
    file_path: str,
    format_type: str = "text",
    output_path: Optional[str] = None,
    sheet_name: str = "0",
    encoding: str = "utf-8"
):
    """
    执行数据画像分析
    
    Args:
        file_path: 数据文件路径
        format_type: 输出格式 ('text' 或 'markdown')
        output_path: 输出文件路径，None则输出到stdout
        sheet_name: Excel工作表名称或索引
        encoding: CSV文件编码
    """
    file_path_obj = Path(file_path)

    if not file_path_obj.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if not file_path_obj.is_file():
        raise ValueError(f"路径不是文件: {file_path}")

    print(f"正在读取文件: {file_path} ...", file=sys.stderr)

    data_parser = DataParser(file_path)
    file_info = data_parser.get_file_info()

    try:
        sheet_index = int(sheet_name)
    except ValueError:
        sheet_index = sheet_name

    df = data_parser.read_data(sheet_name=sheet_index, encoding=encoding)

    print(f"正在分析数据，共 {len(df):,} 行，{len(df.columns)} 列 ...", file=sys.stderr)

    analyzer = DataAnalyzer(df)
    analysis_result = analyzer.analyze()

    print(f"正在生成报告 ...", file=sys.stderr)

    reporter = ReportGenerator(analysis_result, file_info)
    report_content = reporter.generate(format_type=format_type)

    if output_path:
        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path_obj, "w", encoding="utf-8") as f:
            f.write(report_content)
        print(f"报告已保存到: {output_path}", file=sys.stderr)
    else:
        print(report_content)


if __name__ == "__main__":
    main()
