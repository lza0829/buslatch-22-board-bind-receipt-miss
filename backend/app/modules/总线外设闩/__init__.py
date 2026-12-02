"""板级总线占用租约与驱动会话主链，附跨板串线禁的板号证据校验。

架构选择（全局只贯彻一条）：同票绑板臂。
- 占线与板号证据同笔写入：租约簿.板号、总线台.租约板号、总线键前缀逐字符对拍；
- 剪证后再占整拒：板号证据被剪空时，占用写口整笔拒绝，不回退到缺口串线臂；
- 占用不得挂邻板租约：邻板摘要进入本板占用行即判红，跨板写入失败闭。
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.modules.跨板串线禁 import (
    板前缀,
    板号证据,
    板卡册前缀红,
    拉起清幽灵 as _拉起清幽灵,
    验借用租约,
    占用行红,
    逐字符对拍,
    错码_跨板串线,
    串线异常,
    改板前缀 as _改板前缀,
)
from app.modules.邻板租约禁串 import 邻板摘要判红, 释放前取证, 串写差异键


class 闩异常(Exception):
    pass


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"


def _补列(c, 表: str, 列: str, 定义: str) -> None:
    cols = [r[1] for r in c.execute(f"PRAGMA table_info({表})").fetchall()]
    if 列 not in cols:
        c.execute(f"ALTER TABLE {表} ADD COLUMN {列} {定义}")


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 板卡册 (
  板号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  前缀 TEXT NOT NULL DEFAULT '',
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 总线台 (
  总线键 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线名 TEXT NOT NULL,
  协议 TEXT NOT NULL,
  占用态 TEXT NOT NULL DEFAULT '空闲',
  持有租约 TEXT NOT NULL DEFAULT '',
  租约板号 TEXT NOT NULL DEFAULT '',
  冻结 TEXT NOT NULL DEFAULT '否',
  更新时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 外设册 (
  外设号 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  名 TEXT NOT NULL,
  地址摘要 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 租约簿 (
  租约号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  持有会话 TEXT NOT NULL,
  板号 TEXT NOT NULL DEFAULT '',
  世代 INTEGER NOT NULL DEFAULT 1,
  态 TEXT NOT NULL DEFAULT '有效',
  开时 TEXT NOT NULL,
  释时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 会话廊 (
  会话号 TEXT PRIMARY KEY,
  外设号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  租约号 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '关',
  幂等键 TEXT NOT NULL DEFAULT '',
  开时 TEXT NOT NULL DEFAULT '',
  关时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 冲突账 (
  冲突号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  败方会话 TEXT NOT NULL,
  胜出租约 TEXT NOT NULL DEFAULT '',
  错码 TEXT NOT NULL,
  差异键 TEXT NOT NULL DEFAULT '',
  记时 TEXT NOT NULL
);
"""
    )
    
    _补列(c, "板卡册", "前缀", "TEXT NOT NULL DEFAULT ''")
    _补列(c, "总线台", "租约板号", "TEXT NOT NULL DEFAULT ''")
    _补列(c, "租约簿", "板号", "TEXT NOT NULL DEFAULT ''")
    _补列(c, "冲突账", "差异键", "TEXT NOT NULL DEFAULT ''")


def 演示复位(c) -> dict:
    初始化(c)
    for t in ("冲突账", "会话廊", "租约簿", "外设册", "总线台", "板卡册"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    c.execute("INSERT INTO 板卡册(板号,名,前缀,入册时) VALUES(?,?,?,?)", ("板甲", "主控板甲", "板甲", ts))
    c.execute("INSERT INTO 板卡册(板号,名,前缀,入册时) VALUES(?,?,?,?)", ("板乙", "扩展板乙", "板乙", ts))
    buses = [
        ("板甲:SPI0", "板甲", "SPI0", "SPI", "板甲"),
        ("板甲:I2C1", "板甲", "I2C1", "I2C", "板甲"),
        ("板甲:UART0", "板甲", "UART0", "UART", "板甲"),
        ("板乙:SPI0", "板乙", "SPI0", "SPI", "板乙"),
    ]
    for 键, 板, 名, 协议, 前缀 in buses:
        if not 逐字符对拍(前缀, 板前缀(键)):
            raise 闩异常(错码_跨板串线)
        c.execute(
            "INSERT INTO 总线台(总线键,板号,总线名,协议,占用态,持有租约,租约板号,冻结,更新时) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (键, 板, 名, 协议, "空闲", "", "", "否", ts),
        )
    peri = [
        ("外设闪存", "板甲", "板甲:SPI0", "片外闪存", "0x00"),
        ("外设传感", "板甲", "板甲:I2C1", "温湿度", "0x40"),
        ("外设串口屏", "板甲", "板甲:UART0", "串口屏", "tty"),
        ("外设乙闪", "板乙", "板乙:SPI0", "乙板闪存", "0x00"),
    ]
    for 号, 板, 键, 名, 址 in peri:
        c.execute(
            "INSERT INTO 外设册(外设号,板号,总线键,名,地址摘要,入册时) VALUES(?,?,?,?,?,?)",
            (号, 板, 键, 名, 址, ts),
        )
    c.commit()
    return 总览(c)


def 总览(c) -> dict:
    return {
        "板卡数": c.execute("SELECT COUNT(*) FROM 板卡册").fetchone()[0],
        "总线数": c.execute("SELECT COUNT(*) FROM 总线台").fetchone()[0],
        "外设数": c.execute("SELECT COUNT(*) FROM 外设册").fetchone()[0],
        "占用总线": c.execute("SELECT COUNT(*) FROM 总线台 WHERE 占用态='占用'").fetchone()[0],
        "开会话": c.execute("SELECT COUNT(*) FROM 会话廊 WHERE 态='开'").fetchone()[0],
        "有效租约": c.execute("SELECT COUNT(*) FROM 租约簿 WHERE 态='有效'").fetchone()[0],
        "冲突行": c.execute("SELECT COUNT(*) FROM 冲突账").fetchone()[0],
    }


def 记冲突(c, 总线键: str, 败方会话: str, 胜出租约: str, 错码: str, 差异键值: str = "") -> None:
    c.execute(
        "INSERT INTO 冲突账(冲突号,总线键,败方会话,胜出租约,错码,差异键,记时) "
        "VALUES(?,?,?,?,?,?,?)",
        (新号("冲突"), 总线键, 败方会话, 胜出租约, 错码, 差异键值, 现在()),
    )


def _失败闭(c, 总线键: str, 会话号: str, 租约号: str, 错码: str, 差异: str) -> None:
    记冲突(c, 总线键, 会话号, 租约号, 错码, 差异键值=差异)
    c.commit()
    raise 闩异常(错码)


def 开会话(c, 外设号: str, 幂等键: str = "", 借用租约号: str = "") -> dict:
    p = c.execute("SELECT * FROM 外设册 WHERE 外设号=?", (外设号,)).fetchone()
    if not p:
        raise 闩异常("外设不存在")
    if 幂等键:
        old = c.execute(
            "SELECT * FROM 会话廊 WHERE 幂等键=? AND 态='开'", (幂等键,)
        ).fetchone()
        if old:
            return dict(old)
    bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (p["总线键"],)).fetchone()
    if not bus:
        raise 闩异常("总线不存在")
    if bus["冻结"] == "是":
        raise 闩异常("总线已冻结")
    前缀 = 板前缀(p["总线键"])
    会话号 = 新号("会话")
    try:
        
        板 = 板号证据(c, p["总线键"], p["板号"])
        验借用租约(c, 借用租约号, 前缀)
    except 串线异常:
        
        _失败闭(c, p["总线键"], 会话号, 借用租约号, 错码_跨板串线,
                串写差异键(p["板号"], 前缀))
    if bus["占用态"] == "占用" and bus["持有租约"]:
        
        t = c.execute(
            "SELECT * FROM 租约簿 WHERE 租约号=?", (bus["持有租约"],)
        ).fetchone()
        串线 = 占用行红(bus, t) + 邻板摘要判红(bus, t)
        if 串线:
            _失败闭(c, p["总线键"], 会话号, bus["持有租约"], 错码_跨板串线,
                    串写差异键(bus["租约板号"] or (t["板号"] if t else ""), 前缀))
        c.execute(
            "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (会话号, 外设号, p["总线键"], "", "关", 幂等键 or "", "", 现在()),
        )
        _失败闭(c, p["总线键"], 会话号, bus["持有租约"], "总线已占用", "")
    ts = 现在()
    租约号 = 借用租约号 or 新号("租约")
    
    try:
        if 借用租约号:
            c.execute(
                "UPDATE 租约簿 SET 总线键=?, 持有会话=?, 板号=?, 态='有效', 开时=?, 释时='' "
                "WHERE 租约号=?",
                (p["总线键"], 会话号, 板, ts, 租约号),
            )
        else:
            c.execute(
                "INSERT INTO 租约簿(租约号,总线键,持有会话,板号,世代,态,开时,释时) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (租约号, p["总线键"], 会话号, 板, 1, "有效", ts, ""),
            )
        c.execute(
            "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (会话号, 外设号, p["总线键"], 租约号, "开", 幂等键 or "", ts, ""),
        )
        c.execute(
            "UPDATE 总线台 SET 占用态=?, 持有租约=?, 租约板号=?, 更新时=? WHERE 总线键=?",
            ("占用", 租约号, 板, ts, p["总线键"]),
        )
        c.commit()
    except Exception:
        c.rollback()
        raise
    return {
        "会话号": 会话号,
        "租约号": 租约号,
        "总线键": p["总线键"],
        "板号": 板,
        "租约板号": 板,
        "态": "开",
    }


def 关会话(c, 会话号: str) -> dict:
    s = c.execute("SELECT * FROM 会话廊 WHERE 会话号=?", (会话号,)).fetchone()
    if not s:
        raise 闩异常("会话不存在")
    if s["态"] != "开":
        raise 闩异常("会话未开")
    ts = 现在()
    租约号 = s["租约号"]
    前缀 = 板前缀(s["总线键"])
    if 租约号:
        t = c.execute("SELECT * FROM 租约簿 WHERE 租约号=?", (租约号,)).fetchone()
        try:
            
            释放前取证(c, s, t)
        except 串线异常:
            _失败闭(c, s["总线键"], 会话号, 租约号, 错码_跨板串线,
                    串写差异键(t["板号"] if t else "", 前缀))
    c.execute("UPDATE 会话廊 SET 态=?, 关时=? WHERE 会话号=?", ("关", ts, 会话号))
    if 租约号:
        c.execute("UPDATE 租约簿 SET 态=?, 释时=? WHERE 租约号=?", ("已释", ts, 租约号))
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (s["总线键"],)).fetchone()
        if bus and bus["持有租约"] == 租约号:
            c.execute(
                "UPDATE 总线台 SET 占用态=?, 持有租约=?, 租约板号=?, 更新时=? WHERE 总线键=?",
                ("空闲", "", "", ts, s["总线键"]),
            )
    c.commit()
    return {"会话号": 会话号, "态": "关", "释租约": 租约号}


def 改板前缀(c, 板号: str, 新前缀: str) -> dict:
    """板前缀手改整拒：前缀由板号派生，任何手改整笔拒绝。"""
    try:
        _改板前缀(c, 板号, 新前缀)
    except 串线异常 as e:
        raise 闩异常(str(e)) from e


def 拉起清幽灵(c) -> dict:
    return {"清除": _拉起清幽灵(c)}


def 演示占线(c) -> dict:
    演示复位(c)
    return 开会话(c, "外设闪存")


def 演示邻板贴入(c) -> dict:
    """故意把乙板租约摘要贴到甲板占用行：正确实现必须判红。"""
    演示复位(c)
    甲 = 开会话(c, "外设闪存")
    c.execute("UPDATE 总线台 SET 租约板号=? WHERE 总线键=?", ("板乙", 甲["总线键"]))
    c.commit()
    v = 核证(c)
    return {"已贴入": "板乙", "目标": 甲["总线键"], "核对位": v["核对位"], "问题": v["问题"]}


def 演示剪证(c) -> dict:
    """剪掉本板板号证据后再占：按已拍绑板架构整拒，板号面切开。"""
    演示复位(c)
    甲 = 开会话(c, "外设闪存")
    前租约 = c.execute("SELECT COUNT(*) FROM 租约簿").fetchone()[0]
    前会话 = c.execute("SELECT COUNT(*) FROM 会话廊").fetchone()[0]
    
    c.execute("UPDATE 板卡册 SET 前缀='' WHERE 板号='板甲'")
    c.execute("UPDATE 租约簿 SET 板号='' WHERE 租约号=?", (甲["租约号"],))
    c.commit()
    剪后核 = 核证(c)
    拒绝 = ""
    try:
        开会话(c, "外设闪存")
    except 闩异常 as e:
        拒绝 = str(e)
    后租约 = c.execute("SELECT COUNT(*) FROM 租约簿").fetchone()[0]
    后会话 = c.execute("SELECT COUNT(*) FROM 会话廊").fetchone()[0]
    占用 = c.execute(
        "SELECT 占用态, 持有租约, 租约板号 FROM 总线台 WHERE 总线键=?", (甲["总线键"],)
    ).fetchone()
    无幽灵 = 后租约 == 前租约 and 后会话 == 前会话
    return {
        "拒绝": 拒绝,
        "无幽灵占用": 无幽灵,
        "剪证后核对位": 剪后核["核对位"],
        "剪证后问题": 剪后核["问题"],
        "占用态": 占用["占用态"],
        "错码": 错码_跨板串线,
    }


def 演示借邻板租约(c) -> dict:
    """禁借邻板租约号：乙板外设借用甲板租约号必须整拒。"""
    演示复位(c)
    甲 = 开会话(c, "外设闪存")
    拒绝 = ""
    try:
        开会话(c, "外设乙闪", 借用租约号=甲["租约号"])
    except 闩异常 as e:
        拒绝 = str(e)
    return {"拒绝": 拒绝, "错码": 错码_跨板串线}


def 演示半截串写(c) -> dict:
    """半截串证已落占用未提交：回滚后拉起，禁幽灵占用。"""
    演示复位(c)
    
    c.execute(
        "UPDATE 总线台 SET 占用态='占用', 持有租约='租约-邻板', 租约板号='板乙' WHERE 总线键=?",
        ("板甲:SPI0",),
    )
    c.rollback()
    拉起 = 拉起清幽灵(c)
    row = c.execute(
        "SELECT 占用态, 持有租约, 租约板号 FROM 总线台 WHERE 总线键=?",
        ("板甲:SPI0",),
    ).fetchone()
    无幽灵 = (
        row["占用态"] == "空闲"
        and row["持有租约"] == ""
        and row["租约板号"] == ""
    )
    return {"拉起清除": 拉起["清除"], "无幽灵占用": 无幽灵, "占用态": row["占用态"]}


def 演示拉起幽灵(c) -> dict:
    """制造已提交的幽灵占用行，再拉起验证清灯。"""
    演示复位(c)
    c.execute(
        "UPDATE 总线台 SET 占用态='占用', 持有租约='租约-邻板', 租约板号='板乙' WHERE 总线键=?",
        ("板甲:SPI0",),
    )
    c.commit()
    前 = dict(c.execute(
        "SELECT 占用态, 租约板号 FROM 总线台 WHERE 总线键=?", ("板甲:SPI0",)
    ).fetchone())
    拉起 = 拉起清幽灵(c)
    后 = dict(c.execute(
        "SELECT 占用态, 租约板号 FROM 总线台 WHERE 总线键=?", ("板甲:SPI0",)
    ).fetchone())
    return {"起前": 前, "拉起清除": 拉起["清除"], "起后": 后,
            "无幽灵占用": 后["占用态"] == "空闲" and 后["租约板号"] == ""}


def 核证(c) -> dict:
    占用 = [
        dict(r)
        for r in c.execute("SELECT * FROM 总线台 WHERE 占用态='占用'").fetchall()
    ]
    开 = [dict(r) for r in c.execute("SELECT * FROM 会话廊 WHERE 态='开'").fetchall()]
    租 = [dict(r) for r in c.execute("SELECT * FROM 租约簿 WHERE 态='有效'").fetchall()]
    问题 = []
    租映射 = {r["租约号"]: r for r in 租}
    开会话映射 = {r["会话号"]: r for r in 开}
    for b in 占用:
        前缀 = 板前缀(b["总线键"])
        t = 租映射.get(b["持有租约"])
        问题.extend(占用行红(b, t))
        问题.extend(邻板摘要判红(b, t))
        if not b["持有租约"] or t is None:
            问题.append(f"总线{b['总线键']}占用但无有效租约")
            continue
        if t["总线键"] != b["总线键"]:
            问题.append(f"租约{t['租约号']}总线键漂移")
        if t["持有会话"] not in 开会话映射:
            问题.append(f"租约{t['租约号']}持有会话未开")
        else:
            s = 开会话映射[t["持有会话"]]
            if s["租约号"] != t["租约号"]:
                问题.append(f"会话{s['会话号']}租约号不一致")
            if s["总线键"] != b["总线键"]:
                问题.append(f"会话{s['会话号']}总线键不一致")
    for s in 开:
        if not s["租约号"] or s["租约号"] not in 租映射:
            问题.append(f"开会话{s['会话号']}无有效租约")
    for t in 租:
        前缀 = 板前缀(t["总线键"])
        if not t["板号"] or not 逐字符对拍(t["板号"], 前缀):
            问题.append(f"有效租约{t['租约号']}板号证据与键前缀不一致")
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (t["总线键"],)).fetchone()
        if not bus or bus["占用态"] != "占用" or bus["持有租约"] != t["租约号"]:
            问题.append(f"有效租约{t['租约号']}未反映在总线占用")
    问题.extend(板卡册前缀红(c))
    
    去重 = list(dict.fromkeys(问题))
    
    逐键 = []
    for b in c.execute("SELECT * FROM 总线台 ORDER BY 总线键").fetchall():
        b = dict(b)
        前缀 = 板前缀(b["总线键"])
        t = 租映射.get(b["持有租约"])
        单行问题 = 占用行红(b, t) + 邻板摘要判红(b, t) if b["占用态"] == "占用" else []
        逐键.append(
            {
                "总线键": b["总线键"],
                "板号": b["板号"],
                "租约板号": b["租约板号"],
                "租约簿板号": (t["板号"] if t else ""),
                "占用态": b["占用态"],
                "核对位": len(单行问题) == 0,
                "问题": 单行问题,
            }
        )
    return {
        "核对位": len(去重) == 0,
        "错码": 错码_跨板串线 if 去重 else "",
        "问题": 去重,
        "总线": 逐键,
        "占用总线数": len(占用),
        "开会话数": len(开),
        "有效租约数": len(租),
    }
