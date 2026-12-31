# PeakLab 2.7.1 · 研究与论文

本分支提供研究软件源码和独立合成样例。旧版下载链接不对应此源码。完整 Windows 工具箱、个人项目、管理台账和安装包不在本次提交范围内。软件按 MIT 许可分发，拉曼离线页保留嵌入组件的 MIT 声明。桌面分发前另查依赖许可与通知。

## 从源码开始

使用 Python 3.12 和独立环境，在 tools/PeakLab 目录运行以下命令。锁定依赖含平台条件，请先检查对应系统的要求。

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install --require-hashes -r desktop/requirements.txt
    python -m peaklab --no-browser

打开 http://127.0.0.1:8765/static/research.html 。终端保持开启。完成后先保存再按 Ctrl+C 关闭。Windows 可在干净工作副本执行 python desktop/check_versions.py、python desktop/freeze.py 和 python desktop/check.py dist/PeakLab/PeakLab.exe。终端启动若提示端口占用可用 --port 8876 并更换地址中的端口。

## 一次练习

1. 在“材料分析”选 XRD，样品编号填 SYN-20，实验参数填“合成双峰测试”。数据文件选 tests/synthetic-xrd.csv，信号单位填 counts，突出度 5%，波长 1.5406 Å。点“计算并加入项目”。预期峰位约 35.10° 与 35.44°，半高宽 0.20° 和 0.23°。这些数字只用于此合成样例。
2. 在 Figure Studio 把图键填 f1，面板顺序填 s1，填写图注和替代文字。勾选可编辑 SVG 文字与残差，选 160 mm、600 dpi，点“预览并加入论文”。下载 ZIP。SVG 可编辑文字，PNG 是位图。
3. 在 PhD 论文页填写标题。正文写“见 [fig:f1] 和 [tab:s1]。”，检查全文再导出 Word 与论文包。通用稿件需人工核对最终版式。
4. 点“保存项目”。在“核对保存文件”选择刚下载的项目 JSON。重新打开项目，用“核验 ZIP”比对同次导出的包。原始数据包含在项目中，分享前请检查隐私。跨软件版本会显示差异，核对详情后决定是否按新版本重算。
5. 多列表格请用“多列选取与单位换算”，显式指定分隔符、表头、两列和横轴单位换算。先预检，再下载 CSV 与转换记录。保留原始文件后再导入两列副本。

## 验证

执行 python -m unittest discover -s tests -v 和 node tests/columns18.mjs。可选浏览器测试需本机已有 Chrome 和可由 Node 载入的 playwright 模块，将 CHROME 指向浏览器程序。运行 python tests/workflow16.py 新输出目录，将按 tests/xrd16_preset.json 的原有容差进行合成对照。另在现有空目录运行 python tests/run_browser.py 空目录 --save 测试保存与换算。样例验证不能替代真实仪器的校准、实验适用性判断或学校模板验收。
