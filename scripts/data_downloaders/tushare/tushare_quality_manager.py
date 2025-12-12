#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据质量管理器
提供全面的数据质量检查、异常检测和数据修复功能

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
"""

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Union, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import warnings
from collections import defaultdict, Counter

import pandas as pd
import numpy as np
from loguru import logger


class QualityLevel(Enum):
    """数据质量等级"""
    EXCELLENT = "excellent"    # 优秀 (> 0.95)
    GOOD = "good"            # 良好 (0.85 - 0.95)
    FAIR = "fair"            # 一般 (0.70 - 0.85)
    POOR = "poor"            # 较差 (0.50 - 0.70)
    UNACCEPTABLE = "unacceptable"  # 不可接受 (< 0.50)


class SeverityLevel(Enum):
    """问题严重程度"""
    LOW = "low"          # 轻微问题
    MEDIUM = "medium"    # 中等问题
    HIGH = "high"        # 严重问题
    CRITICAL = "critical"  # 关键问题


@dataclass
class QualityIssue:
    """数据质量问题"""
    issue_id: str
    issue_type: str
    severity: SeverityLevel
    description: str
    affected_rows: List[int] = field(default_factory=list)
    affected_columns: List[str] = field(default_factory=list)
    suggested_fix: Optional[str] = None
    auto_fixable: bool = False
    fix_function: Optional[Callable] = None
    detected_at: datetime = field(default_factory=datetime.now)


@dataclass
class QualityReport:
    """数据质量报告"""
    api_name: str
    symbol: Optional[str] = None
    date_range: Optional[Tuple[str, str]] = None
    total_records: int = 0
    quality_score: float = 0.0
    quality_level: QualityLevel = QualityLevel.UNACCEPTABLE
    issues: List[QualityIssue] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=datetime.now)
    processing_time: float = 0.0


class DataQualityRules:
    """数据质量规则定义"""

    @staticmethod
    def get_price_data_rules() -> Dict[str, Dict]:
        """价格数据质量规则"""
        return {
            'completeness': {
                'min_completeness_rate': 0.95,
                'critical_columns': ['open', 'high', 'low', 'close'],
                'description': '数据完整性检查'
            },
            'logic_consistency': {
                'rules': [
                    {
                        'name': 'price_order',
                        'condition': '(low <= high) & (low <= close) & (high >= close)',
                        'description': '价格逻辑：低 <= 高，低 <= 收盘价 <= 高'
                    },
                    {
                        'name': 'positive_volume',
                        'condition': 'volume >= 0',
                        'description': '交易量必须为非负数'
                    },
                    {
                        'name': 'positive_price',
                        'condition': '(open > 0) & (high > 0) & (low > 0) & (close > 0)',
                        'description': '价格必须为正数'
                    }
                ],
                'description': '价格逻辑一致性检查'
            },
            'outlier_detection': {
                'method': 'iqr',
                'threshold': 3.0,
                'columns': ['open', 'high', 'low', 'close', 'volume'],
                'description': '异常值检测'
            },
            'time_continuity': {
                'max_gap_days': 7,
                'expected_frequency': 'daily',
                'description': '时间连续性检查'
            },
            'duplicate_detection': {
                'key_columns': ['ts_code', 'trade_date'],
                'description': '重复数据检测'
            }
        }

    @staticmethod
    def get_financial_data_rules() -> Dict[str, Dict]:
        """财务数据质量规则"""
        return {
            'completeness': {
                'min_completeness_rate': 0.90,
                'critical_columns': ['ts_code', 'end_date'],
                'description': '财务数据完整性检查'
            },
            'value_consistency': {
                'rules': [
                    {
                        'name': 'positive_assets',
                        'condition': 'total_assets >= 0',
                        'description': '总资产必须非负'
                    },
                    {
                        'name': 'accounting_balance',
                        'condition': 'abs(total_assets - total_liab - total_equity) / total_assets < 0.01',
                        'description': '会计恒等式检验'
                    }
                ],
                'description': '财务数值一致性检查'
            },
            'trend_consistency': {
                'columns': ['total_revenue', 'net_profit'],
                'max_change_rate': 5.0,
                'description': '财务指标趋势合理性检查'
            }
        }

    @staticmethod
    def get_basic_info_rules() -> Dict[str, Dict]:
        """基础信息数据质量规则"""
        return {
            'completeness': {
                'min_completeness_rate': 0.98,
                'critical_columns': ['ts_code', 'symbol', 'name'],
                'description': '基础信息完整性检查'
            },
            'format_validity': {
                'rules': [
                    {
                        'name': 'ts_code_format',
                        'pattern': r'^\d{6}\.(SH|SZ)$',
                        'column': 'ts_code',
                        'description': '股票代码格式验证'
                    },
                    {
                        'name': 'date_format',
                        'pattern': r'^\d{8}$',
                        'column': 'list_date',
                        'description': '日期格式验证'
                    }
                ],
                'description': '数据格式有效性检查'
            }
        }


class TushareQualityManager:
    """Tushare数据质量管理器"""

    def __init__(self, enable_auto_fix: bool = True):
        self.enable_auto_fix = enable_auto_fix
        self.rules_registry = {
            'price_data': DataQualityRules.get_price_data_rules(),
            'financial_data': DataQualityRules.get_financial_data_rules(),
            'basic_info': DataQualityRules.get_basic_info_rules()
        }
        self.issue_handlers = self._init_issue_handlers()

    def _init_issue_handlers(self) -> Dict[str, Callable]:
        """初始化问题处理器"""
        return {
            'missing_values': self._handle_missing_values,
            'duplicate_rows': self._handle_duplicate_rows,
            'price_logic_errors': self._handle_price_logic_errors,
            'outliers': self._handle_outliers,
            'invalid_format': self._handle_invalid_format,
            'negative_values': self._handle_negative_values
        }

    def check_data_quality(self, df: pd.DataFrame, api_name: str,
                          symbol: Optional[str] = None,
                          date_range: Optional[Tuple[str, str]] = None,
                          auto_fix: bool = None) -> QualityReport:
        """全面数据质量检查"""
        start_time = time.time()

        if auto_fix is None:
            auto_fix = self.enable_auto_fix

        # 确定适用的规则
        rules = self._get_applicable_rules(api_name)

        # 创建质量报告
        report = QualityReport(
            api_name=api_name,
            symbol=symbol,
            date_range=date_range,
            total_records=len(df)
        )

        # 执行各种质量检查
        self._check_completeness(df, rules, report)
        self._check_logic_consistency(df, rules, report)
        self._check_outliers(df, rules, report)
        self._check_time_continuity(df, rules, report)
        self._check_duplicates(df, rules, report)
        self._check_data_format(df, rules, report)

        # 自动修复问题
        if auto_fix:
            self._auto_fix_issues(df, report)

        # 计算质量分数
        report.quality_score = self._calculate_quality_score(report)
        report.quality_level = self._determine_quality_level(report.quality_score)

        # 计算处理时间
        report.processing_time = time.time() - start_time

        logger.info(f"质量检查完成: {api_name}, 质量分数: {report.quality_score:.3f}, "
                   f"发现问题: {len(report.issues)} 个")

        return report

    def _get_applicable_rules(self, api_name: str) -> Dict[str, Dict]:
        """获取适用的质量规则"""
        # 根据API名称确定规则类型
        price_apis = ['daily', 'weekly', 'monthly', 'bar', 'stk_mins']
        financial_apis = ['income', 'balancesheet', 'cashflow', 'fina_indicator']
        basic_apis = ['stock_basic', 'trade_cal', 'concept', 'industry']

        if api_name in price_apis:
            return self.rules_registry['price_data']
        elif api_name in financial_apis:
            return self.rules_registry['financial_data']
        elif api_name in basic_apis:
            return self.rules_registry['basic_info']
        else:
            # 默认使用基础规则
            return self.rules_registry['basic_info']

    def _check_completeness(self, df: pd.DataFrame, rules: Dict, report: QualityReport):
        """检查数据完整性"""
        completeness_rules = rules.get('completeness', {})
        min_rate = completeness_rules.get('min_completeness_rate', 0.95)
        critical_columns = completeness_rules.get('critical_columns', [])

        # 检查关键列是否存在
        missing_critical = set(critical_columns) - set(df.columns)
        if missing_critical:
            issue = QualityIssue(
                issue_id=f"missing_critical_columns_{int(time.time())}",
                issue_type="missing_columns",
                severity=SeverityLevel.CRITICAL,
                description=f"缺少关键列: {missing_critical}",
                suggested_fix="检查API调用参数或数据源"
            )
            report.issues.append(issue)
            return

        # 计算完整性率
        total_cells = len(df) * len(df.columns)
        missing_cells = df.isnull().sum().sum()
        completeness_rate = 1 - (missing_cells / total_cells)

        # 检查列完整性
        column_completeness = {}
        for col in df.columns:
            missing_count = df[col].isnull().sum()
            completeness_rate_col = 1 - (missing_count / len(df))
            column_completeness[col] = completeness_rate_col

            # 识别缺失值问题
            if missing_count > 0:
                severity = SeverityLevel.HIGH if completeness_rate_col < 0.9 else SeverityLevel.MEDIUM
                if col in critical_columns:
                    severity = SeverityLevel.CRITICAL

                issue = QualityIssue(
                    issue_id=f"missing_values_{col}_{int(time.time())}",
                    issue_type="missing_values",
                    severity=severity,
                    description=f"列 {col} 有 {missing_count} 个缺失值 (完整性: {completeness_rate_col:.3f})",
                    affected_columns=[col],
                    suggested_fix="填充缺失值或删除含缺失值的行",
                    auto_fixable=True,
                    fix_function=self._handle_missing_values
                )
                report.issues.append(issue)

        # 添加完整性指标
        report.metrics['completeness_rate'] = completeness_rate
        report.metrics['column_completeness'] = column_completeness

        # 总体完整性检查
        if completeness_rate < min_rate:
            issue = QualityIssue(
                issue_id=f"low_completeness_{int(time.time())}",
                issue_type="low_completeness",
                severity=SeverityLevel.HIGH,
                description=f"数据完整性过低: {completeness_rate:.3f} < {min_rate}",
                suggested_fix="检查数据源或调整完整性要求"
            )
            report.issues.append(issue)

    def _check_logic_consistency(self, df: pd.DataFrame, rules: Dict, report: QualityReport):
        """检查逻辑一致性"""
        logic_rules = rules.get('logic_consistency', {})
        rule_list = logic_rules.get('rules', [])

        for rule in rule_list:
            rule_name = rule.get('name')
            condition = rule.get('condition')
            description = rule.get('description')

            if not condition:
                continue

            try:
                # 应用条件检查
                invalid_mask = ~df.eval(condition)
                invalid_rows = df[invalid_mask].index.tolist()
                invalid_count = len(invalid_rows)

                if invalid_count > 0:
                    severity = SeverityLevel.HIGH if invalid_count > len(df) * 0.1 else SeverityLevel.MEDIUM

                    issue = QualityIssue(
                        issue_id=f"logic_error_{rule_name}_{int(time.time())}",
                        issue_type="logic_consistency",
                        severity=severity,
                        description=f"{description}: {invalid_count} 条记录违反逻辑",
                        affected_rows=invalid_rows,
                        suggested_fix="修正数据值或删除无效记录",
                        auto_fixable=rule_name == 'price_order',
                        fix_function=self._handle_price_logic_errors
                    )
                    report.issues.append(issue)

            except Exception as e:
                logger.warning(f"执行逻辑规则 {rule_name} 失败: {e}")

    def _check_outliers(self, df: pd.DataFrame, rules: Dict, report: QualityReport):
        """检查异常值"""
        outlier_rules = rules.get('outlier_detection', {})
        if not outlier_rules:
            return

        method = outlier_rules.get('method', 'iqr')
        threshold = outlier_rules.get('threshold', 3.0)
        columns = outlier_rules.get('columns', [])

        for col in columns:
            if col not in df.columns:
                continue

            if method == 'iqr':
                outliers = self._detect_outliers_iqr(df[col], threshold)
            elif method == 'zscore':
                outliers = self._detect_outliers_zscore(df[col], threshold)
            else:
                continue

            outlier_count = len(outliers)
            if outlier_count > 0:
                severity = SeverityLevel.MEDIUM if outlier_count < len(df) * 0.05 else SeverityLevel.HIGH

                issue = QualityIssue(
                    issue_id=f"outliers_{col}_{int(time.time())}",
                    issue_type="outliers",
                    severity=severity,
                    description=f"列 {col} 检测到 {outlier_count} 个异常值",
                    affected_rows=outliers,
                    affected_columns=[col],
                    suggested_fix="验证异常值的准确性或进行平滑处理",
                    auto_fixable=True,
                    fix_function=self._handle_outliers
                )
                report.issues.append(issue)

        # 添加异常值指标
        report.metrics['outlier_ratio'] = len([i for i in report.issues if i.issue_type == 'outliers']) / len(df) if df.empty else 0

    def _detect_outliers_iqr(self, series: pd.Series, threshold: float = 3.0) -> List[int]:
        """使用IQR方法检测异常值"""
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - threshold * IQR
        upper_bound = Q3 + threshold * IQR

        outliers = series[(series < lower_bound) | (series > upper_bound)]
        return outliers.index.tolist()

    def _detect_outliers_zscore(self, series: pd.Series, threshold: float = 3.0) -> List[int]:
        """使用Z-score方法检测异常值"""
        z_scores = np.abs((series - series.mean()) / series.std())
        outliers = series[z_scores > threshold]
        return outliers.index.tolist()

    def _check_time_continuity(self, df: pd.DataFrame, rules: Dict, report: QualityReport):
        """检查时间连续性"""
        continuity_rules = rules.get('time_continuity', {})
        if not continuity_rules or 'trade_date' not in df.columns:
            return

        max_gap_days = continuity_rules.get('max_gap_days', 7)
        frequency = continuity_rules.get('expected_frequency', 'daily')

        # 转换日期列
        try:
            dates = pd.to_datetime(df['trade_date'], format='%Y%m%d')
            dates = dates.sort_values()

            # 计算日期间隔
            date_gaps = dates.diff().dt.days.dropna()

            # 检查异常间隔
            expected_gap = 1 if frequency == 'daily' else 7  # 假设周线间隔7天
            large_gaps = date_gaps[date_gaps > max_gap_days]

            if len(large_gaps) > 0:
                issue = QualityIssue(
                    issue_id=f"time_gaps_{int(time.time())}",
                    issue_type="time_continuity",
                    severity=SeverityLevel.MEDIUM,
                    description=f"检测到 {len(large_gaps)} 个时间间隔 > {max_gap_days} 天",
                    suggested_fix="检查是否为非交易日或数据缺失"
                )
                report.issues.append(issue)

            # 添加连续性指标
            report.metrics['time_continuity_ratio'] = 1 - (len(large_gaps) / len(date_gaps))

        except Exception as e:
            logger.warning(f"时间连续性检查失败: {e}")

    def _check_duplicates(self, df: pd.DataFrame, rules: Dict, report: QualityReport):
        """检查重复数据"""
        duplicate_rules = rules.get('duplicate_detection', {})
        key_columns = duplicate_rules.get('key_columns', [])

        if not key_columns:
            # 默认使用所有列作为键
            key_columns = df.columns.tolist()

        # 检查重复行
        duplicate_mask = df.duplicated(subset=key_columns, keep=False)
        duplicate_rows = df[duplicate_mask]
        duplicate_count = len(duplicate_rows)

        if duplicate_count > 0:
            severity = SeverityLevel.HIGH if duplicate_count > len(df) * 0.05 else SeverityLevel.MEDIUM

            issue = QualityIssue(
                issue_id=f"duplicate_rows_{int(time.time())}",
                issue_type="duplicate_rows",
                severity=severity,
                description=f"发现 {duplicate_count} 条重复记录",
                affected_rows=duplicate_rows.index.tolist(),
                suggested_fix="删除重复记录，保留第一条",
                auto_fixable=True,
                fix_function=self._handle_duplicate_rows
            )
            report.issues.append(issue)

        # 添加重复率指标
        report.metrics['duplicate_ratio'] = duplicate_count / len(df) if len(df) > 0 else 0

    def _check_data_format(self, df: pd.DataFrame, rules: Dict, report: QualityReport):
        """检查数据格式"""
        format_rules = rules.get('format_validity', {})
        rule_list = format_rules.get('rules', [])

        for rule in rule_list:
            pattern = rule.get('pattern')
            column = rule.get('column')
            rule_name = rule.get('name')
            description = rule.get('description')

            if not pattern or column not in df.columns:
                continue

            try:
                import re
                regex = re.compile(pattern)
                invalid_mask = ~df[column].astype(str).str.match(regex)
                invalid_rows = df[invalid_mask].index.tolist()
                invalid_count = len(invalid_rows)

                if invalid_count > 0:
                    severity = SeverityLevel.MEDIUM

                    issue = QualityIssue(
                        issue_id=f"invalid_format_{rule_name}_{int(time.time())}",
                        issue_type="invalid_format",
                        severity=severity,
                        description=f"{description}: {invalid_count} 条记录格式不正确",
                        affected_rows=invalid_rows,
                        affected_columns=[column],
                        suggested_fix="修正数据格式或删除无效记录"
                    )
                    report.issues.append(issue)

            except Exception as e:
                logger.warning(f"执行格式规则 {rule_name} 失败: {e}")

    def _auto_fix_issues(self, df: pd.DataFrame, report: QualityReport):
        """自动修复问题"""
        if not self.enable_auto_fix:
            return

        fixed_issues = []
        for issue in report.issues:
            if issue.auto_fixable and issue.fix_function:
                try:
                    issue.fix_function(df, issue)
                    fixed_issues.append(issue.issue_id)
                    logger.info(f"自动修复问题: {issue.issue_id}")
                except Exception as e:
                    logger.warning(f"自动修复失败 {issue.issue_id}: {e}")

        # 移除已修复的问题
        report.issues = [issue for issue in report.issues if issue.issue_id not in fixed_issues]

    def _calculate_quality_score(self, report: QualityReport) -> float:
        """计算数据质量分数"""
        base_score = 1.0

        # 根据问题严重程度扣分
        for issue in report.issues:
            if issue.severity == SeverityLevel.CRITICAL:
                base_score -= 0.3
            elif issue.severity == SeverityLevel.HIGH:
                base_score -= 0.2
            elif issue.severity == SeverityLevel.MEDIUM:
                base_score -= 0.1
            elif issue.severity == SeverityLevel.LOW:
                base_score -= 0.05

        # 根据指标调整分数
        completeness = report.metrics.get('completeness_rate', 1.0)
        duplicate_ratio = report.metrics.get('duplicate_ratio', 0.0)

        # 综合计算
        final_score = base_score * completeness * (1 - duplicate_ratio * 0.5)
        final_score = max(0.0, min(1.0, final_score))

        return final_score

    def _determine_quality_level(self, score: float) -> QualityLevel:
        """确定质量等级"""
        if score >= 0.95:
            return QualityLevel.EXCELLENT
        elif score >= 0.85:
            return QualityLevel.GOOD
        elif score >= 0.70:
            return QualityLevel.FAIR
        elif score >= 0.50:
            return QualityLevel.POOR
        else:
            return QualityLevel.UNACCEPTABLE

    # 问题处理函数
    def _handle_missing_values(self, df: pd.DataFrame, issue: QualityIssue):
        """处理缺失值"""
        for col in issue.affected_columns:
            if col not in df.columns:
                continue

            if df[col].dtype in ['float64', 'int64']:
                # 数值列：使用前向填充
                df[col].fillna(method='ffill', inplace=True)
                df[col].fillna(method='bfill', inplace=True)
            else:
                # 字符串列：使用默认值
                df[col].fillna('UNKNOWN', inplace=True)

    def _handle_duplicate_rows(self, df: pd.DataFrame, issue: QualityIssue):
        """处理重复行"""
        df.drop_duplicates(inplace=True)

    def _handle_price_logic_errors(self, df: pd.DataFrame, issue: QualityIssue):
        """处理价格逻辑错误"""
        if 'open' in df.columns and 'high' in df.columns and 'low' in df.columns and 'close' in df.columns:
            # 修正价格逻辑：确保 low <= high
            mask = df['low'] > df['high']
            if mask.any():
                df.loc[mask, ['low', 'high']] = df.loc[mask, ['high', 'low']].values

            # 确保价格在合理范围内
            for price_col in ['open', 'high', 'low', 'close']:
                if price_col in df.columns:
                    # 价格不能为负数
                    df.loc[df[price_col] < 0, price_col] = np.nan

    def _handle_outliers(self, df: pd.DataFrame, issue: QualityIssue):
        """处理异常值"""
        for col in issue.affected_columns:
            if col not in df.columns:
                continue

            # 使用IQR方法处理异常值
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 3 * IQR
            upper_bound = Q3 + 3 * IQR

            # 将异常值替换为边界值
            df.loc[df[col] < lower_bound, col] = lower_bound
            df.loc[df[col] > upper_bound, col] = upper_bound

    def _handle_invalid_format(self, df: pd.DataFrame, issue: QualityIssue):
        """处理无效格式"""
        # 格式问题的处理较为复杂，这里只是标记
        pass

    def _handle_negative_values(self, df: pd.DataFrame, issue: QualityIssue):
        """处理负数值"""
        for col in issue.affected_columns:
            if col in df.columns and df[col].dtype in ['float64', 'int64']:
                df.loc[df[col] < 0, col] = 0

    def generate_quality_report(self, report: QualityReport, save_path: Optional[Path] = None) -> Dict[str, Any]:
        """生成质量报告摘要"""
        summary = {
            'basic_info': {
                'api_name': report.api_name,
                'symbol': report.symbol,
                'date_range': report.date_range,
                'total_records': report.total_records,
                'generated_at': report.generated_at.isoformat()
            },
            'quality_assessment': {
                'score': report.quality_score,
                'level': report.quality_level.value,
                'grade': self._get_quality_grade(report.quality_score)
            },
            'issues_summary': {
                'total_issues': len(report.issues),
                'critical_issues': len([i for i in report.issues if i.severity == SeverityLevel.CRITICAL]),
                'high_issues': len([i for i in report.issues if i.severity == SeverityLevel.HIGH]),
                'medium_issues': len([i for i in report.issues if i.severity == SeverityLevel.MEDIUM]),
                'low_issues': len([i for i in report.issues if i.severity == SeverityLevel.LOW])
            },
            'detailed_metrics': report.metrics,
            'issues_details': [
                {
                    'id': issue.issue_id,
                    'type': issue.issue_type,
                    'severity': issue.severity.value,
                    'description': issue.description,
                    'affected_rows_count': len(issue.affected_rows),
                    'affected_columns': issue.affected_columns,
                    'auto_fixable': issue.auto_fixable,
                    'suggested_fix': issue.suggested_fix
                }
                for issue in report.issues
            ],
            'processing_info': {
                'processing_time': report.processing_time,
                'auto_fix_enabled': self.enable_auto_fix
            }
        }

        # 保存报告
        if save_path:
            save_path = Path(save_path)
            save_path.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = save_path / f"quality_report_{report.api_name}_{timestamp}.json"

            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)

            logger.info(f"质量报告已保存: {report_file}")

        return summary

    def _get_quality_grade(self, score: float) -> str:
        """获取质量等级"""
        if score >= 0.95:
            return "A+"
        elif score >= 0.90:
            return "A"
        elif score >= 0.85:
            return "B+"
        elif score >= 0.80:
            return "B"
        elif score >= 0.75:
            return "C+"
        elif score >= 0.70:
            return "C"
        elif score >= 0.60:
            return "D"
        else:
            return "F"


# 便捷函数
def check_data_quality(df: pd.DataFrame, api_name: str, **kwargs) -> QualityReport:
    """便捷的数据质量检查函数"""
    manager = TushareQualityManager()
    return manager.check_data_quality(df, api_name, **kwargs)


def create_quality_manager(enable_auto_fix: bool = True) -> TushareQualityManager:
    """创建质量管理器"""
    return TushareQualityManager(enable_auto_fix=enable_auto_fix)


if __name__ == "__main__":
    # 示例用法
    import pandas as pd
    import numpy as np

    # 创建示例数据
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100, freq='D')

    data = {
        'ts_code': ['000001.SZ'] * 100,
        'trade_date': [d.strftime('%Y%m%d') for d in dates],
        'open': np.random.uniform(10, 20, 100),
        'high': np.random.uniform(10, 25, 100),
        'low': np.random.uniform(5, 20, 100),
        'close': np.random.uniform(10, 20, 100),
        'volume': np.random.uniform(1000000, 10000000, 100)
    }

    df = pd.DataFrame(data)

    # 引入一些质量问题
    df.loc[10, 'open'] = np.nan  # 缺失值
    df.loc[20:25, 'volume'] = -1000  # 负值
    df.loc[30, 'high'] = 5  # 价格逻辑错误（high < low）

    # 质量检查
    manager = TushareQualityManager(enable_auto_fix=True)
    report = manager.check_data_quality(df, 'daily')

    # 生成报告
    summary = manager.generate_quality_report(report, Path('quality_reports'))

    print(f"数据质量检查完成:")
    print(f"质量分数: {report.quality_score:.3f}")
    print(f"质量等级: {report.quality_level.value}")
    print(f"发现问题: {len(report.issues)} 个")

    for issue in report.issues[:5]:  # 显示前5个问题
        print(f"  - {issue.description} ({issue.severity.value})")