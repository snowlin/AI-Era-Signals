"use client";

import { useEffect } from "react";
import type { DataSourceMeta } from "@/lib/api";
import { useAppDispatch, useAppStore } from "@/lib/store";

type DataSourceStatusProps = Partial<DataSourceMeta>;

function backendLabel(status: DataSourceMeta["backendStatus"]): string {
  return status === "ok" ? "OK" : status;
}

function sourceLabel(mode: DataSourceMeta["sourceMode"]): string {
  return mode === "backend" ? "Real backend data" : "Local fallback data";
}

function isDataSourceDebugEnabled() {
  return process.env.NEXT_PUBLIC_DEBUG_DATA_SOURCE === "true" || process.env.NEXT_PUBLIC_DEBUG === "true";
}

export function DataSourceStatus({ sourceMode, backendStatus, apiBaseUrl }: DataSourceStatusProps) {
  const appState = useAppStore();
  const dispatch = useAppDispatch();
  const dataSource: DataSourceMeta = {
    sourceMode: sourceMode ?? appState.dataSource.sourceMode,
    backendStatus: backendStatus ?? appState.dataSource.backendStatus,
    apiBaseUrl: apiBaseUrl ?? appState.dataSource.apiBaseUrl
  };

  useEffect(() => {
    dispatch({
      type: "dataSourceUpdated",
      payload: dataSource
    });
  }, [dataSource.apiBaseUrl, dataSource.backendStatus, dataSource.sourceMode, dispatch]);

  if (!isDataSourceDebugEnabled()) {
    return null;
  }

  return (
    <section className={`data-source-status source-${dataSource.sourceMode}`} aria-label="Data source status">
      <span>
        <strong>Backend</strong>
        {backendLabel(dataSource.backendStatus)}
      </span>
      <span>
        <strong>Source</strong>
        {sourceLabel(dataSource.sourceMode)}
      </span>
      <span>
        <strong>API</strong>
        {dataSource.apiBaseUrl}
      </span>
    </section>
  );
}
