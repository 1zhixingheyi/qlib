#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Qlib依赖安装脚本
解决Windows编码问题的安装工具
"""

import os
import sys
import subprocess
import platform

def run_command(command):
    """安全地执行命令，处理编码问题"""
    try:
        if platform.system() == 'Windows':
            # Windows系统使用UTF-8编码
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='ignore'
            )
        else:
            # Linux/Mac系统
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True
            )

        if result.returncode == 0:
            print(f"✅ 命令执行成功: {command}")
            if result.stdout:
                print(result.stdout)
        else:
            print(f"❌ 命令执行失败: {command}")
            if result.stderr:
                print(f"错误信息: {result.stderr}")

        return result.returncode == 0

    except Exception as e:
        print(f"❌ 执行命令时出现异常: {e}")
        return False

def check_python_version():
    """检查Python版本"""
    print(f"Python版本: {sys.version}")
    if sys.version_info < (3, 7):
        print("❌ 警告: 建议使用Python 3.7+版本")
        return False
    print("✅ Python版本符合要求")
    return True

def install_requirements():
    """安装依赖包"""
    print("\n🚀 开始安装Qlib依赖...")
    print("=" * 50)

    # 设置环境变量
    os.environ['PYTHONIOENCODING'] = 'utf-8'

    # 升级pip
    print("\n1. 升级pip...")
    run_command("python -m pip install --upgrade pip")

    # 安装核心依赖
    print("\n2. 安装核心依赖...")
    core_packages = [
        "numpy>=1.17.0",
        "pandas>=1.0.0",
        "scipy>=1.5.0",
        "scikit-learn>=0.23.0",
        "lightgbm>=3.0.0",
        "cvxpy>=1.1.0",
        "matplotlib>=3.0.0",
        "plotly>=5.0.0",
        "mlflow>=1.0.0",
        "fire>=0.4.0",
        "ruamel.yaml>=0.16.0",
        "tqdm>=4.50.0",
        "loguru>=0.5.0",
        "requests>=2.25.0",
        "joblib>=1.0.0"
    ]

    for package in core_packages:
        print(f"安装 {package}...")
        run_command(f"pip install \"{package}\"")

    # 安装PyTorch（CPU版本）
    print("\n3. 安装PyTorch（CPU版本）...")
    pytorch_cmd = "pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu"
    run_command(pytorch_cmd)

    # 安装其他常用包
    print("\n4. 安装其他常用包...")
    other_packages = [
        "xgboost>=1.2.0",
        "catboost>=0.24.0",
        "baostock>=0.8.0",
        "yahooquery>=2.2.0",
        "datacompy>=0.7.0"
    ]

    for package in other_packages:
        print(f"安装 {package}...")
        run_command(f"pip install \"{package}\"")

    print("\n✅ 依赖安装完成！")

def install_from_file():
    """从requirements文件安装"""
    requirements_files = [
        "requirements.txt",
        "requirements-core.txt"
    ]

    for req_file in requirements_files:
        if os.path.exists(req_file):
            print(f"\n从 {req_file} 安装依赖...")
            if run_command(f"pip install -r \"{req_file}\""):
                print(f"✅ {req_file} 安装成功")
            else:
                print(f"❌ {req_file} 安装失败")
        else:
            print(f"⚠️ 文件不存在: {req_file}")

def verify_installation():
    """验证安装"""
    print("\n🔍 验证关键依赖安装...")

    key_packages = [
        "numpy", "pandas", "scipy", "sklearn",
        "lightgbm", "matplotlib", "plotly", "mlflow"
    ]

    success_count = 0
    for package in key_packages:
        try:
            if package == "sklearn":
                import sklearn
            else:
                __import__(package)
            print(f"✅ {package}")
            success_count += 1
        except ImportError:
            print(f"❌ {package}")

    print(f"\n验证结果: {success_count}/{len(key_packages)} 个包安装成功")

    if success_count == len(key_packages):
        print("🎉 所有关键依赖安装成功！")
    else:
        print("⚠️ 部分依赖安装失败，请检查错误信息")

def check_virtual_env():
    """检查是否在虚拟环境中"""
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        return True, sys.prefix
    return False, None

def main():
    """主函数"""
    print("Qlib依赖安装工具")
    print("解决Windows编码问题的安装脚本")
    print("=" * 50)

    # 检查Python版本
    if not check_python_version():
        return

    # 检查虚拟环境
    in_venv, venv_path = check_virtual_env()

    print(f"当前系统: {platform.system()} {platform.release()}")
    print(f"Python路径: {sys.executable}")
    print(f"工作目录: {os.getcwd()}")

    if in_venv:
        print(f"✅ 当前在虚拟环境中: {venv_path}")
    else:
        print("❌ 当前不在虚拟环境中")
        print("⚠️  建议使用虚拟环境以避免依赖冲突")

        create_venv = input("\n是否创建新的虚拟环境? (y/n): ").strip().lower()
        if create_venv in ['y', 'yes']:
            venv_name = input("请输入虚拟环境名称 (默认: qlib_env): ").strip()
            if not venv_name:
                venv_name = "qlib_env"

            print(f"\n正在创建虚拟环境: {venv_name}")
            if run_command(f"python -m venv {venv_name}"):
                print(f"✅ 虚拟环境 {venv_name} 创建成功")
                print(f"\n请使用以下命令激活虚拟环境:")
                if platform.system() == "Windows":
                    print(f"   {venv_name}\\Scripts\\activate")
                else:
                    print(f"   source {venv_name}/bin/activate")
                print("\n然后在虚拟环境中重新运行此脚本")
                return
            else:
                print(f"❌ 虚拟环境创建失败，继续使用当前环境")

    while True:
        print("\n请选择安装方式:")
        print("1. 自动安装（推荐）")
        print("2. 从requirements文件安装")
        print("3. 验证当前安装")
        print("4. 退出")

        choice = input("\n请输入选择 (1-4): ").strip()

        if choice == "1":
            install_requirements()
        elif choice == "2":
            install_from_file()
        elif choice == "3":
            verify_installation()
        elif choice == "4":
            print("👋 退出安装程序")
            break
        else:
            print("❌ 无效选择，请重新输入")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 用户取消安装")
    except Exception as e:
        print(f"\n❌ 安装过程中出现错误: {e}")
        print("请检查网络连接和Python环境配置")