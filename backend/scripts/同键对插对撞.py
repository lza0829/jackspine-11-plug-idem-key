#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同键对插对撞：同一幂等键双线程真对撞，断言只许一树。

两种现场：
  1. 直插模式（默认）：起两个真实线程，各开一个 SQLite 连接，
     用 Barrier 同时调用 ``插拔幂等键.插写`` 同 (口号, 幂等键)。
     不依赖 fastapi/pytest，系统 python3 即可运行：
         python3 -I scripts/同键对插对撞.py
         python3 scripts/同键对插对撞.py --轮数 5 --连点 8
  2. HTTP 模式：对已启动的后端发真并发请求：
         python3 scripts/同键对插对撞.py --http http://127.0.0.1:12500

判定（任一不满足即见红、退出码 1）：
  - 每轮恰好一个首插、其余命中同一根号；
  - 该口树根数恒为 1、键册行恒为 1；
  - 连点 N 线程同键也只长一树。
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

# 脚本位于 <repo>/scripts/，后端包在 <repo>/backend
_候选后端 = [
    Path(__file__).resolve().parents[1] / "backend",
    Path(__file__).resolve().parents[0] / "backend",
    Path("/workspace/backend"),
]
for _p in _候选后端:
    if (_p / "app" / "modules" / "插拔幂等键" / "__init__.py").exists():
        if str(_p) not in sys.path:
            sys.path.insert(0, str(_p))
        break

from app.modules import 插脊枚举 as 脊  # noqa: E402
from app.modules import 插拔幂等键 as 幂等  # noqa: E402

口序列 = ["口甲", "口乙", "口丙"]
绿 = "\033[32m"
红 = "\033[31m"
重置 = "\033[0m"


def 印(ok: bool, msg: str) -> None:
    print(f"{绿 if ok else 红}[{'绿' if ok else '红'}]{重置} {msg}", flush=True)


def 开连接(库: Path) -> sqlite3.Connection:
    c = sqlite3.connect(str(库), timeout=10.0)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=10000")
    return c


def 清台直连(库: Path) -> None:
    c = 开连接(库)
    try:
        脊.初始化(c)
        幂等.初始化(c)
        脊.演示清台(c)
    finally:
        c.close()


def 查恒一(库: Path, 口号: str, 键: str, 期望根: str | None = None) -> tuple[bool, dict]:
    c = 开连接(库)
    try:
        根数 = c.execute(
            "SELECT COUNT(*) FROM 枚举树 WHERE 口号=? AND 父结点=''", (口号,)
        ).fetchone()[0]
        册数 = c.execute(
            "SELECT COUNT(*) FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
            (口号, 键),
        ).fetchone()[0]
        册 = c.execute(
            "SELECT 树根号 FROM 宿主口幂等键册 WHERE 口号=? AND 幂等键=?",
            (口号, 键),
        ).fetchone()
        根 = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点=''", (口号,)
        ).fetchall()
        根号 = [r["结点号"] for r in 根]
    finally:
        c.close()
    详情 = {"树根数": 根数, "册行数": 册数, "册指": 册["树根号"] if 册 else None,
            "树根": 根号}
    过 = 根数 == 1 and 册数 == 1 and len(根号) == 1
    if 期望根 is not None:
        过 = 过 and 根号 == [期望根] and 详情["册指"] == 期望根
    return 过, 详情


def 对撞一轮直连(库: Path, 口号: str, 键: str, 线程数: int, 轮名: str) -> bool:
    回报: list[dict] = []
    异常: list[str] = []
    锁 = threading.Lock()
    闸 = threading.Barrier(线程数)

    def 工() -> None:
        cc = 开连接(库)
        try:
            闸.wait(timeout=20)
            r = 幂等.插写(cc, 口号, 键, 厂商="对撞Vid", 产品="对撞棒", 类码="08")
            with 锁:
                回报.append(r)
        except Exception as e:  # 线程内异常带回主线程
            with 锁:
                异常.append(f"{type(e).__name__}: {e}")
        finally:
            cc.close()

    线程 = [threading.Thread(target=工, name=f"{轮名}-t{i}") for i in range(线程数)]
    t0 = time.monotonic()
    for t in 线程:
        t.start()
    for t in 线程:
        t.join(timeout=60)
    耗时 = time.monotonic() - t0

    if 异常:
        印(False, f"{轮名} {口号} 键={键} 线程异常：{异常}")
        return False
    if any(t.is_alive() for t in 线程):
        印(False, f"{轮名} 有线程未结束")
        return False
    if len(回报) != 线程数:
        印(False, f"{轮名} 回报数 {len(回报)} != 线程数 {线程数}")
        return False

    首插 = [r for r in 回报 if r.get("首插")]
    命中 = [r for r in 回报 if r.get("命中")]
    根号集 = {r["结点号"] for r in 回报}
    期望根 = 首插[0]["结点号"] if len(首插) == 1 else None
    结构过 = len(首插) == 1 and len(命中) == 线程数 - 1 and len(根号集) == 1
    核过, 详情 = 查恒一(库, 口号, 键, 期望根)

    过 = 结构过 and 核过
    印(
        过,
        f"{轮名} 双线程对撞 {口号} 键={键}：首插 {len(首插)}、命中 {len(命中)}、"
        f"同根={len(根号集) == 1}、库内 {详情}、耗时 {耗时:.3f}s",
    )
    if not 结构过:
        印(False, f"  回报明细：{[(r.get('首插'), r.get('命中'), r.get('结点号')) for r in 回报]}")
    return 过


def 直连模式(轮数: int, 连点数: int) -> bool:
    临时 = Path(tempfile.mkdtemp(prefix="jackspine-对撞-"))
    库 = 临时 / "同键对撞.db"
    print(f"[现场] 直连真双线程，库={库}")
    清台直连(库)
    全过 = True

    # 每轮清台后用两口序列循环，键逐轮不同；核心是每轮恰好双线程同键
    for 轮 in range(1, 轮数 + 1):
        清台直连(库)
        口号 = 口序列[(轮 - 1) % len(口序列)]
        键 = f"K-对撞-r{轮}-{int(time.time()) % 100000}"
        全过 = 对撞一轮直连(库, 口号, 键, 2, f"第{轮}轮") and 全过

    # 连点：N 个线程同一键同时冲
    清台直连(库)
    键 = f"K-连点-{连点数}-{int(time.time()) % 100000}"
    全过 = 对撞一轮直连(库, "口甲", 键, 连点数, f"连点{连点数}线程") and 全过

    return 全过


def _编码路径(path: str) -> str:
    """对含中文的路径/查询做百分号编码；保留分隔符与已有的 %XX 转义。"""
    return urllib.parse.quote(path, safe="/?=&%:+")


def _http_post(base: str, path: str, body: dict) -> dict:
    req = urllib.request.Request(
        base + _编码路径(path),
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + _编码路径(path), timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def 对撞一轮_http(base: str, 口号: str, 键: str, 线程数: int, 轮名: str) -> bool:
    回报: list[dict] = []
    异常: list[str] = []
    锁 = threading.Lock()
    闸 = threading.Barrier(线程数)

    def 工() -> None:
        try:
            闸.wait(timeout=20)
            r = _http_post(
                base, "/api/插",
                {"口号": 口号, "幂等键": 键, "产品": "HTTP对撞棒"},
            )
            with 锁:
                回报.append(r)
        except Exception as e:
            with 锁:
                异常.append(f"{type(e).__name__}: {e}")

    线程 = [threading.Thread(target=工, name=f"{轮名}-http-t{i}") for i in range(线程数)]
    for t in 线程:
        t.start()
    for t in 线程:
        t.join(timeout=60)

    if 异常:
        印(False, f"{轮名} HTTP 线程异常：{异常}")
        return False
    首插 = [r for r in 回报 if r.get("首插")]
    命中 = [r for r in 回报 if r.get("命中")]
    根号集 = {r.get("结点号") for r in 回报}
    h核 = _http_get(base, f"/api/枚口核?口号={urllib.parse.quote(口号)}")
    口行 = next((x for x in h核["行"] if x["口号"] == 口号), None)
    k核 = _http_get(base, f"/api/幂等核证?幂等键={urllib.parse.quote(键)}")
    k行 = k核.get("行", [])
    过 = (
        len(回报) == 线程数
        and len(首插) == 1
        and len(命中) == 线程数 - 1
        and len(根号集) == 1
        and 口行 is not None and 口行["树根"] == 1
        and k核["全过"] is True and len(k行) == 1
        and k行[0]["树根号"] == 首插[0]["结点号"]
    )
    印(
        过,
        f"{轮名} HTTP 双线程 {口号} 键={键}：首插 {len(首插)}、命中 {len(命中)}、"
        f"枚口核树根={口行 and 口行['树根']}、核证={k核['全过']}",
    )
    return 过


def http模式(base: str, 轮数: int, 连点数: int) -> bool:
    print(f"[现场] HTTP 真并发，后端={base}")
    _http_post(base, "/api/演示清台", {})
    全过 = True
    for 轮 in range(1, 轮数 + 1):
        _http_post(base, "/api/演示清台", {})
        口号 = 口序列[(轮 - 1) % len(口序列)]
        键 = f"K-http对撞-r{轮}-{int(time.time()) % 100000}"
        全过 = 对撞一轮_http(base, 口号, 键, 2, f"第{轮}轮") and 全过
    _http_post(base, "/api/演示清台", {})
    键 = f"K-http连点-{连点数}-{int(time.time()) % 100000}"
    全过 = 对撞一轮_http(base, "口甲", 键, 连点数, f"连点{连点数}线程") and 全过
    return 全过


def main() -> int:
    p = argparse.ArgumentParser(description="同键对插对撞：真双线程幂等恒一验证")
    p.add_argument("--http", default="", help="后端地址，如 http://127.0.0.1:12500；缺省走直连")
    p.add_argument("--轮数", type=int, default=3, help="双线程对撞轮数（默认 3）")
    p.add_argument("--连点", type=int, default=8, help="同键连点线程数（默认 8）")
    args = p.parse_args()

    print("=" * 72)
    print("同键对插对撞 · 插拔幂等键（同键只许一树）")
    print("=" * 72)
    try:
        if args.http:
            全过 = http模式(args.http.rstrip("/"), args.轮数, args.连点)
        else:
            全过 = 直连模式(args.轮数, args.连点)
    except Exception as e:
        印(False, f"脚本自身异常：{type(e).__name__}: {e}")
        return 2

    print("-" * 72)
    if 全过:
        印(True, "对撞结论：同键重放恒一——双线程/连点均只长首插一棵树，键册与树根不各长一树。")
        return 0
    印(False, "对撞结论：见红——同键对撞冒出第二树根或键册/核证破口！")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
