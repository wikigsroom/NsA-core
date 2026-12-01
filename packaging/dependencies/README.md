# Platform dependency locks / 平台依赖锁

`requirements.txt` pins direct inputs. These hashed locks pin the complete resolved graph, including PyInstaller on desktop build runners. CI installs with `pip --require-hashes`; Windows/macOS jobs only produce artifacts. The single `release.yml` publisher checks and publishes both bundles.

| Lock | Native runner | Python | Compatibility floor |
|---|---|---|---|
| windows-py314 | Windows x64 | 3.14 | Windows x64 wheels |
| macos-py313 | macOS 15 Intel | 3.13 | macOS 14 universal2/x64 |
| linux-py313 | Ubuntu x64 | 3.13 | manylinux 2.34 |

使用原生 Python 安装固定的 `uv==0.13.11`，再运行 `python packaging/dependencies/lock.py --uv <uv 路径>`。解析器只从 PyPI 获取元数据/轮子，不安装 Python、不运行虚拟化环境。Qt 6.12.1 的轮子要求 macOS 14 / manylinux 2.34，不能按旧平台下限解析。锁文件变更必须经过对应平台构建。

Bundles contain `DEPENDENCIES.json`, `DEPENDENCIES.txt`, `SBOM.cdx.json` and the tracked lock/input files. The inventory checks actual installed package versions against the platform lock and records its digest and source revision. Wheel hashes constrain allowed installer inputs; they are not represented as measurements of frozen executable bytes. Release asset checksums bind the actual finished ZIPs.

安装示例：`python -m pip install --require-hashes -r packaging/dependencies/requirements-windows-py314.lock`。macOS/Linux 选对应文件。服务端与文档环境继续使用各自现有锁文件，互不混用。开发解释器或其他 CPU/Python 组合不自动视为受验收的发布环境。
