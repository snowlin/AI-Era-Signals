"use client";

import { createContext, useContext, useReducer } from "react";
import type { DataSourceMeta } from "@/lib/api";

export type AppState = {
  dataSource: DataSourceMeta;
  reviewSubmittingIds: number[];
  reviewError: string | null;
  globalNotice: string | null;
};

type AppAction =
  | { type: "dataSourceUpdated"; payload: DataSourceMeta }
  | { type: "reviewSubmissionStarted"; payload: number }
  | { type: "reviewSubmissionFinished"; payload: number }
  | { type: "reviewSubmissionFailed"; payload: string }
  | { type: "globalNoticeSet"; payload: string }
  | { type: "globalNoticeCleared" };

const initialState: AppState = {
  dataSource: {
    sourceMode: "fallback",
    backendStatus: "unreachable",
    apiBaseUrl: "unknown"
  },
  reviewSubmittingIds: [],
  reviewError: null,
  globalNotice: null
};

function appStoreReducer(state: AppState, action: AppAction): AppState {
  switch (action.type) {
    case "dataSourceUpdated":
      return {
        ...state,
        dataSource: action.payload
      };
    case "reviewSubmissionStarted":
      return {
        ...state,
        reviewSubmittingIds: [...new Set([...state.reviewSubmittingIds, action.payload])],
        reviewError: null
      };
    case "reviewSubmissionFinished":
      return {
        ...state,
        reviewSubmittingIds: state.reviewSubmittingIds.filter((id) => id !== action.payload)
      };
    case "reviewSubmissionFailed":
      return {
        ...state,
        reviewError: action.payload
      };
    case "globalNoticeSet":
      return {
        ...state,
        globalNotice: action.payload
      };
    case "globalNoticeCleared":
      return {
        ...state,
        globalNotice: null
      };
    default:
      return state;
  }
}

const AppStoreContext = createContext<AppState | null>(null);
const AppDispatchContext = createContext<React.Dispatch<AppAction> | null>(null);

export function AppStoreProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(appStoreReducer, initialState);

  return (
    <AppStoreContext.Provider value={state}>
      <AppDispatchContext.Provider value={dispatch}>{children}</AppDispatchContext.Provider>
    </AppStoreContext.Provider>
  );
}

export function useAppStore(): AppState {
  const state = useContext(AppStoreContext);
  if (!state) {
    throw new Error("useAppStore must be used inside AppStoreProvider");
  }
  return state;
}

export function useAppDispatch(): React.Dispatch<AppAction> {
  const dispatch = useContext(AppDispatchContext);
  if (!dispatch) {
    throw new Error("useAppDispatch must be used inside AppStoreProvider");
  }
  return dispatch;
}
