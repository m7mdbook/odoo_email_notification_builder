#!/usr/bin/env bash
# Fresh disposable database only. Never connect to an existing PostgreSQL host.
set -euo pipefail
cd "$(dirname "$0")/.."
image="${1:-notification-builder-odoo20-test}"
id="email-builder-20-$RANDOM-$$"
network="${id}-net"
db="${id}-db"
cleanup() {
    docker rm -f "$db" >/dev/null 2>&1 || true
    docker network rm "$network" >/dev/null 2>&1 || true
}
trap cleanup EXIT
docker network create "$network" >/dev/null
docker run -d --name "$db" --network "$network" --network-alias db \
    --tmpfs /var/lib/postgresql/data \
    -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres postgres:16 >/dev/null
for _ in $(seq 1 60); do
    if docker exec "$db" pg_isready -U odoo -d postgres >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
docker exec "$db" pg_isready -U odoo -d postgres
# HTTP is intentionally enabled for HOOT browser tests; no port is published.
docker run --rm --network "$network" --shm-size=1g \
    -e HOST=db -e USER=odoo -e PASSWORD=odoo \
    -v "$PWD:/mnt/extra-addons:ro" \
    "$image" odoo -d builder20_acceptance -i email_notification_builder \
    --without-demo=all --test-enable --test-tags /email_notification_builder \
    --stop-after-init 2>&1 | tee odoo20-test.log
# Do not treat a skipped/missing runtime suite as a pass.
grep -E '0 failed, 0 error\(s\) of [1-9][0-9]* tests' odoo20-test.log
# Cross-module web suite should run when the addon registers HOOT assets.
# Keep the log review gate if browser execution is not evidenced.
grep -E 'test_unit_desktop|\[HOOT\]' odoo20-test.log
if grep -Ei 'skipped.*(chrome|browser)|chrome.*(not found|not installed)|Cannot connect to chrome' odoo20-test.log; then
    echo "Browser execution is incomplete; investigate skipped tests." >&2
    exit 1
fi
