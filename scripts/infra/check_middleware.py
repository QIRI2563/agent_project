"""Verify the project's remote middleware without printing credentials."""
import argparse
import io
import json
import os
import ssl
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import redis
import urllib3
from minio import Minio

ROOT = Path(__file__).resolve().parents[2]


def read_env(path):
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=ROOT / ".secrets/middleware.env")
    parser.add_argument("--write-test", action="store_true", help="Round-trip disposable records and clean up only those records")
    args = parser.parse_args()
    env = read_env(args.env_file.resolve())
    # libpq on this Windows host cannot open UTF-8 absolute paths containing
    # Chinese directory names. Resolve the project CA relative to the repo root.
    os.chdir(ROOT)
    run_id = uuid.uuid4().hex
    results = []

    def cert(name):
        path = Path(env[name])
        return str(path if path.is_absolute() else ROOT / path)

    def check(name, fn):
        try:
            detail = fn()
            results.append({"service": name, "ok": True, "detail": detail})
        except Exception as exc:
            message = str(exc)
            for key, value in env.items():
                if value and any(token in key for token in ("PASSWORD", "SECRET", "KEY", "TOKEN", "URL", "DSN")):
                    message = message.replace(value, "<redacted>")
            results.append({"service": name, "ok": False, "error": type(exc).__name__ + ": " + message})

    def postgres():
        with psycopg.connect(host=env["POSTGRES_HOST"], port=int(env["POSTGRES_PORT"]), dbname=env["POSTGRES_DB"], user=env["POSTGRES_USER"], password=env["POSTGRES_PASSWORD"], sslmode="verify-full", sslrootcert=os.path.relpath(cert("POSTGRES_SSLROOTCERT"), ROOT), connect_timeout=10, options="-c statement_timeout=10000") as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database(), current_user, current_setting('server_version')")
                database, user, version = cursor.fetchone()
                if args.write_test:
                    cursor.execute("CREATE TEMP TABLE middleware_connection_probe (value text) ON COMMIT DROP")
                    cursor.execute("INSERT INTO middleware_connection_probe VALUES (%s)", (run_id,))
                    cursor.execute("SELECT value FROM middleware_connection_probe")
                    if cursor.fetchone()[0] != run_id:
                        raise RuntimeError("PostgreSQL round-trip mismatch")
                connection.rollback()
        return {"database": database, "user": user, "version": version, "tls": "verify-full", "write_test": args.write_test}

    def redis_db(index):
        client = redis.Redis(host=env["REDIS_HOST"], port=int(env["REDIS_PORT"]), username=env["REDIS_USERNAME"], password=env["REDIS_PASSWORD"], db=index, ssl=True, ssl_ca_certs=cert("REDIS_CA_CERT"), ssl_cert_reqs="required", ssl_check_hostname=True, socket_connect_timeout=10, socket_timeout=10, decode_responses=True)
        try:
            if not client.ping():
                raise RuntimeError("Redis PING failed")
            if args.write_test:
                key = "agent_project:connectivity:" + run_id
                created = False
                try:
                    created = client.set(key, run_id, nx=True, ex=60)
                    if not created or client.get(key) != run_id:
                        raise RuntimeError("Redis round-trip mismatch")
                finally:
                    if created:
                        client.delete(key)
            return {"database": index, "tls": "verified", "write_test": args.write_test}
        finally:
            client.close()

    pool = urllib3.PoolManager(ssl_context=ssl.create_default_context(cafile=cert("MINIO_CA_CERT")), timeout=urllib3.Timeout(connect=10, read=20), retries=False)
    storage = Minio(env["MINIO_ENDPOINT"], access_key=env["MINIO_ACCESS_KEY"], secret_key=env["MINIO_SECRET_KEY"], secure=True, region=env["MINIO_REGION"], http_client=pool)

    def bucket_check(bucket):
        if not storage.bucket_exists(bucket):
            raise RuntimeError("Configured bucket does not exist")
        if args.write_test:
            key = "_connectivity/" + run_id + ".txt"
            payload = ("middleware connectivity " + run_id).encode()
            created = None
            try:
                created = storage.put_object(bucket, key, io.BytesIO(payload), len(payload), content_type="text/plain")
                response = storage.get_object(bucket, key, version_id=created.version_id)
                try:
                    if response.read() != payload:
                        raise RuntimeError("MinIO round-trip mismatch")
                finally:
                    response.close()
                    response.release_conn()
            finally:
                if created is not None:
                    storage.remove_object(bucket, key, version_id=created.version_id)
        return {"bucket": bucket, "tls": "verified", "write_test": args.write_test}

    def console_check():
        response = pool.request("GET", env["MINIO_CONSOLE_URL"], redirect=False)
        if response.status != 200:
            raise RuntimeError("Console HTTP status " + str(response.status))
        return {"http_status": response.status, "tls": "verified"}

    check("postgresql", postgres)
    for key in ("REDIS_CACHE_DB", "REDIS_BROKER_DB", "REDIS_RESULT_DB"):
        check("redis_" + key.lower(), lambda key=key: redis_db(int(env[key])))
    for key in ("MINIO_BUCKET_ORIGINALS", "MINIO_BUCKET_GENERATED", "MINIO_BUCKET_EXPORTS"):
        check("minio_" + key.lower(), lambda key=key: bucket_check(env[key]))
    check("minio_console", console_check)
    pool.clear()
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "run_id": run_id, "write_test": args.write_test, "results": results}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(result["ok"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
