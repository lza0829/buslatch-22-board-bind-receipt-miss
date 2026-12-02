import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

const 列 = ["板号", "名", "前缀", "入册时"];

export default function 板卡册() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [板号, set板号] = useState("板甲");
  const [新前缀, set新前缀] = useState("板乙");
  const reload = () => 取("/板卡册").then(setRows);
  useEffect(() => { reload(); }, []);
  const 改 = () => {
    setErr("");
    递("/板卡册/改前缀", { 板号, 新前缀 })
      .then(reload)
      .catch((e) => setErr(String(e.message || e)));
  };
  const 红 = (r) => !r.前缀 || r.前缀 !== r.板号;
  return (
    <div>
      <h1 className="题">板卡册</h1>
      <p className="述">
        已入册板卡。甲乙两行并存时前缀必须与租约板号逐字符一致；
        板前缀手改整拒，前缀由板号派生。
      </p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <input value={板号} onChange={(e) => set板号(e.target.value)} />
        <input value={新前缀} onChange={(e) => set新前缀(e.target.value)} />
        <button className="次" onClick={改}>手改前缀（应整拒）</button>
        <button className="次" onClick={reload}>刷新</button>
      </div>
      {!rows.length ? <p className="空">暂无行</p> : (
        <div className="表壳">
          <table className="表">
            <thead>
              <tr>{列.map((k) => <th key={k}>{k}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.板号} className={红(r) ? "串线行红" : undefined}>
                  {列.map((k) => <td key={k}>{String(r[k] ?? "")}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
