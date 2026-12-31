"""在 Mac 上用 Linux/amd64 容器运行 Windows Python，生成并试启动 MemoCat。"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = ROOT / "scripts/Dockerfile.windows"
EXE = "猫咪备忘录.exe"
PROBE = {"id": "wine-check", "title": "打包读写检查", "remindAt": 1000}
PYTHON_URL = "https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg"
PYTHON_SHA256 = "0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8"
# pip 跨平台解析依赖时会沿用宿主机的系统标记，明确列出 Windows 依赖。
WHEELS = (
    "PyQt5==5.15.13", "PyQt5-Qt5==5.15.2", "PyQt5-sip==12.20.2", "Pillow==13.0.0",
    "pywin32==312", "pyinstaller==6.22.3", "pyinstaller-hooks-contrib==2026.11",
    "pefile==2024.8.26", "pywin32-ctypes==0.2.3", "altgraph==0.17.5",
    "packaging==26.4", "setuptools==84.2.1",
)


def prepare_image(folder, refresh):
    fingerprint = hashlib.sha256(DOCKERFILE.read_bytes() +
                                 (PYTHON_SHA256 + " ".join(WHEELS)).encode()).hexdigest()
    image = "memocat-windows:" + fingerprint[:12]
    if not refresh:
        cached = subprocess.run(["docker", "image", "inspect", image],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if cached.returncode == 0:
            print("复用构建镜像", image, flush=True)
            return image

    context = folder / "context"
    context.mkdir()
    runtime = folder / "python.zip"
    print("准备 Windows Python 和构建依赖", flush=True)
    subprocess.run(["curl", "-fsSL", "--connect-timeout", "20", "--max-time", "240",
                    "--retry", "3", "-o", runtime, PYTHON_URL], check=True)
    if hashlib.sha256(runtime.read_bytes()).hexdigest() != PYTHON_SHA256:
        sys.exit("Windows Python 下载校验失败")
    with ZipFile(runtime) as archive:
        for name in archive.namelist():
            if name.startswith("tools/"):
                archive.extract(name, context)
    # Wine 8 不支持 Python 的 WMI 探测，platform 模块会自动使用备用路径。
    (context / "tools/DLLs/_wmi.pyd").unlink()
    subprocess.run([sys.executable, "-m", "pip", "download", "--only-binary=:all:",
                    "--platform", "win_amd64", "--implementation", "cp", "--abi", "cp312",
                    "--python-version", "3.12", "--no-deps", "-d", folder, *WHEELS], check=True)
    site = context / "tools/Lib/site-packages"
    for wheel in folder.glob("*.whl"):
        with ZipFile(wheel) as archive:
            archive.extractall(site)
    for pure in site.glob("*.data/purelib"):
        shutil.copytree(pure, site, dirs_exist_ok=True)
    subprocess.run(["docker", "build", "--platform", "linux/amd64", "-t", image,
                    "-f", DOCKERFILE, context], check=True)
    return image


def stage(root, work):
    # 只复制本地工作区中构建所需的文件，不挂载仓库或用户数据。
    root = root.resolve()
    for pattern in ("widget.py", "scripts/build_exe.py", "tests/windows_checks.py",
                    "tests/test_app.py", "tests/test_store.py", "tests/test_timing.py",
                    "src/memocat/*.py",
                    "src/memocat/art/*.py", "src/memocat/assets/*.png"):
        for src in root.glob(pattern):
            if src.resolve() != src:
                raise ValueError(f"构建输入不能是符号链接：{src}")
            dest = work / src.relative_to(root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)


def publish(work, output):
    log = (work / "dist/widget.log").read_text(encoding="utf-8")
    if ("cat shown" not in log or "started via PyQt5" not in log
            or "EXCEPT" in log or "FATAL" in log):
        raise RuntimeError(f"Windows 启动检查失败\n{log}")
    # 到期提醒应由实际 EXE 读取并回写，备份保留启动前的记录。
    dist = work / "dist"

    def items(name):
        return json.loads((dist / name).read_text(encoding="utf-8"))["items"]

    if (items("memos.json") != [dict(PROBE, notified=True)]
            or items("memos.json.bak1") != [PROBE]
            or (dist / "memos_mirror.json").read_bytes() != (dist / "memos.json").read_bytes()):
        raise RuntimeError("EXE 到期提醒回写、备份或镜像异常")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        pending = Path(folder) / EXE
        shutil.copyfile(work / "dist/MemoCat.exe", pending)
        pending.replace(output / EXE)
    print("已生成", output / EXE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist", help="输出目录（默认 dist）")
    parser.add_argument("--refresh", action="store_true", help="重新下载 Windows 构建工具")
    parser.add_argument("--test-only", action="store_true", help="仅运行 Wine 回归，不打包或发布")
    args = parser.parse_args()
    if not shutil.which("docker") or subprocess.run(
            ["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        sys.exit("请先启动 Docker Desktop，等待引擎就绪后重试")
    with TemporaryDirectory(prefix="memocat-win-") as folder:
        tmp = Path(folder).resolve()
        image = prepare_image(tmp, args.refresh)
        work = tmp / "work"
        stage(ROOT, work)
        docker = ["docker", "run", "--rm", "--network", "none", "--platform", "linux/amd64",
                  "-e", "QT_QPA_PLATFORM=windows", "-e", "LC_ALL=C.UTF-8",
                  "-v", f"{work}:/work", image, "sh", "-ec"]
        print("[环境受限] Wine 无桌面，Qt windows 插件模拟窗口激活", flush=True)
        print("[未验证] Windows 实机显示、系统焦点、托盘和安装升级", flush=True)
        # Wine 异常退出时不一定传回测试失败码，同时要求完整的测试结束标记。
        checks = """
            timeout 120 /usr/lib/wine/wine64 /opt/python/python.exe -B tests/windows_checks.py
            test -f checks.passed
        """
        try:
            subprocess.run(docker + [checks], check=True)
        except subprocess.CalledProcessError as exc:
            sys.exit(f"[失败] Windows 回归未通过或超时（退出码 {exc.returncode}），未发布")
        if args.test_only:
            print("[未验证] 仅测试源码，未构建或启动 EXE")
            return
        # 只在本次构建的空目录投放测试数据，绝不写入用户的输出目录。
        (work / "dist").mkdir()
        (work / "dist/memos.json").write_text(
            json.dumps({"items": [PROBE]}, ensure_ascii=False), encoding="utf-8")
        build = """
            /usr/lib/wine/wine64 /opt/python/python.exe scripts/build_exe.py --wine
            echo "[通过] x64 GUI、图标、校验和、Qt 插件及核心模块"
            cd dist
            /usr/lib/wine/wine64 MemoCat.exe &
            pid=$!
            for n in $(seq 1 60); do
                if test -s memos_mirror.json && grep -q 'started via PyQt5' widget.log 2>/dev/null; then
                    sleep 3
                    kill -0 "$pid"
                    cat widget.log
                    exit 0
                fi
                kill -0 "$pid"
                sleep 1
            done
            cat widget.log >&2
            exit 1
        """
        try:
            subprocess.run(docker + [build], check=True)
            publish(work, args.output)
        except (subprocess.CalledProcessError, RuntimeError, OSError, ValueError, KeyError, TypeError) as exc:
            sys.exit(f"[失败] 构建、启动校验或发布失败：{exc}")
        print("[通过] EXE 启动日志、到期提醒读写、备份及镜像")


if __name__ == "__main__":
    main()
