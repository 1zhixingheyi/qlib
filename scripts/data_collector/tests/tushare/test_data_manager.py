#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试数据管理器
负责管理测试所需的数据集，包括真实测试数据的缓存和管理
遵循TDD原则，确保测试数据的完整性和一致性
"""

import pandas as pd
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import os
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TestDataManager:
    """测试数据管理器"""

    def __init__(self, data_dir: Optional[str] = None):
        """
        初始化测试数据管理器

        Args:
            data_dir: 数据存储目录
        """
        if data_dir is None:
            data_dir = Path(__file__).parent / "test_data"

        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

        # 初始化数据缓存
        self.cache_file = self.data_dir / "cache_metadata.json"
        self.db_file = self.data_dir / "test_data.db"
        self._init_database()
        self._load_cache()

    def _init_database(self):
        """初始化测试数据库"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                # 创建数据表
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS test_datasets (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT UNIQUE NOT NULL,
                        data_type TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        expires_at TIMESTAMP,
                        size_bytes INTEGER,
                        metadata TEXT,
                        is_active BOOLEAN DEFAULT 1
                    )
                """)

                # 创建数据内容表（使用JSON存储DataFrame）
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS test_data_content (
                        dataset_id INTEGER,
                        data_key TEXT,
                        data_content TEXT,
                        FOREIGN KEY (dataset_id) REFERENCES test_datasets (id)
                    )
                """)

                conn.commit()

        except Exception as e:
            logger.error(f"初始化测试数据库失败: {e}")

    def _load_cache(self):
        """加载缓存元数据"""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
            else:
                self.cache = {
                    'datasets': {},
                    'last_updated': None,
                    'version': '1.0'
                }
        except Exception as e:
            logger.warning(f"加载缓存失败，使用空缓存: {e}")
            self.cache = {
                'datasets': {},
                'last_updated': None,
                'version': '1.0'
            }

    def _save_cache(self):
        """保存缓存元数据"""
        try:
            self.cache['last_updated'] = datetime.now().isoformat()
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存缓存失败: {e}")

    def save_test_data(self, name: str, data: pd.DataFrame, data_type: str,
                      expires_days: int = 7, metadata: Optional[Dict] = None) -> bool:
        """
        保存测试数据

        Args:
            name: 数据集名称
            data: 数据DataFrame
            data_type: 数据类型
            expires_days: 过期天数
            metadata: 额外元数据

        Returns:
            是否保存成功
        """
        try:
            # 检查数据有效性
            if data is None or data.empty:
                logger.warning(f"数据为空，跳过保存: {name}")
                return False

            # 计算过期时间
            expires_at = datetime.now() + timedelta(days=expires_days)
            size_bytes = len(data.to_csv(index=False).encode('utf-8'))

            # 保存到数据库
            with sqlite3.connect(self.db_file) as conn:
                # 检查是否已存在
                cursor = conn.execute(
                    "SELECT id FROM test_datasets WHERE name = ?", (name,)
                )
                existing = cursor.fetchone()

                if existing:
                    # 更新现有记录
                    dataset_id = existing[0]
                    conn.execute("""
                        UPDATE test_datasets
                        SET data_type = ?, updated_at = CURRENT_TIMESTAMP,
                            expires_at = ?, size_bytes = ?, metadata = ?
                        WHERE name = ?
                    """, (data_type, expires_at, size_bytes, json.dumps(metadata or {}), name))

                    # 删除旧数据内容
                    conn.execute(
                        "DELETE FROM test_data_content WHERE dataset_id = ?",
                        (dataset_id,)
                    )
                else:
                    # 插入新记录
                    cursor = conn.execute("""
                        INSERT INTO test_datasets (name, data_type, expires_at, size_bytes, metadata)
                        VALUES (?, ?, ?, ?, ?)
                    """, (name, data_type, expires_at, size_bytes, json.dumps(metadata or {})))
                    dataset_id = cursor.lastrowid

                # 保存数据内容（分块保存以避免单个字段过大）
                # 这里简化处理，直接保存为JSON字符串
                data_json = data.to_json(orient='records', date_format='iso')
                conn.execute("""
                    INSERT INTO test_data_content (dataset_id, data_key, data_content)
                    VALUES (?, ?, ?)
                """, (dataset_id, 'main_data', data_json))

                conn.commit()

            # 更新缓存
            self.cache['datasets'][name] = {
                'data_type': data_type,
                'rows': len(data),
                'columns': list(data.columns),
                'created_at': datetime.now().isoformat(),
                'expires_at': expires_at.isoformat(),
                'size_bytes': size_bytes,
                'metadata': metadata or {}
            }
            self._save_cache()

            logger.info(f"成功保存测试数据: {name} ({len(data)} 行, {size_bytes:,} 字节)")
            return True

        except Exception as e:
            logger.error(f"保存测试数据失败: {name}, 错误: {e}")
            return False

    def load_test_data(self, name: str, force_refresh: bool = False) -> Optional[pd.DataFrame]:
        """
        加载测试数据

        Args:
            name: 数据集名称
            force_refresh: 是否强制刷新

        Returns:
            数据DataFrame或None
        """
        try:
            # 检查缓存
            if name in self.cache['datasets'] and not force_refresh:
                cache_info = self.cache['datasets'][name]
                expires_at = datetime.fromisoformat(cache_info['expires_at'])

                # 检查是否过期
                if datetime.now() < expires_at:
                    # 从数据库加载
                    with sqlite3.connect(self.db_file) as conn:
                        cursor = conn.execute("""
                            SELECT d.data_content
                            FROM test_data_content d
                            JOIN test_datasets t ON d.dataset_id = t.id
                            WHERE t.name = ? AND t.is_active = 1
                        """, (name,))

                        result = cursor.fetchone()
                        if result:
                            data_json = result[0]
                            df = pd.read_json(data_json, orient='records')
                            logger.info(f"从缓存加载测试数据: {name} ({len(df)} 行)")
                            return df
                        else:
                            logger.warning(f"缓存中找不到数据: {name}")
                else:
                    logger.info(f"测试数据已过期: {name}")
            else:
                logger.info(f"强制刷新测试数据: {name}" if force_refresh else f"缓存中无数据: {name}")

            return None

        except Exception as e:
            logger.error(f"加载测试数据失败: {name}, 错误: {e}")
            return None

    def list_available_data(self) -> Dict[str, Dict]:
        """
        列出所有可用的测试数据

        Returns:
            可用数据列表
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    SELECT name, data_type, created_at, updated_at, expires_at, size_bytes, metadata
                    FROM test_datasets
                    WHERE is_active = 1
                    ORDER BY updated_at DESC
                """)

                results = {}
                for row in cursor.fetchall():
                    name, data_type, created_at, updated_at, expires_at, size_bytes, metadata = row
                    results[name] = {
                        'data_type': data_type,
                        'created_at': created_at,
                        'updated_at': updated_at,
                        'expires_at': expires_at,
                        'size_bytes': size_bytes,
                        'metadata': json.loads(metadata) if metadata else {}
                    }

                return results

        except Exception as e:
            logger.error(f"列出测试数据失败: {e}")
            return {}

    def cleanup_expired_data(self) -> int:
        """
        清理过期的测试数据

        Returns:
            清理的数据集数量
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                # 标记过期数据为非活跃状态
                cursor = conn.execute("""
                    UPDATE test_datasets
                    SET is_active = 0
                    WHERE expires_at < CURRENT_TIMESTAMP AND is_active = 1
                """)

                cleaned_count = cursor.rowcount
                conn.commit()

                if cleaned_count > 0:
                    logger.info(f"清理了 {cleaned_count} 个过期数据集")

                    # 更新缓存
                    available_data = self.list_available_data()
                    self.cache['datasets'] = available_data
                    self._save_cache()

                return cleaned_count

        except Exception as e:
            logger.error(f"清理过期数据失败: {e}")
            return 0

    def get_cache_info(self) -> Dict[str, Any]:
        """
        获取缓存信息

        Returns:
            缓存信息字典
        """
        try:
            available_data = self.list_available_data()

            total_size = sum(info['size_bytes'] for info in available_data.values())
            total_datasets = len(available_data)

            # 按数据类型统计
            type_stats = {}
            for info in available_data.values():
                data_type = info['data_type']
                type_stats[data_type] = type_stats.get(data_type, 0) + 1

            return {
                'total_datasets': total_datasets,
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'cache_file': str(self.cache_file),
                'db_file': str(self.db_file),
                'last_updated': self.cache.get('last_updated'),
                'type_distribution': type_stats,
                'available_data': list(available_data.keys())
            }

        except Exception as e:
            logger.error(f"获取缓存信息失败: {e}")
            return {}

    def create_test_dataset_template(self) -> Dict[str, Any]:
        """
        创建测试数据集模板

        Returns:
            数据集模板
        """
        template = {
            'basic_info': {
                'name': 'stock_basic_test',
                'data_type': 'stock_basic',
                'description': '股票基础信息测试数据',
                'expires_days': 30,
                'expected_columns': ['ts_code', 'symbol', 'name', 'area', 'industry', 'market']
            },
            'daily_data': {
                'name': 'daily_data_test',
                'data_type': 'daily_data',
                'description': '日线数据测试样本',
                'expires_days': 7,
                'expected_columns': ['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'vol', 'amount']
            },
            'financial_data': {
                'name': 'financial_data_test',
                'data_type': 'financial_data',
                'description': '财务数据测试样本',
                'expires_days': 30,
                'expected_columns': ['ts_code', 'ann_date', 'end_date', 'pe', 'pb', 'ps', 'roe']
            },
            'board_data': {
                'name': 'dragon_tiger_test',
                'data_type': 'board_data',
                'description': '龙虎榜数据测试样本',
                'expires_days': 3,
                'expected_columns': ['ts_code', 'name', 'pct_change', 'reason', 'buy', 'sell']
            }
        }

        return template

    def validate_test_data(self, name: str, expected_schema: Dict[str, List[str]]) -> Dict[str, Any]:
        """
        验证测试数据格式

        Args:
            name: 数据集名称
            expected_schema: 期望的数据结构

        Returns:
            验证结果
        """
        validation_result = {
            'valid': False,
            'errors': [],
            'warnings': [],
            'data_info': {}
        }

        try:
            df = self.load_test_data(name)
            if df is None or df.empty:
                validation_result['errors'].append("数据为空或无法加载")
                return validation_result

            # 基本信息
            validation_result['data_info'] = {
                'rows': len(df),
                'columns': len(df.columns),
                'column_names': list(df.columns),
                'data_types': df.dtypes.to_dict()
            }

            # 验证期望的列
            for table_name, expected_columns in expected_schema.items():
                missing_columns = set(expected_columns) - set(df.columns)
                if missing_columns:
                    validation_result['errors'].append(f"缺少期望的列: {missing_columns}")

            # 检查数据质量
            null_ratio = df.isnull().sum() / len(df)
            high_null_columns = null_ratio[null_ratio > 0.5].index.tolist()
            if high_null_columns:
                validation_result['warnings'].append(f"高空值率的列: {high_null_columns}")

            # 检查重复数据
            duplicate_rows = df.duplicated().sum()
            if duplicate_rows > 0:
                validation_result['warnings'].append(f"发现 {duplicate_rows} 行重复数据")

            # 如果没有错误，标记为有效
            if not validation_result['errors']:
                validation_result['valid'] = True

        except Exception as e:
            validation_result['errors'].append(f"验证过程中出现异常: {e}")

        return validation_result


# 全局数据管理器实例
_test_data_manager = None

def get_test_data_manager() -> TestDataManager:
    """获取全局测试数据管理器实例"""
    global _test_data_manager
    if _test_data_manager is None:
        _test_data_manager = TestDataManager()
    return _test_data_manager