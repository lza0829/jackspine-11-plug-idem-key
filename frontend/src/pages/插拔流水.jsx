import React, { useState } from "react";
import { post } from "../api.js";
import TablePage from "./TablePage.jsx";

export default function 插拔流水() {
  const [key, setKey] = useState(0);
  return (
    <section>
      <TablePage
        key={key}
        title="插拔流水"
        desc="插/拔事件。占位未释时拔会拒并记热拔账。"
        path="/api/插拔流水"
      />
      <div className="行钮" style={{ marginTop: "0.8rem" }}>
        <button
          type="button"
          onClick={async () => {
            try {
              await post("/api/拔", { 口号: "口甲" });
            } catch (_) {
              /* 忙点热拔预期失败 */
            }
            setKey((k) => k + 1);
          }}
        >
          热拔口甲
        </button>
      </div>
    </section>
  );
}
