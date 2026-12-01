import React from "react";
import TablePage from "./TablePage.jsx";

export default function 宿主口() {
  return (
    <TablePage
      title="宿主口"
      desc="宿主 USB 口册。空 / 有树 / 忙 / 忙拔。"
      path="/api/宿主口"
    />
  );
}
