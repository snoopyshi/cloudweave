# 织云 CloudWeave

单人使用的小红书图文内容工厂。支持按宣传类型提交需求、后台批量生成帖子、人工审核通过或重做、单条下载、批次导出，以及历史回看。

本版本继续不做登录。请把服务放在不对外公开的环境中使用。

## 环境要求

- Python 3.11+
- Node.js 18+
- 正式数据写入 MySQL `demo1`。新表一律 `cw_` 前缀，不会改动已有表 `sns_user`
- 启动时只补缺失的 `cw_` 表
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
- 素材库图片：`data/library`

MySQL 只保存路径和元数据。

## 用量展示

系统只统计模型用量，不计算金额。

每个批次会记录：

- 文本调用次数：拆题和写文案都算，含重做
- 输入 token、输出 token
- 出图张数
- 参考图张数：每次出图请求实际送出的参考图数量，按调用累加

拆题计入批次合计，不计入单条帖子。写文案和出图计入对应帖子，再汇总进批次。重做会新增用量，旧明细保留。旧批次没有明细时显示 0。

页面位置：

- 生产批次列表：每张卡片显示该批次用量合计
- 批次详情：顶部显示整批合计，每条帖子显示该帖用量
- 历史库：每张卡片显示该批次用量合计

展示示例：`文本 3 次 · 输入 1200 / 输出 800 token · 出图 5 张`。有参考图时会同时显示参考图张数。生产中的批次仍每 2 秒刷新，用量会跟着增加。

## 素材库组帖

素材库只给学校或机构宣传使用。产品、品牌、其他主题继续走生成配图。

用法：

1. 打开侧栏「素材库」，按内容类型新建相册，例如日常教学、教室环境、学生出品
2. 可重命名相册，并向指定相册一次上传多张图片
3. 新建学校或机构批次时，必须手动选择「生成配图」或「素材库组帖」
4. 选择素材库组帖后，系统用本批核心信息做字面关键词匹配相册
5. 封面和 4 张卡片都从已匹配相册中的真实图片挑选，不生成新图
6. 主题匹配不到相册，或已匹配相册没有图片时，整批失败并给出提示

匹配规则：主题中出现相册名称，或出现相册名称拆出的关键词，即视为匹配成功。第一期不做同义词扩展。匹配到多个相册时，从这些相册一起选图。

素材库组帖完成后，审核、重做、下载、导出和历史库沿用原规则。只重做配图时保留文案，并从本批已匹配相册重新挑选封面和卡片。历史库会标明该批次走的是生成配图还是素材库组帖。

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
6. 查看批次列表、批次详情和历史库中的用量合计，确认页面不展示金额
7. 在素材库新建相册并上传图片，再用学校或机构的素材库组帖路径生产一批
8. 确认素材库组帖的封面和卡片来自已匹配相册；故意用不匹配的主题，确认整批失败并提示
9. 用数据库工具确认 `demo1` 里出现 `cw_*` 表，且 `sns_user` 仍在

## 主要接口

- `GET /api/health`
- `POST /api/batches` 创建批次并开始生产
- `GET /api/batches` 历史批次，含用量合计和出图路径
- `GET /api/batches/{id}` 批次详情，含批次用量和每条帖子用量
- `GET /api/batches/{id}/export` 导出已通过帖子 zip
- `POST /api/posts/{id}/approve` 通过
- `POST /api/posts/{id}/redo` 重做，body 为 `{"mode":"copy"|"images"|"all"}`
- `GET /api/posts/{id}/download` 下载已通过帖子
- `GET /api/files/{image_id}` 读取生成图
- `GET /api/albums` 列出相册
- `POST /api/albums` 新建相册
- `PATCH /api/albums/{id}` 重命名相册
- `POST /api/albums/{id}/images` 向相册上传图片
- `GET /api/library/{image_id}` 读取素材库图片
