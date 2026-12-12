import React from "react";
import ReactDOM from "react-dom/client";
import "@fontsource-variable/hanken-grotesk/wght.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";
import { Landing } from "./pages/Landing";
import "./index.css";

// The public page, built on its own (npm run build:landing) and hosted on GitHub Pages.
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <Landing />
  </React.StrictMode>
);
