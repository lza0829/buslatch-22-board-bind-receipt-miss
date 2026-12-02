import React from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import 入口 from "./pages/入口.jsx";
import 板卡册 from "./pages/板卡册.jsx";
import 外设册 from "./pages/外设册.jsx";
import 总线台 from "./pages/总线台.jsx";
import 会话廊 from "./pages/会话廊.jsx";
import 租约簿 from "./pages/租约簿.jsx";
import 冲突账 from "./pages/冲突账.jsx";
import 总线验 from "./pages/总线验.jsx";
import 页绑定回执 from "./pages/绑定回执.jsx";

const 链 = [
  ["/", "入口"],
  ["/板卡册", "板卡册"],
  ["/外设册", "外设册"],
  ["/总线台", "总线台"],
  ["/会话廊", "会话廊"],
  ["/租约簿", "租约簿"],
  ["/冲突账", "冲突账"],
  ["/总线验", "总线验"],
  ["/绑定回执", "绑定回执核证"],
];

export default function App() {
  return (
    <div className="壳">
      <header className="顶栏">
        <div className="顶内">
          <div className="牌">
            <div className="牌英">Buslatch · Embedded Bus</div>
            <h1 className="牌名">总线闩</h1>
          </div>
          <p className="牌骨">
            占线与板号证据同票：总线键前缀、租约板号、板卡册前缀逐字符对拍。跨板写入失败闭；剪证后再占整拒；占用不得挂邻板租约。
          </p>
          <div className="牌脚">EMBED · :7400</div>
        </div>
        <div className="总线纹" aria-hidden="true" />
      </header>
      <nav className="横导">
        <div className="导内">
          {链.map(([to, l]) => (
            <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "亮" : "")}>
              {l}
            </NavLink>
          ))}
        </div>
      </nav>
      <main className="主">
        <Routes>
          <Route path="/" element={<入口 />} />
          <Route path="/板卡册" element={<板卡册 />} />
          <Route path="/外设册" element={<外设册 />} />
          <Route path="/总线台" element={<总线台 />} />
          <Route path="/会话廊" element={<会话廊 />} />
          <Route path="/租约簿" element={<租约簿 />} />
          <Route path="/冲突账" element={<冲突账 />} />
          <Route path="/总线验" element={<总线验 />} />
          <Route path="/绑定回执" element={<页绑定回执 />} />
        </Routes>
      </main>
    </div>
  );
}
