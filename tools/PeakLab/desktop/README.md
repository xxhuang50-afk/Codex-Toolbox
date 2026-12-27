# PeakLab desktop · 桌面版构建

使用全新构建环境、64 位 CPython 3.12 和本机系统自带的 Tk 支持。命令均从 `tools/PeakLab` 执行。打包只使用本机架构。构建和依赖安装需联网，成品中的常规分析功能可离线使用。构建结果写入 `release/`，请使用独立干净的工作目录。

### Windows x64

在未安装 PeakLab 的测试用户环境中构建。脚本使用 Inno Setup 6.7.4，下载时检查编译器的 SHA-256 与 Authenticode 签名。在临时文件夹内实际安装、测试和卸载生成的应用。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --only-binary=:all: --require-hashes -r desktop/requirements.txt
python -m pip check
python -m unittest discover -s tests -v
.\desktop\build-windows.ps1
```

### Apple Silicon

使用原生 ARM64 Python 和 Xcode Command Line Tools。打包后对应用进行临时签名，校验 ZIP 解压版与只读挂载的 DMG。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: --require-hashes -r desktop/requirements.txt
python -m pip check
python -m unittest discover -s tests -v
bash desktop/build-macos.sh
```

### 核验

`desktop/check.py` 启动实际的已打包程序，构建隐藏控制窗口并启动本机服务。通过 HTTP 检查静态页面、示例图片、双工作表 Excel、模拟硅晶格常数、PCA 与 SVG/PDF/PNG 双联图，最后检查服务退出。测试不需要远程 API。正式发行前应另外进行交互试用。

Windows 可用 `Get-FileHash .\PeakLab_Setup_Windows_x64.exe -Algorithm SHA256` 核对同一发布页的 TXT。macOS 将同平台的两个包和 TXT 放入同一文件夹，运行 `shasum -a 256 -c PeakLab_SHA256_macOS_arm64.txt`。

程序使用 PyInstaller 的文件夹模式。界面和演示数据位于包内，第三方依赖保留各自许可证。见包内的 THIRD_PARTY_NOTICES.txt。默认不执行外部脚本或启用模型下载。

### 更新依赖

调整 pyproject.toml 或 desktop/packaging.in 后，用 `uv pip compile pyproject.toml desktop/packaging.in --extra test --python-version 3.12 --universal --no-build --generate-hashes --output-file desktop/requirements.txt --no-header` 重新锁定版本。复核许可证及哈希，再从空环境进行双平台构建。
