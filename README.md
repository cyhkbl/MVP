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
