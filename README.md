# 拾光：个人事务与记账管理系统

## 运行

在此目录打开 PowerShell，运行 `python main.py`。第一次先注册账号（密码至少 6 位），再登录。程序需要 Python 的 Tkinter 和 matplotlib；缺少 matplotlib 时运行 `python -m pip install -r requirements.txt`。

各账号数据保存在 `data/users/` 中独立的 SQLite 数据库，密码以加盐哈希保存在 `data/accounts.db`。旧版 `data/manager.db` 会保留，新账号不会自动导入旧版记录；需要时可使用旧版导出的 CSV 导入新账号。

## 从 Excel 导入

1. 打开 `导入模板` 文件夹，选择 `待办导入模板.xlsx` 或 `收支导入模板.xlsx`。
2. 用 Excel 打开并参照示例填写，删除不需要的示例行。保留第一行字段名，不要修改或合并表头。另存为 `.xlsx` 格式。
3. 运行程序并登录，进入对应的“待办日程”或“收支记录”页面，点击“Excel 导入”，选择刚保存的文件。
4. 导入成功后可在列表查看。每次导入都会新增记录，不自动去重；有一行不符合要求时整批不写入，修改后再导入。

待办字段：`title` 标题、`due_date` 截止日期、`category` 分类、`priority` 优先级（高/中/低）、`done`（0 未完成、1 已完成）、`note` 备注。

收支字段：`date` 日期、`type`（收入/支出）、`category` 分类、`amount` 正数金额（最多两位小数）、`note` 备注。日期使用 `2026-12-04` 形式；Excel 常见的 1900 日期格式也可识别。程序读取 sheet1；请将数据填在第一个工作表。旧版 `.xls` 先用 Excel 另存为 `.xlsx`。

程序界面也可导出 `.xlsx` 或 `.csv`；CSV 在 Excel 中可通过“数据 → 自文本/CSV”导入，编码选择 UTF-8。导出的空表可作为模板。

## 功能说明

- 待办：新增、修改、删除、完成状态切换及按截止日期筛选。
- 收支：录入、编辑、删除、按月筛选；看板显示月度收支、结余、分类饼图和对比图；支持导出分类月报。
- 多用户：注册、登录，各账号数据独立保存在本地。
- 提醒：程序运行时每分钟检查已到期或逾期的未完成事项，当天每项最多提醒一次；退出程序后不会后台提醒，重新启动会再次检查。
- 备份：点击右上角“备份数据”，保存当前账号的数据库快照。备份不包括账号密码；请同时妥善保管 `data/accounts.db`。备份文件可能包含个人信息，请妥善保存。

## 建议演示步骤

1. 注册两个账号，分别添加记录，演示数据隔离。
2. 录入今天的待办，演示完成状态及运行时提醒。
3. 输入不同类别的收入和支出，展示看板和导出的月报。
4. 填写 Excel 模板并导入；再试一次错误日期，观察错误提示和整批不写入。
5. 点击“备份数据”，将数据库备份到其他位置。

## 文件结构

- `main.py`：窗口、交互与 SQLite 业务逻辑。
- `services.py`：账号、Excel 和数据库备份。
- `导入模板/`：可以直接填写的 Excel 模板。
- `data/`：本地账号和业务数据库。

## 参考项目与资料

以下项目用于参考功能设计、界面思路和工程组织，未直接复制其代码；实际使用第三方源码前应核对仓库许可和署名要求。

| 项目 | 主要参考内容 |
| --- | --- |
| [Expense Tracker + Spending Analyzer](https://github.com/SHS-Codes/Expense-Tracker-Spending-Analyzer) | Tkinter 与 SQLite 项目的页面、图表、数据处理模块组织。 |
| [To-Do List](https://github.com/Kashi-onGit/To-Do_List) | 桌面待办界面和深浅色主题。 |
| [Personal Finance Manager](https://github.com/Schtwiller/personal-finance-app) | 收支分类、预算和图表思路。 |
| [Personal Expense & Finance Tracker](https://github.com/Sharonhoney05/personal-expense-finance-tracker) | README、截图、数据库测试和 CI 的仓库结构。 |
| [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) | 备选界面组件库；是否引入以本机验证和实际需要为准。 |

项目现状分析、目标架构、界面构思和分阶段验收见 [项目审查与升级设计](docs/项目审查与升级设计.md)。设计中标记为“计划”的功能尚未实现。
