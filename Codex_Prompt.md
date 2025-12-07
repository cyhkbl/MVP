```markdown
# CODEx_PROMPT.md — 行情/公告数据管道 + 指标看板（数据/平台向）逐步产出代码

## 全局约束（请 Codex 永远遵守）
1) 语言：Python 3.11+；风格：类型标注、清晰注释、可运行、可测试。  
2) 工程：使用 `src/` 布局；日志统一走 `logging`；配置走 `.env` + `pydantic-settings` 或最小化 `os.environ`。  
3) 幂等：ETL 可重复运行，不产生重复数据；所有落库使用 upsert 或唯一键约束。  
4) 合规：不得实现任何绕过登录/验证码/付费墙/私有接口逆向；必须提供 `COMPLIANCE.md` 说明数据源与频率限制。  
5) 产物：每个阶段结束都要给出“如何运行/如何验收”的命令。

## 阶段 0：初始化工程骨架（必须一次产出）

### 0.1 你要生成的文件
请生成以下文件与目录（完整内容）：

```

project/
pyproject.toml
README.md
COMPLIANCE.md
.env.example
.gitignore
src/
common/
**init**.py
config.py
logging.py
utils.py
pipeline/
**init**.py
adapters/
**init**.py
base.py
akshare_adapter.py
db/
**init**.py
models.py
session.py
etl/
**init**.py
extract.py
transform.py
load.py
quality/
**init**.py
checks.py
rules.py
alerts.py
metrics/
**init**.py
metrics.py
app/
**init**.py
dashboard.py
jobs/
**init**.py
run_daily.py
tests/
test_metrics.py
test_quality.py

````

### 0.2 pyproject.toml 依赖（MVP）
- 必选：`pandas`, `numpy`, `pyarrow`, `httpx`, `sqlalchemy`, `python-dotenv`(可选), `pydantic`(可选), `streamlit`, `plotly`(可选), `pytest`
- 如果用 SQLite：不需要额外驱动
- 代码质量（可选）：`ruff`, `mypy`

### 0.3 需要在 README.md 写清的命令
- 创建虚拟环境 & 安装依赖
- 初始化数据库（SQLite）
- 补数/单日跑批
- 启动 Streamlit 看板
- 跑测试

### 0.4 COMPLIANCE.md（写清楚）
- 数据源名称：本 MVP 允许使用 **AkShare**（它是 Python 数据接口封装库；底层数据来自公开站点；仍需用户自行确认使用合规与频率）
- 限流：默认 QPS=2；失败重试与退避；缓存 raw parquet
- 用途：学习/演示；不对外分发数据；公告只做“标题/时间/链接”等元信息

> 立即输出上述文件的完整内容。不要省略。所有模块先可空实现，但必须可 import，不报错。

---

## 阶段 1：统一配置与日志（让后续所有模块直接用）

### 1.1 config.py 要求
实现一个 `Settings`（类或简单函数）：
- `DB_URL` 默认：`sqlite:///./data/app.db`
- `DATA_DIR` 默认：`./data`
- `RAW_DIR` = `DATA_DIR/raw`
- `STAGED_DIR` = `DATA_DIR/staged`
- `LOG_DIR` = `DATA_DIR/logs`
- `QPS` 默认 2
- `RETRY` 默认 3
- `TIMEOUT` 默认 30
提供 `get_settings()` 单例缓存。

### 1.2 logging.py 要求
实现 `setup_logging()`：
- 控制台 + 文件双 handler
- 文件输出到 `LOG_DIR/app.log`
- 格式包含时间、级别、模块、message

### 1.3 utils.py 要求
- `ensure_dir(path)`
- `parse_date(s: str) -> datetime.date`
- `daterange(start, end)` 生成日期序列（包含 end）

> 输出/更新相应文件内容，并给出最小验收：`python -c "from src.common.config import get_settings; print(get_settings())"`。

---

## 阶段 2：数据库层（SQLite MVP，可平滑升级）

### 2.1 models.py（SQLAlchemy ORM）
定义以下表（字段可按需要补充，但主键/唯一键必须有）：

- `DimSymbol(symbol PK, name, exchange, list_date nullable)`
- `DimIndustry(industry_id PK, industry_name, industry_level nullable)`
- `BridgeSymbolIndustry(symbol FK, industry_id FK, as_of_date, PK(symbol, industry_id, as_of_date))`
- `FactDailyBar(symbol, trade_date, open, high, low, close, prev_close, volume, amount, PK(symbol, trade_date))`
- 可选：`QualityReport(id PK autoinc, dataset, check_name, biz_date, status, details_json, created_at)`

### 2.2 session.py
- `engine = create_engine(DB_URL, future=True)`
- `SessionLocal = sessionmaker(...)`
- `init_db()`：创建 data 目录并 `Base.metadata.create_all(engine)`

> 验收：运行 `python -c "from src.pipeline.db.session import init_db; init_db(); print('ok')"` 后，`data/app.db` 存在。

---

## 阶段 3：数据源适配器（先做一个：AkShare 日线）

> 说明：本阶段目标是“跑通公开行情（日频）”。公告先不做或只留接口空实现。

### 3.1 adapters/base.py
定义抽象基类 `MarketDataAdapter`：
- `name: str`
- `fetch_trading_calendar(start, end) -> list[date]`（MVP 可用工作日近似或直接从返回数据推断）
- `fetch_symbol_list(as_of: date) -> pd.DataFrame`（至少 columns: symbol, name, exchange）
- `fetch_daily_bars(start: date, end: date) -> pd.DataFrame`（返回统一 schema 或至少含可转换字段）
- `fetch_industry_map(as_of: date) -> pd.DataFrame`（MVP 可先返回空 DF）
- `fetch_announcements(start, end) -> pd.DataFrame`（先 raise NotImplementedError）

### 3.2 adapters/akshare_adapter.py（实现）
实现 `AkshareAdapter(MarketDataAdapter)`：
- 使用 `akshare` 拉取 A 股日线：
  - 允许你选择一种最容易跑通的 AkShare 接口（例如“股票历史行情”或“日线数据”），**但必须在代码里写明接口名与返回字段映射**。
- 输出字段统一为：
  - `symbol`（如 `000001.SZ`/`600000.SH`，你实现一个规范化函数）
  - `trade_date`（date）
  - `open, high, low, close`（float）
  - `prev_close`（float，可空）
  - `volume`（float/int）
  - `amount`（float）
- 限流：每个请求前 sleep（`1/QPS`）或简单令牌桶
- 重试：对网络异常重试 3 次指数退避
- 缓存：将拉取结果落 `data/raw/akshare/daily_bars/<YYYY-MM-DD>.parquet`（或按月）

> 验收：写一个小脚本（或在 `run_daily.py` 里提供 `--dry-run`）能拉取最近 5 个交易日并落 raw 文件。

---

## 阶段 4：ETL 三段式（extract/transform/load）

### 4.1 extract.py
实现函数：
- `extract_daily_bars(adapter, start, end) -> list[path]`
  - 对日期分片（按天或按月）
  - 已存在 raw 文件则跳过（幂等）
  - 返回写入的文件路径列表

### 4.2 transform.py
实现：
- `transform_daily_bars(raw_paths) -> pd.DataFrame`
  - 读入 raw parquet，拼接
  - 去重：按 (`symbol`, `trade_date`) 去重
  - 类型标准化、列选择
  - 输出写 staged：`data/staged/daily_bars/<start>_<end>.parquet`
  - 返回 DataFrame（或 staged path）

### 4.3 load.py
实现：
- `upsert_daily_bars(df: pd.DataFrame) -> dict`
  - SQLite upsert：用 `INSERT OR REPLACE` 或 `ON CONFLICT(symbol, trade_date) DO UPDATE`
  - 返回统计：插入/更新行数（SQLite 可用简单估算：总行数）
- `upsert_symbols(df_symbols)`

> 验收：补数近 30 天，`FactDailyBar` 行数 > 0；重复运行行数不翻倍。

---

## 阶段 5：数据质量模块（先日志 + 可选落库）

### 5.1 规则与结果结构
定义一个结果结构（dataclass 或 dict）：
- `check_name`
- `dataset`
- `biz_date`
- `status`（PASS/WARN/FAIL）
- `details`（dict，可 JSON 序列化）

### 5.2 checks.py（至少实现这些）
对某个日期范围的 DataFrame（或从 DB 拉当日数据）执行：

1) `check_primary_key_duplicates(df)`  
2) `check_null_rate(df, columns, threshold)`  
3) `check_price_relations(df)`：high/low 合法性  
4) `check_pct_change_outliers(df, threshold=0.2)`：用 `(close/prev_close-1)`  
5) `check_amount_outliers_zscore(df, z=6)`  

### 5.3 alerts.py
- `emit_quality_logs(results)`：用 `logging.warning/error` 输出
- （可选）`write_quality_report(results)`：写入 `QualityReport`

> 验收：`run_daily` 跑完会在 `data/logs/quality_<date>.log` 或 app.log 中看到检查结果摘要。

---

## 阶段 6：指标计算模块（metrics.py + tests）

### 6.1 metrics.py 实现函数
- `calc_pct_change(df) -> pd.Series`
- `calc_log_return(df) -> pd.Series`
- `calc_rolling_volatility(log_ret: pd.Series, window=20, ann_factor=252) -> pd.Series`
- `aggregate_by_industry(df_bars, df_industry_map) -> pd.DataFrame`
  - MVP：如果没行业映射，就按 `exchange` 或 `symbol` 前缀分组占位

### 6.2 tests/test_metrics.py
- 构造小 DataFrame，验证公式正确
- 检查 rolling vol 输出长度与 NaN 位置合理

---

## 阶段 7：跑批入口 jobs/run_daily.py（支持补数）

### 7.1 CLI 参数（argparse）
- `--date YYYY-MM-DD` 单日
- `--start YYYY-MM-DD --end YYYY-MM-DD` 补数
- `--init-db` 初始化
- `--adapter akshare`（预留）
- `--no-load`（只落 parquet，不入库，方便排错）

### 7.2 主流程（必须有）
`run_range(start, end)`：
1) init_db（如果用户传了 --init-db 或 DB 不存在时自动 init）
2) extract
3) transform
4) quality checks
5) load（可通过 --no-load 关闭）
6) 打印汇总：raw 条数、staged 条数、入库表行数、质量结果 PASS/WARN/FAIL 数

> 验收：`python -m src.jobs.run_daily --init-db --start 2025-11-01 --end 2025-11-15`

---

## 阶段 8：Streamlit 看板（dashboard.py）

### 8.1 页面与组件（至少 4 个 tab）
1) 市场概览：
- 选择日期（默认最新）
- 上涨/下跌家数（用 pct_chg >0/<0）
- Top 20 涨幅/跌幅/成交额（表格）

2) 行业（或占位分组）：
- 分组平均涨跌幅
- 分组成交额汇总

3) 个股详情：
- 输入 symbol
- 近 N 天 close 折线
- 近 N 天波动率折线（20 日年化）

4) 数据质量：
- 展示最近 7 天质量检查结果（从 QualityReport 或从日志解析/简化缓存）
- 异常列表（若你实现了异常明细）

### 8.2 查询实现
- 用 SQLAlchemy 从 SQLite 读取
- 用 `st.cache_data` 缓存查询（key 包含日期/symbol）

> 验收：`streamlit run src/app/dashboard.py`

---

## 阶段 9：工程化加固
1) 增加 `ruff` + `pytest` CI（本地脚本即可）  
2) 增加 `docker-compose.yml`（Postgres + app）并提供升级指南（如何把 DB_URL 改成 postgres）  
3) 增加 `alembic` 迁移（从 create_all 迁移到 alembic）  