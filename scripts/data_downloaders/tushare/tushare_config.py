#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare Pro 配置工具
基于.env.data统一配置管理，实现Tushare官方最佳实践

Author: Claude Code Assistant
Date: 2025-12-13
Version: 2.0 (基于统一配置)
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from loguru import logger
import pandas as pd

# 导入统一配置管理器
sys.path.append(str(Path(__file__).parent.parent.parent))
from data_collector.config_manager import ConfigManager


@dataclass
class TushareDownloadScope:
    """Tushare下载范围配置类，基于官方最佳实践"""

    # === 时间范围配置 (基于.env.data中的统一时间配置) ===
    start_date: str
    end_date: str
    is_full_history: bool

    # === 股票范围配置 (遵循Tushare官方股票代码标准) ===
    target_symbols: Optional[List[str]] = None  # 如: ["000001.SZ", "600000.SH"]
    market_scope: str = "all"  # all/sh/sz/cyb/kcb/bj
    exclude_st: bool = False
    exclude_suspended: bool = True
    exclude_new_days: int = 60

    # === 数据频率配置 (基于.env.data中的频率配置) ===
    frequencies: List[str] = None  # daily/weekly/monthly/minute/tick
    minute_years: int = 3

    # === 数据类型配置 (按官方数据分层) ===
    include_basic: bool = True      # 基础数据
    include_market: bool = True     # 行情数据
    include_financial: bool = True  # 财务数据
    include_reference: bool = True  # 参考数据
    include_special: bool = False   # 特色数据

    # === API配置 (基于积分管理最佳实践) ===
    points_per_minute: int = 200
    request_delay: float = 0.3
    max_workers: int = 3
    retry_times: int = 3

    # === 存储配置 ===
    save_format: str = "csv"
    save_dir: str = ""

    def __post_init__(self):
        """初始化后处理"""
        if not self.frequencies:
            self.frequencies = ["daily", "weekly", "monthly"]

        if not self.save_dir:
            self.save_dir = os.getenv("TUSHARE_DATA_DIR", "tushare_data")


class TushareConfigManager:
    """Tushare配置管理器，基于.env.data统一配置"""

    def __init__(self):
        """初始化配置管理器"""
        try:
            self.config_manager = ConfigManager(load_data_config=True)
            self.tushare_config = self.config_manager.get_tushare_config()
            self.time_config = self.config_manager.get_time_config()
            logger.info("Tushare配置管理器初始化成功")
        except Exception as e:
            logger.error(f"Tushare配置管理器初始化失败: {e}")
            raise

    def get_download_scope(self,
                          symbols: Optional[List[str]] = None,
                          start_date: Optional[str] = None,
                          end_date: Optional[str] = None,
                          frequencies: Optional[List[str]] = None,
                          market_scope: str = "all",
                          validate_trading_days: bool = True) -> TushareDownloadScope:
        """
        获取下载范围配置

        Args:
            symbols: 目标股票代码列表
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            frequencies: 数据频率列表
            market_scope: 市场范围
            validate_trading_days: 是否验证和调整交易日

        Returns:
            TushareDownloadScope: 下载范围配置对象
        """

        # 时间范围配置
        if not start_date:
            start_date = self.time_config.get("DATA_START_DATE", "20000101")
        if not end_date:
            end_date = self.time_config.get("DATA_END_DATE", datetime.now().strftime("%Y%m%d"))

        is_full_history = self.time_config.get("DEFAULT_ALL_HISTORY", True)

        # 交易日历验证和调整
        if validate_trading_days and start_date and end_date:
            logger.info(f"正在验证日期范围: {start_date} 至 {end_date}")

            # 首先验证交易日历
            validation_result = self.validate_trading_days(start_date, end_date)

            if not validation_result["valid"]:
                if not validation_result["trading_days"]:
                    logger.warning("所选日期范围内没有交易日")
                    logger.info(f"建议: {validation_result.get('suggestions', [])}")
                else:
                    logger.warning(f"日期范围包含非交易日: {validation_result['message']}")
                    for suggestion in validation_result.get("suggestions", []):
                        logger.info(f"建议: {suggestion}")

            # 自动调整日期范围为交易日
            adjusted_range = self.adjust_date_range_to_trading_days(start_date, end_date)
            if adjusted_range["adjusted"]:
                logger.info(adjusted_range["message"])
                start_date = adjusted_range["start_date"]
                end_date = adjusted_range["end_date"]

                # 记录调整后的交易日数量
                trading_day_count = adjusted_range.get("trading_day_count", 0)
                logger.info(f"调整后日期范围包含 {trading_day_count} 个交易日")

        # 频率配置
        if not frequencies:
            frequencies = ["daily"]
            if self.time_config.get("MINUTE1_DATA_YEARS", 0) > 0:
                frequencies.append("minute")

        # 分钟数据年数
        minute_years = self.time_config.get("MINUTE1_DATA_YEARS", 3)

        # 保存目录
        save_dir = self.tushare_config.get("data_dir", "tushare_data")

        return TushareDownloadScope(
            start_date=start_date,
            end_date=end_date,
            is_full_history=is_full_history,
            target_symbols=symbols,
            market_scope=market_scope,
            frequencies=frequencies,
            minute_years=minute_years,
            points_per_minute=self.tushare_config.get("points_per_minute", 200),
            request_delay=max(0.3, 60.0 / self.tushare_config.get("points_per_minute", 200)),
            save_format="csv",  # 基于之前的修改，默认使用CSV
            save_dir=save_dir
        )

    def get_api_config(self) -> Dict[str, Any]:
        """获取API配置"""
        return {
            "token": self.tushare_config.get("token"),
            "api_url": self.tushare_config.get("api_url", "https://api.tushare.pro"),
            "points_per_minute": self.tushare_config.get("points_per_minute", 200),
            "points_level": self.tushare_config.get("points_level", 2000),
        }

    def get_storage_config(self) -> Dict[str, Any]:
        """获取存储配置"""
        return {
            "data_dir": self.tushare_config.get("data_dir"),
            "cache_dir": self.tushare_config.get("cache_dir"),
            "save_format": "csv",  # 统一使用CSV格式
            "compress_data": True,
        }

    def validate_stock_codes(self, symbols: List[str]) -> List[str]:
        """
        验证并标准化股票代码 (基于Tushare官方标准)

        Args:
            symbols: 股票代码列表

        Returns:
            List[str]: 标准化后的股票代码列表
        """
        valid_codes = []

        for symbol in symbols:
            symbol = symbol.strip().upper()

            # 检查是否已有正确的后缀
            if any(symbol.endswith(suffix) for suffix in ['.SH', '.SZ', '.BJ', '.HK']):
                valid_codes.append(symbol)
            else:
                # 根据代码前缀推断交易所
                if symbol.startswith(('6', '9')):
                    valid_codes.append(f"{symbol}.SH")  # 沪市
                elif symbol.startswith(('0', '2', '3')):
                    valid_codes.append(f"{symbol}.SZ")  # 深市
                elif symbol.startswith(('8', '4')):
                    valid_codes.append(f"{symbol}.BJ")  # 北交所
                else:
                    logger.warning(f"无法识别股票代码 {symbol} 的交易所，跳过")
                    continue

        return valid_codes

    def calculate_points_estimation(self, scope: TushareDownloadScope) -> Dict[str, int]:
        """
        估算积分消耗 (基于官方积分规则)

        Args:
            scope: 下载范围配置

        Returns:
            Dict[str, int]: 积分估算明细
        """
        estimation = {}

        # 获取股票数量
        stock_count = len(scope.target_symbols) if scope.target_symbols else 5000  # 估算全市场

        # 日线数据: 1积分/股票
        if "daily" in scope.frequencies:
            days = self._calculate_trading_days(scope.start_date, scope.end_date)
            estimation["daily"] = stock_count  # 日线积分按股票数计算

        # 分钟数据: 100积分/股票/年
        if "minute" in scope.frequencies:
            estimation["minute"] = stock_count * scope.minute_years * 100

        # 基础数据: 0.1积分/股票
        if scope.include_basic:
            estimation["basic"] = int(stock_count * 0.1)

        # 财务数据: 0.5积分/股票
        if scope.include_financial:
            estimation["financial"] = int(stock_count * 0.5)

        estimation["total"] = sum(estimation.values())
        return estimation

    def _calculate_trading_days(self, start_date: str, end_date: str) -> int:
        """计算交易日数量 (简化估算)"""
        start = datetime.strptime(start_date, "%Y%m%d")
        end = datetime.strptime(end_date, "%Y%m%d")
        total_days = (end - start).days
        # 估算交易日约为总天数的70%
        return int(total_days * 0.7)

    def create_download_plan(self, scope: TushareDownloadScope) -> Dict[str, Any]:
        """
        创建下载计划 (基于官方最佳实践)

        Args:
            scope: 下载范围配置

        Returns:
            Dict[str, Any]: 下载计划
        """
        points_estimation = self.calculate_points_estimation(scope)

        # 创建下载阶段
        phases = []

        # 阶段1: 基础数据 (低积分优先)
        if scope.include_basic:
            phases.append({
                "name": "基础数据",
                "apis": ["stock_basic", "trade_cal", "namechange"],
                "points": points_estimation.get("basic", 0),
                "priority": 1
            })

        # 阶段2: 核心行情数据
        if "daily" in scope.frequencies:
            phases.append({
                "name": "日线行情",
                "apis": ["daily", "weekly", "monthly"],
                "points": points_estimation.get("daily", 0),
                "priority": 2
            })

        # 阶段3: 分钟数据 (高积分，需要控制频率)
        if "minute" in scope.frequencies:
            phases.append({
                "name": "分钟行情",
                "apis": ["stk_mins"],
                "points": points_estimation.get("minute", 0),
                "priority": 3,
                "special_limit": "每天最多2次"
            })

        # 阶段4: 财务数据
        if scope.include_financial:
            phases.append({
                "name": "财务数据",
                "apis": ["income", "balancesheet", "cashflow", "fina_indicator"],
                "points": points_estimation.get("financial", 0),
                "priority": 4
            })

        # 计算时间估算
        total_points = points_estimation["total"]
        points_per_minute = scope.points_per_minute
        estimated_minutes = total_points / points_per_minute

        return {
            "scope": scope,
            "phases": phases,
            "points_estimation": points_estimation,
            "estimated_time_minutes": estimated_minutes,
            "estimated_time_hours": estimated_minutes / 60,
            "recommendations": self._get_recommendations(scope, points_estimation)
        }

    def _get_recommendations(self, scope: TushareDownloadScope, estimation: Dict[str, int]) -> List[str]:
        """获取下载建议"""
        recommendations = []

        total_points = estimation["total"]

        if total_points > 20000:
            recommendations.append("积分消耗较大，建议分批下载")

        if scope.minute_years > 5:
            recommendations.append("分钟数据时间跨度过长，建议减少到3年以内")

        if len(scope.frequencies) > 3:
            recommendations.append("数据频率过多，建议优先下载核心数据")

        if not scope.exclude_st:
            recommendations.append("建议排除ST股票以提升数据质量")

        # 积分使用建议
        daily_limit = scope.points_per_minute * 8 * 60  # 8小时
        if total_points > daily_limit:
            recommendations.append(f"建议分天下载，每天不超过{daily_limit}积分")

        return recommendations

    def validate_trading_days(self, start_date: str, end_date: str = None) -> Dict[str, Any]:
        """
        验证日期范围是否为交易日

        Args:
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)，如果为None则只验证start_date

        Returns:
            Dict[str, Any]: 验证结果，包含交易日历信息和建议
        """
        try:
            # 获取交易日历文件路径
            trade_cal_file = Path(self.tushare_config.get("data_dir", "")) / "market/calendar/trade_cal.csv"

            if not trade_cal_file.exists():
                logger.warning(f"交易日历文件不存在: {trade_cal_file}")
                return {
                    "valid": False,
                    "message": "交易日历文件不存在，请先下载基础数据",
                    "suggestions": ["运行 --mode basic 下载基础信息（包含交易日历）"],
                    "trading_days": []
                }

            # 读取交易日历数据
            trade_cal_df = pd.read_csv(trade_cal_file)

            # 转换日期格式并筛选数据
            trade_cal_df['cal_date'] = pd.to_datetime(trade_cal_df['cal_date'], format='%Y%m%d')

            start_dt = datetime.strptime(start_date, "%Y%m%d")
            if end_date:
                end_dt = datetime.strptime(end_date, "%Y%m%d")
            else:
                end_dt = start_dt

            # 筛选日期范围内的交易日
            mask = (trade_cal_df['cal_date'] >= start_dt) & (trade_cal_df['cal_date'] <= end_dt)
            date_range_df = trade_cal_df[mask]

            # 获取交易日
            trading_days_df = date_range_df[date_range_df['is_open'] == 1]
            trading_days = trading_days_df['cal_date'].dt.strftime('%Y%m%d').tolist()

            # 非交易日
            non_trading_days_df = date_range_df[date_range_df['is_open'] == 0]
            non_trading_days = non_trading_days_df['cal_date'].dt.strftime('%Y%m%d').tolist()

            # 验证结果
            is_start_trading = start_date in trading_days
            is_end_trading = end_date in trading_days if end_date else is_start_trading

            total_days = len(date_range_df)
            trading_day_count = len(trading_days)

            # 生成建议
            suggestions = []

            if not is_start_trading:
                # 找到开始日期之后的最近交易日
                next_trading_days = [d for d in trading_days if d >= start_date]
                if next_trading_days:
                    suggestions.append(f"开始日期 {start_date} 不是交易日，建议调整为 {next_trading_days[0]}")

            if end_date and not is_end_trading:
                # 找到结束日期之前的最近交易日
                prev_trading_days = [d for d in trading_days if d <= end_date]
                if prev_trading_days:
                    suggestions.append(f"结束日期 {end_date} 不是交易日，建议调整为 {prev_trading_days[-1]}")

            if trading_day_count == 0:
                suggestions.append("所选日期范围内没有交易日，请调整日期范围")
            elif trading_day_count < total_days * 0.5:
                suggestions.append(f"所选日期范围内交易日较少 ({trading_day_count}/{total_days})，建议扩展日期范围")

            return {
                "valid": trading_day_count > 0,
                "start_date": start_date,
                "end_date": end_date,
                "is_start_trading": is_start_trading,
                "is_end_trading": is_end_trading,
                "total_days": total_days,
                "trading_day_count": trading_day_count,
                "trading_days": trading_days,
                "non_trading_days": non_trading_days,
                "suggestions": suggestions,
                "message": f"日期范围包含 {trading_day_count} 个交易日，共 {total_days} 天"
            }

        except Exception as e:
            logger.error(f"交易日历验证失败: {e}")
            return {
                "valid": False,
                "message": f"交易日历验证失败: {e}",
                "suggestions": ["请检查交易日历文件是否存在且格式正确"],
                "trading_days": [],
                "trading_day_count": 0
            }

    def get_nearest_trading_day(self, target_date: str, direction: str = "forward") -> Optional[str]:
        """
        获取距离指定日期最近的交易日

        Args:
            target_date: 目标日期 (YYYYMMDD)
            direction: 搜索方向，"forward"向前找，"backward"向后找，"nearest"找最近的

        Returns:
            Optional[str]: 最近的交易日，如果找不到返回None
        """
        try:
            # 获取交易日历文件路径
            trade_cal_file = Path(self.tushare_config.get("data_dir", "")) / "market/calendar/trade_cal.csv"

            if not trade_cal_file.exists():
                logger.warning(f"交易日历文件不存在: {trade_cal_file}")
                return None

            # 读取交易日历数据
            trade_cal_df = pd.read_csv(trade_cal_file)
            trade_cal_df['cal_date'] = pd.to_datetime(trade_cal_df['cal_date'], format='%Y%m%d')

            target_dt = datetime.strptime(target_date, "%Y%m%d")

            # 获取所有交易日
            trading_days_df = trade_cal_df[trade_cal_df['is_open'] == 1].sort_values('cal_date')
            trading_days = trading_days_df['cal_date'].tolist()

            if not trading_days:
                return None

            if direction == "forward":
                # 向前找第一个交易日
                future_days = [d for d in trading_days if d >= target_dt]
                return future_days[0].strftime('%Y%m%d') if future_days else None

            elif direction == "backward":
                # 向后找第一个交易日
                past_days = [d for d in trading_days if d <= target_dt]
                return past_days[-1].strftime('%Y%m%d') if past_days else None

            elif direction == "nearest":
                # 找最近的交易日
                if target_dt in trading_days:
                    return target_date

                # 计算距离
                distances = [(abs((d - target_dt).days), d) for d in trading_days]
                nearest_day = min(distances, key=lambda x: x[0])[1]
                return nearest_day.strftime('%Y%m%d')

            return None

        except Exception as e:
            logger.error(f"获取最近交易日失败: {e}")
            return None

    def adjust_date_range_to_trading_days(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        调整日期范围以确保是有效的交易日范围

        Args:
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)

        Returns:
            Dict[str, Any]: 调整后的日期范围和相关信息
        """
        try:
            # 验证原始日期范围
            validation_result = self.validate_trading_days(start_date, end_date)

            if validation_result["valid"]:
                # 如果已经是有效的交易日范围，直接返回
                return {
                    "adjusted": False,
                    "start_date": start_date,
                    "end_date": end_date,
                    "trading_day_count": validation_result["trading_day_count"],
                    "message": "日期范围有效，无需调整"
                }

            # 调整开始日期为最近的交易日
            adjusted_start = self.get_nearest_trading_day(start_date, "forward")
            if not adjusted_start:
                adjusted_start = start_date

            # 调整结束日期为最近的交易日
            adjusted_end = self.get_nearest_trading_day(end_date, "backward")
            if not adjusted_end:
                adjusted_end = end_date

            # 验证调整后的日期范围
            if adjusted_start and adjusted_end and adjusted_start <= adjusted_end:
                adjusted_validation = self.validate_trading_days(adjusted_start, adjusted_end)
                return {
                    "adjusted": True,
                    "original_start_date": start_date,
                    "original_end_date": end_date,
                    "start_date": adjusted_start,
                    "end_date": adjusted_end,
                    "trading_day_count": adjusted_validation["trading_day_count"],
                    "suggestions": adjusted_validation.get("suggestions", []),
                    "message": f"日期范围已调整为交易日范围: {adjusted_start} 至 {adjusted_end}"
                }
            else:
                return {
                    "adjusted": False,
                    "start_date": start_date,
                    "end_date": end_date,
                    "trading_day_count": 0,
                    "message": "无法找到有效的交易日范围，请检查日期设置"
                }

        except Exception as e:
            logger.error(f"调整日期范围失败: {e}")
            return {
                "adjusted": False,
                "start_date": start_date,
                "end_date": end_date,
                "trading_day_count": 0,
                "message": f"调整日期范围失败: {e}"
            }


def create_preset_scopes() -> Dict[str, TushareDownloadScope]:
    """
    创建预设下载范围 (基于官方最佳实践)

    Returns:
        Dict[str, TushareDownloadScope]: 预设配置字典
    """
    config_manager = TushareConfigManager()

    presets = {}

    # 快速测试: 2只股票，1年日线数据
    presets["quick_test"] = config_manager.get_download_scope(
        symbols=["000001.SZ", "600000.SH"],
        start_date="20240101",
        end_date="20241201",
        frequencies=["daily"]
    )

    # 单股完整: 1只股票，全历史，全部频率
    presets["single_stock"] = config_manager.get_download_scope(
        symbols=["000001.SZ"],
        frequencies=["daily", "weekly", "monthly", "minute"]
    )

    # A股核心: 全部A股，核心数据类型
    presets["a_share_core"] = config_manager.get_download_scope(
        market_scope="all",
        frequencies=["daily", "weekly", "monthly"],
        start_date="20200101"  # 最近4年数据
    )

    # 全量数据: 所有类型，谨慎使用
    presets["full_data"] = config_manager.get_download_scope(
        market_scope="all",
        frequencies=["daily", "weekly", "monthly", "minute"],
        start_date="20000101"
    )

    return presets


if __name__ == "__main__":
    # 测试配置管理器
    try:
        print("🧪 测试Tushare配置管理器")
        print("=" * 50)

        config_manager = TushareConfigManager()

        # 测试API配置
        api_config = config_manager.get_api_config()
        print(f"✅ API配置: {api_config}")

        # 测试股票代码验证
        test_symbols = ["000001", "600000.SH", "300001", "832077"]
        valid_symbols = config_manager.validate_stock_codes(test_symbols)
        print(f"✅ 股票代码验证: {valid_symbols}")

        # 测试交易日历验证功能
        print("\n📅 测试交易日历验证功能")
        print("-" * 30)

        # 测试几个典型日期
        test_dates = [
            ("20241201", "20241201"),  # 周末
            ("20241202", "20241202"),  # 工作日
            ("20241001", "20241007"),  # 国庆节
            ("20240101", "20240103"),  # 元旦
        ]

        for start_date, end_date in test_dates:
            print(f"\n测试日期范围: {start_date} 至 {end_date}")
            validation_result = config_manager.validate_trading_days(start_date, end_date)

            if validation_result["valid"]:
                print(f"✅ {validation_result['message']}")
            else:
                print(f"⚠️  {validation_result['message']}")
                for suggestion in validation_result.get("suggestions", []):
                    print(f"💡 {suggestion}")

            # 测试最近交易日查找
            nearest = config_manager.get_nearest_trading_day(start_date, "forward")
            if nearest:
                print(f"📅 {start_date} 之后的最近交易日: {nearest}")

        # 测试日期范围调整
        print("\n🔧 测试日期范围自动调整")
        print("-" * 30)

        adjustment_test = ("20241201", "20241201")  # 周末日期
        adjusted = config_manager.adjust_date_range_to_trading_days(*adjustment_test)

        if adjusted["adjusted"]:
            print(f"✅ {adjusted['message']}")
            print(f"   原始范围: {adjusted['original_start_date']} 至 {adjusted['original_end_date']}")
            print(f"   调整范围: {adjusted['start_date']} 至 {adjusted['end_date']}")
        else:
            print(f"ℹ️  {adjusted['message']}")

        # 测试预设配置（包含交易日历验证）
        print("\n📋 测试预设配置（包含交易日历验证）")
        print("-" * 30)

        presets = create_preset_scopes()
        for name, scope in presets.items():
            print(f"\n📋 预设配置: {name}")
            plan = config_manager.create_download_plan(scope)
            print(f"积分估算: {plan['points_estimation']['total']} 分")
            print(f"预计时间: {plan['estimated_time_hours']:.1f} 小时")
            if plan['recommendations']:
                print(f"建议: {', '.join(plan['recommendations'][:2])}")

        print("\n✅ 配置管理器测试完成")

    except Exception as e:
        print(f"❌ 配置管理器测试失败: {e}")
        import traceback
        traceback.print_exc()