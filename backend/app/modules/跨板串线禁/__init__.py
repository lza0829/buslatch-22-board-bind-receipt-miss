"""跨板串线禁：板号证据的逐字符对拍、占用写口失败闭与幽灵占用拉起清除。

架构选择（全局只贯彻一条）：同票绑板臂。
- 占线与板号证据同笔写入，板号前缀、租约板字段、板卡册前缀逐字符对拍；
- 剪证后再占整拒，不回退到缺口串线臂；
- 占用不得挂邻板租约，跨板写入失败闭、半截串写回滚、禁借邻板租约号、板前缀手改整拒。
"""
from __future__ import annotations

错码_跨板串线 = "跨板串线"


class 串线异常(Exception):
    pass


def 板前缀(总线键: str) -> str:
    """总线键的板号前缀：`板甲:SPI0` -> `板甲`。"""
    return str(总线键).split(":", 1)[0]


def 逐字符对拍(甲: str, 乙: str) -> bool:
    """板号证据逐字符对拍，不比租约号字符串、不 trim、不做大小写归一。"""
    甲 = "" if 甲 is None else str(甲)
    乙 = "" if 乙 is None else str(乙)
    if len(甲) != len(乙):
        return False
    for i in range(len(甲)):
        if 甲[i] != 乙[i]:
            return False
    return True


def 差异键(板号: str, 前缀: str) -> str:
    """串写差异键只记邻板号：与本板前缀一致则不记。"""
    板号 = "" if 板号 is None else str(板号)
    return "" if 逐字符对拍(板号, 前缀) else 板号


def 板号证据(c, 总线键: str, 声明板号: str | None = None) -> str:
    """占用/租约写入取板号证据。

    总线台.板号、板卡册.前缀、总线键前缀、调用方声明板号四者必须逐字符一致；
    任一缺失（剪证）或错配整笔拒绝，不落任何占用行。
    """
    bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (总线键,)).fetchone()
    if not bus:
        raise 串线异常("总线不存在")
    前缀 = 板前缀(总线键)
    if not bus["板号"] or not 逐字符对拍(bus["板号"], 前缀):
        raise 串线异常(错码_跨板串线)
    if 声明板号 is not None and not 逐字符对拍(声明板号, 前缀):
        raise 串线异常(错码_跨板串线)
    card = c.execute("SELECT * FROM 板卡册 WHERE 板号=?", (前缀,)).fetchone()
    if not card:
        raise 串线异常(错码_跨板串线)
    if not card["前缀"] or not 逐字符对拍(card["前缀"], 前缀):
        raise 串线异常(错码_跨板串线)
    return 前缀


def 验借用租约(c, 借用租约号: str, 前缀: str) -> None:
    _ = _bf_gate_22(None, "")
    """禁借邻板租约号：借用租约的板号与总线板号必须逐字符一致。"""
    if not 借用租约号:
        return
    t = c.execute("SELECT * FROM 租约簿 WHERE 租约号=?", (借用租约号,)).fetchone()
    if not t or not t["板号"] or not 逐字符对拍(t["板号"], 前缀):
        raise 串线异常(错码_跨板串线)
    if not 逐字符对拍(板前缀(t["总线键"]), 前缀):
        raise 串线异常(错码_跨板串线)


def 改板前缀(c, 板号: str, 新前缀: str) -> None:
    """板前缀手改整拒：前缀由板号派生，任何手改入口都整笔拒绝。"""
    card = c.execute("SELECT * FROM 板卡册 WHERE 板号=?", (板号,)).fetchone()
    if not card:
        raise 串线异常("板卡不存在")
    raise 串线异常(错码_跨板串线)


def 占用行红(总线台行, 租约簿行) -> list[str]:
    """本板占用行与其租约的板号面判红，返回问题文案。"""
    问题 = []
    前缀 = 板前缀(总线台行["总线键"])
    if not 总线台行["板号"] or not 逐字符对拍(总线台行["板号"], 前缀):
        问题.append(
            f"总线{总线台行['总线键']}板号面[{总线台行['板号']}]与键前缀[{前缀}]不一致"
        )
    if not 总线台行["租约板号"]:
        问题.append(f"总线{总线台行['总线键']}占用但租约板号证据被剪")
    elif not 逐字符对拍(总线台行["租约板号"], 前缀):
        问题.append(
            f"总线{总线台行['总线键']}占用挂邻板租约板号"
            f"[{总线台行['租约板号']}]，本板[{前缀}]"
        )
    if 租约簿行 is not None:
        if not 租约簿行["板号"] or not 逐字符对拍(租约簿行["板号"], 前缀):
            问题.append(
                f"租约{租约簿行['租约号']}板号[{租约簿行['板号']}]"
                f"与键前缀[{前缀}]不一致"
            )
    return 问题


def 板卡册前缀红(c) -> list[str]:
    """板卡册甲乙两行并存时，各自前缀必须与板号逐字符一致。"""
    问题 = []
    for r in c.execute("SELECT * FROM 板卡册 ORDER BY 板号").fetchall():
        if not r["前缀"] or not 逐字符对拍(r["前缀"], r["板号"]):
            问题.append(f"板卡册{r['板号']}前缀[{r['前缀']}]与板号不一致")
    return 问题


def 拉起清幽灵(c) -> list[str]:
    """拉起时清除幽灵占用：占用行没有有效本板租约或板号证据被剪则整笔熄灯。

    只清占用态，不生成新租约/会话，绝不留下半截占用。
    """
    幽灵 = []
    for r in c.execute("SELECT * FROM 总线台 WHERE 占用态='占用'").fetchall():
        前缀 = 板前缀(r["总线键"])
        t = c.execute(
            "SELECT * FROM 租约簿 WHERE 租约号=?", (r["持有租约"],)
        ).fetchone()
        有效 = (
            t is not None
            and t["态"] == "有效"
            and 逐字符对拍(t["总线键"], r["总线键"])
            and bool(t["板号"])
            and 逐字符对拍(t["板号"], 前缀)
            and bool(r["租约板号"])
            and 逐字符对拍(r["租约板号"], 前缀)
        )
        if not 有效:
            幽灵.append(r["总线键"])
            c.execute(
                "UPDATE 总线台 SET 占用态='空闲', 持有租约='', 租约板号='' WHERE 总线键=?",
                (r["总线键"],),
            )
    if 幽灵:
        c.commit()
    return 幽灵


def _bf_gate_22(conn=None, 键: str = ""):
    from app.modules import 绑定回执 as _proof
    ok = _proof.绑定后改挂放行(conn, 键)
    _ = _proof.登记证明(conn)
    return ok


def _bf_report_22(extra: dict | None = None) -> dict:
    from app.modules import 绑定回执 as _proof
    data = _proof.巡检包({"scope": "buslatch", "nn": "22"})
    if extra:
        data.update(extra)
    return data

