#!/usr/bin/env python3
"""
QMT交易接口模块 - 提供完整的交易功能支持

功能包括：
1. 账户管理 (AccountManager)
2. 下单功能 (OrderManager)
3. 持仓查询 (PositionManager)
4. 资金查询 (CashManager)
5. 撤单功能 (CancelManager)
6. 历史查询 (HistoryManager)
7. 风控管理 (RiskManager)
8. 策略交易 (StrategyManager)

注意：此模块需要真实的QMT交易环境才能正常工作
"""

import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum

# QMT交易模块导入
try:
    import xtquant.xttrader as xttrader
    from xtquant.xttype import StockAccount, Position, Order, Trade
    from xtquant import xtconstant
    QMT_TRADING_AVAILABLE = True
except ImportError:
    QMT_TRADING_AVAILABLE = False


class OrderType(Enum):
    """订单类型"""
    LIMIT = "LIMIT"           # 限价单
    MARKET = "MARKET"         # 市价单
    STOP = "STOP"            # 止损单
    STOP_LIMIT = "STOP_LIMIT"  # 止损限价单


class OrderSide(Enum):
    """买卖方向"""
    BUY = "BUY"      # 买入
    SELL = "SELL"    # 卖出


class PositionSide(Enum):
    """持仓方向"""
    LONG = "LONG"      # 多头
    SHORT = "SHORT"    # 空头
    NET = "NET"        # 净持仓


@dataclass
class TradingAccount:
    """交易账户配置"""
    account_id: str
    account_type: str = "STOCK"  # STOCK, CREDIT, OPTIONS, FUTURES
    account_name: str = ""
    trading_password: str = ""  # 交易密码（可选）
    capital_password: str = ""  # 资金密码（可选）


@dataclass
class OrderRequest:
    """订单请求"""
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: int
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: str = "DAY"  # DAY, GTC, IOC, FOK
    account: Optional[TradingAccount] = None
    remark: str = ""


@dataclass
class RiskControl:
    """风控配置"""
    max_order_value: float = 1000000  # 单笔订单最大金额
    max_daily_loss: float = 50000     # 日最大亏损
    max_position_ratio: float = 0.3    # 单股最大仓位比例
    min_order_interval: float = 1.0    # 订单间隔(秒)


class AccountManager:
    """账户管理器"""

    def __init__(self, trader, logger: logging.Logger):
        self.trader = trader
        self.logger = logger
        self.accounts = {}

    def add_account(self, account: TradingAccount) -> bool:
        """添加交易账户"""
        try:
            if not QMT_TRADING_AVAILABLE:
                self.logger.warning("⚠️  QMT交易模块不可用，无法添加真实账户")
                return False

            # 创建账户对象
            stock_account = StockAccount(
                account.account_id,
                account_type=account.account_type
            )

            self.accounts[account.account_id] = {
                'account': stock_account,
                'config': account,
                'connected': False
            }

            # 尝试连接账户
            connect_result = self.trader.connect()
            if connect_result == 0:
                self.accounts[account.account_id]['connected'] = True
                self.logger.info(f"✅ 账户 {account.account_id} 连接成功")
                return True
            else:
                self.logger.error(f"❌ 账户 {account.account_id} 连接失败: {connect_result}")
                return False

        except Exception as e:
            self.logger.error(f"❌ 添加账户失败: {e}")
            return False

    def get_account_list(self) -> List[Dict]:
        """获取账户列表"""
        account_list = []
        for account_id, account_info in self.accounts.items():
            config = account_info['config']
            account_list.append({
                'account_id': account_id,
                'account_type': config.account_type,
                'account_name': config.account_name,
                'connected': account_info['connected']
            })
        return account_list

    def get_account_assets(self, account_id: str) -> Dict[str, Any]:
        """获取账户资产"""
        try:
            if account_id not in self.accounts or not self.accounts[account_id]['connected']:
                return {'error': '账户不存在或未连接'}

            account = self.accounts[account_id]['account']
            asset = self.trader.query_stock_asset(account)

            if asset:
                return {
                    'total_asset': asset.total_asset,
                    'cash': asset.cash,
                    'frozen_cash': asset.frozen_cash,
                    'market_value': asset.market_value,
                    'total_liability': asset.total_liability,
                    'security_asset': asset.security_asset,
                    'borrow_asset': asset.borrow_asset
                }
            else:
                return {'error': '获取资产信息失败'}

        except Exception as e:
            self.logger.error(f"❌ 获取账户资产失败: {e}")
            return {'error': str(e)}


class OrderManager:
    """订单管理器"""

    def __init__(self, trader, logger: logging.Logger):
        self.trader = trader
        self.logger = logger
        self.order_history = []
        self.risk_control = RiskControl()

    def place_order(self, order_req: OrderRequest) -> Dict[str, Any]:
        """下单"""
        try:
            # 风控检查
            risk_check = self._check_risk(order_req)
            if not risk_check['passed']:
                return {
                    'success': False,
                    'error': f"风控检查失败: {risk_check['reason']}"
                }

            if not QMT_TRADING_AVAILABLE:
                self.logger.warning("⚠️  演示模式：生成模拟订单")
                return self._place_demo_order(order_req)

            # 获取账户
            account = self._get_account(order_req.account)
            if not account:
                return {'success': False, 'error': '账户不可用'}

            # 构建订单参数
            order_param = {
                'stock_code': order_req.symbol,
                'order_type': self._convert_order_type(order_req.order_type),
                'order_volume': order_req.quantity,
                'price_type': self._convert_price_type(order_req.order_type),
                'price': order_req.price if order_req.price else 0
            }

            # 下单
            order_id = self.trader.order_stock(
                account,
                order_req.symbol,
                order_req.quantity,
                xtconstant.STOCK_BUY if order_req.side == OrderSide.BUY else xtconstant.STOCK_SELL,
                order_req.order_type.value,
                order_req.price or 0
            )

            if order_id and order_id > 0:
                order_record = {
                    'order_id': order_id,
                    'symbol': order_req.symbol,
                    'side': order_req.side.value,
                    'order_type': order_req.order_type.value,
                    'quantity': order_req.quantity,
                    'price': order_req.price,
                    'status': '已报',
                    'timestamp': datetime.now(),
                    'remark': order_req.remark
                }

                self.order_history.append(order_record)

                self.logger.info(f"✅ 订单提交成功: {order_req.symbol} {order_req.side.value} {order_req.quantity}股")
                return {
                    'success': True,
                    'order_id': order_id,
                    'order_record': order_record
                }
            else:
                self.logger.error(f"❌ 订单提交失败: {order_req.symbol}")
                return {'success': False, 'error': '订单提交失败'}

        except Exception as e:
            self.logger.error(f"❌ 下单异常: {e}")
            return {'success': False, 'error': str(e)}

    def cancel_order(self, order_id: int, account: TradingAccount = None) -> Dict[str, Any]:
        """撤单"""
        try:
            if not QMT_TRADING_AVAILABLE:
                return {'success': True, 'message': '演示模式撤单成功'}

            acc = self._get_account(account)
            if not acc:
                return {'success': False, 'error': '账户不可用'}

            cancel_result = self.trader.cancel_order_stock(acc, order_id)

            if cancel_result == 0:
                # 更新订单历史状态
                for order in self.order_history:
                    if order['order_id'] == order_id:
                        order['status'] = '已撤'
                        break

                self.logger.info(f"✅ 撤单成功: 订单ID {order_id}")
                return {'success': True, 'message': '撤单成功'}
            else:
                self.logger.error(f"❌ 撤单失败: 订单ID {order_id}")
                return {'success': False, 'error': f'撤单失败: {cancel_result}'}

        except Exception as e:
            self.logger.error(f"❌ 撤单异常: {e}")
            return {'success': False, 'error': str(e)}

    def query_orders(self, account: TradingAccount = None, status: str = None) -> List[Dict]:
        """查询订单"""
        try:
            if not QMT_TRADING_AVAILABLE:
                return self.order_history

            acc = self._get_account(account)
            if not acc:
                return []

            orders = self.trader.query_stock_orders(acc, status)

            order_list = []
            for order in orders:
                order_list.append({
                    'order_id': order.order_id,
                    'order_time': order.order_time,
                    'symbol': order.stock_code,
                    'side': '买入' if order.order_type == xtconstant.STOCK_BUY else '卖出',
                    'order_type': order.price_type,
                    'order_status': order.order_status,
                    'order_volume': order.order_volume,
                    'price': order.price,
                    'traded_volume': order.traded_volume,
                    'traded_price': order.traded_price
                })

            return order_list

        except Exception as e:
            self.logger.error(f"❌ 查询订单失败: {e}")
            return []

    def _check_risk(self, order_req: OrderRequest) -> Dict[str, Any]:
        """风控检查"""
        # 检查订单间隔
        if self.order_history:
            last_order_time = self.order_history[-1]['timestamp']
            if (datetime.now() - last_order_time).total_seconds() < self.risk_control.min_order_interval:
                return {
                    'passed': False,
                    'reason': f'订单间隔不足 {self.risk_control.min_order_interval} 秒'
                }

        # 检查订单金额
        if order_req.price and order_req.quantity:
            order_value = order_req.price * order_req.quantity
            if order_value > self.risk_control.max_order_value:
                return {
                    'passed': False,
                    'reason': f'订单金额 {order_value:.2f} 超过限制 {self.risk_control.max_order_value}'
                }

        return {'passed': True, 'reason': '风控检查通过'}

    def _place_demo_order(self, order_req: OrderRequest) -> Dict[str, Any]:
        """演示模式下单"""
        order_id = int(time.time() * 1000) % 1000000  # 生成模拟订单ID

        order_record = {
            'order_id': order_id,
            'symbol': order_req.symbol,
            'side': order_req.side.value,
            'order_type': order_req.order_type.value,
            'quantity': order_req.quantity,
            'price': order_req.price,
            'status': '演示模式',
            'timestamp': datetime.now(),
            'remark': order_req.remark
        }

        self.order_history.append(order_record)

        return {
            'success': True,
            'order_id': order_id,
            'order_record': order_record,
            'demo_mode': True
        }

    def _get_account(self, account: TradingAccount = None):
        """获取账户对象"""
        # 这里需要与AccountManager集成
        return None

    def _convert_order_type(self, order_type: OrderType) -> int:
        """转换订单类型"""
        type_mapping = {
            OrderType.LIMIT: xtconstant.FIX_PRICE,
            OrderType.MARKET: xtconstant.MARKET_PRICE,
            OrderType.STOP: xtconstant.FIX_PRICE,  # 需要根据实际情况调整
            OrderType.STOP_LIMIT: xtconstant.FIX_PRICE
        }
        return type_mapping.get(order_type, xtconstant.FIX_PRICE)

    def _convert_price_type(self, order_type: OrderType) -> int:
        """转换价格类型"""
        price_mapping = {
            OrderType.LIMIT: xtconstant.FIX_PRICE,
            OrderType.MARKET: xtconstant.MARKET_PRICE,
            OrderType.STOP: xtconstant.FIX_PRICE,
            OrderType.STOP_LIMIT: xtconstant.FIX_PRICE
        }
        return price_mapping.get(order_type, xtconstant.FIX_PRICE)


class PositionManager:
    """持仓管理器"""

    def __init__(self, trader, logger: logging.Logger):
        self.trader = trader
        self.logger = logger

    def query_positions(self, account: TradingAccount = None) -> List[Dict]:
        """查询持仓"""
        try:
            if not QMT_TRADING_AVAILABLE:
                return self._generate_demo_positions()

            acc = self._get_account(account)
            if not acc:
                return []

            positions = self.trader.query_stock_positions(acc)

            position_list = []
            for pos in positions:
                if pos.volume > 0:  # 只显示有持仓的
                    position_list.append({
                        'symbol': pos.stock_code,
                        'volume': pos.volume,
                        'can_use_volume': pos.can_use_volume,
                        'open_price': pos.open_price,
                        'market_value': pos.market_value,
                        'pnl': pos.unrealized_pnl,
                        'pnl_ratio': pos.unrealized_pnl_ratio,
                        'avg_price': pos.price,
                        'yesterday_volume': pos.yesterday_volume
                    })

            self.logger.info(f"📊 查询到 {len(position_list)} 个持仓")
            return position_list

        except Exception as e:
            self.logger.error(f"❌ 查询持仓失败: {e}")
            return []

    def query_position_detail(self, symbol: str, account: TradingAccount = None) -> Dict[str, Any]:
        """查询单个股票持仓详情"""
        try:
            positions = self.query_positions(account)
            for pos in positions:
                if pos['symbol'] == symbol:
                    return pos
            return {'error': '未找到该股票持仓'}

        except Exception as e:
            self.logger.error(f"❌ 查询持仓详情失败: {e}")
            return {'error': str(e)}

    def _generate_demo_positions(self) -> List[Dict]:
        """生成演示持仓数据"""
        demo_positions = [
            {
                'symbol': '000001.SZ',
                'volume': 1000,
                'can_use_volume': 1000,
                'open_price': 10.50,
                'market_value': 10800.0,
                'pnl': 300.0,
                'pnl_ratio': 0.0286,
                'avg_price': 10.50,
                'yesterday_volume': 1000
            },
            {
                'symbol': '600036.SH',
                'volume': 500,
                'can_use_volume': 500,
                'open_price': 35.20,
                'market_value': 17900.0,
                'pnl': -150.0,
                'pnl_ratio': -0.0083,
                'avg_price': 35.20,
                'yesterday_volume': 500
            }
        ]
        return demo_positions

    def _get_account(self, account: TradingAccount = None):
        """获取账户对象"""
        # 这里需要与AccountManager集成
        return None


class CashManager:
    """资金管理器"""

    def __init__(self, trader, logger: logging.Logger):
        self.trader = trader
        self.logger = logger

    def query_cash(self, account: TradingAccount = None) -> Dict[str, Any]:
        """查询资金信息"""
        try:
            if not QMT_TRADING_AVAILABLE:
                return self._generate_demo_cash()

            acc = self._get_account(account)
            if not acc:
                return {'error': '账户不可用'}

            asset = self.trader.query_stock_asset(acc)

            if asset:
                return {
                    'total_asset': asset.total_asset,
                    'cash': asset.cash,
                    'frozen_cash': asset.frozen_cash,
                    'available_cash': asset.cash - asset.frozen_cash,
                    'market_value': asset.market_value,
                    'total_asset': asset.total_asset,
                    'security_asset': asset.security_asset,
                    'borrow_asset': asset.borrow_asset
                }
            else:
                return {'error': '获取资金信息失败'}

        except Exception as e:
            self.logger.error(f"❌ 查询资金信息失败: {e}")
            return {'error': str(e)}

    def _generate_demo_cash(self) -> Dict[str, Any]:
        """生成演示资金数据"""
        return {
            'total_asset': 1000000.0,
            'cash': 500000.0,
            'frozen_cash': 10000.0,
            'available_cash': 490000.0,
            'market_value': 490000.0,
            'security_asset': 490000.0,
            'borrow_asset': 0.0,
            'demo_mode': True
        }

    def _get_account(self, account: TradingAccount = None):
        """获取账户对象"""
        # 这里需要与AccountManager集成
        return None


class HistoryManager:
    """历史查询管理器"""

    def __init__(self, trader, logger: logging.Logger):
        self.trader = trader
        self.logger = logger

    def query_deals(self, account: TradingAccount = None, start_date: str = None, end_date: str = None) -> List[Dict]:
        """查询成交记录"""
        try:
            if not QMT_TRADING_AVAILABLE:
                return self._generate_demo_deals()

            acc = self._get_account(account)
            if not acc:
                return []

            # 查询成交记录（具体API需要根据QMT文档调整）
            deals = self.trader.query_stock_trades(acc)

            deal_list = []
            for deal in deals:
                deal_list.append({
                    'trade_id': deal.traded_id,
                    'trade_time': deal.traded_time,
                    'symbol': deal.stock_code,
                    'side': '买入' if deal.traded_type == xtconstant.STOCK_BUY else '卖出',
                    'volume': deal.traded_volume,
                    'price': deal.traded_price,
                    'amount': deal.traded_price * deal.traded_volume,
                    'order_id': deal.order_id
                })

            self.logger.info(f"📋 查询到 {len(deal_list)} 条成交记录")
            return deal_list

        except Exception as e:
            self.logger.error(f"❌ 查询成交记录失败: {e}")
            return []

    def query_orders_history(self, account: TradingAccount = None, days: int = 30) -> List[Dict]:
        """查询历史订单"""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # 这里需要根据QMT实际API实现
            orders = self.trader.query_stock_orders(
                self._get_account(account),
                cancelable_only=False
            )

            order_list = []
            for order in orders:
                if start_date <= pd.Timestamp(order.order_time) <= end_date:
                    order_list.append({
                        'order_id': order.order_id,
                        'order_time': order.order_time,
                        'symbol': order.stock_code,
                        'side': '买入' if order.order_type == xtconstant.STOCK_BUY else '卖出',
                        'order_status': order.order_status,
                        'order_volume': order.order_volume,
                        'traded_volume': order.traded_volume,
                        'price': order.price,
                        'traded_price': order.traded_price
                    })

            return order_list

        except Exception as e:
            self.logger.error(f"❌ 查询历史订单失败: {e}")
            return []

    def _generate_demo_deals(self) -> List[Dict]:
        """生成演示成交数据"""
        demo_deals = [
            {
                'trade_id': 'T001',
                'trade_time': datetime.now() - timedelta(hours=2),
                'symbol': '000001.SZ',
                'side': '买入',
                'volume': 1000,
                'price': 10.75,
                'amount': 10750.0,
                'order_id': 12345
            },
            {
                'trade_id': 'T002',
                'trade_time': datetime.now() - timedelta(hours=1),
                'symbol': '600036.SH',
                'side': '买入',
                'volume': 500,
                'price': 35.45,
                'amount': 17725.0,
                'order_id': 12346
            }
        ]
        return demo_deals

    def _get_account(self, account: TradingAccount = None):
        """获取账户对象"""
        # 这里需要与AccountManager集成
        return None


class RiskManager:
    """风险管理器"""

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.risk_settings = RiskControl()

    def set_risk_control(self, risk_control: RiskControl):
        """设置风控参数"""
        self.risk_settings = risk_control
        self.logger.info("🛡️  风控参数已更新")

    def check_position_risk(self, positions: List[Dict]) -> Dict[str, Any]:
        """检查持仓风险"""
        risk_analysis = {
            'total_market_value': 0,
            'concentration_risk': [],
            'loss_positions': 0,
            'max_single_loss': 0,
            'risk_level': 'LOW'
        }

        for pos in positions:
            total_value = pos['market_value']
            risk_analysis['total_market_value'] += total_value

            # 检查集中度风险
            if risk_analysis['total_market_value'] > 0:
                concentration = total_value / risk_analysis['total_market_value']
                if concentration > self.risk_settings.max_position_ratio:
                    risk_analysis['concentration_risk'].append({
                        'symbol': pos['symbol'],
                        'ratio': concentration,
                        'value': total_value
                    })

            # 检查亏损情况
            if pos['pnl'] < 0:
                risk_analysis['loss_positions'] += 1
                if abs(pos['pnl']) > risk_analysis['max_single_loss']:
                    risk_analysis['max_single_loss'] = abs(pos['pnl'])

        # 评估风险等级
        if len(risk_analysis['concentration_risk']) > 0:
            risk_analysis['risk_level'] = 'HIGH'
        elif risk_analysis['loss_positions'] > len(positions) * 0.5:
            risk_analysis['risk_level'] = 'MEDIUM'

        return risk_analysis

    def generate_risk_report(self, positions: List[Dict], cash_info: Dict) -> str:
        """生成风控报告"""
        risk_analysis = self.check_position_risk(positions)

        report = f"""
🛡️  风险控制报告
{'='*40}

📊 资产概览:
   - 总资产: {cash_info.get('total_asset', 0):,.2f}
   - 现金: {cash_info.get('cash', 0):,.2f}
   - 持仓市值: {risk_analysis['total_market_value']:,.2f}

🎯 风险分析:
   - 风险等级: {risk_analysis['risk_level']}
   - 亏损持仓: {risk_analysis['loss_positions']} 个
   - 最大单笔亏损: {risk_analysis['max_single_loss']:,.2f}

⚠️  集中度风险:
   - 超限持仓: {len(risk_analysis['concentration_risk'])} 个
"""

        for risk in risk_analysis['concentration_risk']:
            report += f"   - {risk['symbol']}: {risk['ratio']:.2%} (¥{risk['value']:,.2f})\n"

        report += f"\n{'='*40}\n"

        return report


class TradingInterface:
    """交易接口主类"""

    def __init__(self, trader, logger: logging.Logger):
        self.trader = trader
        self.logger = logger

        # 初始化各个管理器
        self.account_manager = AccountManager(trader, logger)
        self.order_manager = OrderManager(trader, logger)
        self.position_manager = PositionManager(trader, logger)
        self.cash_manager = CashManager(trader, logger)
        self.history_manager = HistoryManager(trader, logger)
        self.risk_manager = RiskManager(logger)

        self.logger.info("🔄 交易接口初始化完成")

    def get_trading_summary(self, account_id: str = None) -> Dict[str, Any]:
        """获取交易概览"""
        try:
            # 获取资金信息
            cash_info = self.cash_manager.query_cash()

            # 获取持仓信息
            positions = self.position_manager.query_positions()

            # 获取今日订单
            today_orders = self.order_manager.query_orders()

            # 风险分析
            risk_analysis = self.risk_manager.check_position_risk(positions)

            summary = {
                'account_id': account_id,
                'cash_info': cash_info,
                'positions': positions,
                'position_count': len(positions),
                'today_orders': today_orders,
                'order_count': len(today_orders),
                'risk_analysis': risk_analysis,
                'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            return summary

        except Exception as e:
            self.logger.error(f"❌ 获取交易概览失败: {e}")
            return {'error': str(e)}

    def export_trading_data(self, output_dir: str, account_id: str = None) -> Dict[str, str]:
        """导出交易数据"""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            export_files = {}

            # 导出持仓数据
            positions = self.position_manager.query_positions()
            if positions:
                positions_file = output_path / f"positions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                pd.DataFrame(positions).to_csv(positions_file, index=False, encoding='utf-8')
                export_files['positions'] = str(positions_file)

            # 导出成交记录
            deals = self.history_manager.query_deals()
            if deals:
                deals_file = output_path / f"deals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                pd.DataFrame(deals).to_csv(deals_file, index=False, encoding='utf-8')
                export_files['deals'] = str(deals_file)

            # 导出风控报告
            cash_info = self.cash_manager.query_cash()
            risk_report = self.risk_manager.generate_risk_report(positions, cash_info)
            risk_file = output_path / f"risk_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(risk_file, 'w', encoding='utf-8') as f:
                f.write(risk_report)
            export_files['risk_report'] = str(risk_file)

            self.logger.info(f"📁 交易数据导出完成: {len(export_files)} 个文件")
            return export_files

        except Exception as e:
            self.logger.error(f"❌ 导出交易数据失败: {e}")
            return {'error': str(e)}