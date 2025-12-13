# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

import abc
import time
import datetime
from pathlib import Path
from typing import List, Dict, Optional

import pandas as pd
import numpy as np
from loguru import logger

from data_collector.akshare.collector import AKShareCollector


class AKShareExtendedCollector(AKShareCollector):
    """
    AKShare扩展数据收集器

    包含更多的数据类型和接口：
    - 财务数据
    - 宏观数据
    - 期货数据
    - 资金流向数据
    - 股票基本信息
    - 研报数据
    - 新闻数据
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fundamental_data_cache = {}

    def get_fundamental_data(self, symbol: str, data_type: str = "financial") -> pd.DataFrame:
        """
        获取基本面数据

        Parameters
        ----------
        symbol: str
            股票代码
        data_type: str
            数据类型，支持:
            - financial: 财务报表数据
            - indicator: 财务指标数据
            - valuation: 估值数据
            - forecast: 预测数据

        Returns
        -------
        pd.DataFrame
            基本面数据
        """
        try:
            ak_symbol = self._convert_symbol_for_akshare(symbol)

            if data_type == "financial":
                # 财务报表数据
                return self._get_financial_statements(ak_symbol)
            elif data_type == "indicator":
                # 财务指标数据
                return self._get_financial_indicators(ak_symbol)
            elif data_type == "valuation":
                # 估值数据
                return self._get_valuation_data(ak_symbol)
            elif data_type == "forecast":
                # 预测数据
                return self._get_forecast_data(ak_symbol)
            else:
                raise ValueError(f"Unsupported fundamental data type: {data_type}")

        except Exception as e:
            logger.warning(f"Failed to get fundamental data for {symbol} ({data_type}): {e}")
            return pd.DataFrame()

    def _convert_symbol_for_akshare(self, symbol: str) -> str:
        """转换股票代码为AKShare格式"""
        if '.' in symbol:
            return symbol.split('.')[0]
        elif symbol.startswith(('sh', 'sz')):
            return symbol[2:]
        else:
            return symbol

    def _get_financial_statements(self, symbol: str) -> pd.DataFrame:
        """获取财务报表数据"""
        try:
            # 利润表
            income_df = ak.stock_financial_analysis_by_report_em(symbol=symbol)
            if income_df is not None and not income_df.empty:
                income_df['report_type'] = 'income'
                income_df['symbol'] = symbol

            # 资产负债表
            balance_df = ak.stock_balance_sheet_by_report_em(symbol=symbol)
            if balance_df is not None and not balance_df.empty:
                balance_df['report_type'] = 'balance'
                balance_df['symbol'] = symbol

            # 现金流量表
            cashflow_df = ak.stock_cash_flow_by_report_em(symbol=symbol)
            if cashflow_df is not None and not cashflow_df.empty:
                cashflow_df['report_type'] = 'cashflow'
                cashflow_df['symbol'] = symbol

            # 合并所有财务报表
            dfs = []
            if not income_df.empty:
                dfs.append(income_df)
            if not balance_df.empty:
                dfs.append(balance_df)
            if not cashflow_df.empty:
                dfs.append(cashflow_df)

            if dfs:
                return pd.concat(dfs, ignore_index=True)
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get financial statements for {symbol}: {e}")
            return pd.DataFrame()

    def _get_financial_indicators(self, symbol: str) -> pd.DataFrame:
        """获取财务指标数据"""
        try:
            # 主要财务指标
            indicator_df = ak.stock_financial_analysis_indicator(symbol=symbol)
            if indicator_df is not None and not indicator_df.empty:
                indicator_df['symbol'] = symbol
                return indicator_df
            else:
                return pd.DataFrame()
        except Exception as e:
            logger.warning(f"Failed to get financial indicators for {symbol}: {e}")
            return pd.DataFrame()

    def _get_valuation_data(self, symbol: str) -> pd.DataFrame:
        """获取估值数据"""
        try:
            # 获取实时数据中的估值信息
            df = ak.stock_zh_a_spot_em()
            stock_data = df[df['代码'] == symbol]
            if not stock_data.empty:
                return stock_data
            else:
                return pd.DataFrame()
        except Exception as e:
            logger.warning(f"Failed to get valuation data for {symbol}: {e}")
            return pd.DataFrame()

    def _get_forecast_data(self, symbol: str) -> pd.DataFrame:
        """获取预测数据"""
        try:
            # 业绩预告
            forecast_df = ak.stock_yjyg_em()
            if forecast_df is not None and not forecast_df.empty:
                stock_forecast = forecast_df[forecast_df['代码'] == symbol]
                if not stock_forecast.empty:
                    return stock_forecast
            return pd.DataFrame()
        except Exception as e:
            logger.warning(f"Failed to get forecast data for {symbol}: {e}")
            return pd.DataFrame()

    def get_macro_data(self, data_type: str = "gdp") -> pd.DataFrame:
        """
        获取宏观经济数据

        Parameters
        ----------
        data_type: str
            数据类型，支持:
            - gdp: GDP数据
            - cpi: CPI数据
            - pmi: PMI数据
            - m2: M2货币供应量
            - interest: 利率数据
            - exchange: 汇率数据

        Returns
        -------
        pd.DataFrame
            宏观数据
        """
        try:
            if data_type == "gdp":
                df = ak.macro_china_gdp()
            elif data_type == "cpi":
                df = ak.macro_china_cpi()
            elif data_type == "pmi":
                df = ak.macro_china_pmi()
            elif data_type == "m2":
                df = ak.macro_china_m2()
            elif data_type == "interest":
                df = ak.shibor_data()
            elif data_type == "exchange":
                df = ak.macro_china_usd_cny()
            else:
                raise ValueError(f"Unsupported macro data type: {data_type}")

            if df is not None and not df.empty:
                df['data_type'] = data_type
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get macro data ({data_type}): {e}")
            return pd.DataFrame()

    def get_futures_data(self, symbol: str = None) -> pd.DataFrame:
        """
        获取期货数据

        Parameters
        ----------
        symbol: str
            期货代码，如果为None则获取所有期货列表

        Returns
        -------
        pd.DataFrame
            期货数据
        """
        try:
            if symbol is None:
                # 获取期货主力合约列表
                df = ak.futures_zh_spot()
            else:
                # 获取特定期货的历史数据
                df = ak.futures_zh_daily(symbol=symbol)

            if df is not None and not df.empty:
                if symbol is not None:
                    df['symbol'] = symbol
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get futures data for {symbol}: {e}")
            return pd.DataFrame()

    def get_money_flow_data(self, symbol: str = None) -> pd.DataFrame:
        """
        获取资金流向数据

        Parameters
        ----------
        symbol: str
            股票代码，如果为None则获取市场整体资金流向

        Returns
        -------
        pd.DataFrame
            资金流向数据
        """
        try:
            if symbol is None:
                # 沪深两市资金流向
                df = ak.stock_hsgt_fund_flow_stock_em()
            else:
                # 个股资金流向
                ak_symbol = self._convert_symbol_for_akshare(symbol)
                df = ak.stock_individual_fund_flow_rank(indicator="个股")

            if df is not None and not df.empty:
                if symbol is not None:
                    # 筛选特定股票的资金流向数据
                    stock_flow = df[df['代码'] == ak_symbol]
                    if not stock_flow.empty:
                        stock_flow['symbol'] = symbol
                        return stock_flow
                    else:
                        return pd.DataFrame()
                else:
                    return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get money flow data for {symbol}: {e}")
            return pd.DataFrame()

    def get_stock_basic_info(self, symbol: str = None) -> pd.DataFrame:
        """
        获取股票基本信息

        Parameters
        ----------
        symbol: str
            股票代码，如果为None则获取所有股票基本信息

        Returns
        -------
        pd.DataFrame
            股票基本信息
        """
        try:
            if symbol is None:
                # 获取所有A股基本信息
                df = ak.stock_info_a_code_name()
            else:
                # 获取特定股票的详细信息
                ak_symbol = self._convert_symbol_for_akshare(symbol)
                df = ak.stock_individual_info_em(symbol=ak_symbol)

            if df is not None and not df.empty:
                if symbol is not None:
                    df['symbol'] = symbol
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get stock basic info for {symbol}: {e}")
            return pd.DataFrame()

    def get_research_report_data(self, keyword: str = None, limit: int = 50) -> pd.DataFrame:
        """
        获取研报数据

        Parameters
        ----------
        keyword: str
            搜索关键词
        limit: int
            获取数量限制

        Returns
        -------
        pd.DataFrame
            研报数据
        """
        try:
            # 获取东方财富研报
            df = ak.stock_report_research_em()
            if df is not None and not df.empty:
                if keyword:
                    # 根据关键词筛选
                    df = df[df['标题'].str.contains(keyword, na=False)]

                # 限制数量
                if len(df) > limit:
                    df = df.head(limit)

                df['data_type'] = 'research_report'
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get research report data: {e}")
            return pd.DataFrame()

    def get_news_data(self, keyword: str = None, limit: int = 100) -> pd.DataFrame:
        """
        获取新闻数据

        Parameters
        ----------
        keyword: str
            搜索关键词
        limit: int
            获取数量限制

        Returns
        -------
        pd.DataFrame
            新闻数据
        """
        try:
            # 获取财联社电报
            df = ak.stock_news_em()
            if df is not None and not df.empty:
                if keyword:
                    # 根据关键词筛选
                    df = df[df['内容'].str.contains(keyword, na=False)]

                # 限制数量
                if len(df) > limit:
                    df = df.head(limit)

                df['data_type'] = 'news'
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get news data: {e}")
            return pd.DataFrame()

    def get_industry_data(self, industry_name: str = None) -> pd.DataFrame:
        """
        获取行业数据

        Parameters
        ----------
        industry_name: str
            行业名称，如果为None则获取所有行业

        Returns
        -------
        pd.DataFrame
            行业数据
        """
        try:
            # 获取行业板块数据
            df = ak.stock_board_industry_name_em()
            if df is not None and not df.empty:
                if industry_name:
                    # 根据行业名称筛选
                    df = df[df['板块名称'].str.contains(industry_name, na=False)]

                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get industry data for {industry_name}: {e}")
            return pd.DataFrame()

    def get_concept_data(self, concept_name: str = None) -> pd.DataFrame:
        """
        获取概念板块数据

        Parameters
        ----------
        concept_name: str
            概念名称，如果为None则获取所有概念

        Returns
        -------
        pd.DataFrame
            概念板块数据
        """
        try:
            # 获取概念板块数据
            df = ak.stock_board_concept_name_em()
            if df is not None and not df.empty:
                if concept_name:
                    # 根据概念名称筛选
                    df = df[df['板块名称'].str.contains(concept_name, na=False)]

                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.warning(f"Failed to get concept data for {concept_name}: {e}")
            return pd.DataFrame()

    def download_extended_data(
        self,
        data_types: List[str] = None,
        symbols: List[str] = None,
        save_dir: str = None
    ):
        """
        下载扩展数据

        Parameters
        ----------
        data_types: List[str]
            数据类型列表，支持:
            - fundamental: 基本面数据
            - macro: 宏观数据
            - futures: 期货数据
            - money_flow: 资金流向
            - stock_info: 股票基本信息
            - research: 研报数据
            - news: 新闻数据
            - industry: 行业数据
            - concept: 概念数据
        symbols: List[str]
            股票代码列表（适用于基本面数据）
        save_dir: str
            保存目录
        """
        if data_types is None:
            data_types = ['fundamental', 'macro', 'money_flow']

        if save_dir is None:
            save_dir = self.save_dir

        save_path = Path(save_dir)
        save_path.mkdir(parents=True, exist_ok=True)

        for data_type in data_types:
            logger.info(f"Downloading {data_type} data...")
            self.sleep()

            try:
                if data_type == 'fundamental':
                    self._download_fundamental_data(symbols, save_path)
                elif data_type == 'macro':
                    self._download_macro_data(save_path)
                elif data_type == 'futures':
                    self._download_futures_data(save_path)
                elif data_type == 'money_flow':
                    self._download_money_flow_data(save_path)
                elif data_type == 'stock_info':
                    self._download_stock_info_data(symbols, save_path)
                elif data_type == 'research':
                    self._download_research_data(save_path)
                elif data_type == 'news':
                    self._download_news_data(save_path)
                elif data_type == 'industry':
                    self._download_industry_data(save_path)
                elif data_type == 'concept':
                    self._download_concept_data(save_path)
                else:
                    logger.warning(f"Unsupported data type: {data_type}")

                logger.info(f"Finished downloading {data_type} data")

            except Exception as e:
                logger.error(f"Failed to download {data_type} data: {e}")

    def _download_fundamental_data(self, symbols: List[str], save_path: Path):
        """下载基本面数据"""
        if symbols is None:
            symbols = self.get_instrument_list()[:10]  # 限制数量避免过多请求

        for symbol in symbols:
            self.sleep()
            df = self.get_fundamental_data(symbol, "financial")
            if not df.empty:
                file_path = save_path / f"fundamental_{symbol}.csv"
                df.to_csv(file_path, index=False)

            df = self.get_fundamental_data(symbol, "indicator")
            if not df.empty:
                file_path = save_path / f"indicator_{symbol}.csv"
                df.to_csv(file_path, index=False)

    def _download_macro_data(self, save_path: Path):
        """下载宏观数据"""
        macro_types = ['gdp', 'cpi', 'pmi', 'm2', 'interest', 'exchange']
        for macro_type in macro_types:
            self.sleep()
            df = self.get_macro_data(macro_type)
            if not df.empty:
                file_path = save_path / f"macro_{macro_type}.csv"
                df.to_csv(file_path, index=False)

    def _download_futures_data(self, save_path: Path):
        """下载期货数据"""
        self.sleep()
        df = self.get_futures_data()
        if not df.empty:
            file_path = save_path / "futures_list.csv"
            df.to_csv(file_path, index=False)

        # 下载主要期货品种的历史数据
        main_futures = ['IF2401', 'IC2401', 'IH2401', 'T2401']  # 股指期货和国债期货
        for future in main_futures:
            self.sleep()
            df = self.get_futures_data(future)
            if not df.empty:
                file_path = save_path / f"future_{future}.csv"
                df.to_csv(file_path, index=False)

    def _download_money_flow_data(self, save_path: Path):
        """下载资金流向数据"""
        self.sleep()
        df = self.get_money_flow_data()
        if not df.empty:
            file_path = save_path / "money_flow_market.csv"
            df.to_csv(file_path, index=False)

        # 下载主要股票的资金流向
        if hasattr(self, 'instrument_list') and self.instrument_list:
            sample_symbols = self.instrument_list[:20]  # 样本股票
            for symbol in sample_symbols:
                self.sleep()
                df = self.get_money_flow_data(symbol)
                if not df.empty:
                    file_path = save_path / f"money_flow_{symbol}.csv"
                    df.to_csv(file_path, index=False)

    def _download_stock_info_data(self, symbols: List[str], save_path: Path):
        """下载股票基本信息"""
        self.sleep()
        df = self.get_stock_basic_info()
        if not df.empty:
            file_path = save_path / "stock_basic_info.csv"
            df.to_csv(file_path, index=False)

        # 下载特定股票的详细信息
        if symbols is None:
            symbols = self.get_instrument_list()[:10]

        for symbol in symbols:
            self.sleep()
            df = self.get_stock_basic_info(symbol)
            if not df.empty:
                file_path = save_path / f"stock_detail_{symbol}.csv"
                df.to_csv(file_path, index=False)

    def _download_research_data(self, save_path: Path):
        """下载研报数据"""
        keywords = ['人工智能', '新能源', '医药', '消费', '金融']
        for keyword in keywords:
            self.sleep()
            df = self.get_research_report_data(keyword, limit=20)
            if not df.empty:
                file_path = save_path / f"research_{keyword}.csv"
                df.to_csv(file_path, index=False)

    def _download_news_data(self, save_path: Path):
        """下载新闻数据"""
        self.sleep()
        df = self.get_news_data(limit=100)
        if not df.empty:
            file_path = save_path / "news_latest.csv"
            df.to_csv(file_path, index=False)

    def _download_industry_data(self, save_path: Path):
        """下载行业数据"""
        self.sleep()
        df = self.get_industry_data()
        if not df.empty:
            file_path = save_path / "industry_list.csv"
            df.to_csv(file_path, index=False)

    def _download_concept_data(self, save_path: Path):
        """下载概念数据"""
        self.sleep()
        df = self.get_concept_data()
        if not df.empty:
            file_path = save_path / "concept_list.csv"
            df.to_csv(file_path, index=False)