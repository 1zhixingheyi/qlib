#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多数据源配置文件
支持AKShare、Tushare、Baostock等多种数据源的配置管理

Date: 2025-12-10
"""

# 数据源优先级配置
DATA_SOURCE_PRIORITY = {
    "stock_daily": ["tushare", "akshare", "baostock"],
    "stock_realtime": ["akshare", "tushare"],
    "index_data": ["akshare", "tushare"],
    "financial_data": ["tushare", "akshare"],
}

# Tushare配置
TUSHARE_CONFIG = {
    "enabled": True,
    "token": "",  # 需要在.env文件中配置 TUSHARE_TOKEN
    "api_url": "http://api.tushare.pro",
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 1,
    "rate_limit": {
        "requests_per_minute": 120,  # 免费用户限制
        "requests_per_day": 10000,
    }
}

# Baostock配置
BAOSTOCK_CONFIG = {
    "enabled": True,
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 1,
}

# AKShare配置（优化版）
AKSHARE_CONFIG = {
    "enabled": True,
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 1,
    "use_proxy": False,  # 默认不使用代理
    "fallback_sources": True,  # 启用备用数据源
    "avoid_eastmoney": False,  # 是否避开东方财富网
}

# 数据源切换策略
FALLBACK_STRATEGY = {
    "enable_auto_fallback": True,
    "retry_count": 3,
    "cache_enabled": True,
    "cache_ttl": 3600,  # 缓存1小时
}

# 本地缓存配置
LOCAL_CACHE_CONFIG = {
    "enabled": True,
    "cache_dir": "data_cache",
    "format": "parquet",  # parquet, csv, json
    "compression": "snappy",
}

# 代理配置
PROXY_CONFIG = {
    "enabled": False,
    "http_proxy": "",
    "https_proxy": "",
    "bypass_domains": [
        "akshare.akfamily.xyz",
        "tushare.pro",
        "baostock.com"
    ]
}