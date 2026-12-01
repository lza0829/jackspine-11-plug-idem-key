import os
import tempfile
from pathlib import Path

import pytest

# 测前指定临时库
_tmpdir = tempfile.mkdtemp(prefix="jackspine-")
os.environ["数据目录"] = _tmpdir

from app.db import 连接  # noqa: E402
from app.modules import 插脊枚举  # noqa: E402
from app import seed  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh():
    db = Path(_tmpdir) / "插脊.db"
    if db.exists():
        db.unlink()
    seed.初始化库()
    yield


def test_演示插棒与净拔():
    c = 连接()
    插脊枚举.演示清台(c)
    插脊枚举.演示插棒(c, "口甲")
    ov = 插脊枚举.总览(c)
    assert ov["结点数"] >= 1
    assert ov["钉中占位"] >= 1
    占 = c.execute("SELECT 占位号 FROM 接口占位 WHERE 态='钉'").fetchone()
    插脊枚举.释占位(c, 占["占位号"])
    out = 插脊枚举.拔(c, "口甲")
    assert out["态"] == "空"
    audit = 插脊枚举.枚口核(c, "口甲")
    assert audit["全过"] is True
    c.close()


def test_忙点热拔落账():
    c = 连接()
    插脊枚举.演示清台(c)
    插脊枚举.演示插棒(c, "口甲")
    with pytest.raises(插脊枚举.脊异常, match="占位未释"):
        插脊枚举.拔(c, "口甲")
    n = c.execute("SELECT COUNT(*) FROM 热拔账").fetchone()[0]
    assert n >= 1
    port = c.execute("SELECT 态 FROM 宿主口册 WHERE 口号='口甲'").fetchone()
    assert port["态"] == "忙拔"
    c.close()
