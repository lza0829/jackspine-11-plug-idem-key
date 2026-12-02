from app.db import 连接
from app.modules import 插脊枚举, 插拔幂等键

STUBS = [
    "同口再插拒",
    "半截枚举回滚",
    "描述符世代钉",
    "跨口串绑禁",
    "占位释同票",
    "类码冲突闸",
    "配置混绑拒",
    "占位超时作废",
    "接口迁树闸",
    "枚举冻结写",
    "插拔幂等键",
    "半截热拔撕裂",
    "邻口占位禁串",
    "端点掩码继承",
    "复合设备仲裁",
    "休眠枚举占位",
    "口容量闸",
    "配置切换闸",
    "端点带宽桶",
    "地址分配钉",
    "集线器层深闸",
    "复位重枚举",
]

建表附 = """
CREATE TABLE IF NOT EXISTS 空桩 (
  名 TEXT PRIMARY KEY,
  状态 TEXT NOT NULL DEFAULT '空桩'
);
"""


def 现在() -> str:
    return 插脊枚举.现在()


def 初始化库() -> None:
    c = 连接()
    插脊枚举.初始化(c)
    插拔幂等键.初始化(c)
    c.executescript(建表附)
    for 名 in STUBS:
        c.execute("INSERT OR IGNORE INTO 空桩(名,状态) VALUES(?, '空桩')", (名,))
        stub_dir = (
            __import__("pathlib").Path(__file__).resolve().parent / "modules" / 名
        )
        if not stub_dir.exists():
            stub_dir.mkdir(parents=True, exist_ok=True)
            (stub_dir / "__init__.py").write_text(
                f'"""空桩：{名}。邻题扩展，底座不实现。"""\n',
                encoding="utf-8",
            )
    if c.execute("SELECT COUNT(*) FROM 宿主口册").fetchone()[0] == 0:
        插脊枚举.演示清台(c)
        # seed 首插带幂等键一行：口甲以种子键完成首插，键册指向首插树根
        插拔幂等键.种子首插(c)
    c.commit()
    c.close()
