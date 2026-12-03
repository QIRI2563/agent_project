"""Inspect middleware or recover its existing credentials over pinned SSH."""
import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[2]
SSH_FINGERPRINT = "hsTscOyKp/qsvG+6cZo1SKRL5yGXt0KzhZMJYQU8ny0"
CA_SHA256 = "8c07e30a945b93f8b1b47469086e38b2549b00992a2df8371d4d333ceedb6a1d"
CONTAINERS = (
    "agent-project-test-postgres-1",
    "agent-project-test-redis-1",
    "agent-project-test-minio-1",
)


class PinnedHostKey(paramiko.MissingHostKeyPolicy):
    def missing_host_key(self, client, hostname, key):
        fingerprint = base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip("=")
        if fingerprint != SSH_FINGERPRINT:
            raise paramiko.SSHException("SSH host key differs from the recorded test server; verify the server identity before proceeding")
        client.get_host_keys().add(hostname, key.get_name(), key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "fetch-secrets"))
    args = parser.parse_args()
    settings = json.loads((ROOT / ".secrets/server.json").read_text(encoding="utf-8-sig"))
    known_hosts = ROOT / ".secrets/known_hosts"
    client = paramiko.SSHClient()
    if known_hosts.exists():
        client.load_host_keys(str(known_hosts))
    client.set_missing_host_key_policy(PinnedHostKey())
    try:
        client.connect(settings["host"], port=int(settings.get("port", 22)), username=settings["username"], password=settings["password"], timeout=15, auth_timeout=15, banner_timeout=15, look_for_keys=False, allow_agent=False)
        client.save_host_keys(str(known_hosts))
        if args.action == "status":
            # Select fields on the server: docker inspect's full output contains secrets.
            command = "docker inspect --format '{{.Name}}|{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{end}}|{{.HostConfig.RestartPolicy.Name}}' " + " ".join(CONTAINERS)
            _, stdout, stderr = client.exec_command(command, timeout=20)
            output, error = stdout.read().decode(), stderr.read().decode()
            code = stdout.channel.recv_exit_status()
            print(output, end="")
            if error:
                print(error, file=sys.stderr, end="")
            return code
        with client.open_sftp() as sftp:
            ca_bytes = sftp.open("/opt/agent-project/secrets/tls/client/ca.crt").read()
            import ssl
            der = ssl.PEM_cert_to_DER_cert(ca_bytes.decode("ascii"))
            if hashlib.sha256(der).hexdigest() != CA_SHA256:
                raise RuntimeError("Remote CA differs from the documented CA; verify certificate rotation before replacing it")
            for name in ("middleware.env", "middleware-admin.env"):
                body = sftp.open("/opt/agent-project/secrets/" + name).read()
                target = ROOT / ".secrets" / name
                target.write_bytes(body)
                target.chmod(0o600)
                print("Recovered " + str(target.relative_to(ROOT)) + " (contents hidden)")
            ca_target = ROOT / "docs/deployment/test-server-ca.crt"
            ca_target.parent.mkdir(parents=True, exist_ok=True)
            ca_target.write_bytes(ca_bytes)
            print("Verified and recovered public CA certificate")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
