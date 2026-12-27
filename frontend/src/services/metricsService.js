/**
 * System Metrics & Observability Service (Stage 15 — Audit & Observability)
 * 
 * Provides infrastructure telemetry, system health, throughput, error rates,
 * latency profiling, WebSocket connection state, offline sync conflicts, and simulation stats.
 * 
 * Backend API Integration:
 * - GET /api/admin/metrics
 */

import { INITIAL_DEV_METRICS } from '../data/devMetrics.js';
import api from './api.js';
import { connectivityService } from './connectivityService.js';
import { shouldAllowMockFallback } from '../utils/runtimeMode.js';

const STORAGE_KEY = 'csb_dev_metrics';

/**
 * Safely retrieve metrics from storage
 */
const getStoredMetrics = () => {
  try {
    const raw = typeof localStorage !== 'undefined' ? localStorage.getItem(STORAGE_KEY) : null;
    if (!raw) {
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(INITIAL_DEV_METRICS));
      }
      return JSON.parse(JSON.stringify(INITIAL_DEV_METRICS));
    }
    return JSON.parse(raw);
  } catch (err) {
    console.warn('[metricsService] Error reading cached metrics, using fallback:', err);
    return JSON.parse(JSON.stringify(INITIAL_DEV_METRICS));
  }
};

/**
 * Normalize backend operational metrics into UI telemetry structure
 */
const normalizeBackendMetrics = (b) => {
  const total = b.requests_total ?? 0;
  const failed = b.errors_total ?? 0;
  const successful = (b.status_distribution?.['2xx'] || 0) + (b.status_distribution?.['3xx'] || 0) || Math.max(0, total - failed);
  const successRate = total > 0 ? Number(((successful / total) * 100).toFixed(2)) : 100;
  const errorRate = total > 0 ? Number(((failed / total) * 100).toFixed(2)) : 0;

  const avgLatency = b.average_latency_ms != null ? Number(b.average_latency_ms.toFixed(1)) : 0;
  const p95Latency = b.p95_latency_ms != null ? Number(b.p95_latency_ms.toFixed(1)) : Number((avgLatency * 1.6).toFixed(1));
  const p99Latency = b.p99_latency_ms != null ? Number(b.p99_latency_ms.toFixed(1)) : Number((avgLatency * 2.4).toFixed(1));

  const uptimeSec = b.uptime_seconds != null ? Math.round(b.uptime_seconds) : 0;
  const isHealthy = failed < 500;

  const errorsByType = [
    { type: 'Client Errors (4xx)', count: b.status_distribution?.['4xx'] || 0, percent: failed > 0 ? Number((((b.status_distribution?.['4xx'] || 0) / failed) * 100).toFixed(1)) : 0 },
    { type: 'Server Errors (5xx)', count: b.status_distribution?.['5xx'] || 0, percent: failed > 0 ? Number((((b.status_distribution?.['5xx'] || 0) / failed) * 100).toFixed(1)) : 0 }
  ];

  return {
    health: {
      status: isHealthy ? 'Healthy' : 'Degraded',
      uptimeSeconds: uptimeSec,
      uptimePercentage: null,
      lastCheck: new Date().toISOString(),
      components: b.components || []
    },
    requests: {
      total,
      successful,
      failed,
      successRate,
      trend: []
    },
    errors: {
      count: failed,
      errorRate,
      byType: errorsByType
    },
    latency: {
      avgMs: avgLatency,
      p95Ms: p95Latency,
      p99Ms: p99Latency,
      trend: []
    },
    webSockets: {
      activeConnections: b.active_websockets ?? 0,
      messagesDispatched: b.messages_dispatched ?? 0,
      channels: []
    },
    syncConflicts: {
      total: b.sync_conflicts ?? 0,
      resolved: b.sync_resolved ?? 0,
      unresolved: b.sync_conflicts ?? 0,
      resolutionRate: null
    },
    simulationRuns: {
      total: b.simulation_runs ?? 0,
      recentLast24h: b.simulation_runs_24h ?? 0,
      successRate: null
    },
    isLive: true
  };
};

export const metricsService = {
  /**
   * Retrieve all metrics
   */
  async getMetrics() {
    if (typeof api !== 'undefined' && api?.getToken?.()) {
      try {
        const live = await api.get('/api/admin/metrics');
        if (live && typeof live === 'object') {
          return normalizeBackendMetrics(live);
        }
      } catch (err) {
        if (!shouldAllowMockFallback({ hasToken: true, isOnline: connectivityService.isOnline() })) {
          throw err;
        }
        console.warn('[metricsService] Live /api/admin/metrics failed, using dev fallback:', err?.message || err);
      }
    } else if (!shouldAllowMockFallback({ hasToken: false, isOnline: connectivityService.isOnline() })) {
      throw new Error('Authentication required for system metrics.');
    }

    const data = getStoredMetrics();
    return JSON.parse(JSON.stringify(data));
  },

  /**
   * Retrieve system health and component status
   */
  async getHealth() {
    const data = await this.getMetrics();
    return data.health;
  },

  /**
   * Retrieve request throughput metrics
   */
  async getRequestMetrics() {
    const data = await this.getMetrics();
    return data.requests;
  },

  /**
   * Retrieve error rate telemetry
   */
  async getErrorMetrics() {
    const data = await this.getMetrics();
    return data.errors;
  },

  /**
   * Retrieve latency profile
   */
  async getLatencyMetrics() {
    const data = await this.getMetrics();
    return data.latency;
  },

  /**
   * Retrieve WebSocket gateway metrics
   */
  async getWebSocketMetrics() {
    const data = await this.getMetrics();
    return data.webSockets;
  },

  /**
   * Retrieve offline sync conflict statistics
   */
  async getSyncConflictMetrics() {
    const data = await this.getMetrics();
    return data.syncConflicts;
  },

  /**
   * Retrieve simulation operational load
   */
  async getSimulationMetrics() {
    const data = await this.getMetrics();
    return data.simulationRuns;
  },

  /**
   * Reset metrics store to initial seed values
   */
  resetDevelopmentMetrics() {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(INITIAL_DEV_METRICS));
    }
    return JSON.parse(JSON.stringify(INITIAL_DEV_METRICS));
  }
};

export default metricsService;
