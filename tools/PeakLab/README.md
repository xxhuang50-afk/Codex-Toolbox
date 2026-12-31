# PeakLab · Materials Science Data Analysis Toolbox

**2.7.2 科研绘图与组图**　[Mac DMG](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_macOS_arm64.dmg) · [Windows EXE](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_Setup_Windows_x64.exe) · [使用教程](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md) · [本版源码](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/25b3ea51bd8245200035e7e95e05737015226714/tools/PeakLab)

拖入 CSV 预览，在「数据处理」里选择一项变换。点「送去组图」继续排版。启动时请保留本机控制窗口。Mac 包为临时签名，未经 Apple 公证。Use the links above for the current desktop version and its matching sources.

![新版科研绘图，合成双峰与拟合残差](../../assets/dev21/peaklab.png)
![新版组图编辑器](../../assets/dev21/figure.png)
本地运行的材料科学数据分析工具箱，采用 Python、NumPy、SciPy、Matplotlib 和 FastAPI。中文 Web 界面使用原生 JavaScript 与 SVG。无需 Node.js、账户、数据库或联网绘图服务。源代码和模拟数据按 [MIT 许可证](LICENSE) 开放。

## 桌面版快速上手

本页同时保留历史工作台的功能说明。仓库默认分支保留历史版源码，2.7.2 的构建与下载请使用上方对应版本链接。

**Windows x64 与 Apple Silicon Mac 均自带 Python、科学计算依赖、界面和模拟数据。** 桌面版在本机运行，用默认浏览器显示工作台。

1. **安装或解压**。Windows 运行安装程序，也可将便携 ZIP 完整解压后双击 `PeakLab.exe`，请保留旁边的 `_internal` 文件夹。Mac 可打开上方原生 DMG 或解压单独的便携 ZIP，将 `PeakLab.app` 拖进「应用程序」。
2. **打开工作台**。首次加载字体可能稍慢。控制窗口显示「本机服务已就绪」后会自动打开浏览器。如果没有打开，请点击「科研绘图」或复制窗口中的地址。首选 `127.0.0.1:8765`，端口忙时自动改用其他本机端口。
3. **试用数据**。在绘图页选择「用示例试一试」或在专业工作台选择「导入 → 材料性质与拉曼光谱」，也可拖入自己的 Excel、CSV 或图片。无需另装 Excel、Python 或 Ollama。
4. **保存后退出**。使用期间保留控制窗口。刷新页面或关闭前先导出所需文件和参数。最后点控制窗口的「退出」停止服务。浏览器本地方案按地址与端口分开保存，跨端口可用 JSON 迁移。

Windows 版本未进行代码签名。Mac 采用临时签名，未经 Apple 公证。请核对发布页中的 SHA-256 校验值，保留系统防护。Intel Mac 可按下方源码说明安装。

[桌面版构建与校验方法](desktop/README.md) · [更新记录](CHANGELOG.md)

**English** · Launch PeakLab.exe from the extracted Windows folder or copy PeakLab.app to Applications on an Apple Silicon Mac. Keep the controller open. The workbench runs at a loopback address in your default browser. Use **导入** for samples and **导出** to save a figure. Export before refreshing. Select **退出** in the controller to stop the service.


## 2.0 可视化工作台

启动后直接进入可视化工作台。原有功能保留在「谱线分析」「相关性矩阵」和「批量处理」。详细用法、公式、单位、物理假设和参考文献见 [离线方法手册](peaklab/static/guide.html)。

1. 拖入文件，或点「导入」体验双工作表 Excel、拉曼截图。点击子图后在右侧「数据」选择来源、X 和一个或多个 Y。支持折线、散点、面积、柱状、直方、箱线、小提琴、拟合、热图、PCA、K-means、随机森林分类和回归等。分类与回归用 X 作目标，选中 Y 作特征。
2. 添加处理步骤。可按步骤清洗、筛选、排序、插值、重采样、去噪、扣基线、归一化、求导、积分和自定义函数。处理结果从原始表逐步计算，可编辑、调整顺序、撤销、重做。处理报告显示每步参数与行数，滤波另报估计噪声 σ、估计降低率、SNR 与改动 RMS。计算假设见手册。分析流程及图形样式保存在「参数方案」，方案保存当前子图及全局样式，不存源文件。
3. 在绘图助手中试用「用 11 点 2 阶平滑去噪，再归一化」「y = sqrt(abs(y))」「四图排版，Science 配色，刻度向内」「在右上角标注“GaN”」。助手默认使用离线规则和数据质量建议，先预览已识别动作，再执行。公式只允许指定的数学表达式。未知函数不会作为程序运行。
4. 选单图、2 图、4 图或 6 图，切换绘图方式后每格可独立设置。另可在批量处理勾选文件，点「自动组图」。输入不足时会以同一数据的多个视图补足，请核对来源。图形样式可统一设置配色、字体、边框、刻度和线型，标注可点击画布放置和拖动。Nature、Science 为自定义风格参考名，不代表期刊授权或标准模板。
5. 导出前核对图中单位和标签。作图预览会缩放，实际输出采用指定毫米尺寸。图片在矢量容器中仍为栅格。工作台的图形设置与「谱线分析」独立，需导出组图请在工作台点击「导出」。

### 2.0 新增输入

| 输入 | 处理方式与限制 |
| --- | --- |
| XLSX、XLSM、XLS、ODS | 读取可见工作表中的数值，保留首个文本列作为可选分类标签。公式只读缓存，不执行宏。ODS 仅适合简单表。工作簿上限 30 张表，总计 300 万数值单元格 |
| PDF、DOCX | 读取 PDF 前 30 页内可识别的有边框表格和 Word 原生表格。不含 OCR，复杂合并表头请先整理 |
| PNG、JPEG、TIFF、BMP、WebP | 可直接组图或输出每列平均灰度。长边最多 3000 像素，首帧按 8 位 RGB 显示。原图限 2400 万像素。标定坐标框并取色后，提取一条轴对齐单色曲线的近似坐标 |
| JSON | 二维数组、行对象数组，或含 columns 与 rows 的对象 |
| RAS、UXD、CIF | 单段 RAS 强度记录、显式双列 UXD、简单单行 CIF loop_ 表。未执行结构求解或不确定度传播 |
| Raman、FTIR、XPS、UV-Vis、热分析、力学、电学等 | 优先导出 Excel 或数值文本并指定列和物理单位。通用工作流支持画图与数值变换，专用仪器二进制文件需厂商软件转换 |

可试用 [Materials_demo.xlsx](peaklab/examples/Materials_demo.xlsx) 和 [Raman_trace.png](peaklab/examples/Raman_trace.png)。图片范围 X=100–1200 cm⁻¹，Y=0–200 a.u.，蓝色 #2877B6。在导入菜单中打开内置图片时已预标定，手动导入文件需自行标定。不要将取图结果视为原始测量。

### 可选的本机自然语言模型

默认不需要模型或 API 密钥。如果本机已有正在运行的 Ollama 和本地模型，可在启动 PeakLab 前在当前终端设置环境变量 `PEAKLAB_OLLAMA_MODEL` 为本地模型名。macOS 使用 `export PEAKLAB_OLLAMA_MODEL="本地模型名"`，PowerShell 使用 `$env:PEAKLAB_OLLAMA_MODEL="本地模型名"`。然后在绘图助手勾选「本机模型」。模型需支持 JSON Schema 格式，程序只把指令文本和操作定义发往本机 127.0.0.1:11434，不发送实验表和图片。请勿在指令里粘贴敏感信息。本机模型为可选组件，未随软件分发，部署的个人预览默认关闭。离线规则始终可用。

## 从源码安装与运行

建议安装 64 位 CPython 3.11 或 3.12。项目最低版本为 Python 3.10。解压源码，进入含有 `pyproject.toml` 的 PeakLab 文件夹，再从该文件夹打开终端。第一次安装需要能从 PyPI 下载依赖。普通用户权限即可，不要把脚本直接在压缩包内运行。

### Windows 10 / 11

安装 python.org 提供的 Python 3.12 和 Python Launcher。在 PowerShell 中运行以下命令。直接调用虚拟环境内的 Python，不需要修改脚本执行策略。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m peaklab
```

如果仅安装了 3.11，请将首行改为 `py -3.11 -m venv .venv`。若系统没有 `py` 启动器，可在确认 `python --version` 后使用 `python -m venv .venv`。

### macOS

安装 python.org 的 Python 3.12 universal2 发行版。Apple Silicon 请使用原生 ARM64 终端。用终端进入解压后的文件夹后运行以下命令。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install .
.venv/bin/python -m peaklab
```

如果 `python3 --version` 已是合适版本，首行可用 `python3 -m venv .venv`。Linux 同样适用。

### 再次打开与退出

- 安装完成后，每次只需执行对应平台最后一行。默认浏览器打开 <http://127.0.0.1:8765/>。首次建立字体缓存可能需要等待片刻。保持终端打开，按 Ctrl+C 退出。
- 若端口占用或不希望自动打开浏览器，在最后一行追加 `--port 8766 --no-browser`，然后访问 <http://127.0.0.1:8766/>。
- 文件由浏览器发给本机 Python 进程处理。程序不向第三方传输实验数据，不将原始文件保存在服务端。刷新页面会丢失未导出的数据和修改。浏览器本地保存的参数方案按主机和端口隔离。
- 如另行获得 wheel，可用虚拟环境内的 `python -m pip install 路径/peaklab_materials-2.0.0-py3-none-any.whl` 替代安装当前目录。wheel 已包含界面、方法手册和示例，科学计算依赖仍需安装。
- 如下载依赖失败，确认使用受支持的 Python 位数与版本，并检查网络和证书。如导出中文缺字，请安装系统中文字体并重启程序，或使用英文标签。若桌面浏览器禁用本地存储，请使用 JSON 保存方案。

## 谱线分析与批量处理

1. 点击导航「谱线分析」，点击左上角「导入」或将一个或多个文件拖到窗口。初始四条谱线均为模拟示例。文件右侧菜单可另存数值 CSV、复制或移除文件。
2. 确认分析类型、峰型和单位。默认使用前两列数值，在「高级参数」中可改列、设定分析区间、波长、频率及寻峰平滑。改动后点击「运行分析」。数据表用原始数值，谱图会合并重复 X 并按物理坐标排序。
3. 点击峰表或图上标记定位峰。拖选可放大，双击恢复全图。查看「拟合残差」及 R²，必要时调整突出度、最小间距和窗口。选区变化会影响相对阈值。
4. XRD 的「晶格分析」可为每个已知反射输入三个 Miller 指数，填写参考晶格常数，得到立方晶格常数和带符号的百分失配。选择内置 Si 示例时会预填已知指数。自行导入数据不会自动判相。
5. 「参数方案」保存当前参数与图形设置至浏览器，支持导出和重新加载 JSON。加载方案会重新分析当前文件。跨文件复用前请核对列号、单位、角度种类、波长和反射匹配。
6. 点击「相关性矩阵」，选择同一表中的 2–24 列后计算。将鼠标移至色块查看 r 和样本数。CSV 包含系数矩阵与有效样本数矩阵。常量或不足两项的配对留空。
7. 「图形设置」可调整字体、字号、尺寸、线宽、标签、颜色、透明、图例和网格。在「导出图形」中查看论文图预览并选择 SVG、PDF、PNG。PNG 支持 300、600、1200 dpi，单图最多 4500 万像素。屏幕拖选只用于查看，导出截取范围请使用高级参数。曲线在 SVG/PDF 中为矢量，SVG 文字转路径，PDF 使用 Type 42 字体，矩阵色块为矢量。排版和分辨率请按期刊要求核对。
8. 「批量处理」逐文件使用已应用的参数，或统一使用选定文件的参数。勾选同类同单位的多条谱线可额外输出归一化叠加图。结果 ZIP 内含每个文件的图、峰表、拟合值与残差、参数，以及汇总 CSV、图形设置和清单。请先查看 `summary.csv` 中各文件的 status 与 Notes。

所有计算的公式、单位、实施约定、适用范围及文献详见 [离线方法手册](peaklab/static/guide.html)，也可从界面右上角「使用指南」进入。

## 导入规范与边界

| 输入 | 支持形式 | 要核对的项目 |
| --- | --- | --- |
| XRD | 2θ 与强度，或单扫描 XRDML | 度、波长 Å、立方晶系和已知 hkl |
| XRR | 2θ、θ 或 qz 与反射率，或单扫描 XRDML | 度或 Å⁻¹。条纹厚度仅作单层估算 |
| Rocking Curve | ω / Δω 与强度，或 Omega 扫描的 XRDML | 输入度，额外报告角秒 |
| NMR | ppm 与实部强度，未压缩 .jdx / .dx | 高 ppm 在左。需正确核种工作频率 MHz |
| XY 和相关矩阵 | .csv / .txt / .tsv / .dat / .xy / .xye | 真实单位和列含义。第三列误差不会自动用作权重 |

- 所有模式均支持数值文本，允许一行列名，分隔符为逗号、Tab、分号或空白。支持 UTF-8、带 BOM 的 UTF-16、GB18030，建议使用 UTF-8 和小数点。分号分列也可使用小数逗号。跳过空行以及以 #、//、!、% 或 $ 开始的行。空值、非数字与非有限值视为缺失。完全非数值的列会被忽略。导入前请清理多行仪器元数据与混排扫描。
- 单扫描 XRDML 解析 dataPoints 内单位为 deg 的 2Theta 或 Omega 变动轴，支持 startPosition/endPosition 或 listPositions，以及 counts 或 intensities。默认优先读取 2Theta。JCAMP-DX 接收 XUNITS=PPM 的 AFFN 数值 XYPOINTS 或等步长 XYDATA。没有读取多谱块、压缩编码、时域 FID 或厂商私有二进制格式的功能，请先在仪器软件内导出谱线。
- 模式建议来自文件名和首列名，仅为初值。例如 XRD 文件可命名为 `sample_XRD.csv`，表头写 `2theta,Intensity`。最小输入示例见 [模拟数据目录](peaklab/examples)。单位标签不会转换数字。
- 文本上限 16 MiB、20 万行、64 列。谱线至少需要 7 个不同 X 值。单次寻峰最多 100 个，批量最多 50 个文件，Web 请求合计最多 64 MiB（JSON 编码后）。大数据请分批处理。
- 使用有界最小二乘拟合正峰及局部直线背景，可选 Gaussian、Lorentzian、等高等宽分量的 Pseudo-Voigt。支持局部重叠峰联合拟合。极弱峰、端点峰、未分辨峰和非线性背景可能导致偏差。没有做仪器展宽去卷积、全谱精修、多层 XRR 反演或 NMR 原始信号预处理。用户需检查拟合窗口及残差。

## 可重现示例

以下为固定随机种子生成的合成数据，不代表实测材料常数。运行 `python -m peaklab.samples` 可重新生成五份数值文件。

| 数据文件 | 生成条件 | 预期结果（约） |
| --- | --- | --- |
| Si_Powder_XRD.csv | a = 5.431 Å，λ = 1.5406 Å | 7 峰，平均 5.43103 Å。参考设为 5.430 Å 时失配 +0.019% |
| TiN_Film_XRR.txt | 单层调制周期对应 32 nm | 16 个极大值，31.93 nm |
| GaN_002_RC.csv | FWHM = 0.085° | 305.9 角秒 |
| Ethanol_NMR.txt | 简化三组信号，400 MHz | 3.65、2.68、1.19 ppm |
| Film_Properties.csv | 40 行，6 个数值列 | 6 × 6 相关矩阵 |

## 命令行与 Python API

下文的 `python` 指虚拟环境内的解释器。Windows 使用 `.\.venv\Scripts\python.exe`，macOS 使用 `.venv/bin/python`。

```bash
python -m peaklab batch peaklab/examples/Si_Powder_XRD.csv --settings peaklab/examples/Si_preset.json --format pdf --output silicon.zip
python -m peaklab batch peaklab/examples/GaN_002_RC.csv peaklab/examples/Ethanol_NMR.txt --format svg --output spectra.zip
```

`--settings` 可传入 GUI 导出的完整 JSON 或某个批量结果内的 settings.json。省略时按文件自动建议初始值。可追加 `--style style.json` 覆盖图形设置，或 `--overlay` 叠加同类谱。命令行不会覆盖已有 ZIP。读取失败会中止命令，已成功读取文件的分析或绘图错误记入汇总表。

```python
from peaklab.analysis import analyze, correlate
from peaklab.models import Correlation, Job
from peaklab.samples import NAMES, example

data, settings, notices = example(NAMES[0])
result = analyze(Job(data=data, settings=settings))
print(result["summary"], result["peaks"][0])
table, _, _ = example(NAMES[4])
print(correlate(Correlation(data=table, selection=[0, 1, 2])))
```

## 测试与贡献

```bash
python -m pip install -e ".[test]"
python -m unittest discover -s tests -v
```

测试包含带噪声的已知峰形、重叠峰、不均匀采样、角度和频率换算、Bragg 定律、晶格匹配、缺失值、文件解析、API、图形尺寸和 ZIP 结构。桌面版 CI 使用 Windows x64 和 Apple Silicon macOS 的 Python 3.12。修改计算方法时请补充已知目标的合成数据测试并同步更新方法手册。

| 路径 | 用途 |
| --- | --- |
| peaklab/models.py、readers.py | 参数校验、文件解析 |
| peaklab/importers.py、flow.py | 表格与图像解析、处理步骤及噪声评估 |
| peaklab/studio.py、assistant.py | 统一绘图与组图、建模、自然语言指令转换 |
| peaklab/analysis.py | 寻峰、局部拟合、晶格、膜厚与相关矩阵 |
| peaklab/plotting.py、batch.py | Matplotlib 排版与批量归档 |
| peaklab/server.py、__main__.py | 本机 API 和 CLI |
| peaklab/static/ | 离线界面、交互图、方法手册 |
| peaklab/samples.py、examples/、tests/ | 生成器、示例和回归测试 |
