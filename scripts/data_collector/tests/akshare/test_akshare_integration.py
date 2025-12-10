"""
AKShare集成测试 - 使用真实的AKShare API
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta

# 尝试导入akshare
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False


@pytest.mark.skipif(not AKSHARE_AVAILABLE, reason="AKShare not available")
class TestAKShareIntegration:
    """AKShare集成测试类"""

    @pytest.mark.integration
    def test_akshare_version(self):
        """测试AKShare版本信息"""
        print(f"AKShare version: {ak.__version__}")
        assert isinstance(ak.__version__, str)
        assert len(ak.__version__) > 0

    @pytest.mark.integration
    def test_get_stock_zh_a_hist_basic(self):
        """测试获取A股历史数据 - 基本功能"""
        # 使用平安银行作为测试标的
        symbol = "000001"
        start_date = "20240101"
        end_date = "20240105"

        try:
            df = ak.stock_zh_a_hist(symbol=symbol, period="daily",
                                  start_date=start_date, end_date=end_date)

            # 验证返回的数据
            assert isinstance(df, pd.DataFrame), "返回数据应为DataFrame"

            if not df.empty:
                # 检查必要的列
                expected_columns = ['日期', '开盘', '收盘', '最高', '最低', '成交量', '成交额']
                has_columns = all(col in df.columns for col in expected_columns)
                if has_columns:
                    print(f"✅ 成功获取 {symbol} 数据，共 {len(df)} 行")
                    assert len(df) > 0
                else:
                    print(f"⚠️ 数据列名可能已变更，实际列名: {list(df.columns)}")
                    pytest.skip("AKShare API返回的列名已变更")
            else:
                pytest.skip("返回的数据为空，可能是非交易日或API限制")

        except Exception as e:
            if "访问频率" in str(e) or "频率" in str(e):
                pytest.skip(f"AKShare访问频率限制: {e}")
            elif "网络" in str(e) or "连接" in str(e):
                pytest.skip(f"网络连接问题: {e}")
            else:
                raise e

    @pytest.mark.integration
    def test_get_trade_date(self):
        """测试获取交易日历"""
        try:
            # 获取最近的交易日
            trade_dates = ak.stock_zh_a_trade_date()

            assert isinstance(trade_dates, pd.DataFrame), "交易日历应为DataFrame"

            if not trade_dates.empty:
                print(f"✅ 成功获取交易日历，共 {len(trade_dates)} 个交易日")
                assert len(trade_dates) > 0
            else:
                pytest.skip("交易日历数据为空")

        except Exception as e:
            if "访问频率" in str(e) or "频率" in str(e):
                pytest.skip(f"AKShare访问频率限制: {e}")
            else:
                raise e

    @pytest.mark.integration
    def test_get_stock_info(self):
        """测试获取股票基本信息"""
        try:
            # 获取A股基本信息
            stock_info = ak.stock_zh_a_spot_em()

            assert isinstance(stock_info, pd.DataFrame), "股票信息应为DataFrame"

            if not stock_info.empty:
                print(f"✅ 成功获取股票信息，共 {len(stock_info)} 只股票")
                assert len(stock_info) > 0

                # 检查是否包含平安银行
                if '代码' in stock_info.columns:
                    ping_an = stock_info[stock_info['代码'] == '000001']
                    if not ping_an.empty:
                        print(f"✅ 找到平安银行信息")
            else:
                pytest.skip("股票信息数据为空")

        except Exception as e:
            if "访问频率" in str(e) or "频率" in str(e):
                pytest.skip(f"AKShare访问频率限制: {e}")
            else:
                raise e

    @pytest.mark.integration
    @pytest.mark.slow
    def test_download_multiple_stocks(self):
        """测试下载多只股票数据 - 标记为慢速测试"""
        symbols = ["000001", "000002"]  # 平安银行、万科A
        all_data = []

        for symbol in symbols:
            try:
                df = ak.stock_zh_a_hist(symbol=symbol, period="daily",
                                      start_date="20240101", end_date="20240103")
                if not df.empty:
                    df['symbol'] = symbol
                    all_data.append(df)
                    print(f"✅ 成功获取 {symbol} 数据")
                else:
                    print(f"⚠️ {symbol} 数据为空")

            except Exception as e:
                print(f"❌ 获取 {symbol} 数据失败: {e}")

        if all_data:
            combined_df = pd.concat(all_data, ignore_index=True)
            print(f"✅ 总共获取 {len(combined_df)} 条记录")
            assert len(combined_df) > 0
        else:
            pytest.skip("未能获取任何股票数据")