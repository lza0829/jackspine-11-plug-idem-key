# -*- coding: utf-8 -*-
"""撕证再放：撕掉幂等证后同键再放，切开验（交付测试文件二，与恒一测分文件）。

现场链路（夹具 ``撕证再放料.json`` 驱动）：
    首插(带键) → 同键重放(树根仍一) → 撕掉键册幂等证 → 同键再放
切开验要点：
    撕证只删 ``宿主口幂等键册`` 行，枚举树首根与带键流水保留；
    再放凭键痕半截拉起，键册补记同一根号——全程不得产生第二树根。

运行：
    cd backend && python -m pytest tests/test_撕证再放.py -q
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parents[1]
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.modules import 插脊枚举 as 脊  # noqa: E402
from app.modules import 插拔幂等键 as 幂等  # noqa: E402

撕证料路径 = Path(__file__).resolve().parents[2] / "fixtures" / "撕证再放料.json"


def 读撕证料() -> dict:
    return json.loads(撕证料路径.read_text(encoding="utf-8"))


def 开连接(库路径: Path) -> sqlite3.Connection:
    c = sqlite3.connect(str(库路径), timeout=10.0)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=10000")
    return c


def 树根(c, 口号: str) -> list[str]:
    return [
        r["结点号"]
        for r in c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
            "ORDER BY 入树时 ASC, rowid ASC",
            (口号,),
        ).fetchall()
    ]


@pytest.fixture()
def 世界(tmp_path: Path):
    库 = tmp_path / "idem-撕证.db"
    c = 开连接(库)
    脊.初始化(c)
    幂等.初始化(c)
    脊.演示清台(c)
    c.close()
    return 库


def _带键插(c, 料首: dict):
    return 幂等.插写(
        c,
        料首["口号"],
        料首["幂等键"],
        厂商=料首["厂商"],
        产品=料首["产品"],
        类码=料首["类码"],
        配置=料首["配置"],
    )


def test_撕证再放切开验(世界):
    料 = 读撕证料()
    首 = 料["首插"]
    口号, 键 = 首["口号"], 首["幂等键"]

    c = 开连接(世界)
    try:
        # ① 首插带键
        r1 = _带键插(c, 首)
        assert r1["首插"] is True and r1["命中"] is False
        首根 = r1["结点号"]
        assert 树根(c, 口号) == [首根]

        # ② 同键重放两次：树根仍一，次次命中首树
        for i in range(料["重放次数"]):
            r = _带键插(c, 首)
            assert r["命中"] is True
            assert r["结点号"] == 首根
            assert r["树根数"] == 1
        assert len(树根(c, 口号)) == 1
        assert c.execute(
            "SELECT COUNT(*) FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
            (口号, 键),
        ).fetchone()[0] == 1

        # ③ 撕证：删掉键册那一行（幂等证），树与流水不动
        撕 = 幂等.撕证(c, 口号, 键)
        assert 撕["撕"] is True
        assert 撕["原树根号"] == 首根
        assert 撕["册余行"] == 0
        assert 撕["撕后树根数"] == 1

        # —— 切开瞬间逐项验 ——
        assert c.execute(
            "SELECT COUNT(*) FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
            (口号, 键),
        ).fetchone()[0] == 料["撕证"]["撕后册行"] == 0
        assert 树根(c, 口号) == [首根], "撕证不得删树"
        assert 幂等.命中(c, 口号, 键) is None, "证撕后命中必须为空"
        # 带键的首插成流水仍在（再放拉起的键痕）
        键痕 = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 口号=? AND 幂等键=? "
            "AND 向='插' AND 结果='成'",
            (口号, 键),
        ).fetchone()[0]
        assert 键痕 == 1

        # ④ 再放同键：半截拉起，补记同一根号，禁第二树
        r再 = _带键插(c, 首)
        assert r再["结点号"] == 首根, "再放必须回到首插那棵树"
        assert r再.get("拉起") is True or r再.get("命中") == "半截拉起"
        assert r再["树根数"] == 1
        assert 树根(c, 口号) == [首根], "撕证再放全程不得冒出第二树根"

        册行 = c.execute(
            "SELECT * FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
            (口号, 键),
        ).fetchall()
        assert len(册行) == 料["断言"]["键册终态行数"] == 1
        assert 册行[0]["树根号"] == 首根

        # ⑤ 核证四要素与核对点
        核 = 幂等.核证(c, 口号=口号, 幂等键=键)
        assert 核["全过"] is True
        行 = 核["行"][0]
        assert 行["幂等键"] == 键
        assert 行["树根数"] == 料["断言"]["撕证后再放树根数"] == 1
        assert 行["口态"] == "有树"
        assert 行["核对"] == "过"
        assert "册指首树" in 行["核对点"]
        assert "单物化键册" in 行["核对点"]

        # ⑥ 流水按键过滤样张：各阶段事件都带同键
        流 = 幂等.流水查询(c, 键)
        结果集 = [f["结果"] for f in 流]
        assert "成" in 结果集
        assert sum(1 for x in 结果集 if "命中" in x) == 料["重放次数"]
        assert "撕证" in 结果集
        assert "半截拉起" in 结果集
        assert all(f["幂等键"] == 键 for f in 流)
    finally:
        c.close()


def test_撕证再放_http切开(tmp_path, monkeypatch):
    """HTTP 全链路：清台 → 首插/重放 → 直连库撕证 → HTTP 再放 → 核证恒一。"""
    import app.db as dbmod

    库 = tmp_path / "http-撕证.db"
    monkeypatch.setattr(dbmod, "数据目录", tmp_path)
    monkeypatch.setattr(dbmod, "库路径", 库)

    from fastapi.testclient import TestClient
    from app.main import app

    料 = 读撕证料()
    首 = 料["首插"]
    body = {
        "口号": 首["口号"],
        "幂等键": 首["幂等键"],
        "厂商": 首["厂商"],
        "产品": 首["产品"],
        "类码": 首["类码"],
        "配置": 首["配置"],
    }

    with TestClient(app) as cli:
        # 清台得到干净三口（同时清空键册），再按夹具故事走
        assert cli.post("/api/演示清台").status_code == 200

        r1 = cli.post("/api/插", json=body)
        assert r1.status_code == 200, r1.text
        首根 = r1.json()["结点号"]
        r2 = cli.post("/api/插", json=body)
        assert r2.status_code == 200
        assert r2.json()["结点号"] == 首根

        # 直连同一 SQLite 文件撕掉键册证（切开）
        tc = sqlite3.connect(str(库), timeout=10)
        try:
            cur = tc.execute(
                "DELETE FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
                (首["口号"], 首["幂等键"]),
            )
            assert cur.rowcount == 1
            tc.commit()
            assert tc.execute(
                "SELECT COUNT(*) FROM 枚举树 WHERE 口号=? AND 父结点=''",
                (首["口号"],),
            ).fetchone()[0] == 1
        finally:
            tc.close()

        # HTTP 再放同键：拉起首树而非 400、而非第二树
        r3 = cli.post("/api/插", json=body)
        assert r3.status_code == 200, r3.text
        j3 = r3.json()
        assert j3["结点号"] == 首根
        assert j3["树根数"] == 1

        h = cli.get("/api/枚口核", params={"口号": 首["口号"]}).json()["行"][0]
        assert h["树根"] == 1 and h["口态"] == "有树" and h["核对"] == "过"

        kz = cli.get("/api/幂等核证", params={"幂等键": 首["幂等键"]}).json()
        assert kz["全过"] is True
        assert kz["行"][0]["核对"] == "过"
        assert kz["行"][0]["树根号"] == 首根

        f = cli.get("/api/插拔流水", params={"幂等键": 首["幂等键"]}).json()
        结果集 = [x["结果"] for x in f]
        # 直连撕证不写撕证流水；再放走半截拉起并带键留痕
        assert "成" in 结果集
        assert sum(1 for x in 结果集 if "命中" in x) == 1
        assert "半截拉起" in 结果集
        assert all(x["幂等键"] == 首["幂等键"] for x in f)
