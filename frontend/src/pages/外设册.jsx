import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

const 列 = ["外设号", "板号", "总线键", "名", "地址摘要", "入册时"];

export default function 外设册() {
  const [rows, setRows] = useState([]);
  useEffect(() => { 取("/外设册").then(setRows); }, []);
  return (
    <div>
      <h1 className="题">外设册</h1>
      <p className="述">
        外设挂接总线键与板号。开会话以外设号为入口，外设板号必须与总线键前缀同票。
      </p>
      <Table rows={rows} cols={列} />
    </div>
  );
}
