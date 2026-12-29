# 修复问题 && 新增功能


## future_trading_date_collector: baostock 改造为 tushare

- `scripts/data_collector/contrib/future_trading_date_collector/future_trading_date_collector.py`
  - 数据源由 baostock(`bs.login` / `bs.query_trade_dates` / `bs.logout`)替换为 tushare:`pro.trade_cal(exchange="SSE", start_date=f"{start_year}0101", end_date=f"{end_year}1231", is_open="1")`
  - 新增 `read_tushare_token()`:从仓库根 `config.yaml` 读取 `tushare.token`(默认路径按 `__file__` 定位,支持 `--config_path` 覆盖),移除 baostock 登录逻辑
  - `cal_date`(`YYYYMMDD`)转换为 `YYYY-MM-DD`,保持原输出格式;查询结果为空时记录 error 日志并返回
  - 其余逻辑不变:年份区间(day.txt 最后日期所在年 → 当年)、1min 展开、与 `day.txt` 并集去重排序、写入 `calendars/{freq}_future.txt`
- `scripts/data_collector/contrib/future_trading_date_collector/requirements.txt`
  - 移除 `baostock`,新增 `tushare`、`pyyaml`

## scripts/data_collector/utils.py 相对 microsoft/qlib 上游的修改

- `get_calendar_list` 重写(提交 5b9a2abe)
  - 上游基于 baostock / akshare / yahooquery 的多数据源实现被整体注释(`'''` 括起),新实现改用 tushare:`get_calendar_list(bench_code="tushare")`
  - 新逻辑:bench_code 不再分流数据源,统一调用 `pro.trade_cal(start_date="20050101", end_date=当天, exchange="", is_open="1")` 获取全市场交易日;`cal_date` 转 `pd.Timestamp` 列表并排序返回,失败时 `logger.error` 并抛异常
- tushare token 改为从 config.yaml 读取(提交 f2a8a235)
  - 新增 `_get_tushare_token()`:从仓库根 `config.yaml`(按 `Path(__file__).resolve().parents[2]` 定位、gitignored)用 `yaml.safe_load` 读取 `tushare.token`
  - `ts.pro_api(_get_tushare_token())` 替换原硬编码 token;新增 `import yaml`