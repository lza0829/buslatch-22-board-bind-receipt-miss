import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";

const 动作 = [
  ["/演示/复位", "复位"],
  ["/演示/占线", "正例·本板占线"],
  ["/演示/邻板贴入", "负例·邻板租约贴入"],
  ["/演示/剪证再占", "负例·剪证再占"],
  ["/演示/借邻板租约", "负例·借邻板租约"],
  ["/演示/拉起幽灵", "负例·拉起幽灵占用"],
];

export default function 入口() {
  const [ov, setOv] = useState(null);
  const [err, setErr] = useState("");
  const [末次, set末次] = useState(null);
  const reload = () => 取("/总览").then(setOv).catch((e) => setErr(String(e.message || e)));
  useEffect(() => { reload(); }, []);
  const 跑 = (path) => {
    setErr("");
    递(path)
      .then((r) => { set末次({ path, r }); return reload(); })
      .catch((e) => { setErr(String(e.message || e)); reload(); });
  };
  return (
    <div>
      <section className="入口英雄">
        <h1 className="巨">总线闩</h1>
        <p className="辅">
          占线与板号证据同票：总线键前缀、租约板号、板卡册前缀逐字符对拍。
          剪证后再占整拒；邻板摘要进入本板占用行整笔判红；跨板写入失败闭。
        </p>
      </section>
      <h2 className="题">操作台</h2>
      <p className="述">正例本板占线应绿；邻板贴入、剪证再占、借邻板租约必须红。</p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        {动作.map(([path, l]) => (
          <button key={path} className={path === "/演示/占线" ? "主钮" : "次"} onClick={() => 跑(path)}>
            {l}
          </button>
        ))}
        <button className="次" onClick={reload}>刷新总览</button>
      </div>
      {末次 && (
        <pre className="码">{末次.path}{"\n"}{JSON.stringify(末次.r, null, 2)}</pre>
      )}
      {ov && (
        <div className="格">
          {Object.entries(ov).map(([k, v]) => (
            <div className="格项" key={k}><b>{String(v)}</b><span>{k}</span></div>
          ))}
        </div>
      )}
    </div>
  );
}
