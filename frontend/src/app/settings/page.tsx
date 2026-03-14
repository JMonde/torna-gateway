'use client';

import { useQuery } from '@tanstack/react-query';
import { DashboardLayout } from '@/components/DashboardLayout';
import { api } from '@/lib/api';
import { Activity, Server, Database, Cpu } from 'lucide-react';
import { format } from 'date-fns';

export default function SettingsPage() {
  const { data: systemStatus, isLoading } = useQuery({
    queryKey: ['systemStatus'],
    queryFn: () => api.getSystemStatus(),
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: () => api.healthCheck(),
    refetchInterval: 10000,
  });

  const { data: user } = useQuery({
    queryKey: ['user'],
    queryFn: () => api.getCurrentUser(),
  });

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'up':
      case 'healthy':
        return 'text-green-500';
      case 'degraded':
        return 'text-yellow-500';
      case 'down':
      case 'unhealthy':
        return 'text-red-500';
      default:
        return 'text-gray-500';
    }
  };

  const getStatusBg = (status: string) => {
    switch (status) {
      case 'up':
      case 'healthy':
        return 'bg-green-100 dark:bg-green-900/20';
      case 'degraded':
        return 'bg-yellow-100 dark:bg-yellow-900/20';
      case 'down':
      case 'unhealthy':
        return 'bg-red-100 dark:bg-red-900/20';
      default:
        return 'bg-gray-100 dark:bg-gray-700';
    }
  };

  return (
    <DashboardLayout>
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Settings</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          System status and account settings
        </p>
      </div>

      {/* System Status */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 mb-8">
        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
            System Status
          </h2>
        </div>

        {isLoading ? (
          <div className="p-6 text-center text-gray-500">Loading...</div>
        ) : (
          <div className="p-6">
            {/* Overall Status */}
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center gap-3">
                <Activity className={`w-6 h-6 ${getStatusColor(systemStatus?.status || '')}`} />
                <span className="text-lg font-medium text-gray-900 dark:text-white">
                  Overall Status
                </span>
              </div>
              <span
                className={`px-3 py-1 rounded-full text-sm font-medium capitalize ${getStatusBg(
                  systemStatus?.status || ''
                )} ${getStatusColor(systemStatus?.status || '')}`}
              >
                {systemStatus?.status}
              </span>
            </div>

            {/* Services Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {/* API Service */}
              <div className="p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                <div className="flex items-center gap-2 mb-2">
                  <Server className="w-5 h-5 text-gray-500" />
                  <span className="font-medium text-gray-900 dark:text-white">API Service</span>
                </div>
                <div className="flex items-center justify-between">
                  <span
                    className={`text-sm capitalize ${getStatusColor(
                      systemStatus?.api_service.status || ''
                    )}`}
                  >
                    {systemStatus?.api_service.status}
                  </span>
                  <span className="text-sm text-gray-500">
                    {systemStatus?.api_service.latency_ms}ms
                  </span>
                </div>
              </div>

              {/* Queue */}
              <div className="p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                <div className="flex items-center gap-2 mb-2">
                  <Database className="w-5 h-5 text-gray-500" />
                  <span className="font-medium text-gray-900 dark:text-white">Queue</span>
                </div>
                <div className="flex items-center justify-between">
                  <span
                    className={`text-sm capitalize ${getStatusColor(
                      systemStatus?.queue.status || ''
                    )}`}
                  >
                    {systemStatus?.queue.status}
                  </span>
                  <span className="text-sm text-gray-500">
                    {systemStatus?.queue.latency_ms}ms
                  </span>
                </div>
              </div>

              {/* Inference */}
              <div className="p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                <div className="flex items-center gap-2 mb-2">
                  <Cpu className="w-5 h-5 text-gray-500" />
                  <span className="font-medium text-gray-900 dark:text-white">Inference</span>
                </div>
                <div className="flex items-center justify-between">
                  <span
                    className={`text-sm capitalize ${getStatusColor(
                      systemStatus?.inference.status || ''
                    )}`}
                  >
                    {systemStatus?.inference.status}
                  </span>
                  <span className="text-sm text-gray-500">
                    {systemStatus?.inference.latency_ms}ms
                  </span>
                </div>
              </div>

              {/* Vector DB */}
              <div className="p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                <div className="flex items-center gap-2 mb-2">
                  <Database className="w-5 h-5 text-gray-500" />
                  <span className="font-medium text-gray-900 dark:text-white">Vector DB</span>
                </div>
                <div className="flex items-center justify-between">
                  <span
                    className={`text-sm capitalize ${getStatusColor(
                      systemStatus?.vector_db.status || ''
                    )}`}
                  >
                    {systemStatus?.vector_db.status}
                  </span>
                  <span className="text-sm text-gray-500">
                    {systemStatus?.vector_db.latency_ms}ms
                  </span>
                </div>
              </div>
            </div>

            {/* GPU Workers */}
            {systemStatus?.gpu_workers && systemStatus.gpu_workers.length > 0 && (
              <div className="mt-6">
                <h3 className="font-medium text-gray-900 dark:text-white mb-3">GPU Workers</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {systemStatus.gpu_workers.map((worker) => (
                    <div
                      key={worker.worker_id}
                      className="p-4 border border-gray-200 dark:border-gray-700 rounded-lg"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium text-gray-900 dark:text-white">
                          {worker.worker_id}
                        </span>
                        <span
                          className={`text-sm capitalize ${getStatusColor(worker.status)}`}
                        >
                          {worker.status}
                        </span>
                      </div>
                      <div className="space-y-1 text-sm text-gray-500">
                        <div className="flex justify-between">
                          <span>Model:</span>
                          <span className="text-gray-900 dark:text-white">
                            {worker.model_loaded || 'None'}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span>Memory:</span>
                          <span className="text-gray-900 dark:text-white">
                            {(worker.gpu_memory_used / 1024).toFixed(1)} /{' '}
                            {(worker.gpu_memory_total / 1024).toFixed(1)} GB
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span>Queue:</span>
                          <span className="text-gray-900 dark:text-white">
                            {worker.queue_size} jobs
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Account Info */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700">
        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
            Account Information
          </h2>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="text-sm text-gray-500 dark:text-gray-400">Email</label>
            <p className="text-gray-900 dark:text-white">{user?.email}</p>
          </div>
          <div>
            <label className="text-sm text-gray-500 dark:text-gray-400">Role</label>
            <p className="text-gray-900 dark:text-white capitalize">{user?.role}</p>
          </div>
          <div>
            <label className="text-sm text-gray-500 dark:text-gray-400">Member Since</label>
            <p className="text-gray-900 dark:text-white">
              {user?.created_at ? format(new Date(user.created_at), 'MMMM d, yyyy') : 'N/A'}
            </p>
          </div>
          <div>
            <label className="text-sm text-gray-500 dark:text-gray-400">API Version</label>
            <p className="text-gray-900 dark:text-white">{health?.version || '0.1.0'}</p>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
