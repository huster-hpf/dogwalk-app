# 🐾 遛狗助手 DogWalk App

> 一款轻量级的遛狗记录与计划管理 Web 应用，支持手机浏览器访问。

![Python](https://img.shields.io/badge/Python-3.8+-blue) ![Flask](https://img.shields.io/badge/Flask-3.0-green) ![SQLite](https://img.shields.io/badge/Database-SQLite-orange) ![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## ✨ 功能特性

| 功能 | 描述 |
|------|------|
| 🔐 用户系统 | 注册/登录，多用户数据独立隔离 |
| 🐶 狗狗档案 | 管理狗狗信息：名字、品种、年龄、体重、emoji 头像 |
| 📅 遛狗计划 | 设置每日目标次数、单次目标时长 |
| 🔔 提醒设置 | 配置每日提醒时间，浏览器通知推送 |
| ⏱ 一键计时 | 开始/结束遛狗自动计时，支持多只狗狗切换 |
| 📝 遛狗记录 | 记录时长、是否排便、备注信息 |
| 📊 基础统计 | 今日/本周/本月 次数与时长汇总 |
| 📱 H5 适配 | 移动端底部抽屉交互，适配手机浏览器 |

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- pip

### 安装与运行

```bash
# 克隆项目
git clone https://github.com/huster-hpf/dogwalk-app.git
cd dogwalk-app

# 安装依赖
pip install -r requirements.txt

# 启动应用
python3 app.py
```

应用默认运行在 **http://0.0.0.0:8999**，浏览器访问 `http://你的IP:8999` 即可使用。

### 演示账号

| 用户名 | 密码 |
|--------|------|
| demo | demo123 |

---

## 📁 项目结构

```
dogwalk-app/
├── app.py                 # Flask 主应用（路由 + 数据库逻辑）
├── requirements.txt       # Python 依赖
├── dogwalk.db             # SQLite 数据库（自动创建）
└── templates/
    ├── base.html          # 基础布局模板
    ├── login.html         # 登录页
    ├── register.html      # 注册页
    ├── dashboard.html     # 首页（统计 + 计时）
    ├── dogs.html          # 狗狗档案列表
    ├── dog_form.html      # 添加/编辑狗狗
    ├── plan.html          # 遛狗计划设置
    └── history.html       # 遛狗历史记录
```

---

## 🔧 配置说明

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| 端口 | `8999` | 修改 `app.py` 末尾 `port=8999` |
| 数据库路径 | `./dogwalk.db` | 修改 `DATABASE` 变量 |
| Secret Key | 内置固定值 | 生产环境建议修改为随机字符串 |

---

## 🛠 生产部署（可选）

使用 systemd 管理服务，开机自启：

```bash
cat > /etc/systemd/system/dogwalk.service << 'EOF'
[Unit]
Description=DogWalk App
After=network.target

[Service]
WorkingDirectory=/path/to/dogwalk-app
ExecStart=/usr/bin/python3 /path/to/dogwalk-app/app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl enable --now dogwalk
```

---

## 📄 License

MIT License © 2026 huster-hpf
