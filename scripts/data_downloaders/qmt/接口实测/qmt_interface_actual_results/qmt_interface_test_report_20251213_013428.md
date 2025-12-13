# QMT接口实际测试报告

测试时间: 2025-12-13 01:34:26
测试耗时: 2.13秒
QMT连接状态: ❌ 未连接

## 模块状态
- **xtdata**: ✅ 可用
- **xttrader**: ✅ 可用
- **xtconstant**: ✅ 可用

## 连接状态
- **xtdata_connect**: ✅
  - 结果: <xtquant.datacenter.IPythonApiClient object at 0x00000218F8A5FC70>

## 接口测试结果

### Connection (0/1 - 0.0%)
- **get_client_info**: ❌
  - 错误: module 'xtquant.xtdata' has no attribute 'get_client_info'

### Trading (0/1 - 0.0%)
- **XtQuantTrader_init**: ❌
  - 错误: 'NoneType' object has no attribute 'encode'

## 测试摘要
- 总测试数: 2
- 成功测试: 0
- 失败测试: 2
- 成功率: 0.0%

## 建议
- ❌ QMT未连接，请确保QMT客户端已启动并登录
- ⚠️ 测试成功率较低，建议检查QMT版本和权限