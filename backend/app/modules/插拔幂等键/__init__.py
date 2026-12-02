"""插拔幂等键：同键命中首插树的唯一键册物化。

物化只留一种：宿主口幂等键册（``宿主口幂等键册``）指向首插树根号。
不在枚举树根上另设幂等封印，也不允许键册与树根封印各长一棵树。

对外三件套：
- ``插写``：插写路径唯一入口。带键时同 (口号, 幂等键) 重放只命中首插树，
  双线程对撞由 ``BEGIN IMMEDIATE`` 串行化 + 键册主键兜底，只许一树；
  半截首插（树与带键流水已落、键账未记）由 ``_拉起`` 认领先树补账，禁第二树。
- ``命中``：只读查键册命中行（不产生任何写入）。
- ``核证``：GET 核证路径，逐键回 幂等键 / 树根数 / 口态 / 核对点。

无键请求完全委托底座 ``插脊枚举.插``，仍走口规则收口；本题只咬同键。
"""
from __future__ import annotations

import sqlite3

from app.modules import 插脊枚举 as 脊

#: seed 首插自带的幂等键（seed 首插带幂等键一行）
种子键 = "seed-首插幂等键-口甲-0001"

#: 键册表名（唯一物化）
键册表 = "宿主口幂等键册"


class 幂等异常(脊.脊异常):
    """插拔幂等核证破口。"""


def 初始化(c) -> None:
    """建键册、给插拔流水补幂等键列、建过滤索引。幂等可重入。"""
    c.executescript(
        f"""
CREATE TABLE IF NOT EXISTS {键册表} (
  口号 TEXT NOT NULL,
  幂等键 TEXT NOT NULL,
  树根号 TEXT NOT NULL,
  首流水号 TEXT NOT NULL,
  首插时 TEXT NOT NULL,
  重放次数 INTEGER NOT NULL DEFAULT 0,
  最近重放时 TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (口号, 幂等键)
);
CREATE INDEX IF NOT EXISTS idx_键册_树根号 ON {键册表}(树根号);
"""
    )
    列 = {r["name"] for r in c.execute("PRAGMA table_info(插拔流水)").fetchall()}
    if "幂等键" not in 列:
        try:
            c.execute(
                "ALTER TABLE 插拔流水 ADD COLUMN 幂等键 TEXT NOT NULL DEFAULT ''"
            )
        except sqlite3.OperationalError as e:  # 并发首初始化时列已被他连接加上
            if "duplicate column name" not in str(e):
                raise
    c.execute(
        "CREATE INDEX IF NOT EXISTS idx_流水_幂等键 ON 插拔流水(幂等键)"
    )
    c.commit()


def _记流水(c, 口号: str, 向: str, 结果: str, 幂等键: str = "") -> tuple[str, str]:
    流水号 = 脊.新号("流水")
    ts = 脊.现在()
    c.execute(
        "INSERT INTO 插拔流水(流水号,口号,向,结果,记时,幂等键) "
        "VALUES(?,?,?,?,?,?)",
        (流水号, 口号, 向, 结果, ts, 幂等键 or ""),
    )
    return 流水号, ts


def _根行(c, 口号: str, 结点号: str):
    return c.execute(
        "SELECT * FROM 枚举树 WHERE 结点号=? AND 口号=? AND 父结点=''",
        (结点号, 口号),
    ).fetchone()


def _树根数(c, 口号: str) -> int:
    return c.execute(
        "SELECT COUNT(*) FROM 枚举树 WHERE 口号=? AND 父结点=''", (口号,)
    ).fetchone()[0]


def _无封印(c) -> bool:
    """单物化核对：枚举树不得带幂等封印列，也不得存在树根封印表。"""
    树列 = {r["name"] for r in c.execute("PRAGMA table_info(枚举树)").fetchall()}
    if "幂等键" in 树列:
        return False
    封印表 = c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='树根封印'"
    ).fetchone()
    return 封印表 is None


def 命中(c, 口号: str, 幂等键: str):
    """只读命中：返回键册行 dict 或 None。不写库、不补树。"""
    初始化(c)
    r = c.execute(
        f"SELECT * FROM {键册表} WHERE 口号=? AND 幂等键=?",
        (口号, 幂等键),
    ).fetchone()
    return dict(r) if r is not None else None


def _找键成流水(c, 口号: str, 幂等键: str):
    """找该 (口,键) 最早一条插成流水——半截首插的键证痕迹。"""
    return c.execute(
        "SELECT 流水号, 记时 FROM 插拔流水 "
        "WHERE 口号=? AND 向='插' AND 结果='成' AND 幂等键=? "
        "ORDER BY 记时 ASC, 流水号 ASC LIMIT 1",
        (口号, 幂等键),
    ).fetchone()


def _找未认领根(c, 口号: str):
    """键册未指向的最早树根（半截首插已落地的那一棵）。"""
    return c.execute(
        """
        SELECT t.* FROM 枚举树 t
        WHERE t.口号=? AND t.父结点=''
          AND NOT EXISTS (
              SELECT 1 FROM 宿主口幂等键册 k WHERE k.树根号 = t.结点号
          )
        ORDER BY t.入树时 ASC, t.rowid ASC
        LIMIT 1
        """,
        (口号,),
    ).fetchone()


def _拉起(c, 口号: str, 幂等键: str) -> dict | None:
    """半截首插拉起（事务内调用）。

    条件：存在一棵键册未认领的树根，且留有同 (口,键) 的插成流水
    （证明这棵树就是该键的首插，而不是无键演示树/异键树）。
    命中则把键册补记到既有根号，绝不另插树。
    """
    键流水 = _找键成流水(c, 口号, 幂等键)
    if 键流水 is None:
        return None
    根 = _找未认领根(c, 口号)
    if 根 is None:
        return None
    首流水号 = 键流水["流水号"]
    首插时 = 根["入树时"] or 键流水["记时"]
    拉起流水号, ts = _记流水(c, 口号, "插", "半截拉起", 幂等键)
    c.execute(
        f"INSERT INTO {键册表}"
        "(口号,幂等键,树根号,首流水号,首插时,重放次数,最近重放时) "
        "VALUES(?,?,?,?,?,0,'')",
        (口号, 幂等键, 根["结点号"], 首流水号, 首插时),
    )
    # 半截时口态可能停在空；树既已落，拉回有树票
    c.execute(
        "UPDATE 宿主口册 SET 态='有树', 更新时=? "
        "WHERE 口号=? AND 态='空'",
        (ts, 口号),
    )
    return {
        "拉起": True,
        "命中": "半截拉起",
        "物化": "键册",
        "幂等键": 幂等键,
        "口号": 口号,
        "结点号": 根["结点号"],
        "流水号": 首流水号,
        "本次流水号": 拉起流水号,
        "树根数": _树根数(c, 口号),
        "口态": "有树",
    }


def 拉起半截首插(c, 口号: str, 幂等键: str) -> dict | None:
    """公开的半截首插拉起入口（自带即时事务），供测试/运维直接调用。"""
    初始化(c)
    c.execute("BEGIN IMMEDIATE")
    try:
        out = _拉起(c, 口号, 幂等键)
        c.commit()
        return out
    except Exception:
        c.rollback()
        raise


def 撕证(c, 口号: str, 幂等键: str) -> dict:
    """撕掉键册上的幂等证（删除键册行），树与流水保留。

    撕后同键再放走 ``插写`` 的半截拉起路径重新锚定首树。
    """
    初始化(c)
    c.execute("BEGIN IMMEDIATE")
    try:
        册 = c.execute(
            f"SELECT * FROM {键册表} WHERE 口号=? AND 幂等键=?",
            (口号, 幂等键),
        ).fetchone()
        if 册 is None:
            raise 脊.脊异常("幂等证不存在")
        c.execute(
            f"DELETE FROM {键册表} WHERE 口号=? AND 幂等键=?",
            (口号, 幂等键),
        )
        流水号, _ = _记流水(c, 口号, "插", "撕证", 幂等键)
        c.commit()
        册余 = c.execute(
            f"SELECT COUNT(*) FROM {键册表} WHERE 口号=? AND 幂等键=?",
            (口号, 幂等键),
        ).fetchone()[0]
        return {
            "撕": True,
            "口号": 口号,
            "幂等键": 幂等键,
            "原树根号": 册["树根号"],
            "撕证流水号": 流水号,
            "册余行": 册余,
            "撕后树根数": _树根数(c, 口号),
        }
    except Exception:
        c.rollback()
        raise


def 插写(
    c,
    口号: str,
    幂等键: str = "",
    厂商: str = "Acme",
    产品: str = "外设",
    类码: str = "00",
    配置: str = "cfg0",
) -> dict:
    """插拔插写（幂等入口）。

    - 空键：委托底座 ``插脊枚举.插``（原口规则，不含键语义）。
    - 带键：即时事务串行化；键册命中 → 回首插树；
      键册缺失但半截首插已落 → 拉起认树补账；
      口上有树却无键证可认 → 口规则拒（异键收口），拒流水中带键；
      干净口 → 流水/树根/描述符/口态/键册同事务首插。
    """
    初始化(c)
    if not 幂等键:
        return 脊.插(
            c,
            口号,
            厂商=厂商,
            产品=产品,
            类码=类码,
            配置=配置,
        )

    c.execute("BEGIN IMMEDIATE")
    try:
        port = c.execute(
            "SELECT * FROM 宿主口册 WHERE 口号=?", (口号,)
        ).fetchone()
        if port is None:
            raise 脊.脊异常("宿主口不存在")
        if port["冻结"] == "是":
            raise 脊.脊异常("宿主口已冻结")

        册 = c.execute(
            f"SELECT * FROM {键册表} WHERE 口号=? AND 幂等键=?",
            (口号, 幂等键),
        ).fetchone()

        if 册 is not None:
            根 = _根行(c, 口号, 册["树根号"])
            if 根 is not None:
                # 同键命中：仍是首插那棵树，不生第二树根
                ts = 脊.现在()
                本次流水号, _ = _记流水(c, 口号, "插", "幂等命中", 幂等键)
                c.execute(
                    f"UPDATE {键册表} SET 重放次数=重放次数+1, "
                    "最近重放时=? WHERE 口号=? AND 幂等键=?",
                    (ts, 口号, 幂等键),
                )
                c.commit()
                return {
                    "命中": True,
                    "重放": True,
                    "首插": False,
                    "物化": "键册",
                    "幂等键": 幂等键,
                    "口号": 口号,
                    "流水号": 册["首流水号"],
                    "本次流水号": 本次流水号,
                    "结点号": 册["树根号"],
                    "树根号": 册["树根号"],
                    "态": port["态"],
                    "口态": port["态"],
                    "重放次数": 册["重放次数"] + 1,
                    "树根数": _树根数(c, 口号),
                }
            # 册在而根号已失（树被净拔等）：落到下面的现状收口逻辑

        # 键册无命中：先认半截首插（树已落、账未记 / 证被撕）
        拉起结果 = _拉起(c, 口号, 幂等键)
        if 拉起结果 is not None:
            c.commit()
            return 拉起结果

        # 无可认领的同键落地树：口态非空即按口规则拒（异键/脏态另收口）
        if port["态"] != "空":
            _记流水(c, 口号, "插", "拒", 幂等键)
            c.commit()
            raise 脊.脊异常("同口已有树")

        # 干净首插：全部物化同一事务，键册与树根一次长成且互相指向
        ts = 脊.现在()
        流水号 = 脊.新号("流水")
        结点号 = 脊.新号("结")
        c.execute(
            "INSERT INTO 插拔流水(流水号,口号,向,结果,记时,幂等键) "
            "VALUES(?,?,?,?,?,?)",
            (流水号, 口号, "插", "成", ts, 幂等键),
        )
        c.execute(
            "INSERT INTO 枚举树"
            "(结点号,口号,父结点,层深,类码摘要,名,入树时) "
            "VALUES(?,?,?,?,?,?,?)",
            (结点号, 口号, "", 0, 类码, 产品, ts),
        )
        c.execute(
            "INSERT INTO 描述符本"
            "(结点号,厂商,产品,配置摘要,世代,写时) VALUES(?,?,?,?,?,?)",
            (结点号, 厂商, 产品, 配置, 1, ts),
        )
        c.execute(
            "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
            ("有树", ts, 口号),
        )
        c.execute(
            f"INSERT INTO {键册表}"
            "(口号,幂等键,树根号,首流水号,首插时,重放次数,最近重放时) "
            "VALUES(?,?,?,?,?,0,'')",
            (口号, 幂等键, 结点号, 流水号, ts),
        )
        c.commit()
        return {
            "命中": False,
            "重放": False,
            "首插": True,
            "物化": "键册",
            "幂等键": 幂等键,
            "口号": 口号,
            "流水号": 流水号,
            "本次流水号": 流水号,
            "结点号": 结点号,
            "树根号": 结点号,
            "态": "有树",
            "口态": "有树",
            "重放次数": 0,
            "树根数": 1,
        }
    except 脊.脊异常:
        # 业务拒口：若拒流水已在事务内写入并提交则无需回滚；
        # 走到这里且事务仍开着（口不存在/冻结），回滚干净。
        if c.in_transaction:
            c.rollback()
        raise
    except Exception:
        if c.in_transaction:
            c.rollback()
        raise


def 核证(c, 口号: str | None = None, 幂等键: str | None = None) -> dict:
    """GET 核证：逐键回 幂等键、树根数、口态、核对点。

    核对点覆盖：册指首树 / 树根数一 / 流水带键 / 口态合票 / 单物化无封印。
    任一点破则该键 ``核对='破'``，整体 ``全过=False``（当场红）。
    """
    初始化(c)
    无封印 = _无封印(c)
    sql = (
        f"SELECT k.口号 AS 口号, k.幂等键 AS 幂等键, k.树根号 AS 树根号, "
        f"k.首流水号 AS 首流水号, k.重放次数 AS 重放次数, k.首插时 AS 首插时, "
        f"p.名 AS 口名, p.态 AS 口态, p.冻结 AS 冻结 "
        f"FROM {键册表} k JOIN 宿主口册 p ON p.口号 = k.口号 WHERE 1=1"
    )
    args: list = []
    if 口号:
        sql += " AND k.口号=?"
        args.append(口号)
    if 幂等键:
        sql += " AND k.幂等键=?"
        args.append(幂等键)
    sql += " ORDER BY k.首插时 ASC, k.口号, k.幂等键"

    行 = []
    全过 = True
    for r in c.execute(sql, args).fetchall():
        d = dict(r)
        根数 = _树根数(c, d["口号"])
        册指根在 = (
            _根行(c, d["口号"], d["树根号"]) is not None
        )
        流水带键 = c.execute(
            "SELECT 1 FROM 插拔流水 WHERE 口号=? AND 幂等键=? AND 向='插' LIMIT 1",
            (d["口号"], d["幂等键"]),
        ).fetchone() is not None
        if 根数 > 0 and d["口态"] in ("有树", "忙", "忙拔"):
            口态合 = True
        elif 根数 == 0 and d["口态"] == "空":
            口态合 = True
        else:
            口态合 = False

        点 = []
        点.append("册指首树" if 册指根在 else "册指根失")
        点.append("树根数一" if 根数 == 1 else f"树根数{根数}")
        点.append("流水带键" if 流水带键 else "流水缺键")
        点.append("口态合票" if 口态合 else "口态破票")
        点.append("单物化键册" if 无封印 else "册封印双物化")

        过 = 册指根在 and 根数 == 1 and 流水带键 and 口态合 and 无封印
        if not 过:
            全过 = False
        d["树根数"] = 根数
        d["核对点"] = 点
        d["核对"] = "过" if 过 else "破"
        行.append(d)
    return {"全过": 全过, "行": 行, "物化": "键册单份"}


def 宿主口页行(c) -> list[dict]:
    """宿主口页数据：口册列 + 幂等键列（由键册经现行树根反指）+ 树根数。"""
    初始化(c)
    rows = c.execute(
        """
        SELECT p.口号 AS 口号, p.名 AS 名, p.态 AS 态, p.冻结 AS 冻结,
               p.更新时 AS 更新时,
               (SELECT k.幂等键 FROM 宿主口幂等键册 k
                 WHERE k.口号 = p.口号
                   AND k.树根号 IN (
                       SELECT t.结点号 FROM 枚举树 t
                       WHERE t.口号 = p.口号 AND t.父结点 = ''
                   )
                 ORDER BY k.首插时 DESC, k.幂等键 DESC LIMIT 1) AS 幂等键,
               (SELECT COUNT(*) FROM 枚举树 t
                 WHERE t.口号 = p.口号 AND t.父结点 = '') AS 树根数
        FROM 宿主口册 p
        ORDER BY p.口号
        """
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        # 固定列序，保证前端 TablePage 首行即可见幂等键列
        out.append(
            {
                "口号": d["口号"],
                "名": d["名"],
                "态": d["态"],
                "冻结": d["冻结"],
                "幂等键": d["幂等键"] or "",
                "树根数": d["树根数"],
                "更新时": d["更新时"],
            }
        )
    return out


def 流水查询(c, 幂等键: str | None = None) -> list[dict]:
    """插拔流水，可按幂等键过滤（按键过滤样张走此路径）。"""
    初始化(c)
    if 幂等键:
        rows = c.execute(
            "SELECT * FROM 插拔流水 WHERE 幂等键=? "
            "ORDER BY 记时 DESC, 流水号 DESC",
            (幂等键,),
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT * FROM 插拔流水 ORDER BY 记时 DESC, 流水号 DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def 口当前键(c, 口号: str) -> str:
    """枚口核用：取该口现行首树对应的幂等键（无则空串）。"""
    初始化(c)
    r = c.execute(
        f"SELECT k.幂等键 AS 键 FROM {键册表} k "
        "WHERE k.口号=? AND k.树根号 IN ("
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='') "
        "ORDER BY k.首插时 DESC LIMIT 1",
        (口号, 口号),
    ).fetchone()
    return r["键"] if r is not None else ""


def 种子首插(c) -> dict:
    """seed 首插带幂等键一行：口甲以种子键完成首插（自身可重入）。"""
    初始化(c)
    已有 = c.execute(
        f"SELECT 1 FROM {键册表} WHERE 口号='口甲' AND 幂等键=?",
        (种子键,),
    ).fetchone()
    if 已有:
        return {"首插": False, "已存在": True, "幂等键": 种子键}
    port = c.execute(
        "SELECT * FROM 宿主口册 WHERE 口号='口甲'"
    ).fetchone()
    if port is None:
        return {"跳过": "宿主口册无口甲"}
    if port["态"] != "空":
        return {"跳过": f"口甲已有态={port['态']}"}
    return 插写(
        c,
        "口甲",
        种子键,
        厂商="SeedVid",
        产品="种子同键树",
        类码="08",
        配置="cfg-seed",
    )
