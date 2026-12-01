import React from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import 总览台 from "./pages/总览台.jsx";
import 宿主口 from "./pages/宿主口.jsx";
import 插拔流水 from "./pages/插拔流水.jsx";
import 枚举树 from "./pages/枚举树.jsx";
import 描述符本 from "./pages/描述符本.jsx";
import 接口占位 from "./pages/接口占位.jsx";
import 热拔账 from "./pages/热拔账.jsx";
import 枚口核 from "./pages/枚口核.jsx";

const 链 = [
  ["/", "总览台"],
  ["/宿主口", "宿主口"],
  ["/插拔流水", "插拔流水"],
  ["/枚举树", "枚举树"],
  ["/描述符本", "描述符本"],
  ["/接口占位", "接口占位"],
  ["/热拔账", "热拔账"],
  ["/枚口核", "枚口核"],
];

export default function App() {
  return (
    <div className="壳">
      <header className="顶栏">
        <div className="顶内">
          <div className="牌">
            <div className="牌英">Jackspine · Host Enum</div>
            <h1 className="牌名">插脊</h1>
          </div>
          <p className="牌骨">
            插上长树，接口先钉再动；占位未释时热拔失败闭，落热拔账。
          </p>
          <div className="牌脚">EMBED · :7500</div>
        </div>
        <div className="针脚纹" aria-hidden="true" />
      </header>
      <nav className="横导">
        <div className="导内">
          {链.map(([to, l]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) => (isActive ? "亮" : "")}
            >
              {l}
            </NavLink>
          ))}
        </div>
      </nav>
      <main className="主">
        <Routes>
          <Route path="/" element={<总览台 />} />
          <Route path="/宿主口" element={<宿主口 />} />
          <Route path="/插拔流水" element={<插拔流水 />} />
          <Route path="/枚举树" element={<枚举树 />} />
          <Route path="/描述符本" element={<描述符本 />} />
          <Route path="/接口占位" element={<接口占位 />} />
          <Route path="/热拔账" element={<热拔账 />} />
          <Route path="/枚口核" element={<枚口核 />} />
        </Routes>
      </main>
    </div>
  );
}
