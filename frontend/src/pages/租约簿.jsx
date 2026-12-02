import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

const 列 = ["租约号", "总线键", "板号", "持有会话", "世代", "态", "开时", "释时"];

export default function 租约簿() {
  const [rows, setRows] = useState([]);
  useEffect(() => { 取("/租约簿").then(setRows); }, []);
  return (
    <div>
      <h1 className="题">租约簿</h1>
      <p className="述">
        每条租约独立记录板号字段，与总线键前缀逐字符对拍；
        禁借邻板租约号，板号不符即跨板串线。
      </p>
      <Table rows={rows} cols={列} />
    </div>
  );
}
