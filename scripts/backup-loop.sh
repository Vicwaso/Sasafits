#!/bin/sh
set -eu
umask 077
mkdir -p /backups
chmod 700 /backups
while true; do
    stamp=$(date -u +%Y%m%dT%H%M%SZ)
    partial="/backups/.sasa-$stamp.partial"
    if pg_dump --format=custom --file="$partial" && pg_restore --list "$partial" >/dev/null; then
        mv "$partial" "/backups/sasa-$stamp.dump"
        find /backups -maxdepth 1 -type f -name 'sasa-*.dump' -mtime +13 -delete
        echo "Database backup completed at $stamp"
        sleep 86400
    else
        echo 'Database backup failed; retrying in 15 minutes' >&2
        rm -f "$partial"
        sleep 900
    fi
done
