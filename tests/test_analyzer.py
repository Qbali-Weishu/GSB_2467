import unittest
import pandas as pd
import numpy as np
from data_profiler.analyzer import DataAnalyzer


class TestDataAnalyzer(unittest.TestCase):
    """DataAnalyzer 单元测试"""

    def setUp(self):
        """测试前准备"""
        pass

    def test_unique_ratio_uses_non_na_count(self):
        """测试唯一值比例使用非空行数作为分母"""
        data = {
            "col1": [1, 2, 3, np.nan, np.nan],
            "col2": ["a", "b", "a", np.nan, np.nan]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        col1 = result["columns"]["col1"]
        col2 = result["columns"]["col2"]

        self.assertEqual(col1["non_na_count"], 3)
        self.assertEqual(col1["unique_count"], 3)
        self.assertEqual(col1["unique_ratio"], 1.0)

        self.assertEqual(col2["non_na_count"], 3)
        self.assertEqual(col2["unique_count"], 2)
        self.assertAlmostEqual(col2["unique_ratio"], 2/3, places=4)

    def test_text_column_high_unique_ratio(self):
        """测试唯一值比例超过50%时判定为文本列"""
        data = {
            "high_unique": [f"text_{i}" for i in range(100)],
            "low_unique": ["cat"] * 60 + ["dog"] * 40
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["high_unique"]["inferred_type"], "text")
        self.assertEqual(result["columns"]["low_unique"]["inferred_type"], "categorical")

    def test_text_column_threshold_50_percent(self):
        """测试唯一值比例刚好在50%阈值的情况"""
        data1 = {
            "col": [f"val_{i % 49}" for i in range(100)]
        }
        df1 = pd.DataFrame(data1)
        analyzer1 = DataAnalyzer(df1)
        result1 = analyzer1.analyze()
        self.assertEqual(result1["columns"]["col"]["inferred_type"], "categorical")

        data2 = {
            "col": [f"val_{i % 51}" for i in range(100)]
        }
        df2 = pd.DataFrame(data2)
        analyzer2 = DataAnalyzer(df2)
        result2 = analyzer2.analyze()
        self.assertEqual(result2["columns"]["col"]["inferred_type"], "text")

    def test_empty_column_handling(self):
        """测试空列处理：标记unknown并跳过统计"""
        data = {
            "normal": [1, 2, 3, 4, 5],
            "all_null": [np.nan, np.nan, np.nan, np.nan, np.nan],
            "another_normal": ["a", "b", "c", "d", "e"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        null_col = result["columns"]["all_null"]
        self.assertEqual(null_col["inferred_type"], "unknown")
        self.assertTrue(null_col.get("is_empty", False))
        
        self.assertNotIn("missing_ratio", null_col)
        self.assertNotIn("unique_count", null_col)
        self.assertNotIn("sample_values", null_col)

        normal_col = result["columns"]["normal"]
        self.assertFalse(normal_col.get("is_empty", False))
        self.assertIn("missing_ratio", normal_col)
        self.assertIn("unique_count", normal_col)

    def test_text_stats_length_calculation(self):
        """测试文本列长度统计"""
        data = {
            "text_col": ["a", "bb", "ccc", "dddd", "eeeee"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        text_stats = result["columns"]["text_col"]["text_stats"]
        
        self.assertEqual(text_stats["count"], 5)
        self.assertEqual(text_stats["min_length"], 1)
        self.assertEqual(text_stats["max_length"], 5)
        self.assertEqual(text_stats["mean_length"], 3.0)
        self.assertEqual(text_stats["median_length"], 3.0)

    def test_text_stats_with_empty_strings(self):
        """测试包含空字符串的文本列"""
        data = {
            "text_col": ["hello", "", "world", "test", "", "pandas"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        text_stats = result["columns"]["text_col"]["text_stats"]
        
        self.assertEqual(text_stats["count"], 6)
        self.assertEqual(text_stats["min_length"], 0)
        self.assertEqual(text_stats["max_length"], 6)

    def test_text_stats_with_missing_values(self):
        """测试包含缺失值的文本列"""
        data = {
            "text_col": ["a", np.nan, "bbb", np.nan, "ccccc"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        text_stats = result["columns"]["text_col"]["text_stats"]
        
        self.assertEqual(text_stats["count"], 3)
        self.assertEqual(text_stats["min_length"], 1)
        self.assertEqual(text_stats["max_length"], 5)

    def test_outlier_detection_iqr_method(self):
        """测试IQR异常值检测方法"""
        data = {
            "normal": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "with_outlier": [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df, outlier_method="iqr")
        result = analyzer.analyze()

        normal_outliers = result["columns"]["normal"]["outliers"]
        self.assertEqual(normal_outliers["method"], "iqr")
        self.assertEqual(normal_outliers["count"], 0)

        outlier_col = result["columns"]["with_outlier"]["outliers"]
        self.assertEqual(outlier_col["method"], "iqr")
        self.assertEqual(outlier_col["count"], 1)
        self.assertIn(100.0, outlier_col["values"])

    def test_outlier_detection_zscore_method(self):
        """测试Z-score异常值检测方法"""
        data = {
            "with_outlier": [10, 11, 12, 13, 14, 15, 16, 17, 18, 100]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df, outlier_method="zscore")
        result = analyzer.analyze()

        outliers = result["columns"]["with_outlier"]["outliers"]
        self.assertEqual(outliers["method"], "zscore")

    def test_datetime_format_detection(self):
        """测试日期格式检测"""
        data = {
            "date_ymd": ["2023-01-15", "2023-01-16", "2023-01-17"],
            "date_slash": ["2023/01/15", "2023/01/16", "2023/01/17"],
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["date_ymd"]["inferred_type"], "datetime")
        self.assertEqual(result["columns"]["date_slash"]["inferred_type"], "datetime")

    def test_custom_date_format(self):
        """测试自定义日期格式"""
        data = {
            "custom_date": ["15/01/2023", "16/01/2023", "17/01/2023"]
        }
        df = pd.DataFrame(data)
        
        analyzer1 = DataAnalyzer(df, date_format="%d/%m/%Y")
        result1 = analyzer1.analyze()
        self.assertEqual(result1["columns"]["custom_date"]["inferred_type"], "datetime")

        analyzer2 = DataAnalyzer(df, date_format="%Y-%m-%d")
        result2 = analyzer2.analyze()
        self.assertEqual(result2["columns"]["custom_date"]["inferred_type"], "datetime")

    def test_numeric_column_detection(self):
        """测试数值列检测"""
        data = {
            "int_col": [1, 2, 3, 4, 5],
            "float_col": [1.1, 2.2, 3.3, 4.4, 5.5],
            "int_with_nan": [1, np.nan, 3, np.nan, 5]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["int_col"]["inferred_type"], "numeric")
        self.assertEqual(result["columns"]["float_col"]["inferred_type"], "numeric")
        self.assertEqual(result["columns"]["int_with_nan"]["inferred_type"], "numeric")

    def test_numeric_stats_calculation(self):
        """测试数值统计计算"""
        data = {
            "nums": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        stats = result["columns"]["nums"]["numeric_stats"]
        self.assertEqual(stats["count"], 10)
        self.assertEqual(stats["mean"], 5.5)
        self.assertEqual(stats["min"], 1.0)
        self.assertEqual(stats["max"], 10.0)
        self.assertEqual(stats["50%"], 5.5)

    def test_missing_values_analysis(self):
        """测试缺失值分析"""
        data = {
            "no_missing": [1, 2, 3, 4, 5],
            "some_missing": [1, np.nan, 3, np.nan, 5],
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        col1 = result["columns"]["no_missing"]
        self.assertEqual(col1["missing_count"], 0)
        self.assertEqual(col1["missing_ratio"], 0.0)

        col2 = result["columns"]["some_missing"]
        self.assertEqual(col2["missing_count"], 2)
        self.assertEqual(col2["missing_ratio"], 0.4)

    def test_categorical_stats(self):
        """测试分类统计"""
        data = {
            "category": ["A", "B", "A", "C", "A", "B", "A", "D", "A", "B"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        col = result["columns"]["category"]
        self.assertEqual(col["inferred_type"], "categorical")
        
        cat_stats = col["categorical_stats"]
        self.assertEqual(cat_stats["mode_count"], 5)
        self.assertEqual(cat_stats["mode_ratio"], 0.5)

    def test_boolean_column_as_categorical(self):
        """测试布尔列被检测为分类"""
        data = {
            "bool_col": [True, False, True, False, True]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["bool_col"]["inferred_type"], "categorical")

    def test_summary_statistics(self):
        """测试数据集概览统计"""
        data = {
            "col1": [1, 2, 3, np.nan, 5],
            "col2": ["a", "b", np.nan, "d", "e"],
            "col3": [1.1, np.nan, 3.3, np.nan, 5.5]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        summary = result["summary"]
        self.assertEqual(summary["total_rows"], 5)
        self.assertEqual(summary["total_columns"], 3)
        self.assertEqual(summary["total_cells"], 15)
        self.assertEqual(summary["total_missing_cells"], 4)
        self.assertEqual(summary["missing_ratio"], 4/15)


class TestDataAnalyzerEdgeCases(unittest.TestCase):
    """DataAnalyzer 边界情况测试"""

    def test_empty_dataframe(self):
        """测试空DataFrame"""
        df = pd.DataFrame()
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["summary"]["total_rows"], 0)
        self.assertEqual(result["summary"]["total_columns"], 0)

    def test_single_row(self):
        """测试单行数据"""
        data = {"col1": [1], "col2": ["a"]}
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["summary"]["total_rows"], 1)
        self.assertEqual(result["columns"]["col2"]["inferred_type"], "text")

    def test_single_column(self):
        """测试单列数据"""
        data = {"col1": [1, 2, 3, 4, 5]}
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["summary"]["total_columns"], 1)
        self.assertEqual(result["columns"]["col1"]["inferred_type"], "numeric")

    def test_all_same_values(self):
        """测试所有值都相同"""
        data = {
            "same_values": [5] * 100,
            "same_cats": ["same"] * 100
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["same_values"]["inferred_type"], "numeric")
        self.assertEqual(result["columns"]["same_cats"]["inferred_type"], "categorical")

    def test_mixed_empty_and_non_empty_columns(self):
        """测试混合空列和非空列"""
        data = {
            "col1": [1, 2, 3, 4, 5],
            "col2": [np.nan, np.nan, np.nan, np.nan, np.nan],
            "col3": ["a", "b", "c", "d", "e"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertTrue(result["columns"]["col2"].get("is_empty", False))
        self.assertFalse(result["columns"]["col1"].get("is_empty", False))
        self.assertFalse(result["columns"]["col3"].get("is_empty", False))

    def test_text_stats_all_same_length(self):
        """测试所有文本长度相同"""
        data = {
            "col": ["aaa", "bbb", "ccc", "ddd", "eee"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        text_stats = result["columns"]["col"]["text_stats"]
        self.assertEqual(text_stats["min_length"], 3)
        self.assertEqual(text_stats["max_length"], 3)
        self.assertEqual(text_stats["mean_length"], 3.0)
        self.assertEqual(text_stats["median_length"], 3.0)


class TestDataAnalyzerMixedDates(unittest.TestCase):
    """混合日期格式测试"""

    def test_mixed_date_formats_detection(self):
        """测试混合日期格式检测"""
        data = {
            "mixed_dates": [
                "2023-01-15",
                "2023/01/16",
                "2023年01月17日",
                "17-01-2023",
                "18/01/2023",
                "2023-01-19 10:30:00",
                "2023.01.20",
                "2023/01/21 14:45:30",
                "01-22-2023",
                "2023-01-23"
            ]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["mixed_dates"]["inferred_type"], "datetime")

    def test_mixed_date_formats_parsing(self):
        """测试混合日期格式解析统计"""
        data = {
            "mixed_dates": [
                "2023-01-15",
                "2023/01/16",
                "2023年01月17日",
                "17-01-2023",
                "18/01/2023",
                "2023-01-19 10:30:00",
                "2023.01.20",
                "2023/01/21 14:45:30",
                "01-22-2023",
                "2023-01-23"
            ]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        datetime_stats = result["columns"]["mixed_dates"]["datetime_stats"]
        self.assertEqual(datetime_stats["count"], 10)


class TestDataAnalyzerEmptyColumn(unittest.TestCase):
    """空列处理测试"""

    def test_empty_column_is_marked(self):
        """测试空列被正确标记"""
        data = {
            "normal": [1, 2, 3],
            "empty": [np.nan, np.nan, np.nan]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertTrue(result["columns"]["empty"].get("is_empty", False))
        self.assertEqual(result["columns"]["empty"]["inferred_type"], "unknown")

    def test_empty_column_skips_stats(self):
        """测试空列跳过统计计算"""
        data = {
            "empty": [np.nan, np.nan, np.nan]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        empty_col = result["columns"]["empty"]
        self.assertNotIn("missing_ratio", empty_col)
        self.assertNotIn("unique_count", empty_col)
        self.assertNotIn("numeric_stats", empty_col)
        self.assertNotIn("text_stats", empty_col)


class TestDataAnalyzerTextLength(unittest.TestCase):
    """文本长度统计测试"""

    def test_text_length_stats(self):
        """测试文本长度统计"""
        data = {
            "text_col": ["a", "bb", "ccc", "dddd", "eeeee", "ffffff"]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        text_stats = result["columns"]["text_col"]["text_stats"]
        self.assertEqual(text_stats["count"], 6)
        self.assertEqual(text_stats["min_length"], 1)
        self.assertEqual(text_stats["max_length"], 6)
        self.assertAlmostEqual(text_stats["mean_length"], 3.5, places=1)
        self.assertAlmostEqual(text_stats["median_length"], 3.5, places=1)

    def test_text_with_varied_lengths(self):
        """测试不同长度的文本"""
        data = {
            "text_col": [
                "short",
                "a bit longer text",
                "",
                "x",
                "this is a much longer text example for testing"
            ]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        text_stats = result["columns"]["text_col"]["text_stats"]
        self.assertEqual(text_stats["count"], 5)
        self.assertEqual(text_stats["min_length"], 0)
        self.assertEqual(text_stats["max_length"], 46)


if __name__ == "__main__":
    unittest.main()
