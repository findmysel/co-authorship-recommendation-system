# 项目启动说明 (Startup Instructions)

该项目包含一个基于 FastAPI 的后端和一个基于 Vue 3 + Vite 的前端，使用 Neo4j 和 PostgreSQL 作为数据库。

## 1. 启动项目 (推荐使用 Docker)

为了简化环境配置，建议使用 Docker Compose 启动整个应用栈。

### 前提条件
- 安装 [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### 启动命令
在项目根目录下，打开终端运行：

```bash
docker-compose up --build
```

首次运行可能需要几分钟来下载镜像和构建依赖。

启动成功后，您将看到以下服务正在运行：
- **Frontend**: http://localhost:5173 (应用主界面)
- **Backend API**: http://localhost:8000
- **API Docs (Swagger)**: http://localhost:8000/docs
- **Neo4j Browser**: http://localhost:7474 (用户名/密码: neo4j/neo4j)
- **Postgres**: 端口 5432 (用户名/密码: postgres/postgres, 数据库: papers)

## 2. 数据导入 (Data Ingestion)

首次启动后，数据库是空的。您需要通过 API 导入初始数据。

1. 打开浏览器访问 Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
2. 找到 `pipeline` 部分的 POST 接口 `/api/pipeline/openalex/ingest_by_query`。
3. 点击 "Try it out"。
4. 输入查询关键词，例如 `"Graph Neural Networks"` 或 `"Artificial Intelligence"`。
5. 点击 "Execute"。

后台将从 OpenAlex 抓取论文和作者数据并存入 Neo4j 数据库。可以在终端查看后端日志以确认进度。

## 3. 本地开发 (不使用 Docker Compose 启动服务)

如果您希望在本地分别运行服务（例如进行开发调试）：

### 后端 (Backend)
1. 确保已启动 Neo4j 和 PostgreSQL 服务（可以使用 Docker 单独启动数据库）。
2. 进入 backend 目录：
   ```bash
   cd backend
   ```
3. 创建并激活虚拟环境 (可选但推荐)。
4. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
5. 启动服务：
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

### 前端 (Frontend)
1. 进入 frontend 目录：
   ```bash
   cd frontend
   ```
2. 安装依赖：
   ```bash
   npm install
   ```
3. 启动开发服务器：
   ```bash
   npm run dev
   ```

## 4. 常见问题

- **数据库连接失败**: 请检查 `docker-compose.yml` 中的环境变量是否与您的本地数据库配置一致（如果仅在本地运行服务）。
- **Neo4j 认证**: 默认设置为 `neo4j/neo4j`。首次登录 Neo4j Browser 可能需要重置密码，或者在 docker 环境变量中指定。
