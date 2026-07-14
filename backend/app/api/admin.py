"""
Super-admin-only system controls: audit log viewing, generic settings
key/value store, and PostgreSQL backup/restore via pg_dump/psql (these
must be present in the container's PATH — see the Dockerfile, which
installs postgresql-client for this reason. NOTE: if you rebuild the image,
make sure `postgresql-client` is installed, or these two endpoints will
return a 500 with a clear error rather than fail silently).
"""
import os
import subprocess
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.models.models import AuditLog, Setting, User
from app.api.deps import require_admin

router = APIRouter(prefix="/api/admin", tags=["Super Admin"])

BACKUP_DIR = os.path.join(settings.UPLOAD_DIR, "backups")


class AuditLogOut:
    pass


@router.get("/audit-logs")
def list_audit_logs(limit: int = 200, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "entity": log.entity,
            "entity_id": log.entity_id,
            "details": log.details,
            "created_at": log.created_at,
        }
        for log in logs
    ]


@router.get("/settings")
def list_settings(db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    return {s.key: s.value for s in db.query(Setting).all()}


@router.put("/settings/{key}")
def update_setting(key: str, value: str, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    setting = db.query(Setting).filter(Setting.key == key).first()
    if not setting:
        setting = Setting(key=key, value=value)
        db.add(setting)
    else:
        setting.value = value
    db.commit()
    return {"key": key, "value": value}


def _parse_db_url():
    parsed = urlparse(settings.DATABASE_URL.replace("+psycopg2", ""))
    return {
        "user": parsed.username,
        "password": parsed.password,
        "host": parsed.hostname,
        "port": parsed.port or 5432,
        "dbname": parsed.path.lstrip("/"),
    }


@router.post("/backup")
def create_backup(db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    db_conf = _parse_db_url()
    filename = f"resolveai_backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.sql"
    path = os.path.join(BACKUP_DIR, filename)

    env = os.environ.copy()
    if db_conf["password"]:
        env["PGPASSWORD"] = db_conf["password"]

    cmd = [
        "pg_dump", "-h", db_conf["host"], "-p", str(db_conf["port"]),
        "-U", db_conf["user"], "-d", db_conf["dbname"], "-f", path,
    ]
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="pg_dump is not installed in this container. Add postgresql-client to the Dockerfile.")

    if result.returncode != 0:
        raise HTTPException(status_code=500, detail=f"Backup failed: {result.stderr}")

    return {"message": "Backup created successfully.", "filename": filename}


@router.get("/backups")
def list_backups(current_user: User = Depends(require_admin)):
    if not os.path.isdir(BACKUP_DIR):
        return []
    return sorted(os.listdir(BACKUP_DIR), reverse=True)


@router.get("/backups/{filename}/download")
def download_backup(filename: str, current_user: User = Depends(require_admin)):
    path = os.path.join(BACKUP_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Backup file not found.")
    return FileResponse(path, filename=filename)


@router.post("/restore")
def restore_backup(file: UploadFile = File(...), current_user: User = Depends(require_admin)):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    temp_path = os.path.join(BACKUP_DIR, f"restore_upload_{file.filename}")
    with open(temp_path, "wb") as f:
        f.write(file.file.read())

    db_conf = _parse_db_url()
    env = os.environ.copy()
    if db_conf["password"]:
        env["PGPASSWORD"] = db_conf["password"]

    cmd = [
        "psql", "-h", db_conf["host"], "-p", str(db_conf["port"]),
        "-U", db_conf["user"], "-d", db_conf["dbname"], "-f", temp_path,
    ]
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="psql is not installed in this container. Add postgresql-client to the Dockerfile.")

    if result.returncode != 0:
        raise HTTPException(status_code=500, detail=f"Restore failed: {result.stderr}")

    return {"message": "Database restored successfully from uploaded backup."}
