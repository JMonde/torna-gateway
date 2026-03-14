/**
 * TypeScript types for Torna Gateway frontend
 */

// Authentication
export interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: 'user' | 'admin';
  is_active: boolean;
  created_at: string;
}

export interface JWTToken {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in: number;
}

export interface UserProfile extends User {
  api_keys_count: number;
}

// API Keys
export interface APIKeyPermissions {
  chat: boolean;
  embeddings: boolean;
  rag: boolean;
}

export interface APIKey {
  id: string;
  key_prefix: string;
  name: string | null;
  permissions: Record<string, boolean>;
  rate_limit_per_minute: number;
  rate_limit_per_day: number;
  is_active: boolean;
  expires_at: string | null;
  last_used_at: string | null;
  created_at: string;
}

export interface APIKeyCreate {
  name?: string;
  permissions?: APIKeyPermissions;
  rate_limit_per_minute?: number;
  rate_limit_per_day?: number;
  expires_at?: string;
}

export interface APIKeyUsage {
  api_key_id: string;
  key_prefix: string;
  total_requests: number;
  total_tokens: number;
  total_cost: number;
  requests_today: number;
  tokens_today: number;
  last_used_at: string | null;
}

// Models
export interface ModelCapabilities {
  streaming?: boolean;
  function_calling?: boolean;
  vision?: boolean;
  fine_tuning?: boolean;
}

export interface Model {
  id: string;
  model_id: string;
  display_name: string;
  provider: string;
  model_type: 'chat' | 'embedding' | 'completion';
  context_length: number;
  input_cost_per_1k_tokens: number | null;
  output_cost_per_1k_tokens: number | null;
  is_active: boolean;
  is_default: boolean;
  capabilities: ModelCapabilities;
  created_at: string;
}

export interface ModelList {
  object: 'list';
  data: Model[];
}

// Chat
export interface ChatMessage {
  role: 'system' | 'user' | 'assistant' | 'function';
  content: string | null;
  name?: string;
}

export interface ChatCompletionRequest {
  model: string;
  messages: ChatMessage[];
  temperature?: number;
  top_p?: number;
  max_tokens?: number;
  stream?: boolean;
  stop?: string | string[];
  presence_penalty?: number;
  frequency_penalty?: number;
  user?: string;
}

export interface UsageInfo {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface ChatCompletionChoice {
  index: number;
  message: ChatMessage;
  finish_reason: string | null;
}

export interface ChatCompletionResponse {
  id: string;
  object: 'chat.completion';
  created: number;
  model: string;
  choices: ChatCompletionChoice[];
  usage: UsageInfo;
}

export interface ChatMessageDelta {
  role?: string;
  content?: string | null;
}

export interface ChatCompletionChunkChoice {
  index: number;
  delta: ChatMessageDelta;
  finish_reason: string | null;
}

export interface ChatCompletionChunk {
  id: string;
  object: 'chat.completion.chunk';
  created: number;
  model: string;
  choices: ChatCompletionChunkChoice[];
  usage?: UsageInfo;
}

// Embeddings
export interface EmbeddingRequest {
  model: string;
  input: string | string[];
  encoding_format?: 'float' | 'base64';
  user?: string;
}

export interface EmbeddingData {
  object: 'embedding';
  index: number;
  embedding: number[];
}

export interface EmbeddingResponse {
  object: 'list';
  data: EmbeddingData[];
  model: string;
  usage: UsageInfo;
}

// Documents
export interface Document {
  id: string;
  filename: string;
  file_size: number;
  mime_type: string;
  status: 'pending' | 'processing' | 'ready' | 'error';
  metadata: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentList {
  object: 'list';
  data: Document[];
  total: number;
}

// RAG
export interface RAGSource {
  document_id: string;
  filename: string;
  content: string;
  score: number;
}

export interface RAGQueryRequest {
  query: string;
  model: string;
  document_ids?: string[];
  top_k?: number;
  temperature?: number;
  max_tokens?: number;
}

export interface RAGQueryResponse {
  answer: string;
  sources: RAGSource[];
  model: string;
  usage: UsageInfo;
}

// Usage
export interface UsageStats {
  date: string;
  model_id: string;
  tokens_input: number;
  tokens_output: number;
  tokens_total: number;
  cost_usd: number;
  request_count: number;
}

export interface UsageByModel {
  model_id: string;
  tokens_total: number;
  cost_usd: number;
  request_count: number;
}

export interface UsageSummary {
  total_tokens: number;
  total_cost: number;
  total_requests: number;
  by_model: UsageByModel[];
  by_day: UsageStats[];
}

// Billing
export interface CostEstimate {
  model: string;
  tokens_input: number;
  tokens_output: number;
  estimated_cost: number;
  currency: string;
}

export interface ProviderPricing {
  provider_name: string;
  model_pattern: string;
  input_cost_per_1k: number;
  output_cost_per_1k: number;
  currency: string;
  effective_from: string;
  effective_to: string | null;
}

// System
export interface ServiceStatus {
  status: 'up' | 'down' | 'degraded';
  latency_ms?: number;
  last_check: string;
}

export interface GPUWorkerStatus {
  worker_id: string;
  status: 'idle' | 'busy' | 'error';
  model_loaded: string | null;
  gpu_memory_used: number;
  gpu_memory_total: number;
  queue_size: number;
}

export interface SystemStatus {
  status: 'healthy' | 'degraded' | 'unhealthy';
  api_service: ServiceStatus;
  queue: ServiceStatus;
  inference: ServiceStatus;
  vector_db: ServiceStatus;
  gpu_workers: GPUWorkerStatus[];
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
}

// Error responses
export interface APIError {
  type: string;
  message: string;
  [key: string]: unknown;
}

export interface ErrorResponse {
  error: APIError;
}
