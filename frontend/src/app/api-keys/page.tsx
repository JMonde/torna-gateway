'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { DashboardLayout } from '@/components/DashboardLayout';
import { api } from '@/lib/api';
import { Key, Plus, Trash2, Copy, Check, BarChart3 } from 'lucide-react';
import { format } from 'date-fns';
import toast from 'react-hot-toast';
import Link from 'next/link';

export default function APIKeysPage() {
  const queryClient = useQueryClient();
  const [showNewKey, setShowNewKey] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const { data: apiKeys, isLoading } = useQuery({
    queryKey: ['apiKeys'],
    queryFn: () => api.listApiKeys(),
  });

  const createKeyMutation = useMutation({
    mutationFn: (name: string) => api.createApiKey({ name }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['apiKeys'] });
      setShowNewKey(false);
      setNewKeyName('');
      toast.success('API key created');
    },
    onError: (error) => {
      toast.error(error.message);
    },
  });

  const revokeKeyMutation = useMutation({
    mutationFn: (keyId: string) => api.revokeApiKey(keyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['apiKeys'] });
      toast.success('API key revoked');
    },
    onError: (error) => {
      toast.error(error.message);
    },
  });

  const handleCreateKey = () => {
    createKeyMutation.mutate(newKeyName || 'New API Key');
  };

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
    toast.success('Copied to clipboard');
  };

  return (
    <DashboardLayout>
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">API Keys</h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Manage your API keys for programmatic access
            </p>
          </div>
          <button
            onClick={() => setShowNewKey(!showNewKey)}
            className="flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
          >
            <Plus className="w-5 h-5 mr-2" />
            New API Key
          </button>
        </div>
      </div>

      {/* New Key Form */}
      {showNewKey && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Create New API Key
          </h2>
          <div className="flex gap-4">
            <input
              type="text"
              value={newKeyName}
              onChange={(e) => setNewKeyName(e.target.value)}
              placeholder="Key name (optional)"
              className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
            <button
              onClick={handleCreateKey}
              disabled={createKeyMutation.isPending}
              className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors"
            >
              {createKeyMutation.isPending ? 'Creating...' : 'Create'}
            </button>
            <button
              onClick={() => setShowNewKey(false)}
              className="px-6 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* API Keys List */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700">
        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
            Your API Keys
          </h2>
        </div>

        {isLoading ? (
          <div className="p-6 text-center text-gray-500">Loading...</div>
        ) : apiKeys?.length === 0 ? (
          <div className="p-6 text-center text-gray-500 dark:text-gray-400">
            <Key className="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p>No API keys yet</p>
            <p className="text-sm mt-2">Create your first API key to get started</p>
          </div>
        ) : (
          <div className="divide-y divide-gray-200 dark:divide-gray-700">
            {apiKeys?.map((key) => (
              <div key={key.id} className="p-6 hover:bg-gray-50 dark:hover:bg-gray-700">
                <div className="flex items-center justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="font-medium text-gray-900 dark:text-white">
                        {key.name || 'Unnamed Key'}
                      </h3>
                      <span
                        className={`px-2 py-1 text-xs rounded-full ${
                          key.is_active
                            ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
                            : 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
                        }`}
                      >
                        {key.is_active ? 'Active' : 'Revoked'}
                      </span>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-500 dark:text-gray-400">
                      <code className="px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded">
                        {key.key_prefix}...
                      </code>
                      <span>Created {format(new Date(key.created_at), 'MMM d, yyyy')}</span>
                      {key.last_used_at && (
                        <span>Last used {format(new Date(key.last_used_at), 'MMM d, yyyy')}</span>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Link
                      href={`/api-keys/${key.id}`}
                      className="p-2 text-gray-500 hover:text-primary-600 transition-colors"
                      title="View usage"
                    >
                      <BarChart3 className="w-5 h-5" />
                    </Link>
                    <button
                      onClick={() => handleCopy(key.id, key.id)}
                      className="p-2 text-gray-500 hover:text-primary-600 transition-colors"
                      title="Copy ID"
                    >
                      {copiedId === key.id ? (
                        <Check className="w-5 h-5" />
                      ) : (
                        <Copy className="w-5 h-5" />
                      )}
                    </button>
                    {key.is_active && (
                      <button
                        onClick={() => revokeKeyMutation.mutate(key.id)}
                        className="p-2 text-gray-500 hover:text-red-600 transition-colors"
                        title="Revoke key"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    )}
                  </div>
                </div>

                {/* Permissions */}
                <div className="mt-4 flex gap-2">
                  {key.permissions.chat && (
                    <span className="px-2 py-1 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300 text-xs rounded">
                      Chat
                    </span>
                  )}
                  {key.permissions.embeddings && (
                    <span className="px-2 py-1 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300 text-xs rounded">
                      Embeddings
                    </span>
                  )}
                  {key.permissions.rag && (
                    <span className="px-2 py-1 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300 text-xs rounded">
                      RAG
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
