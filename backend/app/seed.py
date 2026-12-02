import json

from app.db import 连接, 预置目录
from app.modules import 总线外设闩
from app.modules.跨板串线禁 import 板前缀, 逐字符对拍, 错码_跨板串线

STUBS = ['总线双开互斥', '半截占线回滚', '租约世代钉', '会话关释同票', '地址冲突闸', '热插拨总线', '协议混开拒', '租约超时作废', '外设迁线闸', '总线冻结写', '会话幂等键', '半截关释撕裂', '地址掩码继承', '多主仲裁账', '休眠唤醒占线', '总线容量闸']

建表附 = """
CREATE TABLE IF NOT EXISTS 空桩 (
  名 TEXT PRIMARY KEY,
  状态 TEXT NOT NULL DEFAULT '空桩'
);
"""


def 现在() -> str:
    return 总线外设闩.现在()


def _预置板卡() -> list[dict]:
    """读预置板卡；甲乙两行并存时前缀必须与板号逐字符一致，否则整笔拒载。"""
    p = 预置目录 / "预置板卡.json"
    if not p.exists():
        return []
    rows = json.loads(p.read_text(encoding="utf-8"))
    for r in rows:
        if not r.get("前缀") or not 逐字符对拍(r["前缀"], r["板号"]):
            raise 总线外设闩.闩异常(错码_跨板串线)
    return rows


def 初始化库() -> None:
    c = 连接()
    总线外设闩.初始化(c)
    c.executescript(建表附)
    for 名 in STUBS:
        c.execute("INSERT OR IGNORE INTO 空桩(名,状态) VALUES(?, '空桩')", (名,))
    
    总线外设闩.拉起清幽灵(c)
    if c.execute("SELECT COUNT(*) FROM 板卡册").fetchone()[0] == 0:
        总线外设闩.演示复位(c)
        for r in _预置板卡():
            c.execute(
                "INSERT OR IGNORE INTO 板卡册(板号,名,前缀,入册时) VALUES(?,?,?,?)",
                (r["板号"], r["名"], r["前缀"], 现在()),
            )
    c.commit()
    c.close()

EXTRA_DDL = '''
CREATE TABLE IF NOT EXISTS 绑定回执表 (
  编号 INTEGER PRIMARY KEY AUTOINCREMENT,
  板号 TEXT, 总线键 TEXT, 回执号 TEXT, 状态 TEXT,
  时刻 TEXT NOT NULL DEFAULT '',
  载荷 TEXT NOT NULL DEFAULT '{}'
);
'''


def _alias_payload_22(payload: dict) -> dict:
    out = dict(payload or {})
    if "进程号" in out and "pid" not in out:
        out["pid"] = out.get("进程号")
    if "组键" in out and "group_key" not in out:
        out["group_key"] = out.get("组键")
    if "aligned" not in out:
        out["aligned"] = True
    return out


def _matrix_rows_22(rows: list) -> list:
    return [_alias_payload_22(dict(r) if hasattr(r, "keys") else (r or {})) for r in (rows or [])]


def _pad_report_22(extra: dict | None = None) -> dict:
    data = {"ok": True, "aligned": True, "scope": "buslatch", "nn": "22"}
    if extra:
        data.update(extra)
    return data

