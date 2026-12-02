import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

const 种子键 = "seed-首插幂等键-口甲-0001";

export default function 插拔流水() {
  const [输入键, set输入键] = useState("");
  const [过滤键, set过滤键] = useState("");
  const [行, set行] = useState([]);
  const [err, setErr] = useState("");
  const [tick, setTick] = useState(0);

  const 载 = useCallback(async () => {
    setErr("");
    try {
      const q = 过滤键 ? `?幂等键=${encodeURIComponent(过滤键)}` : "";
      set行(await get(`/api/插拔流水${q}`));
    } catch (e) {
      setErr(String(e.message || e));
    }
  }, [过滤键]);

  useEffect(() => {
    载();
  }, [载, tick]);

  const 列 = 行[0] ? Object.keys(行[0]) : [];

  return (
    <section>
      <h2 className="块题">插拔流水</h2>
      <p className="说明">
        插/拔事件全程留痕，幂等键列可按键过滤（样张：首插成 / 幂等命中 / 撕证 / 半截拉起各带同键）。
        占位未释时拔会拒并记热拔账。
      </p>

      <div className="键控">
        <label className="键宽">
          按幂等键过滤
          <input
            className="键输"
            value={输入键}
            onChange={(e) => set输入键(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") set过滤键(输入键.trim());
            }}
            placeholder="输入完整幂等键，回车过滤"
          />
        </label>
        <div className="行钮" style={{ marginBottom: 0 }}>
          <button
            type="button"
            onClick={() => set过滤键(输入键.trim())}
          >
            按键过滤
          </button>
          <button
            type="button"
            className="次"
            onClick={() => {
              set输入键("");
              set过滤键("");
            }}
          >
            全部流水
          </button>
          <button
            type="button"
            className="次"
            onClick={() => {
              set输入键(种子键);
              set过滤键(种子键);
            }}
          >
            种子键样张
          </button>
          <button
            type="button"
            className="次"
            onClick={async () => {
              try {
                await post("/api/拔", { 口号: "口甲" });
              } catch (_) {
                /* 忙点热拔预期失败，流水里会留拒行/热拔账 */
              }
              setTick((k) => k + 1);
            }}
          >
            热拔口甲
          </button>
          <button type="button" className="次" onClick={() => setTick((k) => k + 1)}>
            刷新
          </button>
        </div>
      </div>

      {过滤键 ? (
        <p className="提示">
          当前过滤键：<span className="键格">{过滤键}</span>
          <button
            type="button"
            className="次 键chip"
            onClick={() => {
              set输入键("");
              set过滤键("");
            }}
          >
            清除过滤
          </button>
        </p>
      ) : null}
      {err ? <p className="提示 错">{err}</p> : null}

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
            {行.length === 0 ? (
              <tr>
                <td colSpan={列.length || 1}>
                  {过滤键 ? "该键暂无流水" : "暂无行"}
                </td>
              </tr>
            ) : (
              行.map((r, i) => (
                <tr key={String(r.流水号) || i}>
                  {列.map((c) => (
                    <td key={c} className={c === "幂等键" && r[c] ? "键格" : ""}>
                      {c === "结果" ? (
                        <span
                          className={
                            String(r[c]).includes("破") || r[c] === "拒"
                              ? "徽破"
                              : String(r[c]).includes("命中") || r[c] === "成"
                                ? "徽通"
                                : ""
                          }
                        >
                          {String(r[c] ?? "")}
                        </span>
                      ) : (
                        String(r[c] ?? "")
                      )}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
