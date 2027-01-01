# Deploy and recover a single-host demo

This release uses a production Next.js build, one Uvicorn process and a PostgreSQL 17 pgvector container. Listeners bind to loopback. Use synthetic data. The host, model cache and database form one failure domain. This is suitable for a private demonstration. A public service would need TLS termination, shared rate controls, managed secrets, alerting, retention, tested high availability and account recovery.

## Promote a tested build

1. Open the [Foundation workflow](https://github.com/jinysong/EnterpriseRAG/actions/workflows/foundation.yml). Choose a successful main push and verify its commit. Download and extract the workflow artifact. Compare `REVISION` with that commit. Run `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS. The checksum catches file corruption. Trust the workflow and commit separately.
2. Extract `tar -xzf EnterpriseRAG.tar.gz` into a fresh release directory. Enter `EnterpriseRAG`. Prerequisites are Bash, Docker with Compose, Node 24, npm, uv, Python 3.12–3.14, curl and OpenSSL. Use the same service user and Compose project across upgrades. Prepare an upgrade only after making a backup.
3. For the first installation, run the following. The installer creates a private .env if absent, installs locked dependencies, builds Next.js and applies migrations. It checks the four foundation tables because a healthy PostgreSQL server can have an empty schema. The initial bootstrap only runs when all four are absent. A partial base schema stops installation.

```sh
scripts/release.sh prepare
uv run --locked python -m backend.admin local admin
scripts/release.sh serve
```

4. From the same release directory in another terminal, run `scripts/release.sh verify`. It probes the proxy, readiness including the trace table, the operations page and anonymous denial. Then run `uv run --locked python -m backend.seed` and enter credentials at the prompts. Wait for all 70 files. Use the README walkthrough to verify a cited answer and a clarification.
5. Keep the supervisor in the foreground. Ctrl+C stops its two children. PostgreSQL persists separately. After an interrupted initial setup, `scripts/release.sh migrate` repeats the schema checks without rebuilding. Do not run two release processes on the same ports.

## Private AWS demonstration plan

This is a deployment procedure, not a record of an AWS deployment. It assumes an authorized sandbox and an existing VPC with outbound access for packages, images, model downloads and Systems Manager.

- Before creating resources, use [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) to set a monthly cost budget within the approved allowance. For a $10 example use actual alerts at $5 and $8 plus a forecast at $10. Confirm the recipient. Notifications can lag and do not guarantee a spending cap. Estimate compute, storage, outbound networking and any VPC endpoints in the selected region. Set a short teardown deadline before launch.
- Use one temporary x86-64 Linux EC2 instance with encrypted storage, an approved Systems Manager instance profile, SSM Agent and an inbound-deny security group. Tag it with owner and expiration. Start with 2 vCPU, 8 GiB RAM and 30 GiB disk for the demo, then size from measurements. Keep PostgreSQL, API and frontend ports closed to public traffic. Use local BGE mode to avoid model API charges.
- Connect using [Session Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html). Install prerequisites and transfer the verified package via an approved private channel. Run the single-host procedure as a dedicated non-root account with authorized container access. Use a second session on the operator laptop to forward just the frontend port.

```sh
aws ssm start-session --target "$INSTANCE_ID" \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["3000"],"localPortNumber":["3000"]}'
```

Open http://127.0.0.1:3000 on the laptop. Check a login, an answer, the trace and sign-out. Run server-side verification on the instance. No cloud credentials belong in this repository or a GitHub artifact.

## Backup, restore and rollback

From the active directory run `scripts/release.sh backup`. The script writes a custom-format dump in `backups/` and checks its table of contents. Treat the file as sensitive. Keep an encrypted copy outside the host under an approved retention policy. A table-of-contents check alone does not prove recoverability.

Test a restore into a **new, empty scratch database**. Choose an unused name and the intended dump. If database creation fails, stop. These commands assume Docker Compose v2.

```sh
set -e
scratch="verify_$(date +%s)"
docker compose exec -T db createdb -U rag "$scratch"
docker compose exec -T db pg_restore --exit-on-error -U rag -d "$scratch" < "$DUMP"
docker compose exec -T db psql -U rag -d "$scratch" -c 'SELECT count(*) FROM documents' -c 'SELECT count(*) FROM embeddings'
```

For an upgrade, retain the old release, dependency directories and a private copy of its configuration. Stop writes and back up. Copy the original .env securely to the candidate directory. Run prepare, serve and verify, skipping administrator bootstrap. Test a known question, source link and denied request. On a code regression stop the candidate and start the previous release on the same compatible database. Recheck readiness and those controls. A nonpersistent signing key requires a fresh login.

For an incompatible database change, keep the failed volume intact. Restore the pre-upgrade dump into an isolated fresh pgvector instance with an empty `rag` database and the matching application version. Validate counts, permissions and retrieval before directing traffic to it. Account for writes since the snapshot before any cutover. Never restore directly over the only live copy.

## Teardown

Stop the supervisor, close the port-forwarding session and run `docker compose down` from the release directory. Named database volumes remain. Keep required backups and dispose of temporary copies under the retention policy. For AWS, [terminate the designated demo instance](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/terminating-instances.html) after verifying the instance ID and backup. Review retained EBS volumes, snapshots, addresses, private artifacts, logs and any demo-only endpoints. Remove only resources created for this exercise. Recheck billing after usage data arrives.
