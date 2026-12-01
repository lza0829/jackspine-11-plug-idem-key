import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

export default function 总览台() {
  const [ov, setOv] = useState(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    setOv(await get("/api/总览"));
  }, []);

  useEffect(() => {
    load().catch((e) => setErr(String(e.message || e)));
  }, [load]);

  async function run(fn, ok) {
    setErr("");
    setMsg("");
    try {
      await fn();
      await load();
      setMsg(ok);
    } catch (e) {
      setErr(String(e.message || e));
    }
  }

  return (
    <section>
      <h2 className="块题">总览台</h2>
      <p className="说明">清台后一键插棒：口甲长树并钉接口 0。占位未释时热拔会进热拔账。</p>
      <div className="行钮">
        <button type="button" onClick={() => run(() => post("/api/演示清台"), "已清台")}>
          演示清台
        </button>
        <button type="button" onClick={() => run(() => post("/api/演示插棒", { 口号: "口甲" }), "已插棒")}>
          演示插棒
        </button>
        <button className="次" type="button" onClick={() => load().catch((e) => setErr(String(e.message || e)))}>
          刷新
        </button>
      </div>
      {msg ? <p className="提示">{msg}</p> : null}
      {err ? <p className="提示 错">{err}</p> : null}
      {ov ? (
        <div className="卡格">
          {Object.entries(ov).map(([k, v]) => (
            <div className="卡" key={k}>
              <b>{v}</b>
              <span>{k}</span>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}
