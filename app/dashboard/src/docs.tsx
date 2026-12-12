import React from "react";
import ReactDOM from "react-dom/client";
import "@fontsource-variable/hanken-grotesk/wght.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";
import { Docs } from "./pages/Docs";
import "./index.css";

// The setup guide, built with the landing page (npm run build:landing) and served at docs/.
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <Docs />
  </React.StrictMode>
);
