# 拾光 ShiGuang

拾光是使用 Python 3.13、PyQt6 和 SQLite 开发的本地个人事务与记账应用，目前仍在完善和测试。

## 安装与启动

在项目目录打开 PowerShell 或 CMD：

```powershell
D:\python3.13\python.exe -m pip install -r requirements.txt
D:\python3.13\python.exe main.py
```

`main.py` 启动 PyQt6 版本；也可以运行 `D:\python3.13\python.exe -m shiguang.app`。`requirements.txt` 包含运行、测试及开发工具，版本尚未锁定。

## 功能与当前边界

- 本地注册和登录，每个账号使用独立的 SQLite 业务数据库。登录用于区分账号，数据库文件没有加密。
- 待办和收支的基础管理、日期/关键词等筛选、首页汇总及图表；金额按整数分保存。
- CSV、Excel 导入导出、月报和当前账号业务数据库备份；备份不包含账号和密码。
- 提醒仅在程序运行时生效，退出后没有后台提醒；恢复备份尚未开放。

V2 尚未完成全部功能及兼容性验收。历史数据库格式、实际 Excel 文件、各平台显示和数据恢复等应结合最新测试记录判断；重要数据请先妥善备份。真实数据迁移或恢复覆盖、对外发布需单独获得用户批准。

## 文档与项目结构

- [文档导航](docs/文档导航.md)：全部开发、设计和测试资料。
- [总体开发与 AI 协作手册](docs/01_总体与交接/项目总体开发与AI协作手册.md)及[交接记录](docs/01_总体与交接/AI协作交接记录.md)：开发现状与后续工作。
- [手动测试流程](docs/04_测试与验收/手动测试流程.md)：使用独立测试库，避免混入真实数据。
- `main.py`：应用启动入口；`shiguang/`：新版界面、业务、账号和文件处理；`tests/`：自动测试。
- `data/`：本地账号与业务数据；`导入模板/`：现有导入模板；隔离测试样例位于仓库外的 `E:\DS\python\拾光_历史验收资料\拾光测试文件`。

## 开发验证

```powershell
$env:QT_API = 'pyqt6'
$env:QT_QPA_PLATFORM = 'offscreen'
D:\python3.13\python.exe -m pytest -q
D:\python3.13\python.exe -m ruff check main.py shiguang tests
```

离屏测试无法替代真实桌面、缩放、键盘操作或所有历史数据兼容性验证。当前界面的展示方向已获用户认可，具体测试覆盖与未完成事项以交接记录为准。

## Windows 打包

打包脚本和锁定的构建依赖位于 `packaging/`。在 PowerShell 中执行：

```powershell
& '.\packaging\build-windows.ps1'
```

脚本使用 Python 3.13 创建隔离环境，复制当前源码及界面资源后打包；它不复制 `data/`。默认每次在 `E:\DS\python\拾光_打包整理\03_最新构建` 下建立独立时间目录，避免覆盖以往结果。给别人运行时，完整复制构建输出的 `dist\ShiGuang` 文件夹。更多说明见 [工作区与打包指南](工作区与打包指南.md)。
