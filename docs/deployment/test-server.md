# 测试服务器中间件接入

最后验证：2026-12-02，当前开发电脑到服务器的公网连接。

## 接手时先做什么

1. 项目默认复用本文件记录的远程 PostgreSQL、Redis、MinIO。实际账号密码在项目根目录 `.secrets/middleware.env`，用配置加载器读取，不将内容打印到对话、日志或 Git。
2. 信任证书使用本目录 `test-server-ca.crt`。所有业务连接启用 TLS 和证书、主机名验证。
3. 运行 `scripts/infra/check_middleware.py` 验证连接；需要验证写入时加 `--write-test`。
4. 该数据库和存储桶已有业务数据。接入现有数据前检查目标 schema、表与对象前缀；新测试使用唯一命名空间。迁移、清空数据、重启或重建服务须按当前任务范围处理。

本次发现三项服务均已部署，因此复用了现有实例和凭据，未重装、升级、修改配置或重启服务器上的服务。Redis 逻辑库划分沿用服务器配置，不代表已经选定 Celery 等任务框架。

## 地址与资源

| 服务 | 地址 | 账号或资源 | 连接要求 |
|---|---|---|---|
| PostgreSQL | `110.42.51.234:25436` | 数据库 `agent_project`，应用用户 `agent_project` | `sslmode=verify-full`，加载 CA |
| Redis | `110.42.51.234:26381` | ACL 用户 `agent_project`；缓存 DB 0、任务队列 DB 1、结果 DB 2 | TLS，验证 CA 和主机名；同时传 username/password |
| MinIO S3 API | `https://110.42.51.234:29100` | Access Key / Secret Key 见私密配置，region `us-east-1` | HTTPS，加载 CA |
| MinIO 控制台 | `https://110.42.51.234:29101` | 管理账号 `agent_project_admin` | 管理密码见 `.secrets/middleware-admin.env` |
| SSH | `110.42.51.234:22` | `root` | 登录信息见 `.secrets/server.json`，仅运维时使用 |

MinIO 私有桶：

- `agent-project-originals`：商品实拍与参考素材。
- `agent-project-generated`：生成图片、视频与中间产物。
- `agent-project-exports`：最终成品与下载包。

前端获取素材应经后端鉴权后使用临时签名地址；数据库密码、Redis 密码、MinIO 密钥和 SSH 凭据留在服务端。控制台供管理使用，应用连接 S3 API 的 `29100` 端口。

## 账号密码在哪里

| 本地文件 | 内容 | 对应服务器文件 |
|---|---|---|
| `.secrets/middleware.env` | PostgreSQL 应用密码、Redis 应用密码、MinIO 应用 Access Key/Secret Key，以及全部连接参数 | `/opt/agent-project/secrets/middleware.env` |
| `.secrets/middleware-admin.env` | PostgreSQL、Redis、MinIO 管理账号密码 | `/opt/agent-project/secrets/middleware-admin.env` |
| `.secrets/server.json` | `host`、`port`、`username`、`password`，用于 SSH 运维 | 用户提供的 SSH 登录信息 |
| `.secrets/known_hosts` | 已记录的 SSH 主机公钥 | SSH 连接时验证 |

这些文件已在当前工作区保存，并由 `.gitignore` 忽略；Windows `.secrets` 目录已限制为当前用户及 SYSTEM 访问。切换同一工作区的智能体可以直接读取。**新电脑或新 clone 不会自动获得密码**：通过安全方式转移 `.secrets`，或准备 `.secrets/server.json` 后使用下述恢复命令。不要将示例占位符作为实际密码。

服务器配置是凭据恢复来源；后续轮换密码时同步服务器文件与本地文件，并重新验证连接。本地存在的 `middleware-discovery.json`、`remote-*` 等文件只是本次排查产生的私密快照，不是应用配置来源。

PostgreSQL 应用用户不是超级用户。当前 `pg_hba.conf` 仅允许应用用户通过 TLS 连接指定数据库；数据库管理员通过 SSH 后在容器内执行运维，不使用公网管理员直连。Redis 应用用户禁用了危险命令类别，但仍需按项目和任务划分 key 前缀。

## 在当前 Windows 工作区验证

以下命令在项目根目录执行。已准备独立的 `.local/infra-venv`，无需重复安装。

```powershell
# 普通连接、认证、TLS、桶存在性及控制台检查
.\.local\infra-venv\Scripts\python.exe scripts/infra/check_middleware.py

# 真实写入与读取验证，并清理本次测试创建的记录
.\.local\infra-venv\Scripts\python.exe scripts/infra/check_middleware.py --write-test

# 经 SSH 只读查看三个容器的状态
.\.local\infra-venv\Scripts\python.exe scripts/infra/server.py status

# 从现有服务器配置恢复本地凭据与公开 CA；不修改远程服务
.\.local\infra-venv\Scripts\python.exe scripts/infra/server.py fetch-secrets
```

新环境准备：

```powershell
python -m venv .local/infra-venv
.\.local\infra-venv\Scripts\python.exe -m pip install -r scripts/infra/requirements.txt
```

Linux/macOS 使用同样的 Python 脚本，将解释器路径替换为 `.local/infra-venv/bin/python`。这些依赖用于运维和连接检查，业务项目依赖将在开发时单独管理。

检查脚本默认只读；`--write-test` 使用 PostgreSQL 会话临时表并回滚、Redis 随机 key（60 秒 TTL）并删除、三个 MinIO 桶内 `_connectivity/<随机ID>.txt` 并删除对应版本。退出码 0 表示全部检查通过，非 0 表示有失败；输出包含时间和逐项结果，不包含密码。

**Windows 中文路径注意**：本机 libpq 读取包含中文的绝对 CA 路径失败，而同一证书使用 ASCII 相对路径连接成功。检查脚本切换到项目根目录，并给 PostgreSQL 传 `docs/deployment/test-server-ca.crt` 的相对路径；保持 `verify-full`。后续应用若遇到同一问题，使用可读取的证书路径处理，保留证书验证。

## TLS 与 SSH 信任信息

- CA 文件：`docs/deployment/test-server-ca.crt`，仅含公开证书，可随项目共享。
- CA 主体：`CN=Agent Project Test CA`。
- CA 证书 DER SHA-256：`8c07e30a945b93f8b1b47469086e38b2549b00992a2df8371d4d333ceedb6a1d`。
- CA 到期：`2036-11-26T09:42:47Z`。服务端叶证书也须分别续期。
- SSH 公钥指纹：`SHA256:hsTscOyKp/qsvG+6cZo1SKRL5yGXt0KzhZMJYQU8ny0`，本次首次连接记录，未通过独立渠道验证。
- `server.py` 对新连接校验该已记录指纹；已有 known_hosts 变更或 CA 变更会报错，需要先核实服务器或证书轮换。

浏览器访问 MinIO 控制台时，需要信任这份项目 CA。Python 检查脚本已显式加载 CA，无需安装系统级证书。当前已验证控制台 HTTPS 页面可达，管理账号登录返回 HTTP 204。

## 服务端部署位置与运维

| 项目 | 已发现配置 |
|---|---|
| 系统 | Ubuntu 24.04.1 LTS |
| Docker / Compose | 29.1.3 / 2.40.3+ds1-0ubuntu1~24.04.1 |
| Compose 项目 | `agent-project-test` |
| Compose 文件 | `/opt/agent-project/middleware/compose.yaml` |
| Docker 网络 | `agent-project-test-network` |
| PostgreSQL 容器 | `agent-project-test-postgres-1`，PostgreSQL 17.12 |
| Redis 容器 | `agent-project-test-redis-1`，Redis 7.4.12 |
| MinIO 容器 | `agent-project-test-minio-1`，RELEASE.2025-10-15T17-29-55Z |
| 自动重启 | 三个容器均为 `unless-stopped` |
| 持久化数据 | `/opt/agent-project/data/postgres`、`/opt/agent-project/data/redis`、`/opt/agent-project/data/minio` |
| 凭据与证书 | `/opt/agent-project/secrets/` |

服务端只读排查命令：

```bash
cd /opt/agent-project/middleware
docker compose -p agent-project-test ps
docker logs --tail 100 agent-project-test-postgres-1
docker logs --tail 100 agent-project-test-redis-1
docker logs --tail 100 agent-project-test-minio-1
```

日志可能含业务内容，先判断是否需要读取，汇报时去除敏感字段。完整 `docker inspect` 和 Compose 渲染配置可能含密码，使用 `server.py status` 或限定输出字段。

服务器还运行其他项目的中间件，应按上述容器名、端口和目录定位。本次发现 `agent_project` 数据库已有多个 schema，包括 `agent_project_phase_one`；这是现场事实，不代表当前本地代码已实现这些功能。禁止将连接检查扩展为清库、迁移历史 schema 或删除其他项目数据。

本次仅确认数据目录持久化，未验证备份或灾难恢复。`/opt/agent-project/backups` 在检查时为空，不能据此宣称存在可用备份。

## 本次验收

- PostgreSQL：当前电脑通过 TLS `verify-full` 登录、临时表写入和读取、事务回滚成功。
- Redis：DB 0、1、2 通过 TLS 和 ACL 认证，PING、带 TTL 写入、读取、删除成功。
- MinIO：三个指定桶通过 HTTPS 和应用密钥验证，上传、读取和删除本次测试对象成功。
- 控制台：HTTPS 证书及主机名校验通过，页面 HTTP 200。
- 管理认证：MinIO `agent_project_admin` 控制台登录 HTTP 204；Redis 管理账号 PING 成功。PostgreSQL 管理操作采用 SSH 内部通道，未验证公网管理员登录（配置明确不允许）。
- 容器：三个服务均为运行中且健康。

逐项连接检查结果保存在 `middleware-verification.json`。连接状态是时间点结果，后续接手时重新运行检查。
