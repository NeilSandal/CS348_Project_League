"""Print each distinct SQL statement from a Flask/SQLAlchemy echo log, in full,
with how many times it ran.  Usage:  python3 show_queries.py flask_sql.log"""
import collections
import re
import sys

record = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d+ INFO sqlalchemy\.engine\.Engine (.*)")
is_sql = re.compile(r"(SELECT|WITH|UPDATE|DELETE|INSERT)\b")
counts, current = collections.Counter(), None

for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = record.match(line)
    if m:
        if current:
            counts[" ".join(current)] += 1
        msg = m.group(1).strip()
        current = [msg] if is_sql.match(msg) else None
    elif current is not None and line.strip() and ' HTTP/1.1"' not in line and not line.startswith(" * "):
        current.append(line.strip())
if current:
    counts[" ".join(current)] += 1

for sql, n in counts.most_common():
    print(f"{n:>3}x  {sql}\n")
