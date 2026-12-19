import { Provider } from "react-redux";
import { store } from "@/app/store";
import { SessionBootstrap } from "@/modules/auth/components/SessionBootstrap";

/** Wrap app with Redux provider */
export function AppProviders({ children }) {
  return (
    <Provider store={store}>
      <SessionBootstrap />
      {children}
    </Provider>
  );
}
