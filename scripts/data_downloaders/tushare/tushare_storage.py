#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tushare数据存储和缓存管理器
提供高效的数据存储、检索、压缩和版本管理功能

Author: Claude Code Assistant
Date: 2025-01-11
Version: 2.0
"""

import hashlib
import json
import os
import shutil
import sqlite3
import time
import zlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Union, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import pickle
import threading

import pandas as pd
import numpy as np
try:
    import pyarrow as pa
    import pyarrow.parquet as pq
    PYARROW_AVAILABLE = True
except ImportError:
    PYARROW_AVAILABLE = False

try:
    import fastparquet
    FASTPARQUET_AVAILABLE = True
except ImportError:
    FASTPARQUET_AVAILABLE = False

try:
    import tables as tb
    TABLES_AVAILABLE = True
except ImportError:
    TABLES_AVAILABLE = False

from loguru import logger
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))


class StorageFormat(Enum):
    """存储格式枚举"""
    PARQUET = "parquet"
    CSV = "csv"
    HDF5 = "hdf5"
    PICKLE = "pickle"
    FEATHER = "feather"


class CompressionType(Enum):
    """压缩类型枚举"""
    NONE = "none"
    GZIP = "gzip"
    SNAPPY = "snappy"
    BROTLI = "brotli"
    LZ4 = "lz4"


@dataclass
class StorageConfig:
    """存储配置"""
    base_dir: Union[str, Path] = "tushare_storage"
    default_format: StorageFormat = StorageFormat.CSV  # 改为CSV格式，避免依赖问题
    default_compression: CompressionType = CompressionType.GZIP
    enable_compression: bool = True
    enable_caching: bool = True
    cache_size_mb: int = 1024
    enable_versioning: bool = True
    max_versions: int = 5
    enable_data_validation: bool = True
    enable_checksum: bool = True
    auto_cleanup_days: int = 30
    partition_by_date: bool = True
    partition_by_symbol: bool = True


@dataclass
class DataMetadata:
    """数据元信息"""
    file_path: str
    api_name: str
    symbol: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    record_count: int = 0
    file_size: int = 0
    checksum: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    version: int = 1
    format: str = ""
    compression: str = ""
    tags: List[str] = field(default_factory=list)
    quality_score: float = 1.0


class DataCache:
    """内存数据缓存"""

    def __init__(self, max_size_mb: int = 1024):
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.cache: Dict[str, Tuple[pd.DataFrame, float, int]] = {}  # key: (data, timestamp, access_count)
        self.access_order: List[str] = []
        self.lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[pd.DataFrame]:
        """获取缓存数据"""
        with self.lock:
            if key in self.cache:
                data, timestamp, access_count = self.cache[key]
                # 检查数据是否过期（1小时）
                if time.time() - timestamp < 3600:
                    self.cache[key] = (data, timestamp, access_count + 1)
                    self._update_access_order(key)
                    self.hits += 1
                    return data
                else:
                    # 数据过期，删除
                    del self.cache[key]
                    self.access_order.remove(key)

            self.misses += 1
            return None

    def put(self, key: str, data: pd.DataFrame):
        """存储数据到缓存"""
        with self.lock:
            # 估算数据大小
            data_size = data.memory_usage(deep=True).sum()
            if data_size > self.max_size_bytes:
                logger.warning(f"数据太大，无法缓存: {data_size} bytes")
                return

            # 清理空间
            self._ensure_space(data_size)

            # 存储数据
            self.cache[key] = (data, time.time(), 1)
            self.access_order.append(key)

    def _update_access_order(self, key: str):
        """更新访问顺序"""
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)

    def _ensure_space(self, required_size: int):
        """确保有足够空间"""
        current_size = self._get_total_size()

        while current_size + required_size > self.max_size_bytes and self.cache:
            # 使用LRU策略删除最久未访问的数据
            lru_key = self.access_order[0]
            del self.cache[lru_key]
            self.access_order.pop(0)
            current_size = self._get_total_size()

    def _get_total_size(self) -> int:
        """获取缓存总大小"""
        total = 0
        for data, _, _ in self.cache.values():
            total += data.memory_usage(deep=True).sum()
        return total

    def clear(self):
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.access_order.clear()

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        with self.lock:
            return {
                'size_mb': self._get_total_size() / (1024 * 1024),
                'items': len(self.cache),
                'hits': self.hits,
                'misses': self.misses,
                'hit_rate': self.hits / (self.hits + self.misses) if (self.hits + self.misses) > 0 else 0
            }


class DatabaseManager:
    """数据库管理器（SQLite）"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_database()

    def _init_database(self):
        """初始化数据库"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 创建元数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT UNIQUE NOT NULL,
                    api_name TEXT NOT NULL,
                    symbol TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    record_count INTEGER,
                    file_size INTEGER,
                    checksum TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    version INTEGER,
                    format TEXT,
                    compression TEXT,
                    tags TEXT,
                    quality_score REAL
                )
            ''')

            # 创建缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cache_index (
                    key TEXT PRIMARY KEY,
                    file_path TEXT,
                    created_at TEXT,
                    accessed_at TEXT,
                    access_count INTEGER
                )
            ''')

            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_metadata_api_symbol ON metadata(api_name, symbol)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_metadata_dates ON metadata(start_date, end_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_metadata_created ON metadata(created_at)')

            conn.commit()
            conn.close()

    def save_metadata(self, metadata: DataMetadata):
        """保存元数据"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT OR REPLACE INTO metadata
                (file_path, api_name, symbol, start_date, end_date, record_count,
                 file_size, checksum, created_at, updated_at, version, format,
                 compression, tags, quality_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                metadata.file_path,
                metadata.api_name,
                metadata.symbol,
                metadata.start_date,
                metadata.end_date,
                metadata.record_count,
                metadata.file_size,
                metadata.checksum,
                metadata.created_at.isoformat(),
                metadata.updated_at.isoformat(),
                metadata.version,
                metadata.format,
                metadata.compression,
                json.dumps(metadata.tags),
                metadata.quality_score
            ))

            conn.commit()
            conn.close()

    def find_data(self, api_name: str, symbol: Optional[str] = None,
                 start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[DataMetadata]:
        """查找数据"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            query = "SELECT * FROM metadata WHERE api_name = ?"
            params = [api_name]

            if symbol:
                query += " AND symbol = ?"
                params.append(symbol)

            if start_date:
                query += " AND start_date <= ?"
                params.append(start_date)

            if end_date:
                query += " AND end_date >= ?"
                params.append(end_date)

            query += " ORDER BY created_at DESC, quality_score DESC"

            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()

            results = []
            for row in rows:
                metadata = DataMetadata(
                    file_path=row[1],
                    api_name=row[2],
                    symbol=row[3],
                    start_date=row[4],
                    end_date=row[5],
                    record_count=row[6],
                    file_size=row[7],
                    checksum=row[8],
                    created_at=datetime.fromisoformat(row[9]),
                    updated_at=datetime.fromisoformat(row[10]),
                    version=row[11],
                    format=row[12],
                    compression=row[13],
                    tags=json.loads(row[14]) if row[14] else [],
                    quality_score=row[15]
                )
                results.append(metadata)

            return results

    def cleanup_old_data(self, days: int = 30):
        """清理旧数据"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

            cursor.execute('''
                DELETE FROM metadata
                WHERE created_at < ? AND id NOT IN (
                    SELECT id FROM metadata
                    WHERE created_at < ?
                    ORDER BY quality_score DESC, created_at DESC
                    LIMIT 100
                )
            ''', (cutoff_date, cutoff_date))

            deleted_count = cursor.rowcount
            conn.commit()
            conn.close()

            logger.info(f"清理了 {deleted_count} 条旧数据记录")


class TushareStorageManager:
    """Tushare存储管理器"""

    def __init__(self, config: StorageConfig):
        # 处理字符串到枚举的转换
        if isinstance(config.default_format, str):
            config.default_format = StorageFormat(config.default_format)
        if isinstance(config.default_compression, str):
            config.default_compression = CompressionType(config.default_compression)

        self.config = config
        self.base_dir = Path(config.base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        self._create_directories()

        # 初始化组件
        self.cache = DataCache(config.cache_size_mb) if config.enable_caching else None
        self.db_manager = DatabaseManager(self.base_dir / "metadata.db")

        # 支持的格式检查
        self._check_format_support()

        # 压缩级别映射
        self.compression_levels = {
            CompressionType.NONE: None,
            CompressionType.GZIP: 6,
            CompressionType.SNAPPY: None,
            CompressionType.BROTLI: 4,
            CompressionType.LZ4: 4
        }

    def _create_directories(self):
        """创建目录结构"""
        directories = [
            "daily", "weekly", "monthly", "minute",  # 按频率
            "stock", "index", "fund", "derivative",   # 按类型
            "basic", "financial", "corporate", "market",  # 按内容
            "cache", "temp", "backup", "archive"     # 管理目录
        ]

        for dir_name in directories:
            (self.base_dir / dir_name).mkdir(exist_ok=True)

    def _check_format_support(self):
        """检查格式支持"""
        self.format_support = {
            StorageFormat.PARQUET: PYARROW_AVAILABLE or FASTPARQUET_AVAILABLE,
            StorageFormat.CSV: True,
            StorageFormat.HDF5: TABLES_AVAILABLE,
            StorageFormat.PICKLE: True,
            StorageFormat.FEATHER: PYARROW_AVAILABLE
        }

        if not self.format_support[self.config.default_format]:
            logger.warning(f"默认格式 {self.config.default_format} 不支持，切换到 CSV")
            self.config.default_format = StorageFormat.CSV

    def _get_file_path(self, api_name: str, symbol: Optional[str] = None,
                      date_range: Optional[Tuple[str, str]] = None,
                      format_type: Optional[StorageFormat] = None) -> Path:
        """生成文件路径"""
        if format_type is None:
            format_type = self.config.default_format

        # 基础目录
        if api_name in ["daily", "weekly", "monthly", "bar", "stk_mins"]:
            base_path = self.base_dir / "stock"
        elif api_name.startswith("index"):
            base_path = self.base_dir / "index"
        elif api_name.startswith("fund"):
            base_path = self.base_dir / "fund"
        elif api_name in ["stock_basic", "trade_cal", "concept", "industry"]:
            base_path = self.base_dir / "basic"
        elif api_name in ["income", "balancesheet", "cashflow", "fina_indicator"]:
            base_path = self.base_dir / "financial"
        else:
            base_path = self.base_dir / "market"

        # 按频率分类
        if api_name in ["daily", "daily_basic"]:
            base_path = base_path / "daily"
        elif api_name == "weekly":
            base_path = base_path / "weekly"
        elif api_name == "monthly":
            base_path = base_path / "monthly"
        elif api_name in ["bar", "stk_mins"]:
            base_path = base_path / "minute"

        # 按符号分区
        if self.config.partition_by_symbol and symbol:
            base_path = base_path / symbol.replace(".", "_")

        # 按日期分区
        if self.config.partition_by_date and date_range:
            start_date = date_range[0]
            year = start_date[:4]
            base_path = base_path / year

        base_path.mkdir(parents=True, exist_ok=True)

        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if symbol:
            filename = f"{api_name}_{symbol}_{timestamp}.{format_type.value}"
        else:
            filename = f"{api_name}_{timestamp}.{format_type.value}"

        return base_path / filename

    def save_data(self, df: pd.DataFrame, api_name: str, symbol: Optional[str] = None,
                 start_date: Optional[str] = None, end_date: Optional[str] = None,
                 format_type: Optional[StorageFormat] = None,
                 tags: Optional[List[str]] = None) -> Path:
        """保存数据"""
        if df.empty:
            raise ValueError("无法保存空数据框")

        if format_type is None:
            format_type = self.config.default_format

        if not self.format_support[format_type]:
            raise ValueError(f"不支持的格式: {format_type}")

        # 生成文件路径
        file_path = self._get_file_path(api_name, symbol, (start_date, end_date), format_type)

        # 数据验证
        if self.config.enable_data_validation:
            self._validate_data(df, api_name)

        # 计算校验和
        checksum = None
        if self.config.enable_checksum:
            checksum = self._calculate_checksum(df)

        # 保存数据
        if format_type == StorageFormat.PARQUET:
            self._save_parquet(df, file_path)
        elif format_type == StorageFormat.CSV:
            self._save_csv(df, file_path)
        elif format_type == StorageFormat.HDF5:
            self._save_hdf5(df, file_path)
        elif format_type == StorageFormat.PICKLE:
            self._save_pickle(df, file_path)
        elif format_type == StorageFormat.FEATHER:
            self._save_feather(df, file_path)

        # 获取文件大小
        file_size = file_path.stat().st_size

        # 创建元数据
        metadata = DataMetadata(
            file_path=str(file_path.relative_to(self.base_dir)),
            api_name=api_name,
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            record_count=len(df),
            file_size=file_size,
            checksum=checksum,
            format=format_type.value,
            compression=self.config.default_compression.value,
            tags=tags or [],
            updated_at=datetime.now()
        )

        # 保存元数据
        self.db_manager.save_metadata(metadata)

        # 缓存数据
        if self.cache:
            cache_key = self._generate_cache_key(api_name, symbol, start_date, end_date)
            self.cache.put(cache_key, df)

        logger.info(f"数据已保存: {file_path} ({len(df)} 条记录, {file_size / 1024 / 1024:.2f} MB)")
        return file_path

    def load_data(self, api_name: str, symbol: Optional[str] = None,
                 start_date: Optional[str] = None, end_date: Optional[str] = None,
                 use_cache: bool = True) -> Optional[pd.DataFrame]:
        """加载数据"""
        # 检查缓存
        if use_cache and self.cache:
            cache_key = self._generate_cache_key(api_name, symbol, start_date, end_date)
            cached_data = self.cache.get(cache_key)
            if cached_data is not None:
                logger.debug(f"从缓存加载数据: {cache_key}")
                return cached_data

        # 从数据库查找
        metadata_list = self.db_manager.find_data(api_name, symbol, start_date, end_date)

        if not metadata_list:
            logger.warning(f"未找到匹配的数据: {api_name}, {symbol}, {start_date}-{end_date}")
            return None

        # 选择最佳数据（按质量和时间）
        best_metadata = metadata_list[0]
        file_path = self.base_dir / best_metadata.file_path

        if not file_path.exists():
            logger.error(f"文件不存在: {file_path}")
            return None

        # 加载数据
        try:
            if best_metadata.format == "parquet":
                df = self._load_parquet(file_path)
            elif best_metadata.format == "csv":
                df = self._load_csv(file_path)
            elif best_metadata.format == "hdf5":
                df = self._load_hdf5(file_path)
            elif best_metadata.format == "pickle":
                df = self._load_pickle(file_path)
            elif best_metadata.format == "feather":
                df = self._load_feather(file_path)
            else:
                raise ValueError(f"不支持的格式: {best_metadata.format}")

            # 数据验证
            if self.config.enable_data_validation and best_metadata.checksum:
                if not self._verify_checksum(df, best_metadata.checksum):
                    logger.error(f"数据校验失败: {file_path}")
                    return None

            # 缓存数据
            if self.cache and use_cache:
                cache_key = self._generate_cache_key(api_name, symbol, start_date, end_date)
                self.cache.put(cache_key, df)

            logger.debug(f"数据加载成功: {file_path} ({len(df)} 条记录)")
            return df

        except Exception as e:
            logger.error(f"加载数据失败: {file_path}, 错误: {e}")
            return None

    def _generate_cache_key(self, api_name: str, symbol: Optional[str] = None,
                           start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
        """生成缓存键"""
        parts = [api_name]
        if symbol:
            parts.append(symbol)
        if start_date:
            parts.append(start_date)
        if end_date:
            parts.append(end_date)
        return "_".join(parts)

    def _validate_data(self, df: pd.DataFrame, api_name: str):
        """验证数据质量"""
        if df.empty:
            raise ValueError("数据框为空")

        # 检查必需列
        required_columns = self._get_required_columns(api_name)
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            raise ValueError(f"缺少必需列: {missing_columns}")

        # 检查数据类型
        for col, expected_type in self._get_column_types(api_name).items():
            if col in df.columns:
                try:
                    df[col] = df[col].astype(expected_type)
                except (ValueError, TypeError):
                    logger.warning(f"列 {col} 类型转换失败")

        # 检查重复数据
        if df.duplicated().any():
            logger.warning(f"数据中存在重复记录，去重前: {len(df)} 条")
            df.drop_duplicates(inplace=True)
            logger.info(f"去重后: {len(df)} 条记录")

    def _get_required_columns(self, api_name: str) -> List[str]:
        """获取必需列"""
        column_requirements = {
            "daily": ["ts_code", "trade_date", "open", "high", "low", "close", "vol"],
            "weekly": ["ts_code", "trade_date", "open", "high", "low", "close", "vol"],
            "monthly": ["ts_code", "trade_date", "open", "high", "low", "close", "vol"],
            "bar": ["ts_code", "trade_time", "open", "high", "low", "close", "vol"],
            "stock_basic": ["ts_code", "symbol", "name"],
            "fina_indicator": ["ts_code", "ann_date", "end_date"],
            "income": ["ts_code", "ann_date", "f_ann_date", "end_date"],
            "balancesheet": ["ts_code", "ann_date", "f_ann_date", "end_date"],
            "cashflow": ["ts_code", "ann_date", "f_ann_date", "end_date"]
        }
        return column_requirements.get(api_name, [])

    def _get_column_types(self, api_name: str) -> Dict[str, type]:
        """获取列类型映射"""
        type_mapping = {
            "daily": {
                "ts_code": "string",
                "trade_date": "string",
                "open": "float64",
                "high": "float64",
                "low": "float64",
                "close": "float64",
                "vol": "float64",
                "amount": "float64"
            },
            "stock_basic": {
                "ts_code": "string",
                "symbol": "string",
                "name": "string",
                "list_date": "string"
            }
        }
        return type_mapping.get(api_name, {})

    def _calculate_checksum(self, df: pd.DataFrame) -> str:
        """计算数据校验和"""
        # 使用MD5计算校验和
        data_string = df.to_string()
        return hashlib.md5(data_string.encode()).hexdigest()

    def _verify_checksum(self, df: pd.DataFrame, expected_checksum: str) -> bool:
        """验证校验和"""
        actual_checksum = self._calculate_checksum(df)
        return actual_checksum == expected_checksum

    # 格式特定的保存和加载方法
    def _save_parquet(self, df: pd.DataFrame, file_path: Path):
        """保存为Parquet格式"""
        compression_map = {
            CompressionType.NONE: None,
            CompressionType.SNAPPY: "snappy",
            CompressionType.GZIP: "gzip",
            CompressionType.BROTLI: "brotli",
            CompressionType.LZ4: "lz4"
        }

        compression = compression_map.get(self.config.default_compression, "snappy")

        if PYARROW_AVAILABLE:
            table = pa.Table.from_pandas(df)
            pq.write_table(
                table,
                file_path,
                compression=compression,
                write_statistics=True
            )
        elif FASTPARQUET_AVAILABLE:
            df.to_parquet(file_path, compression=compression, engine="fastparquet")
        else:
            raise ImportError("需要安装 pyarrow 或 fastparquet")

    def _load_parquet(self, file_path: Path) -> pd.DataFrame:
        """加载Parquet文件"""
        if PYARROW_AVAILABLE:
            table = pq.read_table(file_path)
            return table.to_pandas()
        elif FASTPARQUET_AVAILABLE:
            return pd.read_parquet(file_path, engine="fastparquet")
        else:
            raise ImportError("需要安装 pyarrow 或 fastparquet")

    def _save_csv(self, df: pd.DataFrame, file_path: Path):
        """保存为CSV格式"""
        df.to_csv(file_path, index=False, encoding='utf-8-sig')

    def _load_csv(self, file_path: Path) -> pd.DataFrame:
        """加载CSV文件"""
        return pd.read_csv(file_path, encoding='utf-8-sig')

    def _save_hdf5(self, df: pd.DataFrame, file_path: Path):
        """保存为HDF5格式"""
        if not TABLES_AVAILABLE:
            raise ImportError("需要安装 tables")

        compression_map = {
            CompressionType.NONE: None,
            CompressionType.GZIP: "gzip",
            CompressionType.BROTLI: "brotli",
            CompressionType.LZ4: "lzo"
        }

        compression = compression_map.get(self.config.default_compression, None)

        df.to_hdf(file_path, key='data', mode='w', complib=compression)

    def _load_hdf5(self, file_path: Path) -> pd.DataFrame:
        """加载HDF5文件"""
        if not TABLES_AVAILABLE:
            raise ImportError("需要安装 tables")

        return pd.read_hdf(file_path, key='data')

    def _save_pickle(self, df: pd.DataFrame, file_path: Path):
        """保存为Pickle格式"""
        with open(file_path, 'wb') as f:
            pickle.dump(df, f, protocol=pickle.HIGHEST_PROTOCOL)

    def _load_pickle(self, file_path: Path) -> pd.DataFrame:
        """加载Pickle文件"""
        with open(file_path, 'rb') as f:
            return pickle.load(f)

    def _save_feather(self, df: pd.DataFrame, file_path: Path):
        """保存为Feather格式"""
        if not PYARROW_AVAILABLE:
            raise ImportError("需要安装 pyarrow")

        df.to_feather(file_path)

    def _load_feather(self, file_path: Path) -> pd.DataFrame:
        """加载Feather文件"""
        if not PYARROW_AVAILABLE:
            raise ImportError("需要安装 pyarrow")

        return pd.read_feather(file_path)

    def get_storage_stats(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        total_size = 0
        file_count = 0

        for file_path in self.base_dir.rglob("*"):
            if file_path.is_file():
                total_size += file_path.stat().st_size
                file_count += 1

        cache_stats = self.cache.get_stats() if self.cache else {}

        return {
            'base_directory': str(self.base_dir),
            'total_files': file_count,
            'total_size_mb': total_size / 1024 / 1024,
            'default_format': self.config.default_format.value,
            'compression_enabled': self.config.enable_compression,
            'default_compression': self.config.default_compression.value,
            'cache_enabled': self.config.enable_caching,
            'cache_stats': cache_stats
        }

    def cleanup(self, days: Optional[int] = None):
        """清理存储"""
        if days is None:
            days = self.config.auto_cleanup_days

        # 清理数据库中的旧记录
        self.db_manager.cleanup_old_data(days)

        # 清理临时文件
        temp_dir = self.base_dir / "temp"
        if temp_dir.exists():
            for file_path in temp_dir.glob("*"):
                if file_path.is_file() and (datetime.now() - datetime.fromtimestamp(file_path.stat().st_mtime)).days > 1:
                    file_path.unlink()
                    logger.debug(f"删除临时文件: {file_path}")

        # 清理空目录
        for root, dirs, files in os.walk(self.base_dir, topdown=False):
            for dir_name in dirs:
                dir_path = Path(root) / dir_name
                try:
                    if not any(dir_path.iterdir()):
                        dir_path.rmdir()
                        logger.debug(f"删除空目录: {dir_path}")
                except OSError:
                    pass

        logger.info(f"清理完成 (保留 {days} 天数据)")

    def backup_data(self, backup_path: Union[str, Path], compress: bool = True):
        """备份数据"""
        backup_path = Path(backup_path)
        backup_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = backup_path / f"tushare_backup_{timestamp}"

        if compress:
            # 创建压缩备份
            import zipfile
            with zipfile.ZipFile(f"{backup_file}.zip", 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in self.base_dir.rglob("*"):
                    if file_path.is_file() and file_path.name != "metadata.db":
                        arcname = file_path.relative_to(self.base_dir)
                        zipf.write(file_path, arcname)

            logger.info(f"压缩备份完成: {backup_file}.zip")
        else:
            # 复制数据目录
            shutil.copytree(self.base_dir, backup_file, ignore=shutil.ignore_patterns('*.log'))
            logger.info(f"备份完成: {backup_file}")

    def restore_data(self, backup_file: Union[str, Path]):
        """恢复数据"""
        backup_file = Path(backup_file)

        if backup_file.suffix == '.zip':
            # 解压备份
            import zipfile
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                zipf.extractall(self.base_dir)
            logger.info(f"数据恢复完成: {backup_file}")
        else:
            # 复制备份目录
            shutil.copytree(backup_file, self.base_dir, dirs_exist_ok=True)
            logger.info(f"数据恢复完成: {backup_file}")


# 便捷函数
def create_storage_manager(base_dir: str = "tushare_storage") -> TushareStorageManager:
    """创建存储管理器"""
    config = StorageConfig(
        base_dir=base_dir,
        default_format=StorageFormat.PARQUET,
        default_compression=CompressionType.SNAPPY,
        enable_compression=True,
        enable_caching=True,
        cache_size_mb=1024
    )

    return TushareStorageManager(config)