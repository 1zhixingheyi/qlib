#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT配置设置脚本

用于配置QMT连接参数和测试连接状态。

Author: Claude Code Assistant
Date: 2024年12月
"""

import os
import sys
import yaml
import logging
from pathlib import Path

# 添加qlib路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class QMTConfigSetup:
    """QMT配置设置类"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.config_file = self.project_root / "examples" / "qmt" / "config.yaml"
        self.config = self._load_config()

    def _load_config(self):
        """加载配置文件"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            else:
                logger.error(f"配置文件不存在: {self.config_file}")
                return {}
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}

    def _save_config(self):
        """保存配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False,
                         allow_unicode=True, indent=2)
            logger.info(f"配置文件已保存: {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            return False

    def set_qmt_path(self, qmt_path: str, qmt_exe_path: str = None):
        """设置QMT路径"""
        self.config.setdefault('qmt', {})
        self.config['qmt']['qmt_path'] = qmt_path

        if qmt_exe_path:
            self.config['qmt']['qmt_exe_path'] = qmt_exe_path
        else:
            # 默认exe路径
            default_exe = os.path.join(qmt_path, "bin.x64", "XtMiniQmt.exe")
            self.config['qmt']['qmt_exe_path'] = default_exe

        logger.info(f"QMT路径已设置: {qmt_path}")
        return self._save_config()

    def set_account(self, account_id: str, password: str):
        """设置交易账户"""
        self.config.setdefault('qmt', {})
        self.config.setdefault('account', {})
        self.config['qmt']['account'] = {
            'account_id': account_id,
            'password': password
        }

        logger.info(f"交易账户已设置: {account_id}")
        return self._save_config()

    def set_session_id(self, session_id: int):
        """设置会话ID"""
        self.config.setdefault('qmt', {})
        self.config['qmt']['session_id'] = session_id

        logger.info(f"会话ID已设置: {session_id}")
        return self._save_config()

    def test_config(self):
        """测试配置"""
        logger.info("=== QMT配置测试 ===")

        qmt_config = self.config.get('qmt', {})

        # 检查QMT路径
        qmt_path = qmt_config.get('qmt_path')
        if qmt_path and os.path.exists(qmt_path):
            logger.info(f"✅ QMT路径存在: {qmt_path}")
        else:
            logger.error(f"❌ QMT路径不存在: {qmt_path}")
            return False

        # 检查QMT可执行文件
        qmt_exe = qmt_config.get('qmt_exe_path')
        if qmt_exe and os.path.exists(qmt_exe):
            logger.info(f"✅ QMT可执行文件存在: {qmt_exe}")
        else:
            logger.error(f"❌ QMT可执行文件不存在: {qmt_exe}")
            return False

        # 检查账户信息
        account = qmt_config.get('account', {})
        account_id = account.get('account_id')
        password = account.get('password')

        if account_id and password:
            logger.info(f"✅ 交易账户已配置: {account_id}")
        else:
            logger.error("❌ 交易账户信息不完整")
            return False

        # 检查会话ID
        session_id = qmt_config.get('session_id', 0)
        logger.info(f"✅ 会话ID: {session_id}")

        logger.info("=== 配置测试完成 ===")
        return True

    def show_config(self):
        """显示当前配置"""
        logger.info("=== 当前QMT配置 ===")

        qmt_config = self.config.get('qmt', {})

        logger.info(f"QMT路径: {qmt_config.get('qmt_path', '未设置')}")
        logger.info(f"QMT可执行文件: {qmt_config.get('qmt_exe_path', '未设置')}")
        logger.info(f"会话ID: {qmt_config.get('session_id', 0)}")

        account = qmt_config.get('account', {})
        logger.info(f"交易账号: {account.get('account_id', '未设置')}")
        logger.info(f"登录密码: {'已设置' if account.get('password') else '未设置'}")

        logger.info("==================")

    def setup_default_config(self):
        """设置默认配置（使用您提供的参数）"""
        default_qmt_path = "D:\\国金QMT交易端模拟"
        default_exe_path = "D:\\国金QMT交易端模拟\\bin.x64\\XtMiniQmt.exe"
        default_account_id = "40232221"
        default_password = "259800"

        logger.info("正在设置默认QMT配置...")

        success = True
        success &= self.set_qmt_path(default_qmt_path, default_exe_path)
        success &= self.set_account(default_account_id, default_password)
        success &= self.set_session_id(0)

        if success:
            logger.info("✅ 默认配置设置成功！")
            self.show_config()
            self.test_config()
        else:
            logger.error("❌ 配置设置失败")

        return success


def main():
    """主函数"""
    setup = QMTConfigSetup()

    print("QMT配置设置工具")
    print("=" * 50)
    print("1. 显示当前配置")
    print("2. 设置默认配置（推荐）")
    print("3. 测试配置")
    print("4. 自定义配置")
    print("0. 退出")
    print("=" * 50)

    while True:
        try:
            choice = input("请选择操作 (0-4): ").strip()

            if choice == '0':
                print("退出配置工具")
                break
            elif choice == '1':
                setup.show_config()
            elif choice == '2':
                setup.setup_default_config()
            elif choice == '3':
                setup.test_config()
            elif choice == '4':
                # 自定义配置
                qmt_path = input("请输入QMT安装路径: ").strip()
                qmt_exe = input("请输入QMT可执行文件路径 (可选): ").strip() or None
                account_id = input("请输入交易账号: ").strip()
                password = input("请输入登录密码: ").strip()
                session_id = int(input("请输入会话ID (默认0): ").strip() or "0")

                setup.set_qmt_path(qmt_path, qmt_exe)
                setup.set_account(account_id, password)
                setup.set_session_id(session_id)
                setup.test_config()
            else:
                print("无效选择，请重新输入")

        except KeyboardInterrupt:
            print("\n用户取消操作")
            break
        except Exception as e:
            logger.error(f"操作失败: {e}")


if __name__ == "__main__":
    main()