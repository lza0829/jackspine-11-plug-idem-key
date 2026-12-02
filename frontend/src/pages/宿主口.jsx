import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

const 种子键 = "seed-首插幂等键-口甲-0001";

function 核证表({ 数据 }) {
  const 行 = 数据?.行 || [];
  if (!行.length) {
    return <p className="提示">暂无键册核证行（先在上方带幂等键插写）。</p>;
  }
  const 列 = ["口号", "幂等键", "树根号", "树根数", "口态", "核对", "核对点"];
  return (
    <div className="表外">
      <table>
        <thead>
          <tr>
            {列.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {行.map((r, i) => (
            <tr key={`${r.口号}-${r.幂等键}-${i}`}>
              <td>{r.口号}</td>
              <td className="键格">{r.幂等键}</td>
              <td>{r.树根号}</td>
              <td>{r.树根数}</td>
              <td>{r.口态}</td>
              <td>
                <span className={r.核对 === "过" ? "徽通" : "徽破"}>{r.核对}</span>
              </td>
              <td>
                {(r.核对点 || []).map((p) => (
                  <span
                    key={p}
                    className={`点签 ${p.includes("失") || p.includes("破") || p.includes("双") ? "点破" : "点通"}`}
                  >
                    {p}
                  </span>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function 宿主口() {
  const [口行, set口行] = useState([]);
  const [核证, set核证] = useState(null);
  const [核证过滤, set核证过滤] = useState("");
  const [口号, set口号] = useState("口甲");
  const [键, set键] = useState("K-页面同键-0001");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [忙, set忙] = useState(false);

  const 载口 = useCallback(async () => {
    set口行(await get("/api/宿主口"));
  }, []);

  const 载核证 = useCallback(async (口f = "") => {
    const q = 口f ? `?口号=${encodeURIComponent(口f)}` : "";
    set核证(await get(`/api/幂等核证${q}`));
  }, []);

  useEffect(() => {
    载口().catch((e) => setErr(String(e.message || e)));
    载核证().catch(() => {});
  }, [载口, 载核证]);

  async function 动作(fn, 成讯) {
    setErr("");
    setMsg("");
    set忙(true);
    try {
      const r = await fn();
      setMsg(成讯(r));
      await 载口();
      await 载核证(核证过滤);
    } catch (e) {
      setErr(String(e.message || e));
    } finally {
      set忙(false);
    }
  }

  const 插写请求 = () =>
    post("/api/插", { 口号, 幂等键: 键, 厂商: "页面Vid", 产品: "页面同键棒", 类码: "08" });

  return (
    <section>
      <h2 className="块题">宿主口</h2>
      <p className="说明">
        宿主 USB 口册。幂等键列由「宿主口幂等键册」经现行首插树根反指——同键重放只命中首插树，
        后端事务串行 + 键册主键兜底，不是前端防抖。
      </p>

      <div className="键控">
        <label>
          口号
          <input
            className="键输"
            value={口号}
            onChange={(e) => set口号(e.target.value)}
            placeholder="口甲"
          />
        </label>
        <label className="键宽">
          幂等键
          <input
            className="键输"
            value={键}
            onChange={(e) => set键(e.target.value)}
            placeholder="同键重放必须逐字相同"
          />
        </label>
        <div className="行钮" style={{ marginBottom: 0 }}>
          <button
            type="button"
            disabled={忙 || !口号 || !键}
            onClick={() =>
              动作(
                插写请求,
                (r) =>
                  r.命中
                    ? `同键命中首插树 ${r.结点号}：第 ${r.重放次数} 次重放，树根数 ${r.树根数}（未生第二根）`
                    : `首插成树 ${r.结点号}：幂等键已入键册并指向该根号`,
              )
            }
          >
            插写（首插 / 同键重放同路）
          </button>
          <button
            type="button"
            className="次"
            disabled={忙 || !口号 || !键}
            onClick={() =>
              动作(
                插写请求,
                (r) => `同键再放：${r.命中 ? "命中" : "首插"} 树 ${r.结点号}，树根数 ${r.树根数}`,
              )
            }
          >
            同键再放一次
          </button>
          <button
            type="button"
            className="次"
            disabled={忙 || !口号 || !键}
            onClick={() =>
              动作(
                () => post("/api/撕幂等证", { 口号, 幂等键: 键 }),
                (r) =>
                  `已撕幂等证：键册余 ${r.册余行} 行，撕后树根数 ${r.撕后树根数}（首树保留，可再放切开验）`,
              )
            }
          >
            撕掉幂等证
          </button>
          <button
            type="button"
            className="次"
            disabled={忙}
            onClick={() =>
              动作(
                () => 载核证(口号).then(() => ({})),
                () => `已按口「${口号}」GET 核证`,
              )
            }
          >
            GET 核证本口
          </button>
          <button
            type="button"
            className="次"
            disabled={忙}
            onClick={() => {
              set核证过滤("");
              载核证("").catch((e) => setErr(String(e.message || e)));
            }}
          >
            核证全部键
          </button>
        </div>
      </div>

      {msg ? <p className="提示">✔ {msg}</p> : null}
      {err ? <p className="提示 错">{err}</p> : null}

      <div className="表外">
        <table>
          <thead>
            <tr>
              {["口号", "名", "态", "冻结", "幂等键", "树根数", "更新时"].map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {口行.length === 0 ? (
              <tr>
                <td colSpan={7}>暂无行</td>
              </tr>
            ) : (
              口行.map((r) => (
                <tr key={r.口号}>
                  <td>{r.口号}</td>
                  <td>{r.名}</td>
                  <td>{r.态}</td>
                  <td>{r.冻结}</td>
                  <td className={r.幂等键 ? "键格" : "键空"}>
                    {r.幂等键 || "—（无键）"}
                  </td>
                  <td>{r.树根数}</td>
                  <td>{r.更新时}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <h2 className="块题" style={{ marginTop: "1.6rem" }}>
        幂等核证（GET /api/幂等核证）
      </h2>
      <p className="说明">
        逐键核对：幂等键、树根数、口态、核对点。册指首树 / 树根数一 / 流水带键 / 口态合票 /
        单物化键册任一破口即标红。seed 种子键：
        <button
          type="button"
          className="次 键chip"
          onClick={() => {
            set口号("口甲");
            set键(种子键);
          }}
        >
          {种子键}
        </button>
      </p>
      {核证 ? (
        <p className="提示">
          核证全过：{" "}
          <span className={核证.全过 ? "徽通" : "徽破"}>{核证.全过 ? "是" : "否（当场红）"}</span>
        </p>
      ) : null}
      <核证表 数据={核证} />
    </section>
  );
}
