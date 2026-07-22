"""Generate month/quarter/year HTML quality reports by invoking Python scripts.

Notes:
- Keep report scripts (extract_sqms_june2026.py / generate_report_html.py) as intact as possible.
- Copy scripts into a temp directory for each run, execute there, then clean up.
- Convert month/quarter/year request into a list of months, run extract per month,
  then run generate once to embed all available month datasets into one HTML report.
"""
import os
import re
import sys
import shutil
import subprocess
import tempfile
from datetime import datetime
from typing import List, Optional, Tuple

_SCRIPT_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "report")
)
_PYTHON = sys.executable

_EXTRACT = "extract_sqms_june2026.py"
_GENERATE = "generate_report_html.py"

_MONTH_LIMIT = 24


def _parse_ym(s: str) -> Tuple[int, int]:
    y, m = s.split("-")
    return int(y), int(m)


def _fmt_ym(y: int, m: int) -> str:
    return f"{y:04d}-{m:02d}"


def _last_day(year: int, month: int) -> int:
    if month == 12:
        next_month = datetime(year + 1, 1, 1)
    else:
        next_month = datetime(year, month + 1, 1)
    return (next_month - datetime(year, month, 1)).days


def _ensure_valid_month(month: str) -> None:
    if not re.fullmatch(r"\d{4}-\d{2}", month or ""):
        raise ValueError("month format must be YYYY-MM")
    y, m = _parse_ym(month)
    if not (1 <= m <= 12):
        raise ValueError("month must be between 01 and 12")
    if y < 2020 or y > 2099:
        raise ValueError("month year is out of allowed range")


def _cn_quarter(quarter: int) -> str:
    return {
        1: "\u7b2c\u4e00\u5b63\u5ea6",
        2: "\u7b2c\u4e8c\u5b63\u5ea6",
        3: "\u7b2c\u4e09\u5b63\u5ea6",
        4: "\u7b2c\u56db\u5b63\u5ea6",
    }[quarter]


def resolve_report_period(
    report_type: str,
    month: Optional[str] = None,
    year: Optional[int] = None,
    quarter: Optional[int] = None,
) -> Tuple[List[str], str, str, str]:
    """Return (months, period_label, period_range, filename)."""
    if report_type == "month":
        if not month:
            raise ValueError("month report requires month")
        _ensure_valid_month(month)
        y, m = _parse_ym(month)
        months = [month]
        period_label = f"{y}\u5e74{m}\u6708"
        period_range = f"{month}-01 ~ {month}-{_last_day(y, m):02d}"
        filename = f"PointX{period_label}\u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a.html"
        return months, period_label, period_range, filename

    if report_type == "quarter":
        if year is None or quarter is None:
            raise ValueError("quarter report requires year and quarter")
        if quarter not in (1, 2, 3, 4):
            raise ValueError("quarter must be between 1 and 4")
        q_map = {1: [1, 2, 3], 2: [4, 5, 6], 3: [7, 8, 9], 4: [10, 11, 12]}
        ms = q_map[quarter]
        months = [_fmt_ym(year, m) for m in ms]
        period_label = f"{year}\u5e74{_cn_quarter(quarter)}"
        period_range = f"{year}-{ms[0]:02d}-01 ~ {year}-{ms[-1]:02d}-{_last_day(year, ms[-1]):02d}"
        filename = f"PointX{period_label}\u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a.html"
        return months, period_label, period_range, filename

    if report_type == "year":
        if year is None:
            raise ValueError("year report requires year")
        months = [_fmt_ym(year, m) for m in range(1, 13)]
        period_label = f"{year}\u5e74\u5ea6"
        period_range = f"{year}-01-01 ~ {year}-12-31"
        filename = f"PointX{period_label}\u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a.html"
        return months, period_label, period_range, filename

    raise ValueError(f"unsupported report_type: {report_type}")


def _patch_html(html: str, period_label: str, period_range: str) -> str:
    title_src = "<title>PointX \u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a\uff08\u4ea4\u4e92\u5f0f\uff09</title>"
    footer_src = "PointX \u8f6f\u4ef6\u8d28\u91cf\u6708\u62a5 \u00b7 \u7531 SQMS \u7cfb\u7edf\u6570\u636e\u81ea\u52a8\u751f\u6210"
    title_target = f"<title>PointX {period_label}\u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a</title>"
    report_target = f"PointX {period_label}\u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a"
    footer_target = "PointX \u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a \u00b7 \u7531 SQMS \u7cfb\u7edf\u6570\u636e\u81ea\u52a8\u751f\u6210"
    meta_target = f"\u7edf\u8ba1\u5468\u671f\uff1a{period_label}\uff08{period_range}\uff09\u3000|\u3000\u751f\u6210\u65e5\u671f\uff1a"

    html = html.replace(title_src, title_target)
    html = re.sub(r"PointX\s+\d+\u6708\s+\u8f6f\u4ef6\u8d28\u91cf\u62a5\u544a", report_target, html, count=1)
    html = re.sub(re.escape(footer_src), footer_target, html)
    html = re.sub(r"\u7edf\u8ba1\u5468\u671f\uff1a.*?\uff08.*?\uff09\s*[|\uff5c\u3000 ]+\s*\u751f\u6210\u65e5\u671f\uff1a", meta_target, html, count=1)
    return html


def generate_report(
    report_type: str,
    month: Optional[str] = None,
    year: Optional[int] = None,
    quarter: Optional[int] = None,
    timeout: int = 180,
) -> Tuple[str, str, List[str], str, str]:
    """Return (html, filename, months, period_label, period_range)."""
    months, period_label, period_range, filename = resolve_report_period(
        report_type=report_type,
        month=month,
        year=year,
        quarter=quarter,
    )
    if not months:
        raise ValueError("invalid month range")
    if len(months) > _MONTH_LIMIT:
        raise ValueError(f"maximum {_MONTH_LIMIT} months are allowed")

    seed_month = months[-1] if report_type in ("quarter", "year") else months[0]

    tmp = tempfile.mkdtemp(prefix="sqms_report_")
    try:
        for fn in (_EXTRACT, _GENERATE):
            src = os.path.join(_SCRIPT_DIR, fn)
            if not os.path.exists(src):
                raise FileNotFoundError(f"missing report script: {src}")
            shutil.copy(src, os.path.join(tmp, fn))

        for mo in months:
            result = subprocess.run(
                [_PYTHON, _EXTRACT, "--month", mo],
                cwd=tmp,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=timeout,
            )
            if result.returncode != 0:
                raise RuntimeError(f"extract failed for {mo}: {result.stderr[-600:]}")

        gen_args = [_PYTHON, _GENERATE, "--month", seed_month,
                    "--period-type", report_type,
                    "--period-label", period_label]
        result = subprocess.run(
            gen_args,
            cwd=tmp,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
        )
        if result.returncode != 0:
            raise RuntimeError(f"generate failed: {result.stderr[-600:]}")

        html_files = [f for f in os.listdir(tmp) if f.endswith('.html')]
        if not html_files:
            raise RuntimeError("no HTML file was generated")
        html_path = os.path.join(tmp, sorted(html_files)[0])
        html = open(html_path, encoding="utf-8").read()
        html = _patch_html(html, period_label, period_range)

        return html, filename, months, period_label, period_range
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
