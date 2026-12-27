"""Memória transacional. As projeções são calculadas a partir de eventos preservados."""
import hashlib
import json
import os
import re
import sqlite3
import stat
import uuid
from datetime import datetime, timezone
from pathlib import Path


# Contrato compartilhado com o executável Go. Nunca ler política do projeto avaliado.
RUNTIME = json.loads((Path(__file__).resolve().parents[1] / "references/runtime.json").read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def short(value):
    note(value)
    require(isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", value), "Identificador inválido.")
    return value


# Texto editorial já minimizado. Rejeitar padrões comuns é uma segunda barreira.
def note(value):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 1200, "Forneça um resumo curto e revisado.")
    require(all(c.isprintable() for c in value), "Resumo com caracteres de controle.")
    sensitive = r"(?i)(-----BEGIN|://\S+@|[\w.+-]+@[\w.-]+\.\w+|\bBearer\s+\S+|\b(cookie|authorization|password|token|senha|secret)\s*[:=]\s*\S+|\b(?:gh[pousr]_|AKIA|sk-live-|sk_live_)\S+|\beyJ\w+\.\w+\.\w+|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b)"
    sensitive += r"|github_pat_|(?:api[ _-]?key|access[ _-]?token|private[ _-]?key|set-cookie|passwd)\s*[:=]\s*\S+"
    require(not re.search(sensitive, value), "Minimize dados pessoais e segredos antes de registrar.")
    return value.strip()


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, f"Esperado inteiro entre {low} e {high}.")
    return value


def relative(value):
    note(value)
    parts = value.split("/")
    require(not any(p in ("", ".", "..", ".git") or p.startswith("-") for p in parts)
            and not any(c in value for c in "\\:?*[]\0"), "Use caminho relativo explícito.")
    return value


def one(value, choices):
    require(isinstance(value, str) and value in choices, "Valor fora do catálogo permitido.")
    return value


class Journal:
    def __init__(self, state, project, *, create=False):
        project = Path(project).resolve(strict=True)
        require(project.is_dir(), "Projeto inválido.")
        folder = Path(state).absolute()
        require(folder == folder.resolve() and not folder.is_relative_to(project),
                "Use um diretório privado fora do projeto e sem links simbólicos.")
        if create:
            folder.mkdir(mode=0o700, exist_ok=True)
        require(folder.is_dir(), "Diretório de estado ausente.")
        info = folder.stat()
        require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700,
                "O diretório de estado deve pertencer ao operador e ter modo 0700.")
        require(not any(folder.glob("*.lauren.json")), "Use um diretório separado do estado Go.")
        self.project = project
        db = folder / (digest(str(project)) + ".sqlite3")
        require(create or db.is_file(), "Estado inexistente neste projeto.")
        if db.exists() or db.is_symlink():
            s = db.lstat()
            require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == os.getuid()
                    and not s.st_mode & 0o077, "Arquivo de estado inseguro.")
        previous = os.umask(0o077)
        try:
            self.db = sqlite3.connect(db, timeout=70)
        finally:
            os.umask(previous)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS event (
                seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, audit TEXT NOT NULL,
                kind TEXT NOT NULL, asset TEXT NOT NULL, task TEXT NOT NULL,
                worker TEXT NOT NULL, parent TEXT NOT NULL, stamp TEXT NOT NULL, data TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS anchor ON event(audit,asset,kind,seq);
            CREATE INDEX IF NOT EXISTS lineage ON event(audit,parent,seq);
            CREATE INDEX IF NOT EXISTS assignment ON event(audit,task,worker);
        """)

    def add(self, audit, kind, data, *, asset="", task="", worker="", parent=""):
        eid = uuid.uuid4().hex
        self.db.execute("INSERT INTO event(id,audit,kind,asset,task,worker,parent,stamp,data) VALUES(?,?,?,?,?,?,?,?,?)",
                        (eid, audit, kind, asset, task, worker, parent, now(), canonical(data)))
        return eid

    def rows(self, audit, **filters):
        clauses, args = ["audit=?"], [audit]
        for key, value in filters.items():
            require(key in {"asset", "kind", "task", "worker", "parent", "id"}, "Filtro inválido.")
            clauses.append(key + "=?")
            args.append(value)
        rows = self.db.execute("SELECT * FROM event WHERE " + " AND ".join(clauses) + " ORDER BY seq", args)
        events = []
        for row in rows:
            data = json.loads(row["data"])
            if row["kind"] == "Evidence":
                fingerprint = data.pop("record_sha256", None)
                require(fingerprint == digest(data), "A integridade de uma evidência mudou. Interrompa e revise.")
                data["record_sha256"] = fingerprint
            events.append(dict(dict(row), data=data))
        return events
