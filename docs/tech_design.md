**技术实现文档：历史交易高低点买卖**

**1. 架构概览**
- 数据层：BaostockProvider、AkShareProvider，通过统一接口输出标准 OHLCV。
- 策略层：历史极值突破信号生成。
- 回测层：三种交易模式、资金管理、费用与期货保证金处理。
- 报告层：汇总统计、交易明细与权益曲线输出。

**2. 数据流**
```mermaid
flowchart TD
    A[资产配置 assets.csv] --> B[数据提供者]
    B --> C[历史行情 DataFrame]
    C --> D[信号生成]
    D --> E[回测引擎]
    E --> F[交易明细/权益曲线]
    F --> G[汇总统计]
```

**3. 核心算法**
- 历史极值：逐日更新历史最低价与最高价及对应日期。
- 触发规则：低于历史最低触发买入，高于历史最高触发卖出。
- 期货模型：保证金占用 + 每日盯市 + 平仓释放。

**4. 配置**
- `assets.csv` 字段：`symbol,name,asset_type,exchange,lot_size,multiplier,margin_ratio,provider,commission_rate,stamp_rate,provider_func,provider_kwargs`。
- 期货使用 `provider_func` 与 `provider_kwargs` 指定 AkShare 函数与参数。

**5. 可扩展点**
- 新的数据源：新增 Provider 类并注册。
- 新的策略：新增信号生成函数或策略类。
- 费用模型：按资产类型扩展不同费率或最低收费。

**6. 错误处理**
- 数据源不可用或函数缺失时抛出清晰错误信息。
- 资产配置缺失时阻止回测并提示配置项。
