import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

const 列 = ["冲突号", "总线键", "败方会话", "胜出租约", "错码", "差异键", "记时"];

export default function 冲突账() {
  const [rows, setRows] = useState([]);
  const reload = () => 取("/冲突账").then(setRows);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">冲突账</h1>
      <p className="述">
        争线失败闭落账。跨板串线的差异键只记邻板号，可回翻定位串入来源。
      </p>
      <div className="行"><button className="次" onClick={reload}>刷新</button></div>
      <Table rows={rows} cols={列} />
    </div>
  );
}
