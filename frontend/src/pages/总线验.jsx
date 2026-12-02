import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";

export default function 总线验() {
  const [v, setV] = useState(null);
  const reload = () => 取("/总线验").then(setV);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">总线验</h1>
      <p className="述">
        占用态、开会话、有效租约三方同票，并按总线键交回板号、租约板号、核对位。
        剪证后再串与本板正例分册断言，跨板串线错码与核对位同屏。
      </p>
      <div className="行"><button className="次" onClick={reload}>重新核证</button></div>
      {v && (
        <>
          <p className={v.核对位 ? "通" : "断"}>{v.核对位 ? "核对位通过" : "核对位失败"}</p>
          <div className="行">
            <span className={v.错码 ? "断" : "通"}>错码：{v.错码 || "无"}</span>
          </div>
          <div className="格">
            <div className="格项"><b>{v.占用总线数}</b><span>占用总线数</span></div>
            <div className="格项"><b>{v.开会话数}</b><span>开会话数</span></div>
            <div className="格项"><b>{v.有效租约数}</b><span>有效租约数</span></div>
          </div>
          {!!v.问题?.length && <pre className="码">{v.问题.join("\n")}</pre>}
          {!!v.总线?.length && (
            <>
              <h2 className="题">按总线键交回</h2>
              <div className="表壳">
                <table className="表">
                  <thead>
                    <tr>
                      {["总线键", "板号", "租约板号", "租约簿板号", "占用态", "核对位", "问题"].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {v.总线.map((b) => (
                      <tr key={b.总线键} className={b.核对位 ? undefined : "串线行红"}>
                        <td>{b.总线键}</td>
                        <td>{b.板号}</td>
                        <td>{b.租约板号}</td>
                        <td>{b.租约簿板号}</td>
                        <td>{b.占用态}</td>
                        <td>{b.核对位 ? "通过" : "失败"}</td>
                        <td>{b.问题.join("；")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
