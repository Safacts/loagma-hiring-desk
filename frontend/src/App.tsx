import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ApplicationDetailPage } from "./features/applications/ApplicationDetailPage";
import { ApplicationsPage } from "./features/applications/ApplicationsPage";
import { PipelinePage } from "./features/pipeline/PipelinePage";
import { ApiError } from "./lib/api";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 20_000,
      retry: (failureCount, error) => {
        if (error instanceof ApiError && [400, 404, 409, 422].includes(error.status)) return false;
        return failureCount < 1;
      },
      refetchOnWindowFocus: false,
    },
  },
});

function NotFound() {
  return <div className="not-found"><div className="eyebrow">Loagma Hiring Desk</div><h1>That workspace does not exist.</h1><p>Use the navigation to return to the applications inbox.</p><a className="button button-primary" href="/applications">Back to applications</a></div>;
}

export function App() {
  return <QueryClientProvider client={queryClient}><Routes><Route element={<AppShell />}><Route index element={<Navigate to="/applications" replace />} /><Route path="applications" element={<ApplicationsPage />} /><Route path="applications/:applicationId" element={<ApplicationDetailPage />} /><Route path="pipeline" element={<PipelinePage />} /><Route path="*" element={<NotFound />} /></Route></Routes></QueryClientProvider>;
}
