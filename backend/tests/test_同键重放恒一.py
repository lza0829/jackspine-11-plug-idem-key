# -*- coding: utf-8 -*-
"""同键重放恒一：插拔幂等键交付测试（文件一）。

覆盖：
- 夹具 ``夹具同键重放恒一料.json`` 驱动的首插→同键重放→树根恒一；
- 邻口幂等键不串本口、跨口同键各认各树；
- 同键双线程真对撞只许一树、连点同键不冒充异键；
- 半截首插已落、重放未记账时拉起禁第二树（``test_半截幂等禁二树`` 可单独绿）；
- 错码败路（未知口/冻结/异键占口）插写幂等，不生根；
- seed 首插带幂等键一行；插写与 GET 核证分路径的 HTTP 联调。

运行：
    cd backend && python -m pytest tests/test_同键重放恒一.py -q
    python -m pytest tests/test_同键重放恒一.py::test_半截幂等禁二树 -v
"""
from __future__ import annotations

import json
import sqlite3
import sys
import threading
from pathlib import Path

import pytest

# 无论从哪个目录启动 pytest，都能 import 到 backend/app
_BACKEND = Path(__file__).resolve().parents[1]
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.modules import 插脊枚举 as 脊  # noqa: E402
from app.modules import 插拔幂等键 as 幂等  # noqa: E402

夹具目录 = Path(__file__).resolve().parents[2] / "fixtures"
恒一料路径 = 夹具目录 / "夹具同键重放恒一料.json"


def 读恒一料() -> dict:
    return json.loads(恒一料路径.read_text(encoding="utf-8"))


def 开连接(库路径: Path) -> sqlite3.Connection:
    c = sqlite3.connect(str(库路径), timeout=10.0)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=10000")
    return c


def 根行数(c, 口号: str) -> int:
    return c.execute(
        "SELECT COUNT(*) FROM 枚举树 WHERE 口号=? AND 父结点=''", (口号,)
    ).fetchone()[0]


def 根号列表(c, 口号: str) -> list[str]:
    return [
        r["结点号"]
        for r in c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
            "ORDER BY 入树时 ASC, rowid ASC",
            (口号,),
        ).fetchall()
    ]


def 册行数(c, 口号: str, 键: str) -> int:
    return c.execute(
        "SELECT COUNT(*) FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
        (口号, 键),
    ).fetchone()[0]


@pytest.fixture()
def 世界(tmp_path: Path):
    """每个用例一个全新 SQLite 世界：底座表 + 键册 + 三个宿主口。"""
    库 = tmp_path / "idem-同键.db"
    c = 开连接(库)
    脊.初始化(c)
    幂等.初始化(c)
    脊.演示清台(c)  # 建口甲/乙/丙并清空所有物化表
    c.close()
    return 库


def _双线程同键对撞(库: Path, 口号: str, 键: str, 线程数: int = 2):
    结果: list[tuple[str, object]] = []
    锁 = threading.Lock()
    闸 = threading.Barrier(线程数)

    def 工() -> None:
        cc = 开连接(库)
        try:
            闸.wait(timeout=15)
            r = 幂等.插写(cc, 口号, 键, 厂商="对撞Vid", 产品="对撞棒", 类码="08")
            with 锁:
                结果.append(("ok", r))
        except Exception as e:  # 对撞中任何异常都要带回主线程断言
            with 锁:
                结果.append(("err", f"{type(e).__name__}: {e}"))
        finally:
            cc.close()

    线程 = [threading.Thread(target=工, name=f"同键对撞-{i}") for i in range(线程数)]
    for t in 线程:
        t.start()
    for t in 线程:
        t.join(timeout=30)
        assert not t.is_alive(), "对撞线程超时未结束"
    return 结果


# ---------------------------------------------------------------------------
# 1. 夹具驱动：首插 → 同键重放 → 树根恒一
# ---------------------------------------------------------------------------

def test_同键重放恒一_料(世界):
    料 = 读恒一料()
    主 = 料["主链"]
    口号, 键 = 主["口号"], 主["幂等键"]

    c = 开连接(世界)
    try:
        r1 = 幂等.插写(
            c, 口号, 键,
            厂商=主["厂商"], 产品=主["产品"], 类码=主["类码"], 配置=主["配置"],
        )
        assert r1["首插"] is True and r1["命中"] is False
        首根 = r1["结点号"]

        前根数 = 根行数(c, 口号)
        assert 前根数 == 1

        # 同键重放 N 次：次次命中首插树，根号不变
        for i in range(料["重放次数"]):
            r = 幂等.插写(
                c, 口号, 键,
                厂商=主["厂商"], 产品=主["产品"], 类码=主["类码"], 配置=主["配置"],
            )
            assert r["命中"] is True, f"第{i + 1}次重放必须命中键册"
            assert r["结点号"] == 首根, "重放不得换树"
            assert r["树根数"] == 1
            assert r["口态"] == "有树"
            assert r["重放次数"] == i + 1

        # 物化硬断言：树根仍一、键册仍一行且指向首插根号
        assert 根行数(c, 口号) == 料["断言"]["主链树根数"] == 1
        assert 根号列表(c, 口号) == [首根]
        assert 册行数(c, 口号, 键) == 料["断言"]["主链键册行数"] == 1
        册 = c.execute(
            "SELECT * FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?", (口号, 键)
        ).fetchone()
        assert 册["树根号"] == 首根
        assert 册["重放次数"] == 料["重放次数"]

        # 流水带键且可按键过滤：1 条成 + N 条幂等命中
        流水 = 幂等.流水查询(c, 键)
        assert len(流水) == 1 + 料["重放次数"]
        assert all(f["幂等键"] == 键 for f in 流水)
        结果集 = [f["结果"] for f in 流水]
        assert 结果集.count("成") == 1
        assert 结果集.count("幂等命中") == 料["重放次数"]

        # GET 核证四要素 + 核对点全过
        核 = 幂等.核证(c, 口号=口号, 幂等键=键)
        assert 核["全过"] is True
        行 = 核["行"][0]
        assert 行["幂等键"] == 键
        assert 行["树根数"] == 1
        assert 行["口态"] == "有树"
        assert 行["核对"] == "过"
        assert "核对点" in 行 and len(行["核对点"]) >= 4
        assert "单物化键册" in 行["核对点"]
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 2. 邻口幂等键不得串进本口
# ---------------------------------------------------------------------------

def test_邻口幂等键不串本口(世界):
    料 = 读恒一料()
    主 = 料["主链"]
    邻 = 料["邻口"]
    c = 开连接(世界)
    try:
        r甲 = 幂等.插写(c, 主["口号"], 主["幂等键"], 产品=主["产品"])
        r乙 = 幂等.插写(
            c, 邻["口号"], 邻["幂等键"],
            厂商=邻["厂商"], 产品=邻["产品"], 类码=邻["类码"],
        )
        assert r甲["结点号"] != r乙["结点号"]

        # 键域按口隔离：在口甲查邻口键必须为空
        assert 幂等.命中(c, 主["口号"], 邻["幂等键"]) is None
        # 口甲核证只见口甲自己的键
        核甲 = 幂等.核证(c, 口号=主["口号"])
        assert 核甲["全过"] is True
        assert [r["口号"] for r in 核甲["行"]] == [主["口号"]]
        assert [r["幂等键"] for r in 核甲["行"]] == [主["幂等键"]]
        # 按邻口键核证只回口乙那一行，树根数 1
        核邻 = 幂等.核证(c, 幂等键=邻["幂等键"])
        assert len(核邻["行"]) == 1
        assert 核邻["行"][0]["口号"] == 邻["口号"]
        assert 核邻["行"][0]["树根号"] == r乙["结点号"]
        assert 核邻["行"][0]["树根数"] == 1

        # 宿主口页：口甲键列是主链键，口乙键列是邻口键，互不串
        页 = {r["口号"]: r for r in 幂等.宿主口页行(c)}
        assert 页["口甲"]["幂等键"] == 主["幂等键"]
        assert 页["口乙"]["幂等键"] == 邻["幂等键"]
        assert 页["口丙"]["幂等键"] == ""
    finally:
        c.close()


def test_跨口同键各认各树(世界):
    """同一键字符串落在不同口：键域 (口号,幂等键)，各长一树、回放各认各根。"""
    料 = 读恒一料()
    跨 = 料["跨口同键"]
    键, 口一, 口二 = 跨["键"], 跨["口一"], 跨["口二"]
    c = 开连接(世界)
    try:
        r1 = 幂等.插写(c, 口一, 键, 产品="跨口棒一")
        r2 = 幂等.插写(c, 口二, 键, 产品="跨口棒二")
        assert r1["首插"] and r2["首插"]
        assert r1["结点号"] != r2["结点号"]
        # 同键回放各回各口首树
        h1 = 幂等.插写(c, 口一, 键)
        h2 = 幂等.插写(c, 口二, 键)
        assert h1["命中"] and h1["结点号"] == r1["结点号"]
        assert h2["命中"] and h2["结点号"] == r2["结点号"]
        assert 根行数(c, 口一) == 1 and 根行数(c, 口二) == 1
        assert 册行数(c, 口一, 键) == 1 and 册行数(c, 口二, 键) == 1
        核 = 幂等.核证(c, 幂等键=键)
        assert 核["全过"] is True and len(核["行"]) == 2
        assert {r["口号"]: r["树根号"] for r in 核["行"]} == {
            口一: r1["结点号"],
            口二: r2["结点号"],
        }
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 3. 真双线程对撞 / 连点同键
# ---------------------------------------------------------------------------

def test_同键双线程对撞只许一树(世界):
    料 = 读恒一料()
    撞 = 料["连点对撞"]
    口号, 键 = 撞["口号"], 撞["幂等键"]
    结果 = _双线程同键对撞(世界, 口号, 键, 线程数=撞["双线程"])
    assert len(结果) == 2
    assert all(kind == "ok" for kind, _ in 结果), 结果
    回报 = [r for _, r in 结果]
    首插 = [r for r in 回报 if r.get("首插")]
    命中 = [r for r in 回报 if r.get("命中")]
    assert len(首插) == 1, f"双线程必须恰好一个首插，实际 {回报}"
    assert len(命中) == 1, f"另一个必须命中首插，实际 {回报}"
    同根 = {r["结点号"] for r in 回报}
    assert len(同根) == 1, "对撞双方必须落到同一棵首插树"

    c = 开连接(世界)
    try:
        assert 根行数(c, 口号) == 1
        assert 册行数(c, 口号, 键) == 1
        核 = 幂等.核证(c, 口号=口号, 幂等键=键)
        assert 核["全过"] is True and 核["行"][0]["核对"] == "过"
    finally:
        c.close()


def test_连点同键禁冒充双线程异键(世界):
    """8 个线程同一键同时连点：不得因并发被当成多个异键各长一树。"""
    键 = "K-连点八线程-20261202"
    结果 = _双线程同键对撞(世界, "口甲", 键, 线程数=8)
    assert all(kind == "ok" for kind, _ in 结果), 结果
    回报 = [r for _, r in 结果]
    assert sum(1 for r in 回报 if r.get("首插")) == 1
    assert sum(1 for r in 回报 if r.get("命中")) == 7
    assert len({r["结点号"] for r in 回报}) == 1
    c = 开连接(世界)
    try:
        assert 根行数(c, "口甲") == 1
        assert 册行数(c, "口甲", 键) == 1
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 4. 半截首插：树已落、重放未记账 → 拉起禁第二树
#    （本函数按交付要求命名，可单独 pytest 本函数绿）
# ---------------------------------------------------------------------------

def test_半截幂等禁二树(世界):
    料 = 读恒一料()
    主 = 料["主链"]
    口号, 键 = 主["口号"], 主["幂等键"]

    # 构造“半截首插已落”：带键插成流水 + 枚举树根 + 描述符 + 口态已翻，
    # 唯独键册那一笔未记账（模拟首插事务在键册物化前断裂/旁路漏记）。
    c = 开连接(世界)
    ts = 脊.现在()
    半流水号 = 脊.新号("流水")
    半根号 = 脊.新号("结")
    c.execute(
        "INSERT INTO 插拔流水(流水号,口号,向,结果,记时,幂等键) "
        "VALUES(?,?,?,?,?,?)",
        (半流水号, 口号, "插", "成", ts, 键),
    )
    c.execute(
        "INSERT INTO 枚举树(结点号,口号,父结点,层深,类码摘要,名,入树时) "
        "VALUES(?,?,?,?,?,?,?)",
        (半根号, 口号, "", 0, 主["类码"], 主["产品"], ts),
    )
    c.execute(
        "INSERT INTO 描述符本(结点号,厂商,产品,配置摘要,世代,写时) "
        "VALUES(?,?,?,?,?,?)",
        (半根号, 主["厂商"], 主["产品"], 主["配置"], 1, ts),
    )
    c.execute(
        "UPDATE 宿主口册 SET 态='有树', 更新时=? WHERE 口号=?",
        (ts, 口号),
    )
    c.commit()
    # 断口确认：键册确实没有这一键
    assert 册行数(c, 口号, 键) == 0
    assert 根行数(c, 口号) == 1
    c.close()

    # 重放同键：必须拉起半截首树、补记账，禁止长出第二树根
    c = 开连接(世界)
    try:
        out = 幂等.插写(
            c, 口号, 键,
            厂商=主["厂商"], 产品=主["产品"], 类码=主["类码"], 配置=主["配置"],
        )
        assert out["结点号"] == 半根号, "半截拉起必须认下已落地的首树"
        assert out.get("拉起") is True or out.get("命中") == "半截拉起"
        assert out["树根数"] == 1

        assert 根行数(c, 口号) == 1
        assert 根号列表(c, 口号) == [半根号]
        assert 册行数(c, 口号, 键) == 1
        册 = c.execute(
            "SELECT * FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?", (口号, 键)
        ).fetchone()
        assert 册["树根号"] == 半根号
        assert 册["首流水号"] == 半流水号

        核 = 幂等.核证(c, 口号=口号, 幂等键=键)
        assert 核["全过"] is True
        assert 核["行"][0]["核对"] == "过"

        # 公开拉起入口对已记账世界是幂等无操作的（不重复长树）
        再拉 = 幂等.拉起半截首插(c, 口号, 键)
        assert 再拉 is None
        assert 根行数(c, 口号) == 1
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 5. 错码插写幂等：败路重复不生根、错码稳定
# ---------------------------------------------------------------------------

def test_错码插写败路不生树(世界):
    c = 开连接(世界)
    try:
        # 未知口号：业务错码，不写任何物化
        with pytest.raises(脊.脊异常, match="宿主口不存在"):
            幂等.插写(c, "口九", "K-错码-未知口")
        assert c.execute(
            "SELECT COUNT(*) FROM 宿主口册 WHERE 口号='口九'"
        ).fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM 枚举树").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM 宿主口幂等键册").fetchone()[0] == 0

        # 冻结口：拒
        c.execute("UPDATE 宿主口册 SET 冻结='是' WHERE 口号='口丙'")
        c.commit()
        with pytest.raises(脊.脊异常, match="宿主口已冻结"):
            幂等.插写(c, "口丙", "K-错码-冻结")
        assert c.execute(
            "SELECT COUNT(*) FROM 宿主口幂等键册 WHERE 口号='口丙'"
        ).fetchone()[0] == 0

        # 口甲先用 K1 首插；K2（异键）再插 → 口规则拒，拒流水带 K2
        r1 = 幂等.插写(c, "口甲", "K-占口-甲", 产品="占口棒")
        assert r1["首插"]
        for _ in range(2):
            with pytest.raises(脊.脊异常, match="同口已有树"):
                幂等.插写(c, "口甲", "K-异键-乙", 产品="第二键棒")
        # 始终只有首插那一棵树、K1 一册；K2 只留拒流水
        assert 根行数(c, "口甲") == 1
        assert 根号列表(c, "口甲") == [r1["结点号"]]
        assert 册行数(c, "口甲", "K-占口-甲") == 1
        assert 册行数(c, "口甲", "K-异键-乙") == 0
        拒 = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 幂等键='K-异键-乙' AND 结果='拒'"
        ).fetchone()[0]
        assert 拒 == 2
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 6. seed 首插带幂等键一行
# ---------------------------------------------------------------------------

def test_seed首插带幂等键一行(tmp_path, monkeypatch):
    import app.db as dbmod

    库 = tmp_path / "seed.db"
    monkeypatch.setattr(dbmod, "数据目录", tmp_path)
    monkeypatch.setattr(dbmod, "库路径", 库)
    from app import seed

    seed.初始化库()
    c = dbmod.连接()
    try:
        行 = c.execute(
            "SELECT * FROM 宿主口幂等键册 WHERE 幂等键=?", (幂等.种子键,)
        ).fetchall()
        assert len(行) == 1
        册 = dict(行[0])
        assert 册["口号"] == "口甲"
        根 = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 结点号=? AND 父结点=''",
            (册["树根号"],),
        ).fetchone()
        assert 根 is not None
        流水 = c.execute(
            "SELECT * FROM 插拔流水 WHERE 幂等键=? AND 结果='成'",
            (幂等.种子键,),
        ).fetchall()
        assert len(流水) == 1
        # 种子首插自身可重入：再初始化不产生第二行
        seed.初始化库()
        assert c.execute(
            "SELECT COUNT(*) FROM 宿主口幂等键册 WHERE 幂等键=?",
            (幂等.种子键,),
        ).fetchone()[0] == 1
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 7. HTTP 分路径联调：POST /api/插（写） vs GET /api/幂等核证（证）
# ---------------------------------------------------------------------------

def test_接口分路径_插写与GET核证(tmp_path, monkeypatch):
    import app.db as dbmod

    库 = tmp_path / "http-恒一.db"
    monkeypatch.setattr(dbmod, "数据目录", tmp_path)
    monkeypatch.setattr(dbmod, "库路径", 库)

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as cli:
        # startup 已 seed：宿主口页必须带出幂等键列与种子键
        r口 = cli.get("/api/宿主口")
        assert r口.status_code == 200
        口行 = r口.json()
        assert 口行 and "幂等键" in 口行[0]
        口甲 = next(x for x in 口行 if x["口号"] == "口甲")
        assert 口甲["幂等键"] == 幂等.种子键
        assert 口甲["树根数"] == 1

        键 = "K-http-恒一-0001"
        body = {"口号": "口乙", "幂等键": 键, "厂商": "HttpVid", "产品": "Http棒"}
        r1 = cli.post("/api/插", json=body)
        assert r1.status_code == 200, r1.text
        j1 = r1.json()
        assert j1["首插"] is True and j1["命中"] is False
        首根 = j1["结点号"]

        r2 = cli.post("/api/插", json=body)
        assert r2.status_code == 200, r2.text
        j2 = r2.json()
        assert j2["命中"] is True
        assert j2["结点号"] == 首根
        assert j2["树根数"] == 1 and j2["口态"] == "有树"

        # 枚口核：树根数 + 幂等键
        h = cli.get("/api/枚口核", params={"口号": "口乙"})
        assert h.status_code == 200
        核口 = h.json()["行"][0]
        assert 核口["树根"] == 1
        assert 核口["口态"] == "有树"
        assert 核口["幂等键"] == 键
        assert h.json()["全过"] is True

        # GET 核证独立路径（含别名）
        kz = cli.get("/api/幂等核证", params={"幂等键": 键})
        assert kz.status_code == 200
        kzj = kz.json()
        assert kzj["全过"] is True
        kr = kzj["行"][0]
        assert (kr["幂等键"], kr["树根数"], kr["口态"], kr["核对"]) == (
            键, 1, "有树", "过",
        )
        assert isinstance(kr["核对点"], list) and kr["核对点"]
        assert cli.get("/api/插拔幂等核证", params={"口号": "口乙"}).status_code == 200

        # 流水按键过滤样张
        f = cli.get("/api/插拔流水", params={"幂等键": 键})
        assert f.status_code == 200
        流 = f.json()
        assert len(流) >= 2
        assert all(x["幂等键"] == 键 for x in 流)
        assert any(x["结果"] == "成" for x in 流)
        assert any("命中" in x["结果"] for x in 流)
        全流 = cli.get("/api/插拔流水").json()
        assert all("幂等键" in x for x in 全流)

        # 错码经 HTTP 仍是 400，且不生树
        bad = cli.post("/api/插", json={"口号": "口九", "幂等键": 键})
        assert bad.status_code == 400
        核后 = cli.get("/api/枚口核", params={"口号": "口乙"}).json()["行"][0]
        assert 核后["树根"] == 1
