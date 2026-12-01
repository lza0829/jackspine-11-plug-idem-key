import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

export default function 接口占位() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  const load = useCallback(async () => {
    setRows(await get("/api/接口占位"));
  }, []);

  useEffect(() => {
    load().catch((e) => setErr(String(e.message || e)));
  }, [load]);

  const cols = rows[0] ? Object.keys(rows[0]) : [];

  return (
    <section>
      <h2 className="块题">接口占位</h2>
      <p className="说明">钉住接口序才能用设备；释钉后才允许净拔。</p>
      <div className="行钮">
        <button className="次" type="button" onClick={() => load().catch((e) => setErr(String(e.message || e)))}>
          刷新
        </button>
      </div>
      {msg ? <p className="提示">{msg}</p> : null}
      {err ? <p className="提示 错">{err}</p> : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c}</th>
              ))}
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={(cols.length || 1) + 1}>暂无行</td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={r.占位号}>
                  {cols.map((c) => (
                    <td key={c}>{String(r[c] ?? "")}</td>
                  ))}
                  <td>
                    {r.态 === "钉" ? (
                      <button
                        type="button"
                        onClick={async () => {
                          setErr("");
                          try {
                            await post(`/api/释占位/${r.占位号}`);
                            setMsg(`已释 ${r.占位号}`);
                            await load();
                          } catch (e) {
                            setErr(String(e.message || e));
                          }
                        }}
                      >
                        释钉
                      </button>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
