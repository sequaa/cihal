"use client";

import { useState, useEffect, useCallback } from "react";

interface ModelStatus {
  llm_loaded: boolean;
  llm_model: string | null;
  embeddings_loaded: boolean;
  embedding_model: string | null;
  memory: {
    process_gb: number;
    system_available_gb: number;
    is_critical: boolean;
  };
  idle_seconds: number;
}

const AI_API_BASE =
  process.env.NEXT_PUBLIC_AI_API_URL || "http://localhost:8000";

export default function AIMonitorDashboard() {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const fetchStatus = useCallback(async () => {
    try {
      const res = await fetch(`${AI_API_BASE}/api/v1/status`);
      if (!res.ok) throw new Error("Failed to fetch status");
      const data = await res.json();
      setStatus(data);
      setError(null);
    } catch {
      setError("AI 서버에 연결할 수 없습니다");
      setStatus(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const unloadModels = async () => {
    setActionLoading(true);
    try {
      const res = await fetch(`${AI_API_BASE}/api/v1/models/unload`, {
        method: "POST",
      });
      if (!res.ok) throw new Error("Failed to unload models");
      await fetchStatus();
    } catch {
      setError("모델 언로드에 실패했습니다");
    } finally {
      setActionLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 3000);
    return () => clearInterval(interval);
  }, [fetchStatus]);

  const formatIdleTime = (seconds: number) => {
    if (seconds < 60) return `${Math.floor(seconds)}초`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}분`;
    return `${Math.floor(seconds / 3600)}시간 ${Math.floor((seconds % 3600) / 60)}분`;
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900">
            AI Server Monitor
          </h1>
          <div className="flex items-center gap-4">
            <span
              className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${
                status
                  ? "bg-green-100 text-green-800"
                  : "bg-red-100 text-red-800"
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full mr-2 ${
                  status ? "bg-green-500" : "bg-red-500"
                }`}
              />
              {status ? "Online" : "Offline"}
            </span>
          </div>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-center py-12 text-gray-500">Loading...</div>
        ) : status ? (
          <>
            {/* Memory Stats */}
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <h2 className="text-lg font-semibold mb-4">Memory Usage</h2>
              <div className="grid grid-cols-2 gap-6">
                <div>
                  <div className="text-sm text-gray-500 mb-1">
                    Process Memory
                  </div>
                  <div className="text-3xl font-bold text-gray-900">
                    {status.memory.process_gb.toFixed(2)} GB
                  </div>
                </div>
                <div>
                  <div className="text-sm text-gray-500 mb-1">
                    System Available
                  </div>
                  <div className="text-3xl font-bold text-gray-900">
                    {status.memory.system_available_gb.toFixed(2)} GB
                  </div>
                </div>
              </div>
              {status.memory.is_critical && (
                <div className="mt-4 bg-red-50 border border-red-200 text-red-700 px-4 py-2 rounded">
                  Warning: Memory usage is critical!
                </div>
              )}
              <div className="mt-4">
                <div className="flex justify-between text-sm text-gray-500 mb-1">
                  <span>Memory Pressure</span>
                  <span>
                    {(
                      (status.memory.process_gb /
                        (status.memory.process_gb +
                          status.memory.system_available_gb)) *
                      100
                    ).toFixed(1)}
                    %
                  </span>
                </div>
                <div className="bg-gray-200 rounded-full h-3">
                  <div
                    className={`h-3 rounded-full transition-all duration-300 ${
                      status.memory.is_critical ? "bg-red-500" : "bg-blue-500"
                    }`}
                    style={{
                      width: `${Math.min(
                        (status.memory.process_gb /
                          (status.memory.process_gb +
                            status.memory.system_available_gb)) *
                          100,
                        100
                      )}%`,
                    }}
                  />
                </div>
              </div>
            </div>

            {/* Models */}
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold">Loaded Models</h2>
                <button
                  onClick={unloadModels}
                  disabled={
                    actionLoading ||
                    (!status.llm_loaded && !status.embeddings_loaded)
                  }
                  className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
                >
                  {actionLoading ? "Unloading..." : "Unload All"}
                </button>
              </div>

              <div className="space-y-4">
                {/* LLM */}
                <div className="border rounded-lg p-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium">LLM (Qwen3)</span>
                        <span
                          className={`px-2 py-0.5 text-xs rounded-full ${
                            status.llm_loaded
                              ? "bg-green-100 text-green-800"
                              : "bg-gray-100 text-gray-600"
                          }`}
                        >
                          {status.llm_loaded ? "Loaded" : "Not Loaded"}
                        </span>
                      </div>
                      {status.llm_model && (
                        <div className="text-sm text-gray-500 mt-1 font-mono">
                          {status.llm_model}
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* Embeddings */}
                <div className="border rounded-lg p-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium">Embeddings (BGE-M3)</span>
                        <span
                          className={`px-2 py-0.5 text-xs rounded-full ${
                            status.embeddings_loaded
                              ? "bg-green-100 text-green-800"
                              : "bg-gray-100 text-gray-600"
                          }`}
                        >
                          {status.embeddings_loaded ? "Loaded" : "Not Loaded"}
                        </span>
                      </div>
                      {status.embedding_model && (
                        <div className="text-sm text-gray-500 mt-1 font-mono">
                          {status.embedding_model}
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* Whisper */}
                <div className="border rounded-lg p-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium">Whisper (STT)</span>
                        <span className="px-2 py-0.5 text-xs rounded-full bg-gray-100 text-gray-600">
                          On-demand
                        </span>
                      </div>
                      <div className="text-sm text-gray-500 mt-1">
                        Loaded per request, auto-unloads after use
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Server Info */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-4">Server Info</h2>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-500">API Endpoint</span>
                  <div className="font-mono">{AI_API_BASE}</div>
                </div>
                <div>
                  <span className="text-gray-500">Idle Time</span>
                  <div>{formatIdleTime(status.idle_seconds)}</div>
                </div>
              </div>
            </div>
          </>
        ) : (
          <div className="bg-white rounded-lg shadow p-12 text-center">
            <div className="text-gray-400 mb-4">
              <svg
                className="w-16 h-16 mx-auto"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              AI Server Offline
            </h3>
            <p className="text-gray-500 mb-4">
              서버가 실행 중이지 않거나 연결할 수 없습니다.
            </p>
            <code className="text-sm bg-gray-100 px-3 py-2 rounded block">
              cd backend/ai && uv run uvicorn main:app --reload --port 8000
            </code>
          </div>
        )}
      </div>
    </div>
  );
}
