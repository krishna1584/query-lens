import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { ResultsProvider } from "./hooks/useResults";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <ResultsProvider>
        <App />
      </ResultsProvider>
    </BrowserRouter>
  </StrictMode>,
);
