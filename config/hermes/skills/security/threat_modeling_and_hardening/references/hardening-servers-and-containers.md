# Hardening servers, containers and clusters

Baseline controls for Linux hosts, OCI containers and Kubernetes. Sources: CIS Benchmarks, Kubernetes Pod Security Standards, Docker security docs, NIST SP 800-123 style host guidance, OWASP Top 10:2025 A02.

## Linux host

| Area | Control |
| --- | --- |
| Services | Disable or remove what is not used (`systemctl disable --now`, `ss -tulpn` review) |
| SSH | `PermitRootLogin no`, `PasswordAuthentication no`, `PubkeyAuthentication yes`, `AllowUsers`/`AllowGroups`, `MaxAuthTries 3`, no empty passwords; keep a second session open while testing |
| Firewall | Default deny inbound, allow only needed ports; nftables/ufw/firewalld; default deny outbound where practical |
| Updates | Unattended security updates or a weekly patch window; reboot kernel updates |
| Kernel sysctls | `kernel.kptr_restrict=2`, `kernel.dmesg_restrict=1`, `kernel.yama.ptrace_scope=1`, `net.ipv4.tcp_syncookies=1`, `net.ipv4.conf.all.rp_filter=1`, `net.ipv6.conf.all.accept_ra=0` where not needed |
| Users | No shared accounts; sudo per group with least privilege; `umask 027`; home dirs 750 |
| Time | chrony or systemd-timesyncd; logs and tokens depend on it |
| Auditing | `auditd` rules for auth files, privilege changes; file integrity (AIDE) on configs |
| TLS | TLS 1.2+ (prefer 1.3), modern ciphers, HSTS on web; auto-renewed certificates |
| Backups | Encrypted, tested restores, off-host copy |
| Baselines | Run CIS Benchmark (CIS-CAT), Lynis or OpenSCAP; track deviations with reasons |

- Brute-force protection (fail2ban/sshguard) on SSH and login endpoints; prefer key-only SSH over relying on it.
- Never expose databases, admin panels or metrics to the internet; bind to localhost or private network and tunnel.
- Keep an out-of-band access path (console, break-glass account) with credentials in the secret manager.

## Containers (Docker / OCI)

| Control | How |
| --- | --- |
| Non-root user | Dockerfile `USER app` (numeric uid), `runAsNonRoot: true` |
| Minimal image | Distroless or slim base, no shell/package manager if not needed; digest-pinned `FROM image@sha256:...` |
| Read-only root | `--read-only` plus tmpfs for writable paths |
| Capabilities | `--cap-drop=ALL` and add only needed (`NET_BIND_SERVICE`); never `--privileged` |
| Privilege escalation | `--security-opt no-new-privileges:true` |
| Seccomp / LSMs | default seccomp profile, AppArmor/SELinux profile |
| Host namespaces | No `--pid=host`, `--network=host`, `--ipc=host`, no `/var/run/docker.sock` mount |
| Filesystem | No hostPath mounts; read-only bind mounts; explicit volumes |
| Resources | CPU/memory limits, pids limit to resist fork bombs |
| Secrets | BuildKit `--secret`, runtime env from secret manager; never `ARG`/`ENV` or copied `.env` |
| Images | Scan in CI (Trivy/Grype), sign (cosign), verify before run; rebuild regularly |

Compose example:

```yaml
services:
  app:
    image: registry.example.com/app@sha256:<digest>
    user: "10001:10001"
    read_only: true
    tmpfs: ["/tmp"]
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    pids_limit: 256
    mem_limit: 512m
```

## Kubernetes

- Pod Security Standards: apply `baseline` cluster-wide and `restricted` to application namespaces; `privileged` only for system workloads with justification.
- Restricted essentials: `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, `seccompProfile: RuntimeDefault`, no hostPath/hostNetwork/hostPID, no privileged containers.
- NetworkPolicies: default-deny ingress and egress per namespace, then allow explicit flows; CNI must enforce them.
- RBAC: no wildcard verbs/resources, namespace-scoped roles, no cluster-admin for apps, no default service account tokens (`automountServiceAccountToken: false` unless needed).
- Secrets: encryption at rest with KMS, RBAC on `secrets`, external secret operators, avoid env dumps.
- Admission: Kyverno/OPA Gatekeeper policies for digest pinning, cosign verification, required labels, resource limits.
- Audit: API server audit log at least Metadata level, shipped centrally.
- Node hygiene: kubelet authn/authz (webhook mode), `--anonymous-auth=false`, restrict `kubectl` access, keep control plane patched; run kube-bench for CIS Kubernetes benchmark.

## Review order

1. Exposed ports and services (attack surface).
2. Identity: SSH keys, sudo, service accounts, RBAC.
3. Patch level and base images.
4. Isolation: users, capabilities, seccomp, network policy.
5. Secrets handling and log redaction.
6. Backups and restore test.

## Sources

- CIS Benchmarks: https://www.cisecurity.org/cis-benchmarks
- Kubernetes Pod Security Standards: https://kubernetes.io/docs/concepts/security/pod-security-standards/
- Docker security: https://docs.docker.com/engine/security/
- OWASP Top 10:2025 A02: https://top10.owasp.org/2025/A02_2025-Security_Misconfiguration/
- Mozilla SSL Configuration Generator: https://ssl-config.mozilla.org/
