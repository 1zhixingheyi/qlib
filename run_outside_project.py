#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
在项目目录外运行数据收集脚本的解决方案
"""

import sys
import os
import subprocess
from pathlib import Path

def run_yahoo_collector():
    """运行Yahoo数据收集器，解决qlib导入冲突"""

    # 获取当前项目路径
    project_root = Path(__file__).parent

    # Yahoo收集器脚本路径
    collector_script = project_root / "scripts" / "data_collector" / "yahoo" / "collector.py"

    # 切换到项目根目录外的目录运行
    temp_dir = Path("E:/temp_run_dir")
    temp_dir.mkdir(exist_ok=True)

    try:
        # 在临时目录中运行脚本，但添加正确的Python路径
        env = os.environ.copy()

        # 添加项目路径到PYTHONPATH，但要排除qlib目录
        project_paths = [
            str(project_root / "scripts"),
            str(project_root / "scripts" / "data_collector"),
            str(project_root / "scripts" / "data_collector" / "base")
        ]

        if "PYTHONPATH" in env:
            env["PYTHONPATH"] = env["PYTHONPATH"] + os.pathsep + os.pathsep.join(project_paths)
        else:
            env["PYTHONPATH"] = os.pathsep.join(project_paths)

        # 在临时目录运行
        os.chdir(temp_dir)

        # 运行Yahoo收集器
        cmd = [
            "e:/AI/AI_project/qlib/qlib_env/Scripts/python.exe",
            str(collector_script)
        ]

        print(f"运行命令: {' '.join(cmd)}")
        print(f"工作目录: {temp_dir}")
        print(f"PYTHONPATH: {env.get('PYTHONPATH', 'None')}")

        result = subprocess.run(cmd, env=env, capture_output=True, text=True)

        print("=== 标准输出 ===")
        print(result.stdout)

        if result.stderr:
            print("=== 错误输出 ===")
            print(result.stderr)

        print(f"=== 返回码: {result.returncode} ===")

    except Exception as e:
        print(f"运行出错: {e}")
    finally:
        # 切换回原目录
        os.chdir(project_root)

if __name__ == "__main__":
    print("Yahoo数据收集器启动器")
    print("=" * 50)
    run_yahoo_collector()