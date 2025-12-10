#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT系统诊断工具
全面检查QMT客户端状态、进程、配置和数据文件
"""

import os
import sys
import psutil
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def check_qmt_processes():
    """检查QMT相关进程"""
    print("="*60)
    print("步骤 1: 检查QMT进程状态")
    print("="*60)

    qmt_process_names = [
        'QMT.exe',
        'xtquant.exe',
        'xttrader.exe',
        'QMT投研版',
        'QMT极简版'
    ]

    found_processes = []
    for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        try:
            proc_info = proc.info
            proc_name = proc_info.get('name', '').lower()

            for qmt_name in qmt_process_names:
                if qmt_name.lower() in proc_name:
                    found_processes.append({
                        'pid': proc_info['pid'],
                        'name': proc_info['name'],
                        'exe': proc_info.get('exe', ''),
                        'cmdline': proc_info.get('cmdline', [])
                    })
                    print(f"✅ 发现QMT进程: {proc_info['name']} (PID: {proc_info['pid']})")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not found_processes:
        print("❌ 未发现QMT相关进程")
        print("\n💡 请启动QMT客户端:")
        print("1. 打开QMT投研版或QMT极简版")
        print("2. 完成账号登录")
        print("3. 确保主界面正常运行")
        return False
    else:
        print(f"\n✅ 发现 {len(found_processes)} 个QMT相关进程")
        return True

def check_qmt_installation_paths():
    """检查QMT安装路径"""
    print("\n"+"="*60)
    print("步骤 2: 检查QMT安装路径")
    print("="*60)

    possible_paths = [
        "D:\\国金QMT交易端模拟",
        "D:\\国金QMT交易端",
        "C:\\国金QMT交易端",
        "C:\\国金QMT交易端模拟",
        "D:\\Program Files\\国金QMT交易端",
        "C:\\Program Files\\国金QMT交易端"
    ]

    found_paths = []
    for path in possible_paths:
        if os.path.exists(path):
            found_paths.append(path)
            print(f"✅ 找到QMT安装路径: {path}")

            # 检查关键文件
            key_files = ['QMT.exe', 'xtquant.dll']
            for file in key_files:
                file_path = os.path.join(path, file)
                if os.path.exists(file_path):
                    print(f"   ✓ {file}")
                else:
                    print(f"   ❌ {file} (缺失)")

    if not found_paths:
        print("❌ 未找到QMT安装路径")
        print("\n💡 请确认QMT安装位置")
        return False

    return found_paths

def check_qmt_userdata():
    """检查QMT用户数据目录"""
    print("\n"+"="*60)
    print("步骤 3: 检查QMT用户数据")
    print("="*60)

    userdata_paths = [
        "D:\\国金QMT交易端模拟\\userdata_mini",
        "D:\\国金QMT交易端模拟\\userdata",
        "D:\\国金QMT交易端\\userdata_mini",
        "D:\\国金QMT交易端\\userdata"
    ]

    found_userdata = []
    for path in userdata_paths:
        if os.path.exists(path):
            found_userdata.append(path)
            print(f"✅ 找到用户数据目录: {path}")

            # 检查子目录
            subdirs = ['connect_cfg', 'history']
            for subdir in subdirs:
                subdir_path = os.path.join(path, subdir)
                if os.path.exists(subdir_path):
                    print(f"   ✓ {subdir}/")
                else:
                    print(f"   ❌ {subdir}/ (缺失)")

    if not found_userdata:
        print("❌ 未找到QMT用户数据目录")
        return False

    return found_userdata

def check_qmt_config():
    """检查QMT配置"""
    print("\n"+"="*60)
    print("步骤 4: 检查QMT配置")
    print("="*60)

    try:
        from dotenv import load_dotenv
        env_path = project_root / '.env'

        if env_path.exists():
            load_dotenv(env_path)
            print(f"✅ 加载环境配置: {env_path}")

            config_items = [
                ('QMT_INSTALL_PATH', 'QMT安装路径'),
                ('QMT_USERDATA_DIR', 'QMT用户数据目录'),
                ('QMT_SESSION_ID', 'QMT会话ID')
            ]

            for key, desc in config_items:
                value = os.getenv(key, '')
                if value:
                    exists = os.path.exists(value) if 'PATH' in key else True
                    status = "✅" if exists else "❌"
                    print(f"  {status} {desc}: {value}")
                    if not exists and 'PATH' in key:
                        print(f"     警告: 路径不存在")
                else:
                    print(f"  ❌ {desc}: 未设置")
        else:
            print("❌ 未找到.env配置文件")

    except ImportError:
        print("❌ 未安装python-dotenv，无法检查配置")
    except Exception as e:
        print(f"❌ 配置检查失败: {e}")

def test_xtquant_import():
    """测试xtquant模块"""
    print("\n"+"="*60)
    print("步骤 5: 测试xtquant模块")
    print("="*60)

    try:
        from xtquant import xtdata
        print("✅ xtquant模块导入成功")

        # 检查版本
        try:
            import xtquant
            if hasattr(xtquant, '__version__'):
                print(f"✅ xtquant版本: {xtquant.__version__}")
        except:
            pass

        # 测试连接（不依赖客户端）
        print("\n测试xtquant API响应性...")
        try:
            # 这可能会失败，但可以测试模块是否正常工作
            result = xtdata.connect()
            print(f"✅ xtquant API调用成功: {result}")
            return True
        except Exception as e:
            print(f"❌ xtquant API调用失败: {e}")
            print("   这通常表示QMT客户端未启动")
            return False

    except ImportError as e:
        print(f"❌ xtquant模块导入失败: {e}")
        print("\n💡 解决方案:")
        print("1. 安装xtquant: pip install xtquant")
        print("2. 确保QMT客户端已安装Python扩展")
        return False

def generate_diagnostic_report():
    """生成诊断报告"""
    print("\n"+"="*60)
    print("诊断总结")
    print("="*60)

    report = {
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'qmt_running': False,
        'xtquant_working': False,
        'issues': [],
        'recommendations': []
    }

    # 综合分析
    processes_running = check_qmt_processes()
    install_paths = check_qmt_installation_paths()
    userdata_paths = check_qmt_userdata()
    check_qmt_config()
    xtquant_ok = test_xtquant_import()

    report['qmt_running'] = processes_running
    report['xtquant_working'] = xtquant_ok

    # 问题分析
    if not processes_running:
        report['issues'].append("QMT客户端未运行")
        report['recommendations'].append("启动QMT客户端并完成登录")

    if not install_paths:
        report['issues'].append("未找到QMT安装路径")
        report['recommendations'].append("确认QMT正确安装")

    if not userdata_paths:
        report['issues'].append("未找到QMT用户数据目录")
        report['recommendations'].append("检查QMT数据目录配置")

    if not xtquant_ok:
        report['issues'].append("xtquant模块问题")
        report['recommendations'].append("重新安装xtquant或检查Python环境")

    # 输出总结
    if report['issues']:
        print(f"\n❌ 发现 {len(report['issues'])} 个问题:")
        for i, issue in enumerate(report['issues'], 1):
            print(f"  {i}. {issue}")

        print(f"\n💡 解决建议:")
        for i, rec in enumerate(report['recommendations'], 1):
            print(f"  {i}. {rec}")
    else:
        print("\n✅ QMT系统状态正常!")

    return report

def main():
    """主函数"""
    print("QMT系统诊断工具")
    print(f"诊断时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("功能: 全面检查QMT客户端、配置和数据状态")

    report = generate_diagnostic_report()

    if report['issues']:
        print(f"\n⚠️ 诊断完成: 发现 {len(report['issues'])} 个问题需要解决")
        print("\n🔄 请按照建议解决问题后重新运行测试")
    else:
        print("\n🎉 诊断完成: QMT系统状态正常，可以进行数据下载测试")

if __name__ == "__main__":
    main()