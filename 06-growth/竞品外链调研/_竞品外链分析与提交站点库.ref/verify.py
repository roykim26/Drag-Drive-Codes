# -*- coding: utf-8 -*-
"""交付前读回校验：数据完整性、公式缓存值、格式对象、合规标识。"""
import zipfile
from pathlib import Path

from openpyxl import load_workbook

XLSX = Path(__file__).resolve().parent.parent / "竞品外链分析与提交站点库.xlsx"

wb = load_workbook(XLSX, data_only=False)
wv = load_workbook(XLSX, data_only=True)

print("FILE:", XLSX.name, XLSX.stat().st_size, "bytes")
print("SHEETS:", wb.sheetnames)
assert wb.sheetnames == ["概览", "竞品清单20", "竞品外链明细", "外链站点库", "引用网络", "说明与执行"]

# 1) 行数与表头
expect = {"竞品清单20": (21, 11), "竞品外链明细": (171, 10),
          "外链站点库": (87, 15), "引用网络": (26, 6)}
for name, (rows, cols) in expect.items():
    ws = wb[name]
    assert ws.max_row == rows, f"{name} rows {ws.max_row} != {rows}"
    assert ws.max_column == cols, f"{name} cols {ws.max_column} != {cols}"
    print(f"  {name}: {ws.max_row - 1} data rows x {ws.max_column} cols OK")

# 2) 概览 KPI 缓存值（data_only）
ov = wv["概览"]
print("\nKPI cached values:")
for r in range(6, 13):
    label = ov.cell(row=r, column=1).value
    val = ov.cell(row=r, column=2).value
    print(f"  {label} = {val!r}")
    assert val is not None, f"KPI row {r} has no cached value"
assert ov["B6"].value == 20
assert ov["B8"].value == 170
assert ov["B9"].value == 86
assert ov["B12"].value == 25

# 3) 性质分布合计 == 站点库行数
dist = sum(ov.cell(row=r, column=5).value or 0 for r in range(6, 15))
print(f"\nCategory distribution sum = {dist} (expect 86)")
assert dist == 86, "category distribution does not cover all domains"

# 4) 无错误值 / 空表头
err_tokens = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A")
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and any(t in c.value for t in err_tokens):
                raise AssertionError(f"error token in {ws.title}!{c.coordinate}: {c.value}")
print("No Excel error tokens found.")

# 5) 关键行抽查
c1 = wb["竞品清单20"]
assert c1["B2"].value == "PCGamesN" and c1["B21"].value == "Recmg"
sl = wb["外链站点库"]
rows = {sl.cell(row=r, column=2).value: r for r in range(2, sl.max_row + 1)}
for dom in ("rocodes.gg", "timesaver.gg", "robloxden.com", "pcgamesn.com",
            "roblonews.com", "reddit.com", "esportport.com"):
    assert dom in rows, f"missing domain {dom}"
    r = rows[dom]
    print(f"  {dom:<22} cat={sl.cell(row=r, column=4).value:<12} "
          f"prio={sl.cell(row=r, column=14).value:<4} "
          f"evidence={sl.cell(row=r, column=8).value}")
assert sl.cell(row=rows["rocodes.gg"], column=14).value == "P0"
assert sl.cell(row=rows["esportport.com"], column=14).value == "不做"

# 6) 格式对象
for name in ("竞品清单20", "竞品外链明细", "外链站点库", "引用网络"):
    ws = wb[name]
    assert ws.freeze_panes, f"{name} missing freeze"
    assert ws.auto_filter.ref, f"{name} missing autofilter"
    print(f"  {name}: freeze={ws.freeze_panes} filter={ws.auto_filter.ref}")
cf_rules = [rule for rng in wb["外链站点库"].conditional_formatting for rule in rng.rules]
print(f"  conditional_formatting rules = {len(cf_rules)}; "
      f"data_validations = {len(wb['外链站点库'].data_validations.dataValidation)}")
assert len(cf_rules) >= 4, "missing conditional formatting rules"
assert len(wb["外链站点库"].data_validations.dataValidation) >= 1

# 7) 公式文本仍在（未被重算吞掉）
formula_count = sum(1 for row in wv["概览"].iter_rows()
                    for c in row if isinstance(c.value, str) and c.value.startswith("="))
raw_count = sum(1 for row in wb["概览"].iter_rows()
                for c in row if isinstance(c.value, str) and c.value.startswith("="))
print(f"\nOverview formulas: {raw_count} (recalc reported 16)")
assert raw_count == 16

# 8) AIGC 标识
with zipfile.ZipFile(XLSX) as z:
    assert "docProps/custom.xml" in z.namelist()
    custom = z.read("docProps/custom.xml")
    assert b'name="AIGC"' in custom and b"ContentProducer" in custom
    print("AIGC label present in docProps/custom.xml OK")

print("\nALL CHECKS PASSED")
