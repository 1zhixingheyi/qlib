#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试路径修复
"""

import sys
from pathlib import Path

# 测试修复后的路径
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent.parent.parent

print(f'当前目录: {current_dir}')
print(f'项目根目录: {project_root}')
print(f'项目根目录存在: {project_root.exists()}')

# 测试env文件路径
env_file = project_root / '.env.data'
print(f'环境文件路径: {env_file}')
print(f'环境文件存在: {env_file.exists()}')

if env_file.exists():
    print('✅ 路径修复成功!')

    # 测试环境变量加载
    from dotenv import load_dotenv
    load_dotenv(env_file)
    import os
    token = os.getenv('TUSHARE_TOKEN')
    print(f'✅ Token: {token[:10] if token else "None"}...')
else:
    print('❌ 路径仍然有问题')

# 测试tushare导入
try:
    import tushare as ts
    import os
    print(f'✅ Tushare导入成功')

    # 测试pro_api
    if hasattr(ts, 'pro_api'):
        print('✅ pro_api存在')

        token = os.getenv('TUSHARE_TOKEN')
        if token:
            client = ts.pro_api(token)
            print(f'✅ 客户端创建成功: {type(client)}')
        else:
            print('❌ Token不存在')
    else:
        print('❌ pro_api不存在')

except Exception as e:
    print(f'❌ Tushare导入失败: {e}')