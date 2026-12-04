import csv
import json
from collections.abc import Iterable, Iterator

from app.core.responses import ResponseMeta


class CsvBuffer:
    def write(self, value: str) -> str:
        return value


def csv_cell(value: object) -> object:
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t")):
        return "'" + value
    if isinstance(value, bool):
        return json.dumps(value)
    return value


def report_csv(
    meta: ResponseMeta,
    filters: dict[str, str | None],
    columns: Iterable[str],
    rows: Iterable[Iterable[object]],
) -> Iterator[str]:
    yield f"# generated_at: {meta.generated_at.isoformat()}\r\n"
    yield f"# filters: {json.dumps(filters)}\r\n"
    yield f"# data_sources: {json.dumps(meta.data_sources)}\r\n"
    if meta.is_synthetic:
        yield "# synthetic: true\r\n"
        yield "# Demonstration data; not an official forecast.\r\n"
    else:
        yield "# Research prototype output; not an official forecast.\r\n"

    writer = csv.writer(CsvBuffer())
    yield writer.writerow(columns)
    for row in rows:
        yield writer.writerow(csv_cell(value) for value in row)
