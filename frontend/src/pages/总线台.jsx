import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";

const 列 = [
  ["总线键", "总线键"],
  ["板号", "板号"],
  ["租约板号", "租约板号"],
  ["总线名", "总线名"],
  ["协议", "协议"],
  ["占用态", "占用态"],
  ["持有租约", "持有租约"],
  ["冻结", "冻结"],
  ["更新时", "更新时"],
];

export default function 总线台() {
  const [rows, setRows] = useState([]);
  const reload = () => 取("/总线台").then(setRows);
  useEffect(() => { reload(); }, []);
  const 前缀 = (键) => String(键).split(":", 1)[0];
  const 串线 = (r) =>
    r.占用态 === "占用" && (!r.租约板号 || r.租约板号 !== 前缀(r.总线键));
  return (
    <div>
      <h1 className="题">总线台</h1>
      <p className="述">
        板号与租约板号分列。占用行的板号前缀、租约板字段必须逐字符对拍；
        邻板摘要进入本板占用行即整行判红。只看板号字段，不比租约号字符串。
      </p>
      <div className="行"><button className="次" onClick={reload}>刷新</button></div>
      {!rows.length ? <p className="空">暂无行</p> : (
        <div className="表壳">
          <table className="表">
            <thead>
              <tr>
                {列.map(([k, l]) => <th key={k}>{l}</th>)}
                <th>串线核</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const 红 = 串线(r);
                return (
                  <tr key={r.总线键} className={红 ? "串线行红" : undefined}>
                    {列.map(([k]) => <td key={k}>{String(r[k] ?? "")}</td>)}
                    <td>{红 ? "红·跨板串线" : r.占用态 === "占用" ? "绿·本板" : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
