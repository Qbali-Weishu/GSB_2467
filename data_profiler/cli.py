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
  data-profiler data.xlsx --sheet 0
  data-profiler data.csv --outlier-method zscore
  data-profiler data.csv --date-format "%Y-%m-%d"
  data-profiler data.xlsx --list-sheets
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
        "-l", "--list-sheets",
        action="store_true",
        help="列出Excel文件的所有工作表名称并询问选择"
    )

    parser.add_argument(
        "-e", "--encoding",
        default="utf-8",
        help="CSV文件的编码格式（默认: utf-8）"
    )

    parser.add_argument(
        "-d", "--date-format",
        default=None,
        help="日期格式字符串（如: %%Y-%%m-%%d, %%Y/%%m/%%d 等），不指定则自动识别"
    )

    parser.add_argument(
        "-m", "--outlier-method",
        choices=["iqr", "zscore"],
        default="iqr",
        help="异常值检测方法（默认: iqr，可选: zscore）"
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
            list_sheets=args.list_sheets,
            encoding=args.encoding,
            date_format=args.date_format,
            outlier_method=args.outlier_method
        )
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


def _select_sheet_interactive(sheet_names: list) -> Optional[int]:
    """
    交互式选择工作表
    
    Args:
        sheet_names: 工作表名称列表
    
    Returns:
        选择的工作表索引，或 None 表示取消
    """
    print("\nExcel工作表列表:")
    print("-" * 50)
    for i, name in enumerate(sheet_names):
        print(f"  [{i}] {name}")
    print("-" * 50)
    
    while True:
        try:
            user_input = input(f"\n请输入要分析的工作表索引 (0-{len(sheet_names)-1})，或输入 'q' 退出: ")
            
            if user_input.strip().lower() in ['q', 'quit', 'exit']:
                print("已取消选择")
                return None
            
            sheet_index = int(user_input.strip())
            if 0 <= sheet_index < len(sheet_names):
                print(f"已选择工作表: [{sheet_index}] {sheet_names[sheet_index]}")
                return sheet_index
            else:
                print(f"索引无效，请输入 0 到 {len(sheet_names)-1} 之间的数字")
        except ValueError:
            print("输入无效，请输入数字或 'q'")
        except KeyboardInterrupt:
            print("\n已取消选择")
            return None


def run_profiler(
    file_path: str,
    format_type: str = "text",
    output_path: Optional[str] = None,
    sheet_name: str = "0",
    list_sheets: bool = False,
    encoding: str = "utf-8",
    date_format: Optional[str] = None,
    outlier_method: str = "iqr"
):
    """
    执行数据画像分析
    
    Args:
        file_path: 数据文件路径
        format_type: 输出格式 ('text' 或 'markdown')
        output_path: 输出文件路径，None则输出到stdout
        sheet_name: Excel工作表名称或索引
        list_sheets: 是否列出所有工作表并交互式选择
        encoding: CSV文件编码
        date_format: 日期格式字符串
        outlier_method: 异常值检测方法 ('iqr' 或 'zscore')
    """
    file_path_obj = Path(file_path)

    if not file_path_obj.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if not file_path_obj.is_file():
        raise ValueError(f"路径不是文件: {file_path}")

    data_parser = DataParser(file_path)

    ext = file_path_obj.suffix.lower()
    is_excel = ext in [".xlsx", ".xls"]
    
    selected_sheet = sheet_name
    
    if is_excel:
        sheet_names = data_parser.get_sheet_names()
        
        if list_sheets or str(sheet_name).lower() == "list":
            selected_sheet_index = _select_sheet_interactive(sheet_names)
            if selected_sheet_index is None:
                return
            selected_sheet = selected_sheet_index
        else:
            try:
                selected_sheet = int(sheet_name)
            except ValueError:
                if sheet_name not in sheet_names:
                    print(f"\n警告: 工作表 '{sheet_name}' 不存在，可用的工作表:", file=sys.stderr)
                    for i, name in enumerate(sheet_names):
                        print(f"  [{i}] {name}", file=sys.stderr)
                    print("", file=sys.stderr)
                    return

    print(f"正在读取文件: {file_path} ...", file=sys.stderr)
    
    if is_excel and isinstance(selected_sheet, int):
        print(f"读取工作表: {sheet_names[selected_sheet] if is_excel else selected_sheet}", file=sys.stderr)
    
    file_info = data_parser.get_file_info()

    df = data_parser.read_data(sheet_name=selected_sheet, encoding=encoding)

    print(f"正在分析数据，共 {len(df):,} 行，{len(df.columns)} 列 ...", file=sys.stderr)
    print(f"异常值检测方法: {outlier_method.upper()}", file=sys.stderr)

    analyzer = DataAnalyzer(df, date_format=date_format, outlier_method=outlier_method)
    analysis_result = analyzer.analyze()

    print(f"正在生成报告 ...", file=sys.stderr)

    reporter = ReportGenerator(analysis_result, file_info)
    
    if output_path:
        reporter.save_to_file(output_path, format_type=format_type)
        print(f"报告已保存到: {output_path}", file=sys.stderr)
    else:
        report = reporter.generate(format_type=format_type)
        print(report)


if __name__ == "__main__":
    main()
