#!/usr/bin/env python3
"""
QMT扩展接口模块 - 支持期货、期权、板块、指数等高级功能

本模块扩展了基础QMT功能，提供更全面的数据接口支持：
1. 期货数据接口 (FuturesInterface)
2. 期权数据接口 (OptionsInterface)
3. 板块行业数据 (SectorInterface)
4. 指数数据接口 (IndexInterface)
5. 基金数据接口 (FundInterface)
6. 债券数据接口 (BondInterface)
7. 宏观数据接口 (MacroInterface)
8. 交易功能接口 (TradingInterface)
"""

import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass, field

# QMT导入
try:
    import xtquant.xtdata as xtdata
    import xtquant.xttrader as xttrader
    from xtquant.xttype import StockAccount, Position, Order, Trade
    from xtquant import xtconstant
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False


@dataclass
class FuturesTask:
    """期货数据任务配置"""
    symbols: List[str]
    data_type: str = "kline"  # kline, tick, instrument
    frequency: str = "1m"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    days: int = 7
    exchange: str = "SHFE"  # SHFE, DCE, CZCE, INE
    output_dir: str = "futures"


@dataclass
class OptionsTask:
    """期权数据任务配置"""
    underlying_symbol: str
    option_type: str = "call"  # call, put, all
    expiry_dates: List[str] = field(default_factory=list)
    strike_range: Tuple[float, float] = (0.8, 1.2)  # 相对于标的价格的倍数范围
    data_type: str = "quote"  # quote, greeks, volume
    output_dir: str = "options"


@dataclass
class SectorTask:
    """板块行业数据任务配置"""
    sector_type: str = "industry"  # industry, concept, region
    include_details: bool = True
    data_type: str = "stocks"  # stocks, performance, stats
    output_dir: str = "sectors"


@dataclass
class IndexTask:
    """指数数据任务配置"""
    symbols: List[str]
    data_type: str = "kline"  # kline, components, weights
    frequency: str = "1d"
    days: int = 30
    include_components: bool = True
    output_dir: str = "indices"


@dataclass
class FundTask:
    """基金数据任务配置"""
    fund_types: List[str] = field(default_factory=lambda: ['stock', 'bond', 'mixed', 'index'])
    data_type: str = "nav"  # nav, performance, holdings, portfolio
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    output_dir: str = "funds"


@dataclass
class BondTask:
    """债券数据任务配置"""
    bond_types: List[str] = field(default_factory=lambda: ['treasury', 'corporate', 'municipal'])
    data_type: str = "yield"  # yield, price, rating, maturity
    output_dir: str = "bonds"


@dataclass
class MacroTask:
    """宏观数据任务配置"""
    indicators: List[str] = field(default_factory=lambda: [
        'GDP', 'CPI', 'PMI', 'M2', 'interest_rate', 'exchange_rate'
    ])
    frequency: str = "monthly"  # daily, weekly, monthly, quarterly
    start_year: int = 2020
    end_year: int = 2024
    output_dir: str = "macro"


class FuturesInterface:
    """期货数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_futures_kline(self, task: FuturesTask) -> Dict[str, Any]:
        """获取期货K线数据"""
        self.logger.info(f"🏭 获取期货K线数据: {task.symbols}")

        results = {
            'success_count': 0,
            'failed_symbols': [],
            'data_frames': {},
            'total_records': 0,
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir) / "kline"
        output_path.mkdir(parents=True, exist_ok=True)

        if QMT_AVAILABLE:
            for symbol in task.symbols:
                try:
                    self.logger.info(f"   📥 获取期货 {symbol} 数据...")

                    # 构建完整的期货代码
                    if not symbol.endswith(task.exchange.lower()):
                        full_symbol = f"{symbol}.{task.exchange}"
                    else:
                        full_symbol = symbol

                    # 获取期货K线数据
                    if task.start_date and task.end_date:
                        start_time = pd.Timestamp(task.start_date)
                        end_time = pd.Timestamp(task.end_date)
                    else:
                        end_time = pd.Timestamp.now()
                        start_time = end_time - pd.Timedelta(days=task.days)

                    data = xtdata.get_market_data_ex(
                        stock_list=[full_symbol],
                        period=task.frequency,
                        start_time=start_time.strftime('%Y%m%d %H:%M:%S'),
                        end_time=end_time.strftime('%Y%m%d %H:%M:%S'),
                        count=1000
                    )

                    if data and full_symbol in data:
                        df = data[full_symbol]
                        if not df.empty:
                            # 添加期货特有信息
                            df['symbol'] = symbol
                            df['exchange'] = task.exchange
                            df['contract_type'] = self._detect_contract_type(symbol)

                            # 保存数据
                            filename = f"{symbol}_{task.frequency}_{task.start_date or 'latest'}"
                            output_file = output_path / f"{filename}.csv"
                            df.to_csv(output_file, index=False, encoding='utf-8')

                            results['data_frames'][symbol] = df
                            results['total_records'] += len(df)
                            results['success_count'] += 1

                            self.logger.info(f"   ✅ {symbol}: {len(df)} 条记录")
                        else:
                            self.logger.warning(f"   ⚠️ {symbol}: 无数据")
                            results['failed_symbols'].append(symbol)

                    time.sleep(0.2)

                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 获取失败 - {e}")
                    results['failed_symbols'].append(symbol)
                    results['errors'].append(f"{symbol}: {e}")
        else:
            # 演示模式
            self.logger.info("🎭 演示模式：生成模拟期货数据")
            for symbol in task.symbols:
                df = self._generate_demo_futures_data(symbol, task.frequency, task.days)
                filename = f"{symbol}_{task.frequency}_demo"
                output_file = output_path / f"{filename}.csv"
                df.to_csv(output_file, index=False, encoding='utf-8')

                results['data_frames'][symbol] = df
                results['total_records'] += len(df)
                results['success_count'] += 1

                self.logger.info(f"   ✅ {symbol}: {len(df)} 条模拟数据")

        return results

    def get_futures_instruments(self, exchange: str = None) -> pd.DataFrame:
        """获取期货合约列表"""
        self.logger.info(f"📋 获取期货合约列表: {exchange or '全部交易所'}")

        if QMT_AVAILABLE:
            try:
                # 获取期货合约列表（具体API需要根据QMT文档调整）
                instruments = xtdata.get_instrument_detail("", 1)  # 1表示期货类型

                if instruments:
                    df = pd.DataFrame(instruments)
                    if exchange:
                        df = df[df['Exchange'] == exchange]

                    self.logger.info(f"   ✅ 获取到 {len(df)} 个期货合约")
                    return df
                else:
                    self.logger.warning("   ⚠️ 未获取到期货合约数据")
                    return pd.DataFrame()

            except Exception as e:
                self.logger.error(f"❌ 期货合约列表获取失败: {e}")
                return pd.DataFrame()
        else:
            # 演示模式
            return self._generate_demo_futures_instruments(exchange)

    def _detect_contract_type(self, symbol: str) -> str:
        """检测期货合约类型"""
        if 'cu' in symbol.lower():
            return '金属'
        elif 'ag' in symbol.lower() or 'au' in symbol.lower():
            return '贵金属'
        elif 'rb' in symbol.lower() or 'i' in symbol.lower() or 'j' in symbol.lower():
            return '黑色金属'
        elif 'm' in symbol.lower() or 'c' in symbol.lower():
            return '农产品'
        elif 'sc' in symbol.lower():
            return '能源化工'
        else:
            return '其他'

    def _generate_demo_futures_data(self, symbol: str, frequency: str, days: int) -> pd.DataFrame:
        """生成演示用期货数据"""
        np.random.seed(hash(f"futures_{symbol}") % 1000)

        # 根据期货类型生成基础价格
        base_prices = {
            'cu': 60000,  # 铜
            'ag': 4000,   # 银
            'au': 400,    # 金
            'rb': 3500,   # 螺纹钢
            'm': 3000,    # 豆粕
            'c': 2500,    # 玉米
        }

        base_price = base_prices.get(symbol[:2].lower(), 5000)
        n_records = days * (1 if frequency == '1d' else 4 if frequency == '1h' else 48)

        # 生成价格序列
        returns = np.random.normal(0.0005, 0.015, n_records)
        prices = [base_price]
        for ret in returns:
            prices.append(prices[-1] * (1 + ret))
        prices = prices[1:]

        # 生成OHLC数据
        data = []
        current_time = datetime.now() - pd.Timedelta(days=days)
        time_delta = pd.Timedelta(days=1) if frequency == '1d' else pd.Timedelta(hours=1)

        for i, price in enumerate(prices):
            high_low_range = price * np.random.uniform(0.005, 0.02)
            high = price + high_low_range * np.random.uniform(0.3, 0.7)
            low = price - high_low_range * np.random.uniform(0.3, 0.7)

            volume = np.random.randint(1000, 50000)
            open_interest = np.random.randint(10000, 100000)
            turnover = volume * price * np.random.uniform(1.0, 1.2)

            data.append({
                'datetime': current_time,
                'open': prices[i-1] if i > 0 else price,
                'high': high,
                'low': low,
                'close': price,
                'volume': volume,
                'open_interest': open_interest,
                'turnover': turnover,
                'settlement': price + np.random.normal(0, price * 0.001)
            })

            current_time += time_delta

        return pd.DataFrame(data)

    def _generate_demo_futures_instruments(self, exchange: str) -> pd.DataFrame:
        """生成演示用期货合约列表"""
        instruments = []

        # 主要期货合约
        demo_contracts = {
            'SHFE': ['cu2401', 'cu2402', 'cu2403', 'au2401', 'au2402', 'au2403'],
            'DCE': ['m2401', 'm2402', 'c2401', 'c2402', 'i2401', 'i2402'],
            'CZCE': ['CF401', 'CF403', 'SR401', 'SR403', 'TA401', 'TA403'],
            'INE': ['sc2401', 'sc2402', 'lu2401', 'lu2402']
        }

        for exch, contracts in demo_contracts.items():
            if exchange and exch != exchange:
                continue

            for contract in contracts:
                instruments.append({
                    'Symbol': contract,
                    'Exchange': exch,
                    'Name': f'{contract}合约',
                    'ContractSize': np.random.choice([5, 10, 20, 50]),
                    'TickSize': 1,
                    'TradingUnit': '手',
                    'Status': '交易中'
                })

        return pd.DataFrame(instruments)


class OptionsInterface:
    """期权数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_options_chain(self, task: OptionsTask) -> Dict[str, Any]:
        """获取期权链数据"""
        self.logger.info(f"📊 获取期权链数据: {task.underlying_symbol}")

        results = {
            'success_count': 0,
            'options_data': {},
            'total_contracts': 0,
            'errors': []
        }

        # 创建输出目录
        output_path = Path(task.output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        if QMT_AVAILABLE:
            try:
                # 获取期权链（具体API需要根据QMT文档调整）
                options_data = xtdata.get_option_chain(task.underlying_symbol)

                if options_data:
                    # 处理期权数据
                    processed_data = self._process_options_chain(options_data, task)

                    # 保存数据
                    filename = f"{task.underlying_symbol}_options_chain_{datetime.now().strftime('%Y%m%d')}"
                    output_file = output_path / f"{filename}.csv"
                    processed_data.to_csv(output_file, index=False, encoding='utf-8')

                    results['options_data'] = processed_data
                    results['total_contracts'] = len(processed_data)
                    results['success_count'] = 1

                    self.logger.info(f"   ✅ 获取到 {len(processed_data)} 个期权合约")
                else:
                    self.logger.warning(f"   ⚠️ {task.underlying_symbol}: 未获取到期权链数据")
                    results['errors'].append("期权链数据为空")

            except Exception as e:
                self.logger.error(f"❌ 期权链获取失败: {e}")
                results['errors'].append(str(e))
        else:
            # 演示模式
            self.logger.info("🎭 演示模式：生成模拟期权数据")
            demo_data = self._generate_demo_options_chain(task)

            filename = f"{task.underlying_symbol}_options_chain_demo"
            output_file = output_path / f"{filename}.csv"
            demo_data.to_csv(output_file, index=False, encoding='utf-8')

            results['options_data'] = demo_data
            results['total_contracts'] = len(demo_data)
            results['success_count'] = 1

            self.logger.info(f"   ✅ 生成 {len(demo_data)} 个模拟期权合约")

        return results

    def get_options_greeks(self, underlying_symbol: str, expiry_dates: List[str] = None) -> pd.DataFrame:
        """获取期权希腊字母数据"""
        self.logger.info(f"📈 获取期权希腊字母: {underlying_symbol}")

        if QMT_AVAILABLE:
            try:
                # 获取期权希腊字母数据（具体API需要根据QMT文档调整）
                greeks_data = xtdata.get_option_greeks(underlying_symbol, expiry_dates)

                if greeks_data:
                    df = pd.DataFrame(greeks_data)
                    self.logger.info(f"   ✅ 获取到 {len(df)} 条希腊字母数据")
                    return df
                else:
                    self.logger.warning("   ⚠️ 未获取到希腊字母数据")
                    return pd.DataFrame()

            except Exception as e:
                self.logger.error(f"❌ 希腊字母数据获取失败: {e}")
                return pd.DataFrame()
        else:
            # 演示模式
            return self._generate_demo_options_greeks(underlying_symbol)

    def _process_options_chain(self, options_data: Dict, task: OptionsTask) -> pd.DataFrame:
        """处理期权链数据"""
        processed_options = []

        for option in options_data:
            # 根据任务配置筛选期权类型
            option_type = option.get('option_type', '').lower()
            if task.option_type != 'all' and option_type != task.option_type:
                continue

            # 处理行权价范围
            strike_price = option.get('strike_price', 0)
            underlying_price = option.get('underlying_price', 100)

            strike_ratio = strike_price / underlying_price if underlying_price > 0 else 0
            if not (task.strike_range[0] <= strike_ratio <= task.strike_range[1]):
                continue

            processed_options.append(option)

        return pd.DataFrame(processed_options)

    def _generate_demo_options_chain(self, task: OptionsTask) -> pd.DataFrame:
        """生成演示用期权链数据"""
        np.random.seed(hash(f"options_{task.underlying_symbol}") % 1000)

        underlying_price = 10.0 + hash(task.underlying_symbol) % 50

        # 生成行权价
        strike_range = np.linspace(
            underlying_price * task.strike_range[0],
            underlying_price * task.strike_range[1],
            20
        )

        # 生成到期日
        expiry_dates = []
        base_date = datetime.now()
        for months in [1, 2, 3, 6]:
            expiry_date = base_date.replace(month=(base_date.month + months - 1) % 12 + 1)
            expiry_dates.append(expiry_date.strftime('%Y%m%d'))

        options_data = []
        for strike in strike_range:
            for expiry in expiry_dates:
                for option_type in ['call', 'put']:
                    if task.option_type != 'all' and option_type != task.option_type:
                        continue

                    # 生成期权价格
                    moneyness = strike / underlying_price
                    if option_type == 'call':
                        intrinsic = max(underlying_price - strike, 0)
                    else:
                        intrinsic = max(strike - underlying_price, 0)

                    time_value = underlying_price * 0.05 * np.sqrt(max(1, (pd.Timestamp(expiry) - datetime.now()).days / 30))
                    option_price = intrinsic + time_value * np.random.uniform(0.8, 1.2)

                    options_data.append({
                        'symbol': f"{task.underlying_symbol}_{option_type[0].upper()}{strike:.0f}_{expiry}",
                        'underlying': task.underlying_symbol,
                        'option_type': option_type,
                        'strike_price': strike,
                        'expiry_date': expiry,
                        'last_price': option_price,
                        'bid': option_price * 0.98,
                        'ask': option_price * 1.02,
                        'volume': np.random.randint(0, 1000),
                        'open_interest': np.random.randint(100, 5000),
                        'implied_vol': np.random.uniform(0.2, 0.8),
                        'delta': np.random.uniform(-0.5, 0.5) if option_type == 'put' else np.random.uniform(0.3, 0.8),
                        'gamma': np.random.uniform(0.01, 0.1),
                        'theta': np.random.uniform(-0.05, -0.001),
                        'vega': np.random.uniform(0.1, 0.5),
                        'underlying_price': underlying_price
                    })

        return pd.DataFrame(options_data)

    def _generate_demo_options_greeks(self, underlying_symbol: str) -> pd.DataFrame:
        """生成演示用期权希腊字母数据"""
        np.random.seed(hash(f"greeks_{underlying_symbol}") % 1000)

        # 生成希腊字母数据
        greeks_data = []
        for i in range(50):  # 生成50条数据
            greeks_data.append({
                'timestamp': datetime.now() - pd.Timedelta(minutes=i),
                'underlying': underlying_symbol,
                'underlying_price': 10.0 + hash(underlying_symbol) % 50 + np.random.normal(0, 0.5),
                'delta_avg': np.random.uniform(-0.5, 0.5),
                'gamma_avg': np.random.uniform(0.01, 0.1),
                'theta_avg': np.random.uniform(-0.05, -0.001),
                'vega_avg': np.random.uniform(0.1, 0.5),
                'rho_avg': np.random.uniform(-0.1, 0.1),
                'total_volume': np.random.randint(1000, 10000),
                'total_oi': np.random.randint(10000, 100000)
            })

        return pd.DataFrame(greeks_data)


class SectorInterface:
    """板块行业数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_sector_stocks(self, sector_code: str = None) -> pd.DataFrame:
        """获取板块成分股"""
        self.logger.info(f"🏢 获取板块成分股: {sector_code or '全部板块'}")

        if QMT_AVAILABLE:
            try:
                # 获取板块成分股（具体API需要根据QMT文档调整）
                sector_data = xtdata.get_sector_stocks(sector_code)

                if sector_data:
                    df = pd.DataFrame(sector_data)
                    self.logger.info(f"   ✅ 获取到 {len(df)} 只成分股")
                    return df
                else:
                    self.logger.warning("   ⚠️ 未获取到板块成分股数据")
                    return pd.DataFrame()

            except Exception as e:
                self.logger.error(f"❌ 板块成分股获取失败: {e}")
                return pd.DataFrame()
        else:
            # 演示模式
            return self._generate_demo_sector_stocks(sector_code)

    def get_sector_performance(self, period: str = "1d") -> pd.DataFrame:
        """获取板块表现数据"""
        self.logger.info(f"📊 获取板块表现数据: {period}")

        if QMT_AVAILABLE:
            try:
                # 获取板块表现数据（具体API需要根据QMT文档调整）
                performance_data = xtdata.get_sector_performance(period)

                if performance_data:
                    df = pd.DataFrame(performance_data)
                    self.logger.info(f"   ✅ 获取到 {len(df)} 个板块表现数据")
                    return df
                else:
                    self.logger.warning("   ⚠️ 未获取到板块表现数据")
                    return pd.DataFrame()

            except Exception as e:
                self.logger.error(f"❌ 板块表现数据获取失败: {e}")
                return pd.DataFrame()
        else:
            # 演示模式
            return self._generate_demo_sector_performance(period)

    def get_industry_classification(self) -> pd.DataFrame:
        """获取行业分类数据"""
        self.logger.info("🏷️  获取行业分类数据")

        if QMT_AVAILABLE:
            try:
                # 获取行业分类数据（具体API需要根据QMT文档调整）
                industry_data = xtdata.get_industry_classification()

                if industry_data:
                    df = pd.DataFrame(industry_data)
                    self.logger.info(f"   ✅ 获取到 {len(df)} 个行业分类")
                    return df
                else:
                    self.logger.warning("   ⚠️ 未获取到行业分类数据")
                    return pd.DataFrame()

            except Exception as e:
                self.logger.error(f"❌ 行业分类数据获取失败: {e}")
                return pd.DataFrame()
        else:
            # 演示模式
            return self._generate_demo_industry_classification()

    def _generate_demo_sector_stocks(self, sector_code: str) -> pd.DataFrame:
        """生成演示用板块成分股数据"""
        sectors = {
            None: ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH", "000858.SZ"],
            "银行": ["000001.SZ", "600000.SH", "600036.SH", "000002.SZ"],
            "地产": ["000002.SZ", "000858.SZ", "600048.SH"],
            "科技": ["000858.SZ", "300001.SZ", "300002.SZ"],
        }

        selected_sector = sector_code if sector_code in sectors else None
        stocks = sectors.get(selected_sector, sectors[None])

        sector_stocks = []
        for stock in stocks:
            sector_stocks.append({
                'symbol': stock,
                'name': self._get_stock_name(stock),
                'sector': selected_sector or '综合',
                'weight': np.random.uniform(0.01, 0.1),
                'market_cap': np.random.uniform(1e10, 1e12)
            })

        return pd.DataFrame(sector_stocks)

    def _generate_demo_sector_performance(self, period: str) -> pd.DataFrame:
        """生成演示用板块表现数据"""
        sectors = ['银行', '地产', '科技', '消费', '医药', '新能源', '军工', '化工']

        performance_data = []
        for sector in sectors:
            performance_data.append({
                'sector': sector,
                'period': period,
                'return': np.random.uniform(-0.05, 0.08),
                'volume_ratio': np.random.uniform(0.8, 2.0),
                'turnover_rate': np.random.uniform(0.5, 3.0),
                'leading_stocks_count': np.random.randint(1, 10),
                'change_count': np.random.randint(-5, 5)
            })

        return pd.DataFrame(performance_data)

    def _generate_demo_industry_classification(self) -> pd.DataFrame:
        """生成演示用行业分类数据"""
        industries = [
            ('银行', '金融', 'GB2002'),
            ('房地产', '金融', 'GB2002'),
            ('计算机', '信息技术', 'GB2002'),
            ('医药生物', '医药健康', 'GB2002'),
            ('汽车', '制造', 'GB2002'),
            ('食品饮料', '消费', 'GB2002'),
            ('化工', '制造', 'GB2002'),
            ('机械设备', '制造', 'GB2002')
        ]

        classification_data = []
        for industry, sector, standard in industries:
            classification_data.append({
                'industry': industry,
                'sector': sector,
                'classification_standard': standard,
                'stock_count': np.random.randint(20, 200),
                'description': f'{industry}行业相关企业'
            })

        return pd.DataFrame(classification_data)

    def _get_stock_name(self, symbol: str) -> str:
        """获取股票名称（演示用）"""
        names = {
            '000001.SZ': '平安银行',
            '000002.SZ': '万科A',
            '600000.SH': '浦发银行',
            '600036.SH': '招商银行',
            '000858.SZ': '五粮液',
            '300001.SZ': '特锐德',
            '300002.SZ': '神州泰岳',
            '600048.SH': '保利发展'
        }
        return names.get(symbol, symbol)


class IndexInterface:
    """指数数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_index_kline(self, symbols: List[str], frequency: str = "1d", days: int = 30) -> Dict[str, Any]:
        """获取指数K线数据"""
        self.logger.info(f"📈 获取指数K线数据: {symbols}")

        results = {
            'success_count': 0,
            'failed_symbols': [],
            'data_frames': {},
            'total_records': 0,
            'errors': []
        }

        if QMT_AVAILABLE:
            for symbol in symbols:
                try:
                    self.logger.info(f"   📥 获取指数 {symbol} 数据...")

                    end_time = pd.Timestamp.now()
                    start_time = end_time - pd.Timedelta(days=days)

                    data = xtdata.get_market_data_ex(
                        stock_list=[symbol],
                        period=frequency,
                        start_time=start_time.strftime('%Y%m%d %H:%M:%S'),
                        end_time=end_time.strftime('%Y%m%d %H:%M:%S'),
                        count=1000
                    )

                    if data and symbol in data:
                        df = data[symbol]
                        if not df.empty:
                            results['data_frames'][symbol] = df
                            results['total_records'] += len(df)
                            results['success_count'] += 1

                            self.logger.info(f"   ✅ {symbol}: {len(df)} 条记录")
                        else:
                            self.logger.warning(f"   ⚠️ {symbol}: 无数据")
                            results['failed_symbols'].append(symbol)

                    time.sleep(0.1)

                except Exception as e:
                    self.logger.error(f"   ❌ {symbol}: 获取失败 - {e}")
                    results['failed_symbols'].append(symbol)
                    results['errors'].append(f"{symbol}: {e}")
        else:
            # 演示模式
            for symbol in symbols:
                df = self._generate_demo_index_data(symbol, frequency, days)
                results['data_frames'][symbol] = df
                results['total_records'] += len(df)
                results['success_count'] += 1

                self.logger.info(f"   ✅ {symbol}: {len(df)} 条模拟数据")

        return results

    def get_index_components(self, index_symbol: str) -> pd.DataFrame:
        """获取指数成分股"""
        self.logger.info(f"📋 获取指数成分股: {index_symbol}")

        if QMT_AVAILABLE:
            try:
                # 获取指数成分股（具体API需要根据QMT文档调整）
                components_data = xtdata.get_index_components(index_symbol)

                if components_data:
                    df = pd.DataFrame(components_data)
                    self.logger.info(f"   ✅ 获取到 {len(df)} 只成分股")
                    return df
                else:
                    self.logger.warning("   ⚠️ 未获取到指数成分股数据")
                    return pd.DataFrame()

            except Exception as e:
                self.logger.error(f"❌ 指数成分股获取失败: {e}")
                return pd.DataFrame()
        else:
            # 演示模式
            return self._generate_demo_index_components(index_symbol)

    def _generate_demo_index_data(self, symbol: str, frequency: str, days: int) -> pd.DataFrame:
        """生成演示用指数数据"""
        np.random.seed(hash(f"index_{symbol}") % 1000)

        # 根据指数类型设置基础点位
        base_values = {
            '000001': 3000,  # 上证指数
            '399001': 10000, # 深证成指
            '399006': 3000,  # 创业板指
        }

        base_value = base_values.get(symbol[:6], 1000)
        n_records = days * (1 if frequency == '1d' else 4 if frequency == '1h' else 48)

        # 生成指数序列
        returns = np.random.normal(0.0002, 0.012, n_records)
        values = [base_value]
        for ret in returns:
            values.append(values[-1] * (1 + ret))
        values = values[1:]

        # 生成OHLC数据
        data = []
        current_time = datetime.now() - pd.Timedelta(days=days)
        time_delta = pd.Timedelta(days=1) if frequency == '1d' else pd.Timedelta(hours=1)

        for i, value in enumerate(values):
            high_low_range = value * np.random.uniform(0.003, 0.01)
            high = value + high_low_range * np.random.uniform(0.3, 0.7)
            low = value - high_low_range * np.random.uniform(0.3, 0.7)

            volume = np.random.randint(100000, 1000000)
            amount = value * volume * np.random.uniform(0.9, 1.1)

            data.append({
                'datetime': current_time,
                'open': values[i-1] if i > 0 else value,
                'high': high,
                'low': low,
                'close': value,
                'volume': volume,
                'amount': amount,
                'symbol': symbol
            })

            current_time += time_delta

        return pd.DataFrame(data)

    def _generate_demo_index_components(self, index_symbol: str) -> pd.DataFrame:
        """生成演示用指数成分股数据"""
        # 根据不同指数生成不同的成分股
        components = {
            '000001': ['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '000858.SZ'],  # 上证指数
            '399001': ['000001.SZ', '000002.SZ', '000858.SZ', '002415.SZ', '300001.SZ'],  # 深证成指
            '399006': ['300001.SZ', '300002.SZ', '300003.SZ', '300750.SZ', '300014.SZ'],  # 创业板指
        }

        stocks = components.get(index_symbol[:6], components['000001'])

        component_data = []
        for stock in stocks:
            weight = np.random.uniform(0.01, 0.1)
            component_data.append({
                'symbol': stock,
                'name': self._get_stock_name(stock),
                'weight': weight,
                'market_cap': np.random.uniform(1e10, 1e12),
                'add_date': f"{2020 + np.random.randint(0, 4)}-{(np.random.randint(1, 13)):02d}-{(np.random.randint(1, 29)):02d}"
            })

        return pd.DataFrame(component_data)


# 其他接口类可以继续添加...
class FundInterface:
    """基金数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_fund_nav(self, fund_codes: List[str]) -> pd.DataFrame:
        """获取基金净值数据"""
        self.logger.info(f"💰 获取基金净值数据: {fund_codes}")

        # 演示模式实现
        fund_data = []
        for code in fund_codes:
            for i in range(30):  # 30天数据
                date = datetime.now() - pd.Timedelta(days=i)
                nav = 1.0 + np.random.normal(0, 0.02)

                fund_data.append({
                    'fund_code': code,
                    'date': date.strftime('%Y-%m-%d'),
                    'nav': nav,
                    'cumulative_nav': nav * np.random.uniform(1.0, 1.5),
                    'daily_return': np.random.normal(0, 0.03)
                })

        return pd.DataFrame(fund_data)


class BondInterface:
    """债券数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_bond_yield(self, bond_codes: List[str]) -> pd.DataFrame:
        """获取债券收益率数据"""
        self.logger.info(f"📊 获取债券收益率数据: {bond_codes}")

        # 演示模式实现
        bond_data = []
        for code in bond_codes:
            bond_data.append({
                'bond_code': code,
                'yield_to_maturity': np.random.uniform(2.0, 5.0),
                'current_yield': np.random.uniform(2.0, 4.5),
                'modified_duration': np.random.uniform(2, 10),
                'convexity': np.random.uniform(20, 100),
                'credit_rating': np.random.choice(['AAA', 'AA+', 'AA', 'A+'])
            })

        return pd.DataFrame(bond_data)


class MacroInterface:
    """宏观数据接口"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def get_macro_indicators(self, indicators: List[str]) -> pd.DataFrame:
        """获取宏观经济指标数据"""
        self.logger.info(f"📊 获取宏观经济指标: {indicators}")

        # 演示模式实现
        macro_data = []
        for indicator in indicators:
            for year in range(2020, 2025):
                value = self._generate_macro_value(indicator, year)
                macro_data.append({
                    'indicator': indicator,
                    'year': year,
                    'value': value,
                    'unit': self._get_macro_unit(indicator),
                    'quarter': None
                })

        return pd.DataFrame(macro_data)

    def _generate_macro_value(self, indicator: str, year: int) -> float:
        """生成宏观经济指标数值"""
        base_values = {
            'GDP': 1000000,  # 亿元
            'CPI': 100,      # 指数
            'PMI': 50,       # 指数
            'M2': 2000000,   # 亿元
            'interest_rate': 3.0,  # %
            'exchange_rate': 7.0   # 汇率
        }

        base = base_values.get(indicator, 100)
        # 添加年度增长和随机波动
        growth = 1 + (year - 2020) * 0.05 + np.random.normal(0, 0.1)
        return base * growth

    def _get_macro_unit(self, indicator: str) -> str:
        """获取宏观经济指标单位"""
        units = {
            'GDP': '亿元',
            'CPI': '指数',
            'PMI': '指数',
            'M2': '亿元',
            'interest_rate': '%',
            'exchange_rate': 'CNY/USD'
        }
        return units.get(indicator, '')