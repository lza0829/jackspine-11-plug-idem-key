from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import 连接
from app.modules import 插脊枚举, 插拔幂等键

api = APIRouter()


class 插入(BaseModel):
    口号: str
    厂商: str = "Acme"
    产品: str = "外设"
    类码: str = "00"
    配置: str = "cfg0"
    幂等键: str = ""


class 钉入(BaseModel):
    结点号: str
    接口序: int = 0
    幂等键: str = ""


class 口号入(BaseModel):
    口号: str = "口甲"


class 撕证入(BaseModel):
    口号: str
    幂等键: str


def _rows(sql: str, args=()):
    c = 连接()
    try:
        return [dict(r) for r in c.execute(sql, args).fetchall()]
    finally:
        c.close()


@api.get("/api/健康")
def 健康():
    return {"ok": True, "名": "插脊"}


@api.get("/api/总览")
def 总览():
    c = 连接()
    try:
        return 插脊枚举.总览(c)
    finally:
        c.close()


@api.post("/api/演示清台")
def 演示清台():
    c = 连接()
    try:
        return 插脊枚举.演示清台(c)
    finally:
        c.close()


@api.post("/api/演示插棒")
def 演示插棒(body: 口号入 = 口号入()):
    c = 连接()
    try:
        return 插脊枚举.演示插棒(c, body.口号)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/api/宿主口")
def 宿主口():
    c = 连接()
    try:
        return 插拔幂等键.宿主口页行(c)
    finally:
        c.close()


@api.get("/api/插拔流水")
def 插拔流水(
    幂等键: str | None = None,
    键: str | None = None,
    key: str | None = None,
):
    键值 = 幂等键 or 键 or key
    c = 连接()
    try:
        return 插拔幂等键.流水查询(c, 键值)
    finally:
        c.close()


@api.get("/api/幂等核证")
@api.get("/api/插拔幂等核证")
def 幂等核证(
    口号: str | None = None,
    幂等键: str | None = None,
    键: str | None = None,
    key: str | None = None,
):
    """GET 核证幂等：幂等键、树根数、口态、核对点（与插写分路径）。"""
    键值 = 幂等键 or 键 or key
    c = 连接()
    try:
        return 插拔幂等键.核证(c, 口号=口号, 幂等键=键值)
    finally:
        c.close()


@api.post("/api/撕幂等证")
def 撕幂等证(body: 撕证入):
    c = 连接()
    try:
        return 插拔幂等键.撕证(c, body.口号, body.幂等键)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/api/枚举树")
def 枚举树():
    return _rows("SELECT * FROM 枚举树 ORDER BY 口号, 层深, 结点号")


@api.get("/api/描述符本")
def 描述符本():
    return _rows("SELECT * FROM 描述符本 ORDER BY 结点号")


@api.get("/api/接口占位")
def 接口占位():
    return _rows("SELECT * FROM 接口占位 ORDER BY 钉时 DESC")


@api.get("/api/热拔账")
def 热拔账():
    return _rows("SELECT * FROM 热拔账 ORDER BY 记时 DESC")


@api.get("/api/空桩")
def 空桩():
    return _rows("SELECT * FROM 空桩 ORDER BY 名")


@api.post("/api/插")
def 插(body: 插入):
    c = 连接()
    try:
        return 插拔幂等键.插写(
            c,
            body.口号,
            幂等键=body.幂等键,
            厂商=body.厂商,
            产品=body.产品,
            类码=body.类码,
            配置=body.配置,
        )
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.post("/api/钉占位")
def 钉占位(body: 钉入):
    c = 连接()
    try:
        return 插脊枚举.钉占位(c, body.结点号, body.接口序, body.幂等键)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.post("/api/释占位/{占位号}")
def 释占位(占位号: str):
    c = 连接()
    try:
        return 插脊枚举.释占位(c, 占位号)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.post("/api/拔")
def 拔(body: 口号入):
    c = 连接()
    try:
        return 插脊枚举.拔(c, body.口号)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/api/枚口核")
def 枚口核(口号: str | None = None):
    c = 连接()
    try:
        data = 插脊枚举.枚口核(c, 口号)
        for 行 in data["行"]:
            行["幂等键"] = 插拔幂等键.口当前键(c, 行["口号"])
        return data
    finally:
        c.close()
