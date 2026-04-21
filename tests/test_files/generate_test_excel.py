import pandas as pd
from datetime import datetime, timedelta
import numpy as np

def generate_excel_files():
    """生成测试用的Excel文件"""
    
    data1 = {
        'employee_id': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        'name': ['张三', '李四', '王五', '赵六', '孙七', '周八', '吴九', '郑十', '钱十一', '孙十二'],
        'age': [28, 32, 25, 35, 29, 27, 31, 26, 33, 30],
        'salary': [15000.50, 18000.75, 12000.00, 25000.25, 16000.00, 14000.00, 19000.50, 13000.00, 21000.00, 17000.00],
        'join_date': pd.to_datetime(['2020-01-15', '2019-05-20', '2021-08-10', '2018-03-01', '2020-11-22', 
                                      '2021-02-14', '2019-07-30', '2021-06-18', '2019-12-05', '2020-09-10']),
        'department': ['技术部', '市场部', '技术部', '财务部', '技术部', '市场部', '财务部', '技术部', '市场部', '技术部'],
        'active': [True, True, False, True, True, False, True, True, True, False]
    }
    df1 = pd.DataFrame(data1)
    
    data2 = {
        'product_id': ['P001', 'P002', 'P003', 'P004', 'P005'],
        'product_name': ['笔记本电脑', '无线鼠标', '机械键盘', '显示器', '耳机'],
        'price': [8999.00, 199.00, 499.00, 2999.00, 799.00],
        'stock': [50, 200, 150, 30, 100],
        'category': ['电子设备', '配件', '配件', '电子设备', '配件']
    }
    df2 = pd.DataFrame(data2)
    
    data3 = {
        'order_id': [101, 102, 103, 104, 105, 106],
        'customer_name': ['客户A', '客户B', '客户C', np.nan, '客户E', '客户F'],
        'order_date': pd.to_datetime(['2023-01-15', '2023-01-16', np.nan, '2023-01-18', '2023-01-19', '2023-01-20']),
        'amount': [1500.50, np.nan, 2300.00, 1800.75, np.nan, 3200.00],
        'status': ['已完成', '处理中', '已完成', '已取消', '处理中', '已完成']
    }
    df3 = pd.DataFrame(data3)
    
    output_path = 'tests/test_files/multi_sheet_excel.xlsx'
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df1.to_excel(writer, sheet_name='员工信息', index=False)
        df2.to_excel(writer, sheet_name='产品信息', index=False)
        df3.to_excel(writer, sheet_name='订单信息', index=False)
    
    print(f"Excel文件已生成: {output_path}")
    print("\n工作表列表:")
    print("- 员工信息 (包含完整数据)")
    print("- 产品信息 (包含产品数据)")
    print("- 订单信息 (包含缺失值)")

if __name__ == "__main__":
    generate_excel_files()
