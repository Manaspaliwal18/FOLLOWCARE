import os
import shutil
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from typing import Optional, List, Dict, Any
from app.core.config import settings
from app.core.database import engine

def get_db_file_path() -> str:
    url = settings.DATABASE_URL
    if url.startswith("sqlite:///"):
        path = url.replace("sqlite:///", "")
        return os.path.abspath(path)
    return os.path.abspath("followcare.db")

def compute_sha256(file_path: str) -> str:
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)
    return sha.hexdigest()

def verify_sqlite_integrity(db_path: str) -> bool:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check;")
        res = cursor.fetchone()
        return res is not None and res[0] == "ok"
    except Exception:
        return False
    finally:
        if "conn" in locals():
            conn.close()

def get_record_counts(db_path: str) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    with closing(sqlite3.connect(db_path)) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        for (table_name,) in tables:
            quoted_name = '"' + table_name.replace('"', '""') + '"'
            counts[table_name] = int(conn.execute(f"SELECT COUNT(*) FROM {quoted_name}").fetchone()[0])
    return counts

class BackupManager:
    @staticmethod
    def create_backup(backup_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        Creates an atomic, WAL-flushed, integrity-verified backup of the SQLite database.
        """
        target_dir = os.path.abspath(backup_dir or settings.BACKUP_DIR)
        os.makedirs(target_dir, exist_ok=True)

        db_path = get_db_file_path()
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"Database file not found at: {db_path}")

        # Checkpoint where possible, then use SQLite's online backup API. A
        # filesystem copy can miss committed pages still held in the WAL.
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql("PRAGMA wal_checkpoint(PASSIVE);")
                res = connection.exec_driver_sql("PRAGMA integrity_check;").scalar()
                if res != "ok":
                    raise ValueError(f"Database integrity check failed: {res}")
        except Exception as e:
            # If engine is busy or in-memory, attempt direct connection
            try:
                conn = sqlite3.connect(db_path)
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                res = conn.execute("PRAGMA integrity_check;").fetchone()
                if not res or res[0] != "ok":
                    raise ValueError(f"Direct database integrity check failed: {res}")
            except Exception as inner_e:
                raise RuntimeError(f"Failed to checkpoint SQLite database before backup: {e} / {inner_e}")
            finally:
                if "conn" in locals():
                    conn.close()

        # Step 2: Generate Backup File
        timestamp_str = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        backup_filename = f"followcare_backup_{timestamp_str}.db"
        backup_path = os.path.join(target_dir, backup_filename)
        temp_path = backup_path + ".tmp"
        try:
            with closing(sqlite3.connect(db_path, timeout=30)) as source, closing(sqlite3.connect(temp_path)) as destination:
                source.backup(destination)
                destination.commit()
            os.replace(temp_path, backup_path)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

        # Step 3: Compute Checksum and Verify Destination
        sha256_hash = compute_sha256(backup_path)
        is_valid = verify_sqlite_integrity(backup_path)
        if not is_valid:
            if os.path.exists(backup_path):
                os.remove(backup_path)
            raise RuntimeError("Backup file failed integrity verification.")

        file_size = os.path.getsize(backup_path)
        metadata = {
            "filename": backup_filename,
            "created_at": datetime.utcnow().isoformat(),
            "hospital_name": settings.HOSPITAL_NAME,
            "size_bytes": file_size,
            "sha256": sha256_hash,
            "record_counts": get_record_counts(backup_path),
            "integrity": "OK"
        }

        # Write metadata JSON
        meta_path = os.path.join(target_dir, f"{backup_filename}.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        return metadata

    @staticmethod
    def list_backups(backup_dir: Optional[str] = None) -> List[Dict[str, Any]]:
        target_dir = os.path.abspath(backup_dir or settings.BACKUP_DIR)
        if not os.path.exists(target_dir):
            return []

        backups = []
        for fname in os.listdir(target_dir):
            if fname.endswith(".db"):
                db_path = os.path.join(target_dir, fname)
                meta_path = os.path.join(target_dir, f"{fname}.json")
                if os.path.exists(meta_path):
                    try:
                        with open(meta_path, "r", encoding="utf-8") as f:
                            meta = json.load(f)
                            backups.append(meta)
                            continue
                    except Exception:
                        pass
                
                # Fallback if no JSON
                backups.append({
                    "filename": fname,
                    "created_at": datetime.fromtimestamp(os.path.getmtime(db_path)).isoformat(),
                    "hospital_name": settings.HOSPITAL_NAME,
                    "size_bytes": os.path.getsize(db_path),
                    "sha256": compute_sha256(db_path),
                    "integrity": "OK"
                })

        backups.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return backups

    @staticmethod
    def restore_backup(backup_filename: str, backup_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        Safely restores a backup, taking a safety pre-restore backup first.
        """
        # Security: sanitize filename against path traversal
        clean_fname = os.path.basename(backup_filename)
        if clean_fname != backup_filename or not clean_fname.endswith(".db"):
            raise ValueError("Invalid backup filename.")
        target_dir = os.path.abspath(backup_dir or settings.BACKUP_DIR)
        backup_path = os.path.join(target_dir, clean_fname)

        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file '{clean_fname}' does not exist.")

        # Verify integrity of backup before touching live DB
        if not verify_sqlite_integrity(backup_path):
            raise ValueError(f"Backup file '{clean_fname}' is corrupted or invalid SQLite database.")

        # Validate the recorded checksum when metadata is present.
        metadata_path = os.path.join(target_dir, f"{clean_fname}.json")
        if os.path.isfile(metadata_path):
            with open(metadata_path, "r", encoding="utf-8") as metadata_file:
                metadata = json.load(metadata_file)
            expected_hash = metadata.get("sha256")
            if expected_hash and compute_sha256(backup_path) != expected_hash:
                raise ValueError(f"Backup file '{clean_fname}' does not match its SHA-256 metadata.")

        # Step 1: Pre-restore Safety Backup of live DB
        active_db = get_db_file_path()
        if os.path.exists(active_db):
            BackupManager.create_backup(backup_dir=target_dir)

        # Restore through SQLite itself. This works with the application's WAL
        # connections and avoids replacing a database file that Windows has open.
        with closing(sqlite3.connect(backup_path, timeout=30)) as source, closing(sqlite3.connect(active_db, timeout=30)) as destination:
            source.backup(destination)
            destination.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            destination.commit()
        if not verify_sqlite_integrity(active_db):
            raise RuntimeError("Restored database failed SQLite integrity verification.")

        return {
            "status": "RESTORED",
            "restored_from": clean_fname,
            "restored_at": datetime.utcnow().isoformat(),
            "sha256": compute_sha256(active_db)
        }
