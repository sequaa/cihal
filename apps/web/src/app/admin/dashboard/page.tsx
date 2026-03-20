"use client";

import { useState, useEffect, useCallback } from "react";

interface YoutubeChannel {
  id: number;
  channelId: string;
  handle: string;
  channelName: string;
  lastSyncTime: string | null;
  isActive: boolean;
  createdAt: string;
}

interface QueueStatus {
  workerState: string;
  totalPending: number;
  details: {
    channel: number;
    indexing: number;
    question: number;
    evaluation: number;
  };
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080";

export default function YoutubeDashboard() {
  const [channels, setChannels] = useState<YoutubeChannel[]>([]);
  const [queueStatus, setQueueStatus] = useState<QueueStatus | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Form states
  const [channelId, setChannelId] = useState("");
  const [handle, setHandle] = useState("");
  const [channelName, setChannelName] = useState("");

  const fetchChannels = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/v1/admin/youtube-channels`);
      if (res.ok) {
        const data = await res.json();
        setChannels(data);
      }
    } catch (err) {
      console.error("Failed to fetch channels:", err);
    }
  }, []);

  const fetchQueueStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/v1/admin/queue-status`);
      if (res.ok) {
        const data = await res.json();
        setQueueStatus(data);
      }
    } catch (err) {
      console.error("Failed to fetch queue status:", err);
    }
  }, []);

  const triggerMockExtraction = async () => {
    setExtracting(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/admin/questions/extract-mock-exams`, {
        method: "POST"
      });
      if (res.ok) {
        const data = await res.json();
        setSuccess(`Successfully enqueued ${data.data.enqueuedCount} extraction jobs!`);
        fetchQueueStatus();
      } else {
        setError("Failed to trigger mock exam extraction.");
      }
    } catch (err) {
      setError("Network error triggering extraction.");
    } finally {
      setExtracting(false);
    }
  };

  const submitChannel = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!channelId.trim() || !handle.trim() || !channelName.trim()) return;

    setSubmitting(true);
    setError(null);
    setSuccess(null);

    try {
      const res = await fetch(`${API_BASE}/api/v1/admin/youtube-channels`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
            channelId: channelId.trim(),
            handle: handle.trim(),
            channelName: channelName.trim()
        }),
      });
      if (res.ok) {
        setChannelId("");
        setHandle("");
        setChannelName("");
        setSuccess("Channel registered successfully!");
        fetchChannels();
      } else {
        const errData = await res.text();
        setError(errData || "Failed to add channel");
      }
    } catch (err) {
      setError("Failed to add channel. Network Error.");
    } finally {
      setSubmitting(false);
    }
  };

  const toggleStatus = async (id: number, currentStatus: boolean) => {
    try {
      await fetch(`${API_BASE}/api/v1/admin/youtube-channels/${id}/status?isActive=${!currentStatus}`, {
        method: "PATCH"
      });
      fetchChannels();
    } catch (err) {
      console.error("Failed to update status", err);
    }
  };

  useEffect(() => {
    fetchChannels();
    fetchQueueStatus();

    const interval = setInterval(() => {
      fetchQueueStatus();
    }, 5000); // Polling queue status every 5 seconds

    return () => clearInterval(interval);
  }, [fetchChannels, fetchQueueStatus]);

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return "Never";
    return new Date(dateStr).toLocaleString();
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900">
            Dashboard
          </h1>
          
          <div className="flex gap-4">
            <button
               onClick={triggerMockExtraction}
               disabled={extracting}
               className="px-6 py-2 bg-purple-600 text-white font-bold rounded-lg hover:bg-purple-700 disabled:opacity-50 transition-colors shadow-sm"
            >
              {extracting ? "Processing..." : "Extract All Mock Exams"}
            </button>
          </div>
        </div>

        {/* Status Messages */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6 shadow-sm">
            {error}
          </div>
        )}
        {success && (
          <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-lg mb-6 shadow-sm">
            {success}
          </div>
        )}

        {/* Queue Stats Component */}
        {queueStatus && (
          <div className="space-y-4 mb-8">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <StatCard 
                label="Worker State" 
                value={queueStatus.workerState} 
                color={queueStatus.workerState === "PROCESSING" ? "blue" : "gray"} 
              />
              <StatCard 
                label="Total Pending Tasks" 
                value={queueStatus.totalPending.toString()} 
                color={queueStatus.totalPending > 0 ? "yellow" : "green"} 
              />
            </div>
            
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard 
                label="Channel Queue" 
                value={queueStatus.details.channel.toString()} 
                color="gray"
                size="small"
              />
              <StatCard 
                label="Indexing Queue" 
                value={queueStatus.details.indexing.toString()} 
                color="gray"
                size="small"
              />
              <StatCard 
                label="Question Queue" 
                value={queueStatus.details.question.toString()} 
                color="gray"
                size="small"
              />
              <StatCard 
                label="Evaluation Queue" 
                value={queueStatus.details.evaluation.toString()} 
                color="gray"
                size="small"
              />
            </div>
          </div>
        )}

        {/* Add Channel Form */}
        <div className="bg-white rounded-lg shadow p-6 mb-8 border border-gray-200">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Register New Channel</h2>
          <form onSubmit={submitChannel} className="flex flex-col md:flex-row gap-4">
            <input
              type="text"
              value={channelId}
              onChange={(e) => setChannelId(e.target.value)}
              placeholder="Channel ID (e.g. UC_x5XG1OV2P6uZZ5FSM9Ttw)"
              className="flex-1 px-4 py-2 text-gray-900 placeholder-gray-500 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <input
              type="text"
              value={handle}
              onChange={(e) => setHandle(e.target.value)}
              placeholder="Handle (e.g. @OpicNojam)"
              className="flex-1 px-4 py-2 text-gray-900 placeholder-gray-500 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <input
              type="text"
              value={channelName}
              onChange={(e) => setChannelName(e.target.value)}
              placeholder="Display Name (e.g. 오픽노잼)"
              className="flex-1 px-4 py-2 text-gray-900 placeholder-gray-500 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <button
              type="submit"
              disabled={submitting || !channelId || !handle || !channelName}
              className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap"
            >
              {submitting ? "Registering..." : "Add Channel"}
            </button>
          </form>
          {error && <p className="mt-2 text-red-600 text-sm">{error}</p>}
        </div>

        {/* Channels Table */}
        <div className="bg-white rounded-lg shadow overflow-hidden border border-gray-200">
          <div className="px-6 py-4 border-b border-gray-300 bg-gray-50">
            <h2 className="text-xl font-bold text-gray-900">Registered Channels</h2>
            <p className="text-sm font-medium text-gray-700 mt-1">Active channels will be scraped automatically by the scheduler.</p>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-100 border-b border-gray-300">
                <tr>
                  <th className="px-6 py-3 text-left text-sm font-bold text-gray-900 uppercase tracking-wider">
                    Channel Info
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-bold text-gray-900 uppercase tracking-wider">
                    Handle Identifier
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-bold text-gray-900 uppercase tracking-wider">
                    Scraping Status
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-bold text-gray-900 uppercase tracking-wider">
                    Last Successfully Synced
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-bold text-gray-900 uppercase tracking-wider">
                    Registered On
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {channels.map((channel) => (
                  <tr key={channel.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex flex-col">
                        <span className="text-base font-bold text-gray-900">{channel.channelName}</span>
                        <span className="text-sm font-medium text-gray-700 font-mono mt-1">{channel.channelId}</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className="text-sm text-blue-600 hover:underline cursor-pointer">
                        {channel.handle}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                       <button
                         onClick={() => toggleStatus(channel.id, channel.isActive)}
                         className={`px-3 py-1 inline-flex text-xs leading-5 font-semibold rounded-full shadow-sm transition-colors ${
                           channel.isActive
                             ? "bg-green-100 text-green-800 hover:bg-red-100 hover:text-red-800"
                             : "bg-gray-100 text-gray-800 hover:bg-green-100 hover:text-green-800"
                         }`}
                         title="Click to toggle active status"
                       >
                         {channel.isActive ? "Active (Click to Pause)" : "Paused (Click to Resume)"}
                       </button>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-800">
                      {formatDate(channel.lastSyncTime)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-700">
                      {formatDate(channel.createdAt)}
                    </td>
                  </tr>
                ))}
                {channels.length === 0 && (
                  <tr>
                    <td
                      colSpan={5}
                      className="px-6 py-12 text-center text-gray-700 font-medium flex flex-col items-center"
                    >
                      <svg className="w-12 h-12 text-gray-400 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"></path>
                      </svg>
                      No YouTube channels registered yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  color,
  size = "normal",
}: {
  label: string;
  value: string;
  color: "yellow" | "blue" | "green" | "red" | "gray";
  size?: "normal" | "small";
}) {
  const colorClasses = {
    yellow: "bg-yellow-50 border-yellow-200 text-yellow-700",
    blue: "bg-blue-50 border-blue-200 text-blue-700",
    green: "bg-green-50 border-green-200 text-green-700",
    red: "bg-red-50 border-red-200 text-red-700",
    gray: "bg-gray-50 border-gray-200 text-gray-700",
  };

  const paddingClass = size === "small" ? "p-3" : "p-6";
  const valueSizeClass = size === "small" ? "text-2xl" : "text-4xl";
  const labelSizeClass = size === "small" ? "text-xs" : "text-sm";

  return (
    <div className={`rounded-lg border-2 ${paddingClass} shadow-sm transition-all ${colorClasses[color]}`}>
      <div className={`${valueSizeClass} font-extrabold tracking-tight text-gray-900`}>{value}</div>
      <div className={`${labelSizeClass} font-bold opacity-100 mt-1 uppercase tracking-wider text-gray-800`}>{label}</div>
    </div>
  );
}
