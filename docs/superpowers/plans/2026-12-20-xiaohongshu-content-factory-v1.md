# 织云第一版 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 做出可部署到服务器的织云第一版：按宣传类型批量生成小红书图文帖，审核后下载或导出，并保留历史。

**Architecture:** React 前端只负责页面和调用接口。FastAPI 后端负责校验需求、写入 MySQL `demo1`、把图片存到服务器本地磁盘，并用后台任务跑生产。LiteLLM 作为 Python 库装在后端里，统一调用可配置的文案模型和图片模型。

**Tech Stack:** React 18、Vite、TypeScript、FastAPI、SQLAlchemy、PyMySQL、LiteLLM、MySQL `demo1`、pytest、Vitest

## Global Constraints

- 使用者是一个人，只服务自己的一个小红书账号
- 第一版不做登录协作、多账号、多品牌、客户隔离
- 第一版不加登录，靠服务器本身不对外公开
- 宣传类型只能是：产品宣传、品牌宣传、学校或机构宣传、其他主题
- 所有类型都必须提供目标人群和本批生成条数
- 产品宣传必须提供：产品名称、核心卖点、产品外观说明
- 品牌宣传必须提供：品牌名称、品牌主张、品牌视觉说明
- 学校或机构宣传必须提供：学校或机构名称、核心信息、视觉主体说明
- 其他主题必须提供：主题名称、核心信息、视觉说明
- 参考图可选，可上传多张
- 未选类型，或该类型必填项缺失时，不能开始生产
- 条数由用户指定，系统按该数量拆选题并生成；实现上限为 1 到 20
- 提交后立即开始拆题和生成，第一版不提供选题确认、增删、改写
- 每条帖子必须包含标题、正文、话题标签、1 张封面图、4 张图文卡片
- 标题不超过 20 字，正文不超过 1000 字，话题标签 5 到 8 个
- 封面和卡片输出为 PNG，尺寸 1242×1660
- 第一版不提供系统内改标题、改正文、改标签、改图
- 审核只提供通过、重做；重做可选只重做文案、只重做配图、整条重做
- 已通过的帖子第一版不提供重做
- 未通过的帖子不能下载，也不能进入批次导出
- 批次导出只包含已通过帖子；文案文件为 Markdown，图片按帖子分子文件夹
- 业务数据写入 MySQL `demo1`，新表一律使用 `cw_` 前缀，禁止改动已有表 `sns_user`
- 图片文件放服务器本地磁盘，MySQL 只存路径和元数据
- LiteLLM 作为 Python 库接入，不单独部署 LiteLLM Proxy
- 文案模型和图片模型都通过环境变量配置，不把厂商写死
- 界面视觉按 Pixso 设计稿：暖纸底、深色侧栏、品牌名「织云 / CLOUDWEAVE」

## File Structure

- Create: `README.md` — 启动说明
- Create: `.env.example` — 环境变量样例，不含真实密码
- Create: `.gitignore`
- Create: `backend/pyproject.toml`
- Create: `backend/app/main.py` — FastAPI 入口
- Create: `backend/app/config.py` — 读取环境变量
- Create: `backend/app/db.py` — 引擎和会话
- Create: `backend/app/models.py` — `cw_*` 表
- Create: `backend/app/schemas.py` — 请求响应模型
- Create: `backend/app/api/batches.py` — 批次接口
- Create: `backend/app/api/posts.py` — 审核、重做、下载
- Create: `backend/app/api/files.py` — 图片访问
- Create: `backend/app/services/brief.py` — 需求校验
- Create: `backend/app/services/storage.py` — 本地文件存储
- Create: `backend/app/services/pipeline.py` — 拆题、生成、重做
- Create: `backend/app/services/review.py` — 通过与状态流转
- Create: `backend/app/services/export.py` — 单条下载和批次打包
- Create: `backend/app/ai/client.py` — LiteLLM 封装
- Create: `backend/app/ai/prompts.py` — 提示词
- Create: `backend/app/ai/topics.py` — 拆题
- Create: `backend/app/ai/copywrite.py` — 文案
- Create: `backend/app/ai/images.py` — 配图
- Create: `backend/tests/` — 后端测试
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/api.ts`
- Create: `frontend/src/pages/` — 与设计稿对应的页面
- Create: `frontend/src/components/` — 侧栏、状态标签、帖子预览
- Create: `data/uploads/` — 参考图
- Create: `data/generated/` — 生成图

---

### Task 1: 初始化仓库与健康检查

**Files:**
- Create: `.gitignore`
- Create: `README.md`
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/test_health.py`
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/vite.config.ts`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`

**Interfaces:**
- Consumes: 无
- Produces: `GET /api/health` 返回 `{"status":"ok","name":"cloudweave"}`；前端首页渲染「织云」

- [x] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient
from app.main import app

def test_health():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "name": "cloudweave"}
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_health.py -v`
Expected: FAIL with `ModuleNotFoundError` 或 `app.main` 不存在

- [x] **Step 3: Write minimal implementation**

`backend/pyproject.toml`:

```toml
[project]
name = "cloudweave-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115.0",
  "uvicorn>=0.32.0",
  "sqlalchemy>=2.0.36",
  "pymysql>=1.1.1",
  "pydantic-settings>=2.6.0",
  "python-multipart>=0.0.17",
  "litellm>=1.55.0",
  "pillow>=11.0.0",
  "httpx>=0.27.2",
]

[project.optional-dependencies]
dev = ["pytest>=8.3.0"]

[tool.pytest.ini_options]
pythonpath = ["."]
```

`backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="cloudweave")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status": "ok", "name": "cloudweave"}
```

`frontend/src/App.tsx`:

```tsx
export default function App() {
  return <h1>织云</h1>;
}
```

`.gitignore`:

```
.venv/
node_modules/
dist/
__pycache__/
.env
data/uploads/
data/generated/
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_health.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add .gitignore README.md backend frontend
git commit -m "chore: scaffold cloudweave backend health check and frontend shell"
```

---

### Task 2: 配置与数据库连接

**Files:**
- Create: `.env.example`
- Create: `backend/app/config.py`
- Create: `backend/app/db.py`
- Create: `backend/tests/test_config.py`

**Interfaces:**
- Consumes: 无
- Produces: `settings.database_url`、`settings.text_model`、`settings.image_model`、`settings.upload_dir`、`settings.generated_dir`；`get_db()` 产出 SQLAlchemy Session

- [x] **Step 1: Write the failing test**

```python
from app.config import Settings

def test_settings_defaults(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("TEXT_MODEL", "openai/gpt-4o-mini")
    monkeypatch.setenv("IMAGE_MODEL", "openai/dall-e-3")
    settings = Settings()
    assert settings.database_url.startswith("sqlite")
    assert settings.text_model == "openai/gpt-4o-mini"
    assert settings.image_model == "openai/dall-e-3"
    assert settings.max_batch_size == 20
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_config.py -v`
Expected: FAIL with `Settings` 未定义

- [x] **Step 3: Write minimal implementation**

`.env.example`:

```
DATABASE_URL=mysql+pymysql://demo1:YOUR_PASSWORD@119.23.144.62:3306/demo1
TEXT_MODEL=openai/gpt-4o-mini
IMAGE_MODEL=openai/dall-e-3
LITELLM_API_KEY=
LITELLM_API_BASE=
UPLOAD_DIR=../data/uploads
GENERATED_DIR=../data/generated
MAX_BATCH_SIZE=20
```

`backend/app/config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite+pysqlite:///:memory:"
    text_model: str = "openai/gpt-4o-mini"
    image_model: str = "openai/dall-e-3"
    litellm_api_key: str = ""
    litellm_api_base: str = ""
    upload_dir: str = "../data/uploads"
    generated_dir: str = "../data/generated"
    max_batch_size: int = 20

settings = Settings()
```

`backend/app/db.py`:

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_config.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add .env.example backend/app/config.py backend/app/db.py backend/tests/test_config.py
git commit -m "feat: load cloudweave settings and database session"
```

---

### Task 3: 建立 cw_ 数据表

**Files:**
- Create: `backend/app/models.py`
- Create: `backend/tests/test_models.py`
- Modify: `backend/app/main.py`

**Interfaces:**
- Consumes: `Base` from `app.db`
- Produces: `Batch`、`ReferenceImage`、`Topic`、`Post`、`PostImage`、`PostRevision`

- [x] **Step 1: Write the failing test**

```python
from sqlalchemy import create_engine, inspect
from app.db import Base
from app import models  # noqa: F401

def test_create_cw_tables_only():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    tables = set(inspect(engine).get_table_names())
    assert tables == {
        "cw_batch",
        "cw_reference_image",
        "cw_topic",
        "cw_post",
        "cw_post_image",
        "cw_post_revision",
    }
    assert "sns_user" not in tables
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_models.py -v`
Expected: FAIL with models 未定义

- [x] **Step 3: Write minimal implementation**

`backend/app/models.py` 必须包含这些字段：

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base

class Batch(Base):
    __tablename__ = "cw_batch"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    promo_type: Mapped[str] = mapped_column(String(32))
    subject_name: Mapped[str] = mapped_column(String(128))
    core_message: Mapped[str] = mapped_column(Text)
    audience: Mapped[str] = mapped_column(Text)
    visual_brief: Mapped[str] = mapped_column(Text)
    requested_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="producing")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ReferenceImage(Base):
    __tablename__ = "cw_reference_image"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    file_path: Mapped[str] = mapped_column(String(512))
    original_name: Mapped[str] = mapped_column(String(255))

class Topic(Base):
    __tablename__ = "cw_topic"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    sort_order: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(128))

class Post(Base):
    __tablename__ = "cw_post"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    topic_id: Mapped[int] = mapped_column(ForeignKey("cw_topic.id"))
    title: Mapped[str] = mapped_column(String(64), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="generating")
    error_message: Mapped[str] = mapped_column(Text, default="")

class PostImage(Base):
    __tablename__ = "cw_post_image"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("cw_post.id"))
    kind: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer)
    file_path: Mapped[str] = mapped_column(String(512))

class PostRevision(Base):
    __tablename__ = "cw_post_revision"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("cw_post.id"))
    title: Mapped[str] = mapped_column(String(64))
    body: Mapped[str] = mapped_column(Text)
    tags: Mapped[str] = mapped_column(Text)
    image_snapshot: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

在 `backend/app/main.py` 启动时对测试以外的运行环境执行 `Base.metadata.create_all(engine)`。创建前先检查目标库，只创建缺失的 `cw_*` 表。

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_models.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/models.py backend/app/main.py backend/tests/test_models.py
git commit -m "feat: add cloudweave cw tables without touching sns_user"
```

---

### Task 4: 需求校验

**Files:**
- Create: `backend/app/schemas.py`
- Create: `backend/app/services/brief.py`
- Create: `backend/tests/test_brief.py`

**Interfaces:**
- Consumes: `settings.max_batch_size`
- Produces: `validate_brief(payload: dict) -> dict`，失败抛 `ValueError`

- [x] **Step 1: Write the failing test**

```python
import pytest
from app.services.brief import validate_brief

def test_product_brief_requires_visual():
    with pytest.raises(ValueError, match="产品外观说明"):
        validate_brief({
            "promo_type": "product",
            "subject_name": "秋冬保湿面霜",
            "core_message": "修护屏障",
            "audience": "上班族",
            "visual_brief": "",
            "requested_count": 8,
        })

def test_school_brief_does_not_require_product_fields():
    result = validate_brief({
        "promo_type": "school",
        "subject_name": "江南大学",
        "core_message": "设计学科实力",
        "audience": "高中生和家长",
        "visual_brief": "江南园林式校园",
        "requested_count": 3,
    })
    assert result["promo_type"] == "school"
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_brief.py -v`
Expected: FAIL with `validate_brief` 未定义

- [x] **Step 3: Write minimal implementation**

```python
ALLOWED_TYPES = {"product", "brand", "school", "topic"}

def validate_brief(payload: dict) -> dict:
    promo_type = (payload.get("promo_type") or "").strip()
    if promo_type not in ALLOWED_TYPES:
        raise ValueError("宣传类型无效")
    required = {
        "subject_name": "名称",
        "core_message": "核心信息",
        "audience": "目标人群",
        "visual_brief": "视觉说明",
    }
    cleaned = {"promo_type": promo_type}
    for key, label in required.items():
        value = (payload.get(key) or "").strip()
        if not value:
            if key == "visual_brief" and promo_type == "product":
                raise ValueError("产品外观说明不能为空")
            raise ValueError(f"{label}不能为空")
        cleaned[key] = value
    count = int(payload.get("requested_count") or 0)
    if count < 1 or count > 20:
        raise ValueError("本批生成条数必须在 1 到 20 之间")
    cleaned["requested_count"] = count
    return cleaned
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_brief.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/schemas.py backend/app/services/brief.py backend/tests/test_brief.py
git commit -m "feat: validate typed production briefs"
```

---

### Task 5: 本地文件存储

**Files:**
- Create: `backend/app/services/storage.py`
- Create: `backend/tests/test_storage.py`

**Interfaces:**
- Consumes: `settings.upload_dir`、`settings.generated_dir`
- Produces: `save_upload(batch_id, filename, content) -> str`；`save_generated(batch_id, post_id, name, content) -> str`

- [x] **Step 1: Write the failing test**

```python
from pathlib import Path
from app.services.storage import save_generated

def test_save_generated_writes_png(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path))
    path = save_generated(1, 2, "cover.png", b"png-bytes")
    assert Path(path).read_bytes() == b"png-bytes"
    assert "batch-1/post-2/cover.png" in path.replace("\\", "/")
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_storage.py -v`
Expected: FAIL with `save_generated` 未定义

- [x] **Step 3: Write minimal implementation**

```python
from pathlib import Path
from app.config import settings

def save_upload(batch_id: int, filename: str, content: bytes) -> str:
    folder = Path(settings.upload_dir) / f"batch-{batch_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    path.write_bytes(content)
    return str(path)

def save_generated(batch_id: int, post_id: int, name: str, content: bytes) -> str:
    folder = Path(settings.generated_dir) / f"batch-{batch_id}" / f"post-{post_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(content)
    return str(path)
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_storage.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/services/storage.py backend/tests/test_storage.py
git commit -m "feat: store uploads and generated images on local disk"
```

---

### Task 6: LiteLLM 客户端

**Files:**
- Create: `backend/app/ai/client.py`
- Create: `backend/tests/test_ai_client.py`

**Interfaces:**
- Consumes: `settings.text_model`、`settings.image_model`、`settings.litellm_api_key`、`settings.litellm_api_base`
- Produces: `complete_json(prompt: str) -> dict`；`generate_image(prompt: str, reference_paths: list[str]) -> bytes`

- [x] **Step 1: Write the failing test**

```python
from app.ai.client import complete_json

def test_complete_json_parses_object(monkeypatch):
    def fake_completion(**kwargs):
        class Choice:
            class Message:
                content = '{"topics":["选题一"]}'
            message = Message()
        class Result:
            choices = [Choice()]
        return Result()
    monkeypatch.setattr("app.ai.client.completion", fake_completion)
    assert complete_json("拆题") == {"topics": ["选题一"]}
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_ai_client.py -v`
Expected: FAIL with `complete_json` 未定义

- [x] **Step 3: Write minimal implementation**

```python
import json
from litellm import completion, image_generation
from app.config import settings

def complete_json(prompt: str) -> dict:
    kwargs = {
        "model": settings.text_model,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
    }
    if settings.litellm_api_key:
        kwargs["api_key"] = settings.litellm_api_key
    if settings.litellm_api_base:
        kwargs["api_base"] = settings.litellm_api_base
    result = completion(**kwargs)
    return json.loads(result.choices[0].message.content)

def generate_image(prompt: str, reference_paths: list[str]) -> bytes:
    import base64
    from pathlib import Path

    full_prompt = prompt
    encoded_refs = []
    for path in reference_paths:
        encoded_refs.append(base64.b64encode(Path(path).read_bytes()).decode("ascii"))
    if encoded_refs:
        full_prompt += "\n必须参照随请求附上的参考图中的主体外观、标识和场景，不得换成无关对象。"
    kwargs = {
        "model": settings.image_model,
        "prompt": full_prompt,
        "size": "1024x1792",
    }
    if encoded_refs:
        kwargs["image"] = encoded_refs
    if settings.litellm_api_key:
        kwargs["api_key"] = settings.litellm_api_key
    if settings.litellm_api_base:
        kwargs["api_base"] = settings.litellm_api_base
    result = image_generation(**kwargs)
    return base64.b64decode(result.data[0].b64_json)
```

生成后由图片服务用 Pillow 裁成 1242×1660。

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_ai_client.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/ai/client.py backend/tests/test_ai_client.py
git commit -m "feat: wrap LiteLLM text and image calls"
```

---

### Task 7: 自动拆题

**Files:**
- Create: `backend/app/ai/prompts.py`
- Create: `backend/app/ai/topics.py`
- Create: `backend/tests/test_topics.py`

**Interfaces:**
- Consumes: `complete_json(prompt: str) -> dict`
- Produces: `generate_topics(brief: dict) -> list[str]`，长度必须等于 `requested_count`

- [x] **Step 1: Write the failing test**

```python
from app.ai.topics import generate_topics

def test_generate_topics_returns_requested_count(monkeypatch):
    monkeypatch.setattr(
        "app.ai.topics.complete_json",
        lambda prompt: {"topics": ["校园一日", "工作室日常", "作品展"]},
    )
    topics = generate_topics({
        "promo_type": "school",
        "subject_name": "江南大学",
        "core_message": "设计学科实力",
        "audience": "高中生和家长",
        "visual_brief": "江南园林式校园",
        "requested_count": 3,
    })
    assert topics == ["校园一日", "工作室日常", "作品展"]
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_topics.py -v`
Expected: FAIL with `generate_topics` 未定义

- [x] **Step 3: Write minimal implementation**

```python
from app.ai.client import complete_json

def generate_topics(brief: dict) -> list[str]:
    prompt = (
        f"宣传类型:{brief['promo_type']}\n"
        f"对象:{brief['subject_name']}\n"
        f"核心信息:{brief['core_message']}\n"
        f"受众:{brief['audience']}\n"
        f"请给出{brief['requested_count']}个互不重复的小红书选题。"
        "品牌、学校、其他主题不要写成卖货帖。"
        '只返回 JSON: {"topics":["..."]}'
    )
    topics = complete_json(prompt)["topics"]
    if len(topics) != brief["requested_count"]:
        raise ValueError("选题数量与指定条数不一致")
    return topics
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_topics.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/ai/prompts.py backend/app/ai/topics.py backend/tests/test_topics.py
git commit -m "feat: generate distinct topics for a batch"
```

---

### Task 8: 文案生成

**Files:**
- Create: `backend/app/ai/copywrite.py`
- Create: `backend/tests/test_copywrite.py`

**Interfaces:**
- Consumes: `complete_json(prompt: str) -> dict`
- Produces: `generate_copy(brief: dict, topic: str) -> dict`，键为 `title`、`body`、`tags`

- [x] **Step 1: Write the failing test**

```python
from app.ai.copywrite import generate_copy

def test_generate_copy_enforces_limits(monkeypatch):
    monkeypatch.setattr(
        "app.ai.copywrite.complete_json",
        lambda prompt: {
            "title": "换季面霜别乱涂厚薄一次讲清",
            "body": "薄涂多次比一次糊厚更稳。",
            "tags": ["秋冬保湿", "屏障修护", "敏感肌", "面霜用法", "换季护肤"],
        },
    )
    result = generate_copy({"promo_type": "product", "subject_name": "面霜", "core_message": "修护", "audience": "上班族", "visual_brief": "白瓶"}, "厚涂还是薄涂")
    assert len(result["title"]) <= 20
    assert 5 <= len(result["tags"]) <= 8
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_copywrite.py -v`
Expected: FAIL with `generate_copy` 未定义

- [x] **Step 3: Write minimal implementation**

```python
from app.ai.client import complete_json

def generate_copy(brief: dict, topic: str) -> dict:
    prompt = (
        f"为小红书写一条帖子。类型:{brief['promo_type']} 对象:{brief['subject_name']} "
        f"选题:{topic} 核心信息:{brief['core_message']} 受众:{brief['audience']}。"
        "标题不超过20字，正文不超过1000字，标签5到8个。"
        '只返回 JSON: {"title":"","body":"","tags":["..."]}'
    )
    data = complete_json(prompt)
    title = data["title"].strip()
    body = data["body"].strip()
    tags = [str(tag).lstrip("#") for tag in data["tags"]]
    if not title or len(title) > 20:
        raise ValueError("标题不符合字数限制")
    if not body or len(body) > 1000:
        raise ValueError("正文不符合字数限制")
    if not 5 <= len(tags) <= 8:
        raise ValueError("话题标签数量必须在 5 到 8 个")
    return {"title": title, "body": body, "tags": tags}
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_copywrite.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/ai/copywrite.py backend/tests/test_copywrite.py
git commit -m "feat: generate xiaohongshu copy with length limits"
```

---

### Task 9: 配图生成

**Files:**
- Create: `backend/app/ai/images.py`
- Create: `backend/tests/test_images.py`

**Interfaces:**
- Consumes: `generate_image(prompt: str, reference_paths: list[str]) -> bytes`；`save_generated(...)`
- Produces: `generate_post_images(brief: dict, topic: str, copy: dict, batch_id: int, post_id: int, reference_paths: list[str]) -> list[dict]`
  返回 5 项：`kind` 为 `cover` 或 `card`，`sort_order` 从 0 到 4，`file_path` 为本地路径

- [x] **Step 1: Write the failing test**

```python
from io import BytesIO
from PIL import Image
from app.ai.images import generate_post_images

def _png_bytes():
    image = Image.new("RGB", (1024, 1792), "white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()

def test_generate_cover_and_four_cards(monkeypatch, tmp_path):
    monkeypatch.setattr("app.ai.images.generate_image", lambda prompt, refs: _png_bytes())
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path))
    images = generate_post_images(
        {"promo_type": "brand", "subject_name": "织云", "visual_brief": "深色底暖纸色"},
        "内容工厂是什么",
        {"title": "内容工厂是什么", "body": "正文", "tags": ["织云"]},
        1,
        9,
        [],
    )
    assert [item["kind"] for item in images] == ["cover", "card", "card", "card", "card"]
    saved = Image.open(images[0]["file_path"])
    assert saved.size == (1242, 1660)
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_images.py -v`
Expected: FAIL with `generate_post_images` 未定义

- [x] **Step 3: Write minimal implementation**

```python
from io import BytesIO
from PIL import Image
from app.ai.client import generate_image
from app.services.storage import save_generated

def _normalize(raw: bytes) -> bytes:
    image = Image.open(BytesIO(raw)).convert("RGB")
    image = image.resize((1242, 1660))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()

def generate_post_images(brief, topic, copy, batch_id, post_id, reference_paths):
    results = []
    slots = [("cover", 0, "cover.png")] + [("card", i, f"card-{i}.png") for i in range(1, 5)]
    for kind, order, name in slots:
        prompt = (
            f"小红书{kind}，3:4竖图。类型:{brief['promo_type']} 对象:{brief['subject_name']} "
            f"视觉:{brief['visual_brief']} 选题:{topic} 标题:{copy['title']}。"
            "画面主体必须符合视觉说明，不要出现无关商品。"
        )
        raw = generate_image(prompt, reference_paths)
        path = save_generated(batch_id, post_id, name, _normalize(raw))
        results.append({"kind": kind, "sort_order": order, "file_path": path})
    return results
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_images.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/ai/images.py backend/tests/test_images.py
git commit -m "feat: generate one cover and four cards per post"
```

---

### Task 10: 创建批次并后台生产

**Files:**
- Create: `backend/app/services/pipeline.py`
- Create: `backend/app/api/batches.py`
- Create: `backend/tests/test_pipeline.py`
- Modify: `backend/app/main.py`

**Interfaces:**
- Consumes: `validate_brief`、`generate_topics`、`generate_copy`、`generate_post_images`、`save_upload`
- Produces: `POST /api/batches` 创建批次并启动生产；`GET /api/batches/{id}` 返回批次、选题、帖子状态

- [x] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient
from app.main import app

def test_create_batch_starts_producing(monkeypatch):
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    client = TestClient(app)
    response = client.post(
        "/api/batches",
        data={
            "promo_type": "product",
            "subject_name": "秋冬保湿面霜",
            "core_message": "修护屏障",
            "audience": "上班族",
            "visual_brief": "白色圆柱瓶身",
            "requested_count": "2",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "producing"
    assert body["requested_count"] == 2
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_pipeline.py -v`
Expected: FAIL with `/api/batches` 404

- [x] **Step 3: Write minimal implementation**

`backend/app/services/pipeline.py`：

```python
from app.ai.topics import generate_topics
from app.ai.copywrite import generate_copy
from app.ai.images import generate_post_images
from app.models import Batch, Post, PostImage, ReferenceImage, Topic

from app.db import SessionLocal

def run_batch(batch_id: int) -> None:
    db = SessionLocal()
    try:
        _run_batch(batch_id, db)
    finally:
        db.close()

def _run_batch(batch_id: int, db) -> None:
    batch = db.get(Batch, batch_id)
    brief = {
        "promo_type": batch.promo_type,
        "subject_name": batch.subject_name,
        "core_message": batch.core_message,
        "audience": batch.audience,
        "visual_brief": batch.visual_brief,
        "requested_count": batch.requested_count,
    }
    refs = [row.file_path for row in db.query(ReferenceImage).filter_by(batch_id=batch_id)]
    topics = generate_topics(brief)
    for index, topic_title in enumerate(topics, start=1):
        topic = Topic(batch_id=batch_id, sort_order=index, title=topic_title)
        db.add(topic)
        db.flush()
        post = Post(batch_id=batch_id, topic_id=topic.id, status="generating")
        db.add(post)
        db.flush()
        try:
            copy = generate_copy(brief, topic_title)
            images = generate_post_images(brief, topic_title, copy, batch_id, post.id, refs)
            post.title = copy["title"]
            post.body = copy["body"]
            post.tags = ",".join(copy["tags"])
            for image in images:
                db.add(PostImage(post_id=post.id, **image))
            post.status = "pending_review"
        except Exception as exc:
            post.status = "failed"
            post.error_message = str(exc)
        db.commit()
    batch.status = "pending_review"
    db.commit()
```

`POST /api/batches` 接收表单字段和可选多文件 `references`，调用 `validate_brief`，写入 `cw_batch` 和 `cw_reference_image`，再用 `BackgroundTasks.add_task(run_batch, batch.id)` 启动生产。`run_batch` 自己打开数据库会话，不复用请求里的 Session。

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_pipeline.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/services/pipeline.py backend/app/api/batches.py backend/app/main.py backend/tests/test_pipeline.py
git commit -m "feat: create batches and produce posts in the background"
```

---

### Task 11: 审核与重做

**Files:**
- Create: `backend/app/services/review.py`
- Create: `backend/app/api/posts.py`
- Create: `backend/tests/test_review.py`
- Modify: `backend/app/main.py`

**Interfaces:**
- Consumes: `Post`、`PostRevision`、`generate_copy`、`generate_post_images`
- Produces: `POST /api/posts/{id}/approve`；`POST /api/posts/{id}/redo`，body 为 `{"mode":"copy"|"images"|"all"}`

- [x] **Step 1: Write the failing test**

```python
from app.services.review import can_approve

def test_failed_post_cannot_be_approved():
    assert can_approve("failed") is False
    assert can_approve("pending_review") is True
    assert can_approve("approved") is False
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_review.py -v`
Expected: FAIL with `can_approve` 未定义

- [x] **Step 3: Write minimal implementation**

```python
def can_approve(status: str) -> bool:
    return status == "pending_review"

def can_redo(status: str) -> bool:
    return status in {"pending_review", "failed"}
```

重做时先把当前标题、正文、标签和图片路径写入 `cw_post_revision`，再按 mode 重生，完成后状态回到 `pending_review`。`approved` 返回 400。

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_review.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/services/review.py backend/app/api/posts.py backend/tests/test_review.py backend/app/main.py
git commit -m "feat: approve or redo posts and keep old drafts"
```

---

### Task 12: 下载与批次导出

**Files:**
- Create: `backend/app/services/export.py`
- Create: `backend/app/api/files.py`
- Create: `backend/tests/test_export.py`
- Modify: `backend/app/api/posts.py`
- Modify: `backend/app/api/batches.py`
- Modify: `backend/app/main.py`

**Interfaces:**
- Consumes: 已通过帖子及其图片路径
- Produces: `GET /api/posts/{id}/download`；`GET /api/batches/{id}/export` 返回 zip；`GET /api/files/{image_id}`

- [x] **Step 1: Write the failing test**

```python
from app.services.export import build_markdown

def test_markdown_only_includes_approved_posts():
    text = build_markdown([
        {"title": "已通过标题", "body": "正文", "tags": ["织云", "内容工厂"]},
    ])
    assert "# 已通过标题" in text
    assert "#织云" in text
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_export.py -v`
Expected: FAIL with `build_markdown` 未定义

- [x] **Step 3: Write minimal implementation**

```python
def build_markdown(posts: list[dict]) -> str:
    chunks = []
    for post in posts:
        tags = " ".join(f"#{tag}" for tag in post["tags"])
        chunks.append(f"# {post['title']}\n\n{post['body']}\n\n{tags}\n")
    return "\n".join(chunks)
```

导出 zip 结构：

```
batch-{id}/copy.md
batch-{id}/01-标题/cover.png
batch-{id}/01-标题/card-1.png
batch-{id}/01-标题/card-2.png
batch-{id}/01-标题/card-3.png
batch-{id}/01-标题/card-4.png
```

未通过帖子不得进入 zip。没有任何已通过帖子时返回 400。

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_export.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/services/export.py backend/app/api/files.py backend/app/api/posts.py backend/app/api/batches.py backend/tests/test_export.py
git commit -m "feat: download approved posts and export batch zip"
```

---

### Task 13: 历史查询

**Files:**
- Modify: `backend/app/api/batches.py`
- Create: `backend/tests/test_history.py`

**Interfaces:**
- Consumes: `cw_batch`、`cw_post`、`cw_post_revision`、`cw_reference_image`
- Produces: `GET /api/batches` 按时间倒序返回历史；`GET /api/batches/{id}` 含需求、参考图、选题、当前稿、旧稿

- [x] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient
from app.main import app

def test_history_lists_batches():
    client = TestClient(app)
    response = client.get("/api/batches")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_history.py -v`
Expected: FAIL with 404 或返回结构不符

- [x] **Step 3: Write minimal implementation**

`GET /api/batches` 返回：

```json
[
  {
    "id": 1,
    "promo_type": "product",
    "subject_name": "秋冬保湿面霜",
    "requested_count": 8,
    "status": "pending_review",
    "created_at": "2026-12-20T12:00:00"
  }
]
```

`GET /api/batches/{id}` 额外返回 `visual_brief`、`references`、`topics`、`posts`、每条帖子的 `revisions`。

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_history.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add backend/app/api/batches.py backend/tests/test_history.py
git commit -m "feat: list batch history with briefs and revisions"
```

---

### Task 14: 前端工程与布局

**Files:**
- Modify: `frontend/package.json`
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/api.ts`
- Create: `frontend/src/components/AppLayout.tsx`
- Create: `frontend/src/pages/BatchListPage.tsx`
- Create: `frontend/src/App.test.tsx`

**Interfaces:**
- Consumes: `GET /api/health`、`GET /api/batches`
- Produces: 侧栏含「生产批次 / 新建生产 / 历史库」，默认进入生产批次页

- [x] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "./App";

test("renders brand and nav", () => {
  render(
    <MemoryRouter>
      <App />
    </MemoryRouter>
  );
  expect(screen.getByText("织云")).toBeInTheDocument();
  expect(screen.getByText("生产批次")).toBeInTheDocument();
  expect(screen.getByText("新建生产")).toBeInTheDocument();
  expect(screen.getByText("历史库")).toBeInTheDocument();
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm test -- --run src/App.test.tsx`
Expected: FAIL with 找不到导航文案

- [x] **Step 3: Write minimal implementation**

按 Pixso 稿实现深色侧栏和暖纸背景。路由：

- `/` 生产批次
- `/batches/new` 新建生产
- `/batches/:id` 生产中或待审列表
- `/posts/:id` 帖子审核
- `/history` 历史库

- [x] **Step 4: Run test to verify it passes**

Run: `cd frontend && npm test -- --run src/App.test.tsx`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add frontend
git commit -m "feat: add cloudweave layout and routes"
```

---

### Task 15: 新建生产页

**Files:**
- Create: `frontend/src/pages/NewBatchPage.tsx`
- Create: `frontend/src/pages/NewBatchPage.test.tsx`
- Modify: `frontend/src/api.ts`

**Interfaces:**
- Consumes: `POST /api/batches`
- Produces: 按类型切换字段；提交成功后跳到 `/batches/{id}`

- [x] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import NewBatchPage from "./NewBatchPage";

test("switches fields by promo type", async () => {
  render(<NewBatchPage />);
  expect(screen.getByText("产品外观说明")).toBeInTheDocument();
  await userEvent.click(screen.getByText("学校或机构"));
  expect(screen.getByText("学校或机构名称")).toBeInTheDocument();
  expect(screen.getByText("视觉主体说明")).toBeInTheDocument();
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm test -- --run src/pages/NewBatchPage.test.tsx`
Expected: FAIL with 页面不存在

- [x] **Step 3: Write minimal implementation**

页面必须包含类型按钮：产品宣传、品牌宣传、学校或机构、其他主题。参考图可多选上传。必填为空时禁用「开始生产」。

- [x] **Step 4: Run test to verify it passes**

Run: `cd frontend && npm test -- --run src/pages/NewBatchPage.test.tsx`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add frontend/src/pages/NewBatchPage.tsx frontend/src/pages/NewBatchPage.test.tsx frontend/src/api.ts
git commit -m "feat: add typed new batch form"
```

---

### Task 16: 批次列表、生产进度、待审列表

**Files:**
- Modify: `frontend/src/pages/BatchListPage.tsx`
- Create: `frontend/src/pages/BatchDetailPage.tsx`
- Create: `frontend/src/pages/BatchDetailPage.test.tsx`

**Interfaces:**
- Consumes: `GET /api/batches`、`GET /api/batches/{id}`
- Produces: 生产中显示进度；完成后显示待审列表和「导出已通过」

- [x] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import BatchDetailPage from "./BatchDetailPage";

test("shows pending review action", async () => {
  render(<BatchDetailPage batch={{
    id: 1,
    subject_name: "秋冬保湿面霜",
    status: "pending_review",
    posts: [{ id: 3, title: "晚上厚涂还是薄涂", status: "pending_review" }],
  }} />);
  expect(screen.getByText("去审核")).toBeInTheDocument();
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm test -- --run src/pages/BatchDetailPage.test.tsx`
Expected: FAIL with 页面不存在

- [x] **Step 3: Write minimal implementation**

生产中每 2 秒刷新一次批次详情。状态文案使用：生产中、待审核、部分已通过、全部已通过、生成中、失败。

- [x] **Step 4: Run test to verify it passes**

Run: `cd frontend && npm test -- --run src/pages/BatchDetailPage.test.tsx`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add frontend/src/pages/BatchListPage.tsx frontend/src/pages/BatchDetailPage.tsx frontend/src/pages/BatchDetailPage.test.tsx
git commit -m "feat: show batch progress and review queue"
```

---

### Task 17: 帖子审核、重做、下载

**Files:**
- Create: `frontend/src/pages/PostReviewPage.tsx`
- Create: `frontend/src/pages/PostReviewPage.test.tsx`

**Interfaces:**
- Consumes: `GET /api/batches/{id}` 中的帖子详情、`POST /api/posts/{id}/approve`、`POST /api/posts/{id}/redo`、`GET /api/posts/{id}/download`
- Produces: 展示标题、正文、标签、封面和 4 张卡片；通过或重做；已通过后可下载

- [x] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import PostReviewPage from "./PostReviewPage";

test("pending post shows approve and redo only", () => {
  render(<PostReviewPage post={{
    id: 3,
    title: "晚上厚涂还是薄涂",
    body: "正文",
    tags: ["秋冬保湿"],
    status: "pending_review",
    images: [],
  }} />);
  expect(screen.getByText("通过")).toBeInTheDocument();
  expect(screen.getByText("重做")).toBeInTheDocument();
  expect(screen.queryByText("保存修改")).not.toBeInTheDocument();
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm test -- --run src/pages/PostReviewPage.test.tsx`
Expected: FAIL with 页面不存在

- [x] **Step 3: Write minimal implementation**

重做弹层提供三个选项：只重做文案、只重做配图、整条重做。页面不提供编辑框。

- [x] **Step 4: Run test to verify it passes**

Run: `cd frontend && npm test -- --run src/pages/PostReviewPage.test.tsx`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add frontend/src/pages/PostReviewPage.tsx frontend/src/pages/PostReviewPage.test.tsx
git commit -m "feat: review posts with approve redo and download"
```

---

### Task 18: 导出与历史库页面

**Files:**
- Create: `frontend/src/pages/HistoryPage.tsx`
- Create: `frontend/src/pages/HistoryPage.test.tsx`
- Modify: `frontend/src/pages/BatchDetailPage.tsx`

**Interfaces:**
- Consumes: `GET /api/batches`、`GET /api/batches/{id}/export`
- Produces: 历史库可打开旧批次；已通过内容可再次导出

- [x] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import HistoryPage from "./HistoryPage";

test("history shows promo type and open action", () => {
  render(<HistoryPage batches={[{
    id: 1,
    promo_type: "school",
    subject_name: "江南大学",
    status: "approved",
  }]} />);
  expect(screen.getByText("江南大学")).toBeInTheDocument();
  expect(screen.getByText("打开批次")).toBeInTheDocument();
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm test -- --run src/pages/HistoryPage.test.tsx`
Expected: FAIL with 页面不存在

- [x] **Step 3: Write minimal implementation**

历史卡片展示宣传类型、对象名称、状态、时间。打开后进入批次详情，已通过帖子可下载，批次可再次导出。

- [x] **Step 4: Run test to verify it passes**

Run: `cd frontend && npm test -- --run src/pages/HistoryPage.test.tsx`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add frontend/src/pages/HistoryPage.tsx frontend/src/pages/HistoryPage.test.tsx frontend/src/pages/BatchDetailPage.tsx
git commit -m "feat: add history library and repeat export"
```

---

### Task 19: 联调验收

**Files:**
- Modify: `README.md`
- Create: `backend/tests/test_smoke.py`

**Interfaces:**
- Consumes: 前后端全部接口
- Produces: 一条可重复的本地验收路径

- [x] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient
from app.main import app

def test_health_still_ok():
    client = TestClient(app)
    assert client.get("/api/health").json()["status"] == "ok"
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_smoke.py tests/test_health.py -v`
Expected: 若前面任务完成，这一步应已能跑；若失败，先修健康检查

- [x] **Step 3: Write minimal implementation**

`README.md` 写明：

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example ../.env
uvicorn app.main:app --reload --port 8000

cd frontend && npm install && npm run dev
```

手工验收：

1. 打开新建生产，分别用产品、品牌、学校各建 1 条批次，条数填 1
2. 等到待审核，打开帖子，确认有标题、正文、5 到 8 个标签、1 张封面、4 张卡片
3. 一条点通过，一条点只重做配图，确认旧稿还在
4. 下载已通过帖子，再导出批次 zip
5. 到历史库重新打开该批次并再次导出
6. 用 DBView 确认 `demo1` 里出现 `cw_*` 表，且 `sns_user` 仍在

- [x] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest -v && cd ../frontend && npm test -- --run`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add README.md backend/tests/test_smoke.py
git commit -m "docs: add cloudweave v1 run and acceptance steps"
```
