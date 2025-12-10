#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare打板专题数据收集器
专门负责收集打板相关的特色数据，包括龙虎榜、涨跌停、题材概念等
"""

import os
import time
import logging
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta

# 设置日志
logging.basicConfig(level=logging.INFO)

try:
    import tushare as ts
    import pandas as pd
except ImportError as e:
    raise ImportError(f"请安装tushare和pandas库: pip install tushare pandas - 错误: {e}")

# 添加项目路径
import sys
from pathlib import Path
CUR_DIR = Path(__file__).resolve().parent
sys.path.append(str(CUR_DIR.parent.parent))

from data_collector.base import BaseCollector as TushareBaseCollector


class TushareBoardCollector(TushareBaseCollector):
    """Tushare打板专题数据收集器"""

    def __init__(self, save_dir: str = "default", token: Optional[str] = None):
        """
        初始化打板数据收集器

        Args:
            save_dir: 数据保存目录
            token: Tushare API token
        """
        # 初始化logger和pro_client
        self.logger = logging.getLogger(__name__)

        # 初始化Tushare客户端
        self.token = token or os.getenv('TUSHARE_TOKEN')
        if self.token:
            self.pro_client = ts.pro_api(self.token)
        else:
            self.pro_client = None
            self.logger.warning("未配置Tushare token，部分功能将不可用")

        # 初始化积分层级
        self.points_level = int(os.getenv('TUSHARE_POINTS_LEVEL', '2000'))

        # 调用父类初始化
        try:
            super().__init__(save_dir, token)
        except Exception as e:
            self.logger.warning(f"父类初始化失败，使用简化模式: {e}")
            # 简化模式初始化
            self.save_dir = save_dir

        # 打板专题特定的API权限配置
        self.board_api_permissions = {
            2000: {
                'allowed': ['top_list'],  # 龙虎榜数据
                'restricted': [
                    'limit_list_d', 'limit_step', 'limit_cpt_list',
                    'kpl_concept', 'kpl_concept_cons', 'limit_list_ths'
                ],
                'description': '基础权限：仅龙虎榜数据'
            },
            5000: {
                'allowed': [
                    'top_list', 'limit_list_d', 'limit_step',
                    'kpl_concept', 'kpl_concept_cons', 'limit_list_ths'
                ],
                'restricted': ['limit_cpt_list'],
                'description': '标准权限：龙虎榜、涨跌停、题材数据'
            },
            8000: {
                'allowed': [
                    'top_list', 'limit_list_d', 'limit_step',
                    'limit_cpt_list', 'kpl_concept', 'kpl_concept_cons',
                    'limit_list_ths'
                ],
                'restricted': [],
                'description': '高级权限：全功能打板数据'
            }
        }

        self.logger.info(f"打板数据收集器初始化完成，当前积分层级: {self.points_level}")

    def check_board_permissions(self) -> Dict[str, Any]:
        """
        检查打板专题API权限

        Returns:
            Dict: 权限信息
        """
        current_permissions = self.board_api_permissions.get(self.points_level, {})
        allowed_apis = current_permissions.get('allowed', [])
        restricted_apis = current_permissions.get('restricted', [])

        return {
            'points_level': self.points_level,
            'allowed_apis': allowed_apis,
            'restricted_apis': restricted_apis,
            'description': current_permissions.get('description', '未知权限'),
            'total_available': len(allowed_apis),
            'total_restricted': len(restricted_apis)
        }

    def get_board_tier_info(self) -> Dict[str, Any]:
        """
        获取打板专题积分层级信息

        Returns:
            Dict: 层级信息
        """
        current_level = self.points_level
        current_tier = self.board_api_permissions.get(current_level, {})

        # 找到下一层级
        all_levels = sorted(self.board_api_permissions.keys())
        current_index = all_levels.index(current_level) if current_level in all_levels else -1
        next_level = all_levels[current_index + 1] if current_index + 1 < len(all_levels) else None

        return {
            'current_level': current_level,
            'current_tier': current_tier,
            'next_level': next_level,
            'next_tier': self.board_api_permissions.get(next_level, {}) if next_level else None,
            'is_highest_tier': current_level == max(all_levels),
            'upgrade_benefits': self._get_tier_upgrade_benefits(current_level, next_level)
        }

    def _get_tier_upgrade_benefits(self, current: int, next_level: Optional[int]) -> List[str]:
        """获取层级升级的好处"""
        if not next_level:
            return []

        current_allowed = set(self.board_api_permissions.get(current, {}).get('allowed', []))
        next_allowed = set(self.board_api_permissions.get(next_level, {}).get('allowed', []))

        new_apis = next_allowed - current_allowed
        benefits = []

        if 'limit_list_d' in new_apis:
            benefits.append("涨跌停和炸板数据 - 分析市场情绪和个股强度")
        if 'limit_step' in new_apis:
            benefits.append("连板天梯数据 - 识别强势股和市场热度")
        if 'limit_cpt_list' in new_apis:
            benefits.append("最强板块统计 - 洞察热点板块轮动")
        if 'kpl_concept' in new_apis:
            benefits.append("开盘啦题材数据 - 获取专业题材概念")
        if 'kpl_concept_cons' in new_apis:
            benefits.append("题材成分股 - 精准定位热点概念标的")

        return benefits

    def get_dragon_tiger_list(self, trade_date: str, ts_code: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        获取龙虎榜每日交易明细

        Args:
            trade_date: 交易日期 (YYYYMMDD)
            ts_code: 股票代码 (可选)

        Returns:
            DataFrame: 龙虎榜数据
        """
        if 'top_list' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问龙虎榜数据")
            return None

        try:
            self.logger.info(f"获取龙虎榜数据，日期: {trade_date}, 代码: {ts_code}")

            params = {'trade_date': trade_date}
            if ts_code:
                params['ts_code'] = ts_code

            df = self.pro_client.top_list(**params)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取龙虎榜数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到龙虎榜数据，日期: {trade_date}")
                return None

        except Exception as e:
            self.logger.error(f"获取龙虎榜数据失败: {e}")
            return None

    def get_limit_list_d(self, trade_date: str, limit_type: str = 'U',
                        exchange: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        获取涨跌停和炸板数据

        Args:
            trade_date: 交易日期 (YYYYMMDD)
            limit_type: 涨跌停类型 (U涨停 D跌停 Z炸板)
            exchange: 交易所 (SH上交所 SZ深交所 BJ北交所)

        Returns:
            DataFrame: 涨跌停数据
        """
        if 'limit_list_d' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问涨跌停数据，需要5000积分")
            return None

        try:
            self.logger.info(f"获取涨跌停数据，日期: {trade_date}, 类型: {limit_type}")

            params = {'trade_date': trade_date, 'limit_type': limit_type}
            if exchange:
                params['exchange'] = exchange

            df = self.pro_client.limit_list_d(**params)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取涨跌停数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到涨跌停数据，日期: {trade_date}, 类型: {limit_type}")
                return None

        except Exception as e:
            self.logger.error(f"获取涨跌停数据失败: {e}")
            return None

    def get_limit_step(self, trade_date: str, nums: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        获取涨停股票连板天梯

        Args:
            trade_date: 交易日期 (YYYYMMDD)
            nums: 连板次数，支持多个输入，例如nums='2,3'

        Returns:
            DataFrame: 连板天梯数据
        """
        if 'limit_step' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问连板天梯数据，需要5000积分")
            return None

        try:
            self.logger.info(f"获取连板天梯数据，日期: {trade_date}")

            params = {'trade_date': trade_date}
            if nums:
                params['nums'] = nums

            df = self.pro_client.limit_step(**params)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取连板天梯数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到连板天梯数据，日期: {trade_date}")
                return None

        except Exception as e:
            self.logger.error(f"获取连板天梯数据失败: {e}")
            return None

    def get_limit_cpt_list(self, trade_date: str) -> Optional[pd.DataFrame]:
        """
        获取涨停最强板块统计

        Args:
            trade_date: 交易日期 (YYYYMMDD)

        Returns:
            DataFrame: 最强板块数据
        """
        if 'limit_cpt_list' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问最强板块数据，需要8000积分")
            return None

        try:
            self.logger.info(f"获取最强板块统计，日期: {trade_date}")

            df = self.pro_client.limit_cpt_list(trade_date=trade_date)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取最强板块数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到最强板块数据，日期: {trade_date}")
                return None

        except Exception as e:
            self.logger.error(f"获取最强板块数据失败: {e}")
            return None

    def get_kpl_concept(self, trade_date: str, name: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        获取开盘啦题材数据

        Args:
            trade_date: 交易日期 (YYYYMMDD)
            name: 题材名称 (可选)

        Returns:
            DataFrame: 题材数据
        """
        if 'kpl_concept' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问开盘啦题材数据，需要5000积分")
            return None

        try:
            self.logger.info(f"获取开盘啦题材数据，日期: {trade_date}")

            params = {'trade_date': trade_date}
            if name:
                params['name'] = name

            df = self.pro_client.kpl_concept(**params)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取开盘啦题材数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到开盘啦题材数据，日期: {trade_date}")
                return None

        except Exception as e:
            self.logger.error(f"获取开盘啦题材数据失败: {e}")
            return None

    def get_kpl_concept_cons(self, trade_date: str, ts_code: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        获取开盘啦题材成分股

        Args:
            trade_date: 交易日期 (YYYYMMDD)
            ts_code: 题材代码 (可选)

        Returns:
            DataFrame: 题材成分股数据
        """
        if 'kpl_concept_cons' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问题材成分数据，需要5000积分")
            return None

        try:
            self.logger.info(f"获取开盘啦题材成分股，日期: {trade_date}")

            params = {'trade_date': trade_date}
            if ts_code:
                params['ts_code'] = ts_code

            df = self.pro_client.kpl_concept_cons(**params)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取题材成分股数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到题材成分股数据，日期: {trade_date}")
                return None

        except Exception as e:
            self.logger.error(f"获取题材成分股数据失败: {e}")
            return None

    def get_limit_list_ths(self, trade_date: str, limit_type: str = 'U') -> Optional[pd.DataFrame]:
        """
        获取同花顺涨跌停榜单

        Args:
            trade_date: 交易日期 (YYYYMMDD)
            limit_type: 涨跌停类型 (U涨停 D跌停)

        Returns:
            DataFrame: 同花顺涨跌停数据
        """
        if 'limit_list_ths' not in self.check_board_permissions()['allowed_apis']:
            self.logger.error("当前积分层级无权限访问同花顺涨跌停数据，需要5000积分")
            return None

        try:
            self.logger.info(f"获取同花顺涨跌停榜单，日期: {trade_date}, 类型: {limit_type}")

            df = self.pro_client.limit_list_ths(trade_date=trade_date, limit_type=limit_type)

            if df is not None and not df.empty:
                self.logger.info(f"成功获取同花顺涨跌停数据，共 {len(df)} 条记录")
                return df
            else:
                self.logger.warning(f"未找到同花顺涨跌停数据，日期: {trade_date}, 类型: {limit_type}")
                return None

        except Exception as e:
            self.logger.error(f"获取同花顺涨跌停数据失败: {e}")
            return None

    def get_board_data_summary(self, trade_date: str) -> Dict[str, Any]:
        """
        获取指定日期的打板数据概览

        Args:
            trade_date: 交易日期 (YYYYMMDD)

        Returns:
            Dict: 数据概览
        """
        summary = {
            'trade_date': trade_date,
            'data_status': {},
            'available_apis': self.check_board_permissions()['allowed_apis'],
            'points_level': self.points_level
        }

        permissions = self.check_board_permissions()

        # 检查各项数据可用性
        if 'top_list' in permissions['allowed_apis']:
            try:
                df = self.get_dragon_tiger_list(trade_date)
                summary['data_status']['dragon_tiger'] = {
                    'available': df is not None,
                    'count': len(df) if df is not None else 0
                }
            except:
                summary['data_status']['dragon_tiger'] = {'available': False, 'count': 0}

        if 'limit_list_d' in permissions['allowed_apis']:
            try:
                df_up = self.get_limit_list_d(trade_date, 'U')
                df_down = self.get_limit_list_d(trade_date, 'D')
                summary['data_status']['limit_up'] = {
                    'available': df_up is not None,
                    'count': len(df_up) if df_up is not None else 0
                }
                summary['data_status']['limit_down'] = {
                    'available': df_down is not None,
                    'count': len(df_down) if df_down is not None else 0
                }
            except:
                summary['data_status']['limit_up'] = {'available': False, 'count': 0}
                summary['data_status']['limit_down'] = {'available': False, 'count': 0}

        if 'limit_step' in permissions['allowed_apis']:
            try:
                df = self.get_limit_step(trade_date)
                summary['data_status']['limit_step'] = {
                    'available': df is not None,
                    'count': len(df) if df is not None else 0
                }
            except:
                summary['data_status']['limit_step'] = {'available': False, 'count': 0}

        return summary

    def get_board_status_report(self) -> Dict[str, Any]:
        """
        获取打板数据收集器状态报告

        Returns:
            Dict: 状态报告
        """
        permissions = self.check_board_permissions()
        tier_info = self.get_board_tier_info()

        return {
            'collector_type': 'TushareBoardCollector',
            'points_level': self.points_level,
            'token_configured': bool(self.token),
            'permissions': permissions,
            'tier_info': tier_info,
            'api_support': {
                'dragon_tiger_list': 'top_list' in permissions['allowed_apis'],
                'limit_list': 'limit_list_d' in permissions['allowed_apis'],
                'continuous_limit': 'limit_step' in permissions['allowed_apis'],
                'hot_concept_sectors': 'limit_cpt_list' in permissions['allowed_apis'],
                'kpl_themes': 'kpl_concept' in permissions['allowed_apis'],
                'kpl_theme_stocks': 'kpl_concept_cons' in permissions['allowed_apis'],
                'ths_limit_list': 'limit_list_ths' in permissions['allowed_apis']
            },
            'usage_recommendations': self._get_board_usage_recommendations()
        }

    def _get_board_usage_recommendations(self) -> Dict[str, Any]:
        """获取打板数据使用建议"""
        level = self.points_level

        if level >= 8000:
            return {
                'strategy': '全面打板分析',
                'recommended_apis': ['全部可用接口'],
                'use_cases': [
                    '龙虎榜资金流向分析',
                    '涨跌停个股强度判断',
                    '连板天梯热点追踪',
                    '最强板块轮动分析',
                    '开盘啦题材概念挖掘'
                ],
                'upgrade_suggestion': '已是最高权限，享受完整功能'
            }
        elif level >= 5000:
            return {
                'strategy': '主流打板策略',
                'recommended_apis': ['top_list', 'limit_list_d', 'limit_step', 'kpl_concept'],
                'use_cases': [
                    '龙虎榜异动个股跟踪',
                    '涨跌停情绪指标分析',
                    '连板股筛选和监控',
                    '题材概念热点识别'
                ],
                'upgrade_suggestion': '升级到8000积分解锁最强板块统计功能'
            }
        else:
            return {
                'strategy': '基础龙虎榜分析',
                'recommended_apis': ['top_list'],
                'use_cases': [
                    '龙虎榜上榜个股分析',
                    '机构席位追踪',
                    '游资活跃度监控'
                ],
                'upgrade_suggestion': '升级到5000积分解锁涨跌停和题材数据'
            }

    # 实现抽象方法以符合BaseCollector接口
    def get_data(self, **kwargs):
        """获取数据的主要接口（打板专用）"""
        data_type = kwargs.get('data_type', 'dragon_tiger_list')
        trade_date = kwargs.get('trade_date')

        if data_type == 'dragon_tiger_list':
            return self.get_dragon_tiger_list(
                trade_date=trade_date,
                ts_code=kwargs.get('ts_code')
            )
        elif data_type == 'limit_list':
            return self.get_limit_list_d(
                trade_date=trade_date,
                limit_type=kwargs.get('limit_type', 'U'),
                exchange=kwargs.get('exchange')
            )
        elif data_type == 'limit_step':
            return self.get_limit_step(
                trade_date=trade_date,
                nums=kwargs.get('nums')
            )
        elif data_type == 'hot_sectors':
            return self.get_limit_cpt_list(trade_date=trade_date)
        elif data_type == 'kpl_concept':
            return self.get_kpl_concept(
                trade_date=trade_date,
                name=kwargs.get('name')
            )
        elif data_type == 'kpl_concept_cons':
            return self.get_kpl_concept_cons(
                trade_date=trade_date,
                ts_code=kwargs.get('ts_code')
            )
        elif data_type == 'ths_limit_list':
            return self.get_limit_list_ths(
                trade_date=trade_date,
                limit_type=kwargs.get('limit_type', 'U')
            )
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")

    def get_instrument_list(self):
        """获取打板相关的股票代码列表"""
        # 返回A股主要股票代码，用于打板分析
        try:
            # 使用基础的Tushare接口获取股票列表
            df = self.pro_client.stock_basic(exchange='', list_status='L')
            if df is not None and not df.empty:
                return df['ts_code'].tolist()
            return []
        except Exception as e:
            self.logger.error(f"获取股票列表失败: {e}")
            return []

    def normalize_symbol(self, symbol):
        """标准化股票代码格式"""
        if not symbol:
            return symbol

        # 确保代码格式为 ts_code 格式 (如: 000001.SZ)
        if '.' in symbol:
            return symbol.upper()

        # 如果只有数字，根据规则添加交易所后缀
        if symbol.isdigit():
            if symbol.startswith('6'):
                return f"{symbol}.SH"
            elif symbol.startswith('0') or symbol.startswith('3'):
                return f"{symbol}.SZ"

        return symbol.upper()