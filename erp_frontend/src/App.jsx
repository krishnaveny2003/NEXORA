import { AppProviders } from "@/app/providers";
import { AppRouter } from "@/app/router";

/** Root application component */
export default function App() {
  return (
    <AppProviders>
      <AppRouter />
    </AppProviders>
  );
}
