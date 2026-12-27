import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldAlert,
  Flame,
  Users2,
  GitMerge,
  BarChart3,
  Cpu,
  ArrowRight,
  Plus,
  Clock,
  Activity,
  CheckCircle2,
  FileCheck2,
  Map
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import SummaryCard from '../../components/dashboard/SummaryCard';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import SectionHeader from '../../components/common/SectionHeader';
import { analyticsService } from '../../services/analyticsService';
import { emergencyService } from '../../services/emergencyService';
import { certificationService } from '../../services/certificationService';
import { auditService } from '../../services/auditService';

export const AdminDashboard = () => {
  const [dashboard, setDashboard] = useState(null);
  const [emergencies, setEmergencies] = useState([]);
  const [pendingCerts, setPendingCerts] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    let active = true;
    const loadCommandCenter = async () => {
      try {
        const [dashRes, emgRes, certRes, auditRes] = await Promise.allSettled([
          analyticsService.getFullDashboardData(),
          emergencyService.getEmergencies(),
          certificationService.getCertifications({ verificationStatus: 'pending' }),
          auditService.getAuditLogs()
        ]);

        if (!active) return;

        if (dashRes.status === 'fulfilled' && dashRes.value) {
          setDashboard(dashRes.value);
        } else {
          setLoadError('Live telemetry unavailable');
        }

        if (emgRes.status === 'fulfilled' && Array.isArray(emgRes.value)) {
          const openList = emgRes.value.filter(
            (e) => e.status !== 'resolved' && e.status !== 'cancelled'
          );
          setEmergencies(openList);
        }

        if (certRes.status === 'fulfilled' && Array.isArray(certRes.value)) {
          setPendingCerts(
            certRes.value.filter((c) => c.verificationStatus === 'pending')
          );
        }

        if (auditRes.status === 'fulfilled' && Array.isArray(auditRes.value)) {
          setAuditLogs(auditRes.value.slice(0, 4));
        }
      } catch (err) {
        if (active) setLoadError(err?.message || 'Unable to load command center data');
      } finally {
        if (active) setLoading(false);
      }
    };

    loadCommandCenter();
    return () => {
      active = false;
    };
  }, []);

  const kpis = dashboard?.kpis;
  const severityList = dashboard?.emergencies?.bySeverity || [];
  const critCount = severityList.find((s) => s.name === 'Critical')?.count ?? 0;
  const highCount = severityList.find((s) => s.name === 'High')?.count ?? 0;
  const modCount = severityList.find((s) => s.name === 'Medium')?.count ?? 0;
  const avgMinutes = dashboard?.response?.avgResponseMinutes;

  return (
    <div>
      {/* Page Header */}
      <PageHeader
        title="Incident Command Center"
        subtitle="Disaster & Emergency Resource Orchestration System"
        badge={
          <Badge variant={emergencies.length > 0 ? 'critical' : 'neutral'}>
            {emergencies.length > 0 ? `${emergencies.length} Active Incidents` : 'Operations Console Ready'}
          </Badge>
        }
        actions={
          <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
            <Link to="/admin/simulations">
              <Button variant="outline" size="sm" icon={<Cpu size={15} />}>
                Run Drill Simulation
              </Button>
            </Link>
            <Link to="/admin/emergencies">
              <Button variant="primary" size="sm" icon={<Plus size={15} />}>
                Create Incident Dispatch
              </Button>
            </Link>
          </div>
        }
      />

      {loadError && !dashboard && (
        <div style={{ marginBottom: 'var(--space-4)', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
          {loadError}. Displaying available live records only.
        </div>
      )}

      {/* 1. SUMMARY CARDS AREA */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: 'var(--space-4)',
          marginBottom: 'var(--space-8)'
        }}
      >
        <SummaryCard
          title="Active Emergencies"
          value={loading ? '...' : String(kpis?.activeEmergencies ?? emergencies.length)}
          subtitle={`${critCount} Critical · ${highCount} High · ${modCount} Medium`}
          icon={<Flame size={20} color="var(--color-critical)" />}
          badge={critCount > 0 ? <Badge variant="critical">Critical</Badge> : null}
        />
        <SummaryCard
          title="Available Volunteers"
          value={loading ? '...' : String(kpis?.availableVolunteers ?? '—')}
          subtitle={`Out of ${kpis?.registeredVolunteers ?? 0} registered responders`}
          icon={<Users2 size={20} />}
          badge={<Badge variant="success">Live</Badge>}
        />
        <SummaryCard
          title="Avg. Response Time"
          value={loading ? '...' : (avgMinutes != null ? `${avgMinutes}m` : 'N/A')}
          subtitle="Measured from live assignments"
          icon={<Clock size={20} />}
        />
        <SummaryCard
          title="Acceptance Rate"
          value={loading ? '...' : (kpis?.responseRate != null ? `${kpis.responseRate}%` : 'N/A')}
          subtitle={`${kpis?.verifiedSkills ?? 0} indexed skill entries`}
          icon={<Activity size={20} />}
          badge={<Badge variant="primary">Telemetry</Badge>}
        />
      </div>

      {/* 2-COLUMN MAIN CONTENT & SECONDARY INFORMATION AREA */}
      <div
        className="admin-dashboard-grid"
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 2fr) minmax(0, 1fr)',
          gap: 'var(--space-8)',
          alignItems: 'start'
        }}
      >
        {/* Left Column: Active Incidents Command Overview */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          <Card>
            <SectionHeader
              title="Active Incidents Under Municipal Monitoring"
              icon={<ShieldAlert size={18} color="var(--color-critical)" />}
              action={
                <Link to="/admin/emergencies">
                  <Button variant="ghost" size="sm" endIcon={<ArrowRight size={14} />}>
                    Manage All
                  </Button>
                </Link>
              }
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              {loading ? (
                <div style={{ padding: 'var(--space-4)', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                  Loading live emergency incidents...
                </div>
              ) : emergencies.length === 0 ? (
                <div style={{ padding: 'var(--space-4)', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                  No active or open emergencies currently reported.
                </div>
              ) : (
                emergencies.slice(0, 5).map((emg) => {
                  const reqSkills = Array.isArray(emg.requirements)
                    ? emg.requirements.map((r) => r.skill).filter(Boolean)
                    : [];
                  const targetCount = Number(emg.requiredVolunteers) || 1;
                  return (
                    <div
                      key={emg.id}
                      style={{
                        padding: 'var(--space-4)',
                        borderRadius: 'var(--radius-md)',
                        background: 'var(--bg-surface-elevated)',
                        border: '1px solid var(--border-subtle)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 'var(--space-3)'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <StatusBadge status={emg.severity} pulse={emg.severity === 'critical'} />
                          <span style={{ fontWeight: 700, fontSize: 'var(--font-base)' }}>{emg.title}</span>
                        </div>
                        <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                          Incident ID: <strong>{emg.id}</strong>
                        </span>
                      </div>

                      <div style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)' }}>
                        Sector Location: <strong>{emg.location || 'Not specified'}</strong> · Status: <strong>{emg.status}</strong>
                      </div>

                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--font-xs)' }}>
                        <span style={{ color: 'var(--text-muted)' }}>Required Headcount:</span>
                        <span style={{ fontWeight: 600 }}>{targetCount} Responders</span>
                      </div>

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'var(--space-1)', flexWrap: 'wrap', gap: '8px' }}>
                        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                          {reqSkills.length > 0 ? reqSkills.map((sk) => (
                            <Badge key={sk} variant="neutral" style={{ fontSize: '10px' }}>
                              {sk}
                            </Badge>
                          )) : (
                            <Badge variant="neutral" style={{ fontSize: '10px' }}>
                              {emg.category || 'General Emergency'}
                            </Badge>
                          )}
                        </div>
                        <div style={{ display: 'flex', gap: '8px' }}>
                          <Link to={`/admin/emergencies/${emg.id}?tab=map`}>
                            <Button variant="outline" size="sm" icon={<Map size={14} />}>
                              Tactical Map
                            </Button>
                          </Link>
                          <Link to="/admin/matching">
                            <Button variant="outline" size="sm" icon={<GitMerge size={14} />}>
                              Dispatch Engine
                            </Button>
                          </Link>
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </Card>

          {/* Activity Area: Incident Operations Audit Log Preview */}
          <Card>
            <SectionHeader
              title="Incident Log & Operation Stream"
              icon={<Activity size={18} />}
              action={
                <Link to="/admin/audit">
                  <Button variant="ghost" size="sm" endIcon={<ArrowRight size={14} />}>
                    Audit Center
                  </Button>
                </Link>
              }
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {auditLogs.length === 0 ? (
                <div style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                  No recent audit events recorded.
                </div>
              ) : (
                auditLogs.map((log) => (
                  <div key={log.id} style={{ display: 'flex', alignItems: 'center', gap: '12px', fontSize: 'var(--font-xs)', padding: 'var(--space-2) 0' }}>
                    <CheckCircle2 size={16} color={log.status === 'Success' ? 'var(--color-success)' : 'var(--color-critical)'} />
                    <span style={{ color: 'var(--text-primary)', flex: 1 }}>
                      <strong>{log.action}</strong> on {log.entity} ({log.entityId}) by {log.actor}
                    </span>
                    <span style={{ color: 'var(--text-muted)' }}>
                      {log.timestamp ? new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
                    </span>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>

        {/* Right Column: Secondary Info (Verification Queue + System Status) */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Verification Queue Summary */}
          <Card>
            <SectionHeader
              title="Verification Queue"
              icon={<FileCheck2 size={18} />}
              action={
                <Link to="/admin/verification-queue">
                  <Badge variant={pendingCerts.length > 0 ? 'warning' : 'neutral'}>
                    {pendingCerts.length} Pending
                  </Badge>
                </Link>
              }
            />
            <p style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-4)' }}>
              Volunteer credentials requiring administrative validation before incident assignment.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginBottom: 'var(--space-4)' }}>
              {pendingCerts.length === 0 ? (
                <div style={{ padding: 'var(--space-3)', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                  No pending credential verifications.
                </div>
              ) : (
                pendingCerts.slice(0, 3).map((cert) => (
                  <div key={cert.id} style={{ padding: 'var(--space-3)', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)' }}>
                    <div style={{ fontWeight: 600, fontSize: 'var(--font-xs)' }}>{cert.volunteerName || 'Volunteer'}</div>
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      {cert.name} · {cert.issuingOrg || 'Issuing Org Unspecified'}
                    </div>
                  </div>
                ))
              )}
            </div>

            <Link to="/admin/verification-queue">
              <Button variant="secondary" size="sm" style={{ width: '100%' }}>
                Process Verification Queue
              </Button>
            </Link>
          </Card>

          {/* Quick Engine Links */}
          <Card>
            <div style={{ fontSize: 'var(--font-sm)', fontWeight: 700, marginBottom: 'var(--space-3)' }}>
              Command Quick Actions
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
              <Link to="/admin/matching" style={{ textDecoration: 'none' }}>
                <Button variant="outline" size="sm" style={{ width: '100%', justifyContent: 'flex-start' }} icon={<GitMerge size={16} />}>
                  Skill Matching Engine
                </Button>
              </Link>
              <Link to="/admin/analytics" style={{ textDecoration: 'none' }}>
                <Button variant="outline" size="sm" style={{ width: '100%', justifyContent: 'flex-start' }} icon={<BarChart3 size={16} />}>
                  Readiness Analytics
                </Button>
              </Link>
              <Link to="/admin/simulations" style={{ textDecoration: 'none' }}>
                <Button variant="outline" size="sm" style={{ width: '100%', justifyContent: 'flex-start' }} icon={<Cpu size={16} />}>
                  Disaster Simulator
                </Button>
              </Link>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default AdminDashboard;
