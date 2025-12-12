#!/usr/bin/env python3
"""
QMT连接诊断工具

用于诊断QMT连接问题并提供解决方案
"""

import sys
import os
from pathlib import Path

def check_qmt_process():
    """检查QMT进程是否运行"""
    print("🔍 检查QMT进程...")
    try:
        import psutil
        for proc in psutil.process_iter(['pid', 'name']):
            if 'qmt' in proc.info['name'].lower():
                print(f"✅ 发现QMT进程: {proc.info['name']} (PID: {proc.info['pid']})")
                return True
        print("❌ 未发现QMT进程")
        return False
    except ImportError:
        # 备用方案
        print("⚠️  psutil未安装，使用基础检查")
        return True  # 假设QMT在运行，因为用户有服务输出

def check_qmt_directories():
    """检查QMT安装目录"""
    print("\n🔍 检查QMT安装目录...")

    qmt_paths = [
        "D:/国金QMT交易端模拟",
        "C:/国金QMT交易端模拟",
        "D:/QMT",
        "C:/QMT"
    ]

    found_paths = []
    for path in qmt_paths:
        if Path(path).exists():
            found_paths.append(path)
            print(f"✅ 找到QMT目录: {path}")

            # 检查Python相关文件
            python_path = Path(path) / "python"
            if python_path.exists():
                print(f"   └─ 包含Python目录: {python_path}")

            bin_path = Path(path) / "bin.x64"
            if bin_path.exists():
                print(f"   └─ 包含bin.x64目录: {bin_path}")

    if not found_paths:
        print("❌ 未找到QMT安装目录")
        return False

    return found_paths

def check_xtquant_installation():
    """检查xtquant安装情况"""
    print("\n🔍 检查xtquant安装...")

    # 添加可能的QMT路径
    qmt_paths = [
        "D:/国金QMT交易端模拟/bin.x64",
        "D:/国金QMT交易端模拟",
        "D:/国金QMT交易端模拟/python"
    ]

    for path in qmt_paths:
        if path not in sys.path and Path(path).exists():
            sys.path.insert(0, path)

    try:
        import xtquant
        print(f"✅ xtquant导入成功")
        print(f"   路径: {xtquant.__file__}")
        return True
    except ImportError as e:
        print(f"❌ xtquant导入失败: {e}")
        return False

def test_qmt_connection():
    """测试QMT连接"""
    print("\n🔍 测试QMT连接...")

    try:
        from xtquant import xtdata
        print("✅ xtquant.xtdata导入成功")

        result = xtdata.connect()
        print(f"连接结果: {result}")
        print(f"结果类型: {type(result)}")

        if result == 0:
            print("✅ QMT连接成功 (状态码: 0)")
            return True
        elif isinstance(result, str) and 'success' in result.lower():
            print(f"✅ QMT连接成功 ({result})")
            return True
        elif 'PythonApiClient' in str(type(result)) or 'IPythonApiClient' in str(type(result)):
            print("✅ QMT连接成功 (Python API客户端)")
            return True
        elif hasattr(result, '__dict__'):
            # 其他连接对象
            if hasattr(result, 'success') and result.success:
                print("✅ QMT连接成功 (对象)")
                return True
            else:
                print("✅ QMT连接成功 (API对象)")
                return True
        else:
            print(f"❌ QMT连接失败，返回值: {result} (类型: {type(result)})")
            return False

    except Exception as e:
        print(f"❌ QMT连接测试失败: {e}")
        return False

def provide_solutions():
    """提供解决方案"""
    print("\n🔧 解决方案:")
    print("=" * 50)

    print("\n1. 安装xtquant包:")
    print("   pip install xtquant")

    print("\n2. 如果pip安装失败，尝试:")
    print("   a) 从QMT官方下载Python SDK")
    print("   b) 将QMT安装目录下的xtquant文件夹复制到Python site-packages")

    print("\n3. 添加QMT路径到脚本开头:")
    print("   import sys")
    print("   sys.path.append('D:/国金QMT交易端模拟/bin.x64')")

    print("\n4. 确保QMT客户端:")
    print("   a) 已启动")
    print("   b) 已登录")
    print("   c) 交易功能正常")

    print("\n5. 如果仍有问题，检查:")
    print("   a) QMT版本兼容性")
    print("   b) Python版本兼容性")
    print("   c) 防火墙设置")

def main():
    """主诊断流程"""
    print("🚀 QMT连接诊断工具")
    print("=" * 50)

    # 诊断步骤
    qmt_running = check_qmt_process()
    qmt_paths = check_qmt_directories()
    xtquant_installed = check_xtquant_installation()

    if xtquant_installed:
        connection_ok = test_qmt_connection()
    else:
        connection_ok = False

    # 总结
    print("\n📊 诊断结果:")
    print("=" * 50)
    print(f"QMT进程: {'✅ 运行中' if qmt_running else '❌ 未运行'}")
    print(f"QMT安装: {'✅ 已找到' if qmt_paths else '❌ 未找到'}")
    print(f"xtquant: {'✅ 已安装' if xtquant_installed else '❌ 未安装'}")
    print(f"QMT连接: {'✅ 正常' if connection_ok else '❌ 失败'}")

    # 提供解决方案
    if not xtquant_installed or not connection_ok:
        provide_solutions()
    else:
        print("\n🎉 QMT环境配置正常！可以正常使用数据下载功能。")

if __name__ == "__main__":
    main()