import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.跨板串线禁 import 板前缀, 逐字符对拍

夹具目录 = Path(__file__).resolve().parents[2] / "fixtures"


def _夹(名: str) -> dict:
    return json.loads((夹具目录 / 名).read_text(encoding="utf-8"))


@pytest.fixture()
def client():
    with TestClient(app) as c:
        assert c.post("/演示/复位").status_code == 200
        yield c


def test_健康(client):
    r = client.get("/健康")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_占线冲突关释核证(client):
    r = client.post("/会话廊/开", json={"外设号": "外设闪存"})
    assert r.status_code == 200
    sid = r.json()["会话号"]
    assert r.json()["租约板号"] == "板甲"
    r2 = client.post("/会话廊/开", json={"外设号": "外设闪存"})
    assert r2.status_code == 409
    conflicts = client.get("/冲突账").json()
    assert len(conflicts) >= 1
    assert client.post("/会话廊/关", json={"会话号": sid}).status_code == 200
    v = client.get("/总线验").json()
    assert v["核对位"] is True




def test_绑板同票夹_本板正例绿(client):
    for 用例 in _夹("绑板同票夹.json")["用例"]:
        外设 = 用例["外设号"]
        外设们 = 外设 if isinstance(外设, list) else [外设]
        client.post("/演示/复位")
        结果 = [client.post("/会话廊/开", json={"外设号": x}) for x in 外设们]
        assert all(r.status_code == 200 for r in 结果), 用例["名"]
        for x, r in zip(外设们, 结果):
            assert r.json()["租约板号"] == r.json()["总线键"].split(":")[0]
        v = client.get("/总线验").json()
        if "核对位" in 用例["期望"]:
            assert v["核对位"] is 用例["期望"]["核对位"], 用例["名"]
        if "占用总线数" in 用例["期望"]:
            assert v["占用总线数"] == 用例["期望"]["占用总线数"]
        if "有效租约数" in 用例["期望"]:
            assert v["有效租约数"] == 用例["期望"]["有效租约数"]


def test_本板占用绿可点验(client):
    r = client.post("/会话廊/开", json={"外设号": "外设闪存"})
    assert r.status_code == 200
    bus = [b for b in client.get("/总线台").json() if b["总线键"] == "板甲:SPI0"][0]
    assert bus["占用态"] == "占用"
    assert bus["板号"] == "板甲"
    assert bus["租约板号"] == "板甲"
    assert bus["持有租约"] == r.json()["租约号"]
    租 = [t for t in client.get("/租约簿").json() if t["租约号"] == r.json()["租约号"]][0]
    assert 租["板号"] == "板甲"
    assert client.get("/总线验").json()["核对位"] is True


def test_板号面与租约板字段分列_逐字符对拍(client):
    client.post("/会话廊/开", json={"外设号": "外设闪存"})
    bus = [b for b in client.get("/总线台").json() if b["总线键"] == "板甲:SPI0"][0]
    
    assert 逐字符对拍(bus["板号"], 板前缀(bus["总线键"]))
    assert 逐字符对拍(bus["租约板号"], 板前缀(bus["总线键"]))
    
    assert bus["板号"] != bus["持有租约"]




def test_串线缺口夹_邻板贴入红(client):
    r = client.post("/演示/邻板贴入")
    assert r.status_code == 200
    body = r.json()
    assert body["核对位"] is False
    assert any("邻板" in p for p in body["问题"]), body["问题"]
    assert client.get("/总线验").json()["错码"] == "跨板串线"


def test_串线缺口夹_剪证再占整拒且不串邻板(client):
    r = client.post("/演示/剪证再占")
    assert r.status_code == 200
    body = r.json()
    assert body["拒绝"] == "跨板串线"
    assert body["无幽灵占用"] is True
    assert body["剪证后核对位"] is False
    
    assert any("板卡册" in p for p in body["剪证后问题"]), body["剪证后问题"]
    assert any("租约" in p and "板号" in p for p in body["剪证后问题"])


def test_串线缺口夹_禁借邻板租约(client):
    r = client.post("/演示/借邻板租约")
    assert r.status_code == 200
    assert r.json()["拒绝"] == "跨板串线"
    v = client.get("/总线验").json()
    assert v["核对位"] is True, v["问题"]


def test_串线缺口夹_板前缀手改整拒(client):
    r = client.post("/板卡册/改前缀", json={"板号": "板甲", "新前缀": "板乙"})
    assert r.status_code == 409
    assert "跨板串线" in r.text
    
    r2 = client.post("/板卡册/改前缀", json={"板号": "板甲", "新前缀": "板甲"})
    assert r2.status_code == 409


def test_串线缺口夹_半截串写无幽灵(client):
    r = client.post("/演示/半截串写")
    assert r.status_code == 200
    assert r.json()["无幽灵占用"] is True
    bus = [b for b in client.get("/总线台").json() if b["总线键"] == "板甲:SPI0"][0]
    assert bus["占用态"] == "空闲"
    assert bus["租约板号"] == ""


def test_串线缺口夹_已提交幽灵拉起熄灯(client):
    r = client.post("/演示/拉起幽灵")
    assert r.status_code == 200
    body = r.json()
    assert body["无幽灵占用"] is True
    assert body["起后"]["占用态"] == "空闲"
    assert "板甲:SPI0" in body["拉起清除"]


def test_串线缺口夹_串写差异键只记邻板号(client):
    client.post("/演示/邻板贴入")
    
    r = client.post("/会话廊/开", json={"外设号": "外设闪存"})
    assert r.status_code == 409
    assert "跨板串线" in r.text
    冲突 = client.get("/冲突账").json()
    串线行 = [x for x in 冲突 if x["错码"] == "跨板串线"]
    assert 串线行 and 串线行[0]["差异键"] == "板乙"


def test_串线核证错码与核对位同屏(client):
    client.post("/演示/邻板贴入")
    v = client.get("/总线验").json()
    assert v["核对位"] is False
    assert v["错码"] == "跨板串线"
    assert v["问题"]


def test_板卡册甲乙前缀一致(client):
    client.post("/演示/复位")
    rows = client.get("/板卡册").json()
    assert {r["板号"] for r in rows} == {"板甲", "板乙"}
    for r in rows:
        assert r["前缀"] == r["板号"]
    assert client.get("/总线验").json()["核对位"] is True


def test_邻板册必须红(client):
    """板卡册甲行被改前缀后必须整面判红。"""
    client.post("/演示/复位")
    from app.db import 连接

    c = 连接()
    try:
        c.execute("UPDATE 板卡册 SET 前缀='板乙' WHERE 板号='板甲'")
        c.commit()
    finally:
        c.close()
    v = client.get("/总线验").json()
    assert v["核对位"] is False
    assert any("板卡册" in p for p in v["问题"]), v["问题"]


def test_核证按总线键交回板号与租约板号(client):
    client.post("/会话廊/开", json={"外设号": "外设闪存"})
    v = client.get("/总线验").json()
    row = [b for b in v["总线"] if b["总线键"] == "板甲:SPI0"][0]
    assert row["核对位"] is True
    assert row["板号"] == "板甲"
    assert row["租约板号"] == "板甲"
    assert row["租约簿板号"] == "板甲"
    
    idle = [b for b in v["总线"] if b["总线键"] == "板乙:SPI0"][0]
    assert idle["板号"] == "板乙"
    assert idle["租约板号"] == ""
    assert idle["核对位"] is True


def test_串写同窗失败闭_不落占用(client):
    """故意邻板租约贴入后同窗再开：失败闭，占用态与租约板号原样不被改写。"""
    client.post("/演示/邻板贴入")
    before = [b for b in client.get("/总线台").json() if b["总线键"] == "板甲:SPI0"][0]
    r = client.post("/会话廊/开", json={"外设号": "外设闪存"})
    assert r.status_code == 409
    after = [b for b in client.get("/总线台").json() if b["总线键"] == "板甲:SPI0"][0]
    assert after["占用态"] == before["占用态"]
    assert after["租约板号"] == "板乙"  
    assert after["持有租约"] == before["持有租约"]
    assert client.get("/总线验").json()["核对位"] is False
