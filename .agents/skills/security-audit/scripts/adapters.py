"""Adaptadores locais opcionais. O Engine passa somente arquivos da atribuição corrente."""
import contextlib
import os
from pathlib import Path
import resource
import shutil
import signal
import stat
import subprocess
import tempfile

from memory import relative, require

BINPATH = "/usr/local/bin:/usr/bin:/bin"
PROGRAM = {"static-analysis": "semgrep", "dependency-audit": "trivy", "secrets-audit": "gitleaks"}


def snapshot(project, files, dest):
    # Revalidar a lista inteira antes de qualquer leitura, inclusive em uma
    # chamada direta do adaptador. O Planner também valida a atribuição.
    require(isinstance(files, list) and 0 < len(files) <= 64, "Lista de arquivos inválida.")
    names = [relative(name) for name in files]
    require(len(set(names)) == len(names), "Arquivo repetido na atribuição.")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    total = 0
    for name in names:
        # openat por componente evita seguir links inclusive durante a cópia.
        with contextlib.ExitStack() as stack:
            fd = os.open(project, flags)
            stack.callback(os.close, fd)
            parts = Path(name).parts
            for directory in parts[:-1]:
                fd = os.open(directory, flags, dir_fd=fd)
                stack.callback(os.close, fd)
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            src = stack.enter_context(os.fdopen(fd, "rb"))
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Entrada não é arquivo regular individual.")
            data = src.read(4 * 1024 * 1024 + 1)
            total += len(data)
            require(len(data) <= 4 * 1024 * 1024 and total <= 32 * 1024 * 1024, "Limite do snapshot excedido.")
            # O destino privado também é percorrido por descritores. Nunca
            # substituir um arquivo existente ou seguir links na saída.
            out_dir = os.open(dest, flags)
            stack.callback(os.close, out_dir)
            for directory in parts[:-1]:
                with contextlib.suppress(FileExistsError):
                    os.mkdir(directory, 0o700, dir_fd=out_dir)
                out_dir = os.open(directory, flags, dir_fd=out_dir)
                stack.callback(os.close, out_dir)
            out_fd = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=out_dir)
            with os.fdopen(out_fd, "wb") as target:
                target.write(data)


def caps():
    resource.setrlimit(resource.RLIMIT_CPU, (50, 55))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def run_adapter(name, project, files):
    program = PROGRAM[name]
    box, exe = (shutil.which(p, path=BINPATH) for p in ("bwrap", program))
    if not box or not exe:
        return {"status": "unavailable", "reason": "Pré-requisito ausente: bubblewrap ou " + program}
    require(files, "Nenhum arquivo autorizado para esta tarefa.")
    # Configurações de scanner vindas do alvo podem suprimir resultados ou carregar extensões.
    reserved = {".gitleaks.toml", ".gitleaksignore", ".semgrepignore", ".gitignore", ".trivyignore",
                ".trivyignore.yaml", "trivy.yaml", ".trivy.yaml", ".trivyignore.yml"}
    require(all(not set(Path(p).parts).intersection(reserved) for p in files), "Arquivo de controle de ferramenta excluído.")
    if name == "static-analysis":
        files = [f for f in files if f.endswith(".py")]
        if not files:
            return {"status": "unavailable", "reason": "A regra Semgrep embutida requer fonte Python."}
    common = [box, "--unshare-all", "--new-session", "--die-with-parent", "--cap-drop", "ALL",
              "--clearenv", "--setenv", "PATH", BINPATH, "--setenv", "HOME", "/tmp/home",
              "--setenv", "LC_ALL", "C", "--setenv", "PYTHONDONTWRITEBYTECODE", "1"]
    for system in ("/usr", "/bin", "/lib", "/lib64"):
        if Path(system).is_dir():
            common += ["--ro-bind", system, system]
    common += ["--proc", "/proc", "--dev", "/dev", "--size", str(128 << 20), "--tmpfs", "/tmp",
               "--dir", "/tmp/home", "--chdir", "/tmp"]
    if name == "static-analysis":
        args = ["scan", "--metrics=off", "--disable-version-check", "--strict", "--error", "--no-git-ignore",
                "--jobs", "1", "--lang", "python", "--pattern", "subprocess.run(..., shell=True, ...)", "/input"]
        match_code = 1
    elif name == "secrets-audit":
        args = ["dir", "--redact=100", "--no-banner", "--ignore-gitleaks-allow", "--exit-code", "7", "/input"]
        match_code = 7
    else:
        cache = Path("/var/cache/trivy/db")
        if not all((cache / file).is_file() for file in ("trivy.db", "metadata.json")):
            return {"status": "unavailable", "reason": "Base offline do Trivy ausente em /var/cache/trivy/db."}
        common += ["--dir", "/tmp/cache", "--ro-bind", str(cache), "/tmp/cache/db"]
        args = ["fs", "--cache-dir", "/tmp/cache", "--offline-scan", "--skip-db-update", "--skip-java-db-update",
                "--skip-check-update", "--scanners", "vuln", "--parallel", "1", "--exit-code", "7", "/input"]
        match_code = 7
    # Descartar stdout/stderr do scanner evita persistência de snippets, tokens e PII.
    with tempfile.TemporaryDirectory(prefix="security-audit-", dir="/tmp") as tmp:
        dest = Path(tmp)
        require(not dest.is_relative_to(project), "O scratch precisa ficar fora do projeto.")
        snapshot(project, files, dest)
        # Códigos sentinela distinguem falha do sandbox e sinal do scanner.
        dispatch = '"$@"; rc=$?; [ "$rc" -eq 0 ] && exit 40; [ "$rc" -eq "$expected" ] && exit 41; exit 42'
        command = [*common, "--ro-bind", str(dest), "/input", "--setenv", "expected", str(match_code),
                   "--", "/bin/sh", "-c", dispatch, "scanner", exe, *args]
        proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, env={"PATH": BINPATH}, start_new_session=True,
                                preexec_fn=caps, cwd=tmp)
        try:
            code = proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            return {"status": "timeout", "program": program, "argv": args}
    status = "signal" if code == 41 else "completed" if code == 40 else "error"
    return {"status": status, "program": program, "argv": args, "runner_exit_code": code, "files": files}
