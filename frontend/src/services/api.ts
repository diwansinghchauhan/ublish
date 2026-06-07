// API base URL - connects to backend gateway
const API_BASE_URL = 'http://127.0.0.1:8000';

export interface HealthResponse {
  status: string;
  [key: string]: unknown;
}

export interface Event {
  id: string;
  timestamp: string;
  camera: string;
  type: string;
  confidence?: number;
  details?: Record<string, unknown>;
}

export interface Camera {
  id: string;
  name: string;
  location?: string;
  status?: string;
}

export interface ModuleInfo {
  name: string;
  displayName: string;
  route: string;
  status?: string;
  health?: HealthResponse;
}

export interface ModuleFolder {
  name: string;
  path: string;
  exists: boolean;
  scripts?: string[];
  scriptCount?: number;
  artifacts?: string[];
}

export interface ModulesResponse {
  modules: ModuleInfo[];
  folders: ModuleFolder[];
}

// Generic fetch wrapper
async function fetchApi<T>(endpoint: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`);
  if (!response.ok) {
    throw new Error(`API Error: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

// Health check
export async function getHealth(): Promise<HealthResponse> {
  return fetchApi<HealthResponse>('/health');
}

// Get all modules
export async function getModules(): Promise<ModulesResponse> {
  return fetchApi<ModulesResponse>('/api/modules');
}

// Get module folders
export async function getModuleFolders(): Promise<{ folders: ModuleFolder[] }> {
  return fetchApi<{ folders: ModuleFolder[] }>('/api/modules/folders');
}

// Module-specific endpoints
const moduleEndpoints = {
  helmet: '/api/helmet',
  'fire-smoke': '/api/fire-smoke',
  intrusion: '/api/intrusion',
  speed: '/api/speed',
  violence: '/api/violence',
} as const;

export type ModuleType = keyof typeof moduleEndpoints;

export function getModuleHealth(module: ModuleType): Promise<HealthResponse> {
  return fetchApi<HealthResponse>(`${moduleEndpoints[module]}/health`);
}

export function getModuleEvents(module: ModuleType): Promise<{ events: Event[] }> {
  return fetchApi<{ events: Event[] }>(`${moduleEndpoints[module]}/events`);
}

export function getModuleCameras(module: ModuleType): Promise<{ cameras: Camera[] }> {
  return fetchApi<{ cameras: Camera[] }>(`${moduleEndpoints[module]}/cameras`);
}

// =====================
// Snapshot API
// =====================

export interface Snapshot {
  filename: string;
  path: string;
  size: number;
  modified: number;
}

export interface SnapshotsResponse {
  module: string;
  snapshots: Snapshot[];
  count: number;
}

export interface LatestSnapshotResponse {
  module: string;
  latest: Snapshot | null;
}

// Map module keys to API module keys
const snapshotModuleMap: Record<ModuleType, string> = {
  helmet: 'helmet',
  'fire-smoke': 'fire_smoke',
  intrusion: 'intrusion',
  speed: 'speed',
  violence: 'violence',
};

export function getModuleSnapshots(module: ModuleType): Promise<SnapshotsResponse> {
  const apiModule = snapshotModuleMap[module];
  return fetchApi<SnapshotsResponse>(`/api/snapshots/${apiModule}/snapshots`);
}

export function getModuleLatestSnapshot(module: ModuleType): Promise<LatestSnapshotResponse> {
  const apiModule = snapshotModuleMap[module];
  return fetchApi<LatestSnapshotResponse>(`/api/snapshots/${apiModule}/snapshots-latest`);
}

// Crowd violence snapshots (separate from main violence)
export async function getCrowdViolenceSnapshots(): Promise<SnapshotsResponse> {
  return fetchApi<SnapshotsResponse>('/api/snapshots/violence/crowd-snapshots');
}

export async function getCrowdViolenceLatestSnapshot(): Promise<LatestSnapshotResponse> {
  return fetchApi<LatestSnapshotResponse>('/api/snapshots/violence/crowd-snapshots-latest');
}
