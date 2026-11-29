import csv
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from io import StringIO

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from tigaman_climate import classify_spi3

from app.core.errors import APIError
from app.db.models import ClimateRecord, Province

REQUIRED_COLUMNS = (
    "province_code",
    "observation_month",
    "rainfall_mm",
    "spi3",
    "data_source",
)
MONTH_PATTERN = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")
NUMBER_PATTERN = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
)


class RowError(BaseModel):
    row: int
    column: str
    message: str


class DatasetRow(BaseModel):
    province_code: str
    observation_month: str
    rainfall_mm: Decimal | None
    spi3: Decimal | None
    data_source: str
    drought_class: int | None


def read_csv(content: bytes) -> list[tuple[int, dict[str, str] | None]]:
    try:
        reader = csv.reader(
            StringIO(content.decode("utf-8-sig"), newline=""), strict=True
        )
        header = next(reader, [])
        missing = set(REQUIRED_COLUMNS).difference(header)
        if missing:
            raise APIError(
                422,
                "VALIDATION_ERROR",
                f"Missing columns: {', '.join(sorted(missing))}",
            )
        if len(set(header)) != len(header):
            raise APIError(
                422, "VALIDATION_ERROR", "CSV contains duplicate column names"
            )

        rows = []
        while True:
            line = reader.line_num + 1
            cells = next(reader, None)
            if cells is None:
                return rows
            if cells:
                fields = dict(zip(header, cells)) if len(cells) == len(header) else None
                rows.append((line, fields))
    except UnicodeDecodeError:
        raise APIError(422, "VALIDATION_ERROR", "CSV must be UTF-8") from None
    except csv.Error:
        raise APIError(422, "VALIDATION_ERROR", "Malformed CSV") from None


def valid_text(value: str) -> bool:
    return (
        bool(value.strip())
        and "\x00" not in value
        and not value.lstrip(" ").startswith(("=", "+", "@", "\t"))
        and not value.lstrip().startswith(("=", "+", "@"))
    )


def number(value: str, lower: int, upper: Decimal, scale: str) -> Decimal | None:
    value = value.strip()
    if not value:
        return None
    if not NUMBER_PATTERN.fullmatch(value):
        raise ValueError
    try:
        parsed = Decimal(value)
        if not lower <= parsed <= upper:
            raise ValueError
        return parsed.quantize(Decimal(scale), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError from None


def validate_rows(
    session: Session, rows: list[tuple[int, dict[str, str] | None]]
) -> tuple[list[DatasetRow], list[RowError]]:
    provinces = set(session.scalars(select(Province.code)))
    existing = set(
        session.execute(
            select(Province.code, ClimateRecord.observation_month)
            .join(ClimateRecord)
            .where(ClimateRecord.is_synthetic.is_(False))
        ).all()
    )
    seen = set()
    accepted = []
    errors = []

    for line, fields in rows:
        if fields is None:
            errors.append(
                RowError(row=line, column="row", message="Wrong number of cells")
            )
            continue
        row_errors = {}

        province, month, rainfall, spi3, source = (
            fields[key] for key in REQUIRED_COLUMNS
        )
        province_valid = valid_text(province) and province.strip() in provinces
        if not province_valid:
            row_errors["province_code"] = "Expected a known province code"
        month_is_safe = valid_text(month)
        month = month.strip()
        try:
            if not month_is_safe or not MONTH_PATTERN.fullmatch(month):
                raise ValueError
            observation_date = date.fromisoformat(f"{month}-01")
        except ValueError:
            row_errors["observation_month"] = "Expected a valid month in YYYY-MM format"
        else:
            if province_valid:
                key = (province.strip(), observation_date)
                if key in seen:
                    row_errors["observation_month"] = (
                        "Duplicate province and month in CSV"
                    )
                elif key in existing:
                    row_errors["observation_month"] = (
                        "Non-synthetic observation already exists"
                    )
                seen.add(key)

        try:
            rainfall_value = number(rainfall, 0, Decimal("99999.99"), "0.01")
        except ValueError:
            row_errors["rainfall_mm"] = (
                "Expected rainfall from 0 to 99999.99 mm or an empty cell"
            )
        try:
            spi3_value = number(spi3, -5, Decimal(5), "0.001")
        except ValueError:
            row_errors["spi3"] = "Expected SPI-3 from -5 to 5 or an empty cell"
        if not valid_text(source):
            row_errors["data_source"] = "Expected a non-empty, formula-safe data source"

        if row_errors:
            errors.extend(
                RowError(row=line, column=column, message=message)
                for column, message in row_errors.items()
            )
        else:
            accepted.append(
                DatasetRow(
                    province_code=province.strip(),
                    observation_month=month,
                    rainfall_mm=rainfall_value,
                    spi3=spi3_value,
                    drought_class=classify_spi3(spi3_value),
                    data_source=source.strip(),
                )
            )

    return accepted, errors
