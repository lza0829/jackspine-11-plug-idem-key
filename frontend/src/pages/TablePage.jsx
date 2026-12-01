import React, { useEffect, useState } from "react";
import { get } from "../api.js";

export default function TablePage({ title, desc, path, action }) {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  async function load() {
    setErr("");
    try {
      setRows(await get(path));
    } catch (e) {
      setErr(String(e.message || e));
    }
  }

  useEffect(() => {
    load();
  }, [path]);

  const cols = rows[0] ? Object.keys(rows[0]) : [];

  return (
    <section>
      <h2 className="块题">{title}</h2>
      {desc ? <p className="说明">{desc}</p> : null}
      <div className="行钮">
        <button className="次" type="button" onClick={load}>
          刷新
        </button>
        {action ? (
          <button
            type="button"
            onClick={async () => {
              setMsg("");
              setErr("");
              try {
                await action();
                setMsg("已执行");
                await load();
              } catch (e) {
                setErr(String(e.message || e));
              }
            }}
          >
            {action.label || "执行"}
          </button>
        ) : null}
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
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={cols.length || 1}>暂无行</td>
              </tr>
            ) : (
              rows.map((r, i) => (
                <tr key={i}>
                  {cols.map((c) => (
                    <td key={c}>{String(r[c] ?? "")}</td>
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
