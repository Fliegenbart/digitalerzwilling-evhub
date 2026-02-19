import React from "react";
import { createRoot } from "react-dom/client";
import HiLPro from "../hil-stage1.jsx";

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Missing #root element");
}

createRoot(rootElement).render(
  <React.StrictMode>
    <HiLPro />
  </React.StrictMode>
);
