# 行情/公告数据管道 + 指标看板（MVP） | Market Data Pipeline & Dashboard (MVP)

## 中文说明
基于 AkShare 的行情采集、质量检查、指标计算与 Streamlit 看板。Python 3.11+，`src/` 布局，.env 配置，日志落盘。

### 快速开始
```bash
# 1) 创建虚拟环境（Windows PowerShell）
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2) 安装依赖
pip install -U pip
pip install -e .

# 3) 可选：加载环境变量
cp .env.example .env
```

### 常用命令
- 配置检查  
  ```bash
  python -c "from src.common.config import get_settings; print(get_settings())"
  ```
- 初始化数据库（SQLite，幂等）  
  ```bash
  python -m src.pipeline.db.session
  ```
- 跑批（单日/区间，可加 --init-db 首次初始化，可加 --no-load 跳过入库）  
  ```bash
  python -m src.jobs.run_daily --date 2024-01-05
  python -m src.jobs.run_daily --start 2024-01-01 --end 2024-01-15
  ```
- Streamlit 看板  
  ```bash
  streamlit run src/app/dashboard.py
  ```
- 测试 / 本地 CI  
  ```bash
  pytest
  bash scripts/run_ci.sh   # ruff + pytest
  ```
- Alembic 迁移  
  ```bash
  alembic upgrade head
  # 如果模型有更新
  alembic revision --autogenerate -m "init"
  ```

### 目录概览
- `src/common`: 配置、日志、工具  
- `src/pipeline`: 适配器、ETL、质量、指标、DB  
- `src/app`: Streamlit 看板  
- `src/jobs`: 跑批入口  
- `tests`: 单元测试  
- `alembic`: 迁移脚手架  
- `scripts/run_ci.sh`: 本地 CI 脚本

### 部署/升级
- 切换 Postgres：设置 `DB_URL=postgresql+psycopg2://user:pass@host:5432/dbname`
- Docker Compose（Postgres + Streamlit）：`docker compose up --build`

---
## English Guide
AkShare-based market data ingestion, quality checks, metrics, and Streamlit dashboard. Python 3.11+, `src/` layout, .env-configurable with file logging.

### Quickstart
```bash
# 1) Create venv (PowerShell example)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2) Install deps
pip install -U pip
pip install -e .

# 3) Optional env
cp .env.example .env
```

### Commands
- Config check:  
  ```bash
  python -c "from src.common.config import get_settings; print(get_settings())"
  ```
- Init DB (SQLite, idempotent):  
  ```bash
  python -m src.pipeline.db.session
  ```
- Run ETL (single/range; add --init-db on first run; add --no-load to skip DB load):  
  ```bash
  python -m src.jobs.run_daily --date 2024-01-05
  python -m src.jobs.run_daily --start 2024-01-01 --end 2024-01-15
  ```
- Dashboard:  
  ```bash
  streamlit run src/app/dashboard.py
  ```
- Tests / local CI:  
  ```bash
  pytest
  bash scripts/run_ci.sh   # ruff + pytest
  ```
- Alembic migrations:  
  ```bash
  alembic upgrade head
  alembic revision --autogenerate -m "init"
  ```

### Structure
- `src/common`: settings, logging, utils  
- `src/pipeline`: adapters, ETL, quality, metrics, DB  
- `src/app`: Streamlit dashboard  
- `src/jobs`: batch entrypoints  
- `tests`: unit tests  
- `alembic`: migration scaffold  
- `scripts/run_ci.sh`: local CI script

### Deploy / Postgres
- Set `DB_URL=postgresql+psycopg2://user:pass@host:5432/dbname`
- Docker Compose (Postgres + Streamlit): `docker compose up --build`

## 你这个定位：券商/投行“后台技术岗”，路演不是刚需

你大一、无实习、在学高数+CS61A——现在最划算的路线是：
**用“技术作品 + 金融业务理解 + 可沟通表达”去换第一段相关经历**。
所谓“路演”，在你这个方向等价物是：**项目演示 / 作品讲解 / 技术分享**（面试官更吃这一套）。

---

## 券商/投行的“后台技术岗”大概在做什么？

不同券商/投行叫法不一，但常见技术岗位包括：

* **交易系统/柜台/OMS/EMS/撮合相关**（低延迟、稳定性、风控、并发）
* **清算/结算/资金/风控系统**（强一致性、账务、对账、权限、审计）
* **数据平台/实时计算/报表**（ETL、流处理、指标体系、数据质量）
* **量化/研究/投研支持平台**（但这更偏“技术+业务”）
* **信息安全/基础设施/运维开发**（合规、安全、灾备）

你越早把“金融系统的严谨感”做进项目里，越容易被当成“像从业者的人”。

---

## 大一你该怎么准备：三件事优先级最高

### 1）编程硬实力：把 CS61A 学到“能做东西”

* CS61A（Python、递归、高阶函数）对你非常有用
* 同步补一个：**数据结构与算法（LeetCode）**（不用卷成大厂水平，但要能过技术面）

### 2）工程习惯：写得像“可上线”

投行/券商很看重：

* 日志、异常处理、权限、审计、可回溯
* 数据一致性、对账思维
* 接口设计、测试、文档

### 3）金融业务理解：别背名词，要理解“钱和单子怎么走”

你不需要 CFA 级别，但要能讲清楚：

* 订单（委托）→ 撮合 → 成交 → 清算/结算 → 资金/证券交收
* 风控（限额、保证金、穿仓、持仓、风控规则）
* 对账（系统间、日终、差异处理）

```markdown
行情/公告数据管道 + 指标看板（偏数据/平台）

* 爬/拉取公开行情数据（注意合法合规，选公开源）
* 清洗入库（ETL）
* 做一个简单看板：涨跌幅、成交额、波动率、行业分组等
* 加一个“数据质量模块”：缺失检测、异常值报警（哪怕只是打印日志）
```