# 织云 CloudWeave

单人使用的小红书图文内容工厂。第一版支持按宣传类型提交需求、后台批量生成帖子、人工审核通过或重做、单条下载、批次导出，以及历史回看。

第一版不做登录。请把服务放在不对外公开的环境中使用。

## 环境要求

- Python 3.11+
- Node.js 18+
- 正式数据写入 MySQL `demo1`。新表一律 `cw_` 前缀，不会改动已有表 `sns_user`
- 文案模型和图片模型通过 LiteLLM 以 Python 库方式调用，不单独部署 Proxy
- 默认接入火山方舟。文案用 `volcengine/doubao-seed-2-1-pro-260628`，配图用 `volcengine/doubao-seedream-5-5-261028`

没有 MySQL 密码或模型密钥时，后端仍可启动；单元测试使用 SQLite 和 mock 的 LiteLLM 客户端。真实 `demo1` 联调和真实出图需要自行填写 `.env`。

## 启动

```bash
cp .env.example .env
# 编辑 .env，填入 DATABASE_URL、ARK_API_KEY 等，不要把真实密码提交进仓库
# 如果方舟控制台给的是 Endpoint ID，把 TEXT_MODEL / IMAGE_MODEL 改成 volcengine/<Endpoint ID>

cd backend
uv run uvicorn app.main:app --reload --port 8000
```

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 http://localhost:5173 。前端开发服务器会把 `/api` 代理到 http://localhost:8000 。

图片保存在服务器本地磁盘：

- 参考图：`data/uploads`
- 生成图：`data/generated`

MySQL 只保存路径和元数据。

## 测试

```bash
cd backend
uv run python -m pytest -v

cd ../frontend
npm test -- --run
npm run build
```

## 手工验收

1. 打开新建生产，分别用产品、品牌、学校各建 1 条批次，条数填 1
2. 等到待审核，打开帖子，确认有标题、正文、5 到 8 个标签、1 张封面、4 张卡片
3. 一条点通过，一条点只重做配图，确认旧稿还在
4. 下载已通过帖子，再导出批次 zip
5. 到历史库重新打开该批次并再次导出
6. 用数据库工具确认 `demo1` 里出现 `cw_*` 表，且 `sns_user` 仍在

## 主要接口

- `GET /api/health`
- `POST /api/batches` 创建批次并开始生产
- `GET /api/batches` 历史批次
- `GET /api/batches/{id}` 批次详情
- `GET /api/batches/{id}/export` 导出已通过帖子 zip
- `POST /api/posts/{id}/approve` 通过
- `POST /api/posts/{id}/redo` 重做，body 为 `{"mode":"copy"|"images"|"all"}`
- `GET /api/posts/{id}/download` 下载已通过帖子
- `GET /api/files/{image_id}` 读取生成图
