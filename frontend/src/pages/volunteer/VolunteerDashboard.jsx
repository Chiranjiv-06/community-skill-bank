import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Zap,
  Flame,
  Clock,
  ArrowRight,
  AlertTriangle,
  CheckCircle,
  Bell,
  Calendar,
  ShieldCheck,
  MapPin,
  ClipboardList
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import SummaryCard from '../../components/dashboard/SummaryCard';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import StatusBadge from '../../components/common/StatusBadge';
import Button from '../../components/common/Button';
import SectionHeader from '../../components/common/SectionHeader';
import { useAuth } from '../../context/AuthContext';
import { analyticsService } from '../../services/analyticsService';
import { emergencyService } from '../../services/emergencyService';
import { notificationService } from '../../services/notificationService';
import { communityService } from '../../services/communityService';

export const VolunteerDashboard = () => {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [emergencies, setEmergencies] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    const fetchDashboardData = async () => {
      try {
        const [analyticsRes, emergenciesRes, notifsRes, activitiesRes] = await Promise.allSettled([
          analyticsService.getMyVolunteerAnalytics(),
          emergencyService.getEmergencies(),
          notificationService.getNotifications(),
          communityService.getActivities()
        ]);

        if (isMounted) {
          if (analyticsRes.status === 'fulfilled') setAnalytics(analyticsRes.value);
          if (emergenciesRes.status === 'fulfilled') {
            const list = Array.isArray(emergenciesRes.value) ? emergenciesRes.value : emergenciesRes.value?.items || [];
            setEmergencies(list);
          }
          if (notifsRes.status === 'fulfilled') {
            const notifList = Array.isArray(notifsRes.value) ? notifsRes.value : notifsRes.value?.items || [];
            setNotifications(notifList.slice(0, 3));
          }
          if (activitiesRes.status === 'fulfilled') {
            const actList = Array.isArray(activitiesRes.value) ? activitiesRes.value : activitiesRes.value?.items || [];
            setActivities(actList.slice(0, 3));
          }
        }
      } catch (err) {
        console.error('[VolunteerDashboard] Error loading dashboard data:', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchDashboardData();
    return () => {
      isMounted = false;
    };
  }, []);

  const openEmergencies = emergencies.filter(e => e.status !== 'resolved' && e.status !== 'cancelled');

  return (
    <div>
      {/* Page Header */}
      <PageHeader
        title={`Welcome back, ${user?.name || 'Responder'}`}
        subtitle={`Volunteer Readiness Console — Operational Status: ${user?.status === 'active' || user?.is_active ? 'High Readiness' : 'Inactive'}`}
        badge={<StatusBadge status={user?.status || 'active'} label={user?.status === 'active' ? 'Available for Deployment' : (user?.status || 'Active')} />}
        actions={
          <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
            <Link to="/volunteer/assignments">
              <Button variant="outline" size="sm" icon={<ClipboardList size={15} />}>
                My Assignments
              </Button>
            </Link>
            <Link to="/volunteer/report-emergency">
              <Button variant="danger" size="sm" icon={<AlertTriangle size={15} />}>
                Report Incident
              </Button>
            </Link>
            <Link to="/volunteer/skills">
              <Button variant="primary" size="sm" icon={<Zap size={15} />}>
                Update Skills
              </Button>
            </Link>
          </div>
        }
      />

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
          title="Verified Skills"
          value={analytics ? String(analytics?.skills?.verified ?? analytics?.verified_skills ?? 0) : (loading ? '...' : '0')}
          subtitle={`Total Registered: ${analytics?.skills?.total ?? analytics?.total_skills ?? 0}`}
          icon={<Zap size={20} />}
          badge={(analytics?.skills?.verified ?? analytics?.verified_skills ?? 0) > 0 ? <Badge variant="success">Verified</Badge> : null}
        />
        <SummaryCard
          title="Incident Alerts"
          value={String(openEmergencies.length)}
          subtitle={openEmergencies.length > 0 ? `${openEmergencies.length} Open Incidents` : 'No active alerts'}
          icon={<Flame size={20} />}
          badge={openEmergencies.some(e => e.severity === 'critical') ? <Badge variant="critical">Urgent</Badge> : null}
        />
        <SummaryCard
          title="Responses Logged"
          value={String(analytics?.assignments?.completed ?? analytics?.completed_assignments ?? 0)}
          subtitle={`${analytics?.assignments?.active ?? analytics?.active_assignments ?? 0} active in progress`}
          icon={<CheckCircle size={20} />}
        />
        <SummaryCard
          title="Resilience Hours"
          value={`${analytics?.trust?.total_verified_hours ?? analytics?.total_field_hours ?? 0}h`}
          subtitle="Verified field contribution total"
          icon={<Clock size={20} />}
        />
      </div>

      {/* 2-COLUMN MAIN CONTENT & SECONDARY INFORMATION AREA */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 2fr) minmax(0, 1fr)',
          gap: 'var(--space-8)',
          alignItems: 'start'
        }}
      >
        {/* Left Column: Main Active Incidents & Responses */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          <Card>
            <SectionHeader
              title="Active Incidents Requiring Your Verified Skills"
              icon={<Flame size={18} />}
              action={
                <Link to="/volunteer/emergencies">
                  <Button variant="ghost" size="sm" endIcon={<ArrowRight size={14} />}>
                    View All
                  </Button>
                </Link>
              }
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              {openEmergencies.length === 0 ? (
                <div style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)', fontSize: 'var(--font-sm)' }}>
                  No active incidents currently requiring deployment in your sector.
                </div>
              ) : (
                openEmergencies.slice(0, 3).map((emergency) => (
                  <div
                    key={emergency.id}
                    style={{
                      padding: 'var(--space-4)',
                      borderRadius: 'var(--radius-md)',
                      background: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 'var(--space-2)'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <StatusBadge status={emergency.severity || 'medium'} pulse={emergency.severity === 'critical'} />
                        <span style={{ fontWeight: 700, fontSize: 'var(--font-sm)' }}>{emergency.title}</span>
                      </div>
                      <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                        Status: {emergency.status}
                      </span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: 'var(--font-xs)', color: 'var(--text-secondary)' }}>
                      <MapPin size={13} color="var(--color-primary)" />
                      <span>{emergency.location || 'Location not specified'}</span>
                    </div>

                    {emergency.requiredSkills && Array.isArray(emergency.requiredSkills) && emergency.requiredSkills.length > 0 && (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                        {emergency.requiredSkills.map((sk) => (
                          <Badge key={sk} variant="neutral" style={{ fontSize: '10px' }}>
                            {sk}
                          </Badge>
                        ))}
                      </div>
                    )}

                    <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 'var(--space-2)' }}>
                      <Link to="/volunteer/emergencies">
                        <Button variant="outline" size="sm">
                          View Details
                        </Button>
                      </Link>
                    </div>
                  </div>
                ))
              )}
            </div>
          </Card>

          {/* Activity Area: Upcoming Community Drills */}
          <Card>
            <SectionHeader
              title="Community Preparedness Activities"
              icon={<Calendar size={18} />}
              action={
                <Link to="/volunteer/activities">
                  <Button variant="ghost" size="sm" endIcon={<ArrowRight size={14} />}>
                    Calendar
                  </Button>
                </Link>
              }
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {activities.length === 0 ? (
                <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>
                  No upcoming community preparedness activities scheduled.
                </div>
              ) : (
                activities.map((activity) => (
                  <div
                    key={activity.id}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: 'var(--space-3)',
                      borderRadius: 'var(--radius-md)',
                      background: 'var(--bg-surface-elevated)'
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: 'var(--font-sm)' }}>{activity.title}</div>
                      <div style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                        {activity.date || 'TBD'} · {activity.location || 'Sector TBD'}
                      </div>
                    </div>
                    <Badge variant="primary">
                      {activity.participantCount ?? activity.registeredCount ?? 0} Joined
                    </Badge>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>

        {/* Right Column: Secondary Info (Passport + Notifications) */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Skill Passport Summary */}
          <Card style={{ border: '1px solid var(--border-highlight)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: 'var(--space-3)' }}>
              <ShieldCheck size={20} color="var(--color-primary)" />
              <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700 }}>Digital Skill Passport</h3>
            </div>
            <p style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-4)' }}>
              Server-verified digital credential badge issued to your account for field authorization.
            </p>

            <div
              style={{
                background: 'var(--bg-surface-elevated)',
                padding: 'var(--space-4)',
                borderRadius: 'var(--radius-md)',
                display: 'flex',
                flexDirection: 'column',
                gap: 'var(--space-2)',
                marginBottom: 'var(--space-4)'
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--font-xs)' }}>
                <span style={{ color: 'var(--text-muted)' }}>Passport ID:</span>
                <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                  {user?.id ? `PASSPORT-${String(user.id).padStart(4, '0')}` : 'Not available'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--font-xs)' }}>
                <span style={{ color: 'var(--text-muted)' }}>Trust Rating:</span>
                <span style={{ fontWeight: 700, color: 'var(--color-success)' }}>
                  {analytics?.trust?.average_rating !== null && analytics?.trust?.average_rating !== undefined
                    ? `${analytics.trust.average_rating}/5.0 (${analytics.trust.reliability_tier || 'Verified'})`
                    : (analytics?.trust_score !== null && analytics?.trust_score !== undefined
                      ? `${analytics.trust_score}% Verified`
                      : 'Pending Evaluation')}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--font-xs)' }}>
                <span style={{ color: 'var(--text-muted)' }}>Status:</span>
                <Badge variant={user?.status === 'active' ? 'success' : 'neutral'} style={{ fontSize: '10px' }}>
                  {user?.status === 'active' ? 'Active Cleared' : (user?.status || 'Active')}
                </Badge>
              </div>
            </div>

            <Link to="/volunteer/skill-passport">
              <Button variant="secondary" size="sm" style={{ width: '100%' }}>
                View Full Skill Passport
              </Button>
            </Link>
          </Card>

          {/* Notification Area */}
          <Card>
            <SectionHeader
              title="Recent Dispatches"
              icon={<Bell size={18} />}
              action={
                <Link to="/volunteer/notifications">
                  <Button variant="ghost" size="sm">
                    All
                  </Button>
                </Link>
              }
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {notifications.length === 0 ? (
                <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>
                  No recent dispatches or notifications.
                </div>
              ) : (
                notifications.map((notif) => (
                  <div
                    key={notif.id}
                    style={{
                      padding: 'var(--space-3)',
                      borderRadius: 'var(--radius-md)',
                      background: 'var(--bg-surface-elevated)',
                      borderLeft: `3px solid ${notif.type === 'critical' ? 'var(--color-critical)' : 'var(--color-success)'}`
                    }}
                  >
                    <div style={{ fontSize: 'var(--font-xs)', fontWeight: 700, color: 'var(--text-primary)' }}>
                      {notif.title}
                    </div>
                    <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                      {notif.message}
                    </p>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default VolunteerDashboard;
