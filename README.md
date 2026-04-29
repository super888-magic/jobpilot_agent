# JobPilot Agent

中文 AI 求职投递规划系统。它面向 AI 应用工程师作品集场景，支持注册登录、PDF 简历解析、CSV 岗位导入、Agent 岗位优先级排序、投递任务生成和样例评测。

## 项目架构

```text
React + Vite + Ant Design
        |
        | HTTP /api
        v
FastAPI + SQLAlchemy + Pydantic
        |
        | SQLite / PostgreSQL
        v
JobPilot data

FastAPI services:
- resume_parser：PDF 简历文本抽取和规则画像
- csv_importer：岗位 CSV 校验与导入
- agent：岗位本地评分、智谱 GLM 精排、投递任务生成
- sample_library：样例简历和样例岗位加载
```

核心设计是“本地规则兜底 + 模型增强”。岗位分析先用本地规则快速排序，再把 Top 候选交给智谱 GLM 精排；模型超时、限流或返回异常时，系统会回退到本地评分，避免前端长时间等待。

## 功能

- 上传 PDF 简历并抽取技能、项目、教育和目标关键词
- 批量导入岗位 CSV，校验必填字段并返回无效行
- 内置 20 份合成 PDF 简历样例、结构化画像和 100 条岗位样例
- 样例库支持一键初始化演示数据，适合面试现场快速展示
- Agent 固定执行 `parse_resume -> normalize_jobs -> score_jobs -> generate_tasks`
- 根据技能匹配、城市匹配、岗位方向、薪资、成长价值、成功概率生成岗位排序
- 自动生成投递任务、简历定制任务和面试准备事项
- 支持任务状态流转、投递进度看板和推荐 Top 5
- 支持智谱 GLM OpenAI 兼容接口；未配置 Key 时使用本地启发式逻辑，便于演示

## 快速启动

复制环境变量文件：

```bash
cp .env.example .env
```

启动完整环境：

```bash
docker compose up --build
```

访问：

- 前端：http://localhost:3000
- 后端 API：http://localhost:8000/docs

## 本地开发

后端：

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

前端：

```bash
cd frontend
npm install
npm run dev
```

## 环境变量

- `DATABASE_URL`：数据库连接，Docker 默认使用 PostgreSQL
- `SECRET_KEY`：JWT 签名密钥
- `ZAI_API_KEY`：智谱 API Key
- `ZAI_MODEL`：模型名称，默认 `glm-4-flash`
- `ZAI_BASE_URL`：默认 `https://open.bigmodel.cn/api/paas/v4/`

## CSV 格式

必填列：

```csv
company,title,city,salary,jd
```

可选列：

```csv
source,url,tech_stack,deadline
```

参考样例：

- [sample_jobs_100.csv](samples/sample_jobs_100.csv)
- [resume_profiles.json](samples/resume_profiles.json)
- [resume_index.csv](samples/resume_index.csv)
- [resumes](samples/resumes)

## 测试

```bash
cd backend
pytest
```

测试覆盖 CSV 校验、Agent JSON 解析、排序稳定性和核心 API 流程。

## Windows Server 部署

当前线上环境是 Windows Server 原生部署，不使用 Docker：

- 后端：Windows 计划任务 `JobPilotBackend`，在 `C:\jobpilot-agent\backend` 运行 `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
- 前端：Caddy 计划任务 `JobPilotCaddy`，监听 80 端口，服务 `frontend/dist` 静态文件
- 反向代理：Caddy 将 `/api/*` 转发到 `http://127.0.0.1:8000`
- 线上路径：`C:\jobpilot-agent`
- 公网访问：`http://120.26.106.139`

部署脚本位于 [deploy/windows](deploy/windows)。推荐顺序：

1. 在阿里云 Workbench 的管理员 PowerShell 中运行 `deploy/windows/enable-openssh.ps1` 的内容，启用 OpenSSH。
2. 在阿里云安全组放行 TCP 22，确认本机可执行 `ssh Administrator@120.26.106.139`。
3. 本地运行 `scripts/make_release.ps1` 生成 `release/jobpilot-agent.zip`。
4. 通过 `scp` 上传部署包到服务器。
5. 在服务器创建 `.env`，写入新的智谱 Key。
6. 运行 `deploy/windows/apply-release.ps1` 解压发布包、安装依赖、注册并启动后端计划任务。

本地打包：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\make_release.ps1
```

上传发布包：

```powershell
scp D:\projects_pycharm\jobpilot-agent\release\jobpilot-agent.zip Administrator@120.26.106.139:C:/Users/Administrator/Downloads/jobpilot-agent.zip
```

服务器部署：

```powershell
powershell.exe -ExecutionPolicy Bypass -File C:\jobpilot-agent\deploy\windows\apply-release.ps1 -ZipPath C:\Users\Administrator\Downloads\jobpilot-agent.zip -ProjectRoot C:\jobpilot-agent
```

健康检查：

```powershell
Invoke-WebRequest http://127.0.0.1:8000/health -UseBasicParsing
Invoke-WebRequest http://127.0.0.1/api/health -UseBasicParsing
```

## 本地与服务器同步

日常开发建议采用：

1. 本地修改代码并运行测试。
2. 本地构建前端并生成 release zip。
3. 使用 `scp` 上传 zip 到服务器。
4. 在服务器执行 `apply-release.ps1`。
5. 用 `/health` 和浏览器验证功能。

不要直接把本地 `.env`、数据库、上传文件或 release 目录提交到 GitHub。线上真实密钥只保存在服务器 `C:\jobpilot-agent\.env`。
