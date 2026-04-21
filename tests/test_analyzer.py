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

        # col1: 3个非空值，3个唯一值，比例应该是 3/3 = 1.0
        self.assertEqual(col1["non_na_count"], 3)
        self.assertEqual(col1["unique_count"], 3)
        self.assertEqual(col1["unique_ratio"], 1.0)

        # col2: 3个非空值，2个唯一值，比例应该是 2/3 ≈ 0.6667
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

        # high_unique: 100个唯一值，100个非空，比例100% -> 应该是 text
        high_unique_col = result["columns"]["high_unique"]
        self.assertEqual(high_unique_col["inferred_type"], "text")

        # low_unique: 2个唯一值，100个非空，比例2% -> 应该是 categorical
        low_unique_col = result["columns"]["low_unique"]
        self.assertEqual(low_unique_col["inferred_type"], "categorical")

    def test_text_column_threshold_50_percent(self):
        """测试唯一值比例刚好在50%阈值的情况"""
        # 49个唯一值，100行 -> 49% < 50% -> categorical
        data1 = {
            "col": [f"val_{i % 49}" for i in range(100)]
        }
        df1 = pd.DataFrame(data1)
        analyzer1 = DataAnalyzer(df1)
        result1 = analyzer1.analyze()
        # 49个唯一值，100个非空，比例49%，且数量<=50 -> categorical
        self.assertEqual(result1["columns"]["col"]["inferred_type"], "categorical")

        # 51个唯一值，100行 -> 51% > 50% -> text
        data2 = {
            "col": [f"val_{i % 51}" for i in range(100)]
        }
        df2 = pd.DataFrame(data2)
        analyzer2 = DataAnalyzer(df2)
        result2 = analyzer2.analyze()
        # 51个唯一值，100个非空，比例51% > 50% -> text
        self.assertEqual(result2["columns"]["col"]["inferred_type"], "text")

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

    def test_datetime_column_detection(self):
        """测试日期时间列检测"""
        data = {
            "date_ymd": ["2023-01-15", "2023-01-16", "2023-01-17"],
            "date_dmy": ["15-01-2023", "16-01-2023", "17-01-2023"],
            "date_slash": ["2023/01/15", "2023/01/16", "2023/01/17"],
            "datetime": ["2023-01-15 10:30:00", "2023-01-16 14:45:30", "2023-01-17 09:15:00"],
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["date_ymd"]["inferred_type"], "datetime")
        self.assertEqual(result["columns"]["date_dmy"]["inferred_type"], "datetime")
        self.assertEqual(result["columns"]["date_slash"]["inferred_type"], "datetime")
        self.assertEqual(result["columns"]["datetime"]["inferred_type"], "datetime")

    def test_datetime_with_custom_format(self):
        """测试使用自定义日期格式"""
        data = {
            "custom_date": ["15/01/2023", "16/01/2023", "17/01/2023"]
        }
        df = pd.DataFrame(data)
        
        # 使用正确的格式
        analyzer1 = DataAnalyzer(df, date_format="%d/%m/%Y")
        result1 = analyzer1.analyze()
        self.assertEqual(result1["columns"]["custom_date"]["inferred_type"], "datetime")

        # 使用错误的格式
        analyzer2 = DataAnalyzer(df, date_format="%Y-%m-%d")
        result2 = analyzer2.analyze()
        # 自定义格式不匹配，可能会被推断为其他类型
        self.assertNotEqual(result2["columns"]["custom_date"]["inferred_type"], "datetime")

    def test_boolean_column_as_categorical(self):
        """测试布尔列被检测为分类"""
        data = {
            "bool_col": [True, False, True, False, True]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        self.assertEqual(result["columns"]["bool_col"]["inferred_type"], "categorical")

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
        self.assertEqual(stats["25%"], 3.25)
        self.assertEqual(stats["75%"], 7.75)

    def test_outlier_detection(self):
        """测试异常值检测"""
        data = {
            "normal": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "with_outlier": [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]
        }
        df = pd.DataFrame(data)
        analyzer = DataAnalyzer(df)
        result = analyzer.analyze()

        # 正常数据应该没有异常值
        normal_outliers = result["columns"]["normal"]["outliers"]
        self.assertEqual(normal_outliers["count"], 0)

        # 包含异常值的数据应该检测到异常值
        outlier_col = result["columns"]["with_outlier"]["outliers"]
        self.assertEqual(outlier_col["count"], 1)
        self.assertIn(100.0, outlier_col["values"])

    def test_missing_values_analysis(self):
        """测试缺失值分析"""
        data = {
            "no_missing": [1, 2, 3, 4, 5],
            "some_missing": [1, np.nan, 3, np.nan, 5],
            "all_missing": [np.nan, np.nan, np.nan, np.nan, np.nan]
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

        col3 = result["columns"]["all_missing"]
        self.assertEqual(col3["missing_count"], 5)
        self.assertEqual(col3["missing_ratio"], 1.0)
        self.assertEqual(col3["inferred_type"], "unknown")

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
        self.assertEqual(col["unique_count"], 4)
        
        cat_stats = col["categorical_stats"]
        # 众数是 A，出现了5次
        self.assertEqual(cat_stats["mode_count"], 5)
        self.assertEqual(cat_stats["mode_ratio"], 0.5)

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
        # 总缺失单元格数: col1有1个, col2有1个, col3有2个 = 4个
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
        # 唯一值比例: 1/1 = 100% > 50%，所以是text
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

        # 数值列：1个唯一值，比例1% -> 但类型是numeric
        self.assertEqual(result["columns"]["same_values"]["inferred_type"], "numeric")
        # 分类列：1个唯一值，比例1% -> categorical
        self.assertEqual(result["columns"]["same_cats"]["inferred_type"], "categorical")


if __name__ == "__main__":
    unittest.main()
