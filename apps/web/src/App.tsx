import { useQuery } from "@tanstack/react-query";
import { LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { currentUser } from "./api/client";
import { EditorPage } from "./pages/EditorPage";
import { LibraryPage } from "./pages/LibraryPage";
import { SignInPage } from "./pages/SignInPage";

function RequireUser({ children }: { children: ReactNode }) {
  const me = useQuery({ queryKey: ["me"], queryFn: currentUser });
  if (me.isLoading) {
    return (
      <p className="shell save-status">
        <LoaderCircle className="spin" aria-hidden="true" />
        Loading…
      </p>
    );
  }
  if (me.isError) {
    return <Navigate to="/sign-in" replace />;
  }
  return children;
}

export function App() {
  return (
    <Routes>
      <Route path="/sign-in" element={<SignInPage />} />
      <Route
        path="/"
        element={
          <RequireUser>
            <LibraryPage />
          </RequireUser>
        }
      />
      <Route
        path="/documents/:id"
        element={
          <RequireUser>
            <EditorPage />
          </RequireUser>
        }
      />
    </Routes>
  );
}
