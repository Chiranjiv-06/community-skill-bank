import React, { useState, useEffect } from 'react';
import {
  BarChart3,
  Award,
  Zap,
  GraduationCap,
  Activity,
  Clock,
  ShieldCheck,
  HeartHandshake,
  CheckCircle,
  AlertCircle,
  RefreshCw,
  TrendingUp,
  MapPin,
  Flame
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import LoadingState from '../../components/states/LoadingState';
import EmptyState from '../../components/states/EmptyState';
import { useAuth } from '../../context/AuthContext';
import analyticsService from '../../services/analyticsService';
import { assignmentService } from '../../services/assignmentService';

export const VolunteerAnalyticsPage = () => {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [assignments, setAssignments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchVolunteerAnalytics = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [analyticsData, assignmentsData] = await Promise.all([
        analyticsService.getMyVolunteerAnalytics().catch((err) => {
          console.warn('[VolunteerAnalyticsPage] Error loading analytics:', err);
          return null;
        }),
        assignmentService.getAssignmentsForVolunteer(user?.id).catch((err) => {
          console.warn('[VolunteerAnalyticsPage] Error loading assignments:', err);
          return [];
        })
      ]);

      setAnalytics(analyticsData);
      setAssignments(assignmentsData || []);
    } catch (err) {
      console.error('[VolunteerAnalyticsPage] Failed to load data:', err);
      setError('Unable to load volunteer performance telemetry.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchVolunteerAnalytics();
  }, [user?.id]);

  if (isLoading) {
    return <LoadingState message="Aggregating volunteer operational telemetry..." minHeight="380px" />;
  }

  const completedAssignments = assignments.filter((a) => a.status === 'completed');
  const activeAssignments = assignments.filter((a) => ['assigned', 'accepted', 'in_progress'].includes(a.status));

  // Safe real metrics
  const totalSkills = analytics?.skills?.total ?? 0;
  const verifiedSkills = analytics?.skills?.verified ?? 0;
  const totalCerts = analytics?.certifications?.total ?? 0;
  const verifiedCerts = analytics?.certifications?.verified ?? 0;
  const completedTraining = analytics?.training?.completed ?? 0;
  const trainingHours = analytics?.training?.total_hours ?? 0;
  const completedMissions = analytics?.trust?.completed_missions ?? completedAssignments.length;
  const totalVerifiedHours = analytics?.trust?.total_verified_hours ?? 0;
  const reliabilityTier = analytics?.trust?.reliability_tier || 'Registered Volunteer';
  const averageRating = analytics?.trust?.average_rating;
  const communityHours = analytics?.community?.community_hours ?? 0;
  const totalActivities = analytics?.community?.total_activities ?? 0;

  return (
    <div style={{ maxWidth: '1100px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Page Header */}
      <PageHeader
        title="Volunteer Analytics"
        subtitle="Personal operational telemetry tracking verified readiness, disaster deployments, community hours, and field trust metrics."
        icon={<BarChart3 size={24} color="var(--color-primary)" />}
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={fetchVolunteerAnalytics}
            icon={<RefreshCw size={14} />}
          >
            Refresh Telemetry
          </Button>
        }
      />

      {error && (
        <div
          style={{
            padding: 'var(--space-4)',
            background: 'var(--color-critical-bg)',
            border: '1px solid var(--color-critical-border)',
            borderRadius: 'var(--radius-md)',
            color: 'var(--color-critical)',
            display: 'flex',
            alignItems: 'center',
            gap: 'var(--space-3)'
          }}
        >
          <AlertCircle size={20} />
          <span>{error}</span>
        </div>
      )}

      {/* 1. KEY OPERATIONAL READINESS METRICS */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: 'var(--space-4)'
        }}
      >
        <Card style={{ padding: 'var(--space-4)', borderLeft: '4px solid var(--color-primary)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
              Field Deployments
            </span>
            <Activity size={18} color="var(--color-primary)" />
          </div>
          <div style={{ fontSize: 'var(--font-2xl)', fontWeight: 700, color: 'var(--text-primary)' }}>
            {completedMissions}
          </div>
          <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
            {activeAssignments.length > 0 ? `${activeAssignments.length} active deployment in progress` : 'No active incident deployments'}
          </span>
        </Card>

        <Card style={{ padding: 'var(--space-4)', borderLeft: '4px solid var(--color-success)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
              Verified Service Hours
            </span>
            <Clock size={18} color="var(--color-success)" />
          </div>
          <div style={{ fontSize: 'var(--font-2xl)', fontWeight: 700, color: 'var(--text-primary)' }}>
            {totalVerifiedHours} hrs
          </div>
          <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
            Includes field missions & certified exercises
          </span>
        </Card>

        <Card style={{ padding: 'var(--space-4)', borderLeft: '4px solid var(--color-info)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
              Credentials & Certs
            </span>
            <Award size={18} color="var(--color-info)" />
          </div>
          <div style={{ fontSize: 'var(--font-2xl)', fontWeight: 700, color: 'var(--text-primary)' }}>
            {verifiedCerts}
          </div>
          <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
            {totalCerts > 0 ? `${verifiedCerts} verified of ${totalCerts} on record` : 'No credentials logged'}
          </span>
        </Card>

        <Card style={{ padding: 'var(--space-4)', borderLeft: '4px solid var(--color-warning)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
              Reliability Tier
            </span>
            <ShieldCheck size={18} color="var(--color-warning)" />
          </div>
          <div style={{ fontSize: 'var(--font-lg)', fontWeight: 700, color: 'var(--text-primary)' }}>
            {reliabilityTier}
          </div>
          <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
            {averageRating ? `Incident Supervisor Rating: ${averageRating.toFixed(1)} / 5.0` : 'Pending initial mission evaluation'}
          </span>
        </Card>
      </div>

      {/* 2. READINESS & BREAKDOWN GRID */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-6)' }}>
        {/* Skills & Capability Distribution */}
        <Card>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 'var(--space-4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Zap size={18} color="var(--color-primary)" />
              <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700 }}>Operational Skill Coverage</h3>
            </div>
            <Badge variant="primary">{totalSkills} Total Skills</Badge>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: 'var(--space-3)',
                background: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                fontSize: 'var(--font-sm)'
              }}
            >
              <span style={{ color: 'var(--text-secondary)' }}>Verified High-Readiness Skills</span>
              <strong style={{ color: 'var(--color-success)' }}>{verifiedSkills}</strong>
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: 'var(--space-3)',
                background: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                fontSize: 'var(--font-sm)'
              }}
            >
              <span style={{ color: 'var(--text-secondary)' }}>Pending Verification</span>
              <strong style={{ color: 'var(--text-primary)' }}>{Math.max(0, totalSkills - verifiedSkills)}</strong>
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: 'var(--space-3)',
                background: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                fontSize: 'var(--font-sm)'
              }}
            >
              <span style={{ color: 'var(--text-secondary)' }}>Completed Training Drills</span>
              <strong style={{ color: 'var(--color-info)' }}>{completedTraining} ({trainingHours} hrs)</strong>
            </div>
          </div>
        </Card>

        {/* Community & Mutual Aid Preparedness */}
        <Card>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 'var(--space-4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <HeartHandshake size={18} color="var(--color-success)" />
              <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700 }}>Community Preparedness</h3>
            </div>
            <Badge variant="success">{totalActivities} Activities</Badge>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: 'var(--space-3)',
                background: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                fontSize: 'var(--font-sm)'
              }}
            >
              <span style={{ color: 'var(--text-secondary)' }}>Community Action Events Attended</span>
              <strong style={{ color: 'var(--text-primary)' }}>{totalActivities}</strong>
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: 'var(--space-3)',
                background: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                fontSize: 'var(--font-sm)'
              }}
            >
              <span style={{ color: 'var(--text-secondary)' }}>Community Service Hours</span>
              <strong style={{ color: 'var(--color-success)' }}>{communityHours} hrs</strong>
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: 'var(--space-3)',
                background: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                fontSize: 'var(--font-sm)'
              }}
            >
              <span style={{ color: 'var(--text-secondary)' }}>Account Standby Status</span>
              <Badge variant={analytics?.is_active ? 'success' : 'neutral'}>
                {analytics?.is_active ? 'Active Responder' : 'Inactive'}
              </Badge>
            </div>
          </div>
        </Card>
      </div>

      {/* 3. RECENT DEPLOYMENT HISTORY */}
      <Card>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 'var(--space-4)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Flame size={18} color="var(--color-critical)" />
            <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700 }}>Incident Deployment Log</h3>
          </div>
          <Badge variant={completedAssignments.length > 0 ? 'success' : 'neutral'}>
            {completedAssignments.length} Missions Completed
          </Badge>
        </div>

        {completedAssignments.length === 0 ? (
          <EmptyState
            icon={<Activity size={32} color="var(--text-muted)" />}
            title="No completed deployments yet"
            description="When Incident Command assigns and verifies your deployment in an active emergency, your response record will appear here."
          />
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {completedAssignments.map((asg) => (
              <div
                key={asg.id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: 'var(--space-3) var(--space-4)',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-subtle)',
                  flexWrap: 'wrap',
                  gap: 'var(--space-3)'
                }}
              >
                <div>
                  <h4 style={{ fontSize: 'var(--font-sm)', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '2px' }}>
                    {asg.emergencyTitle}
                  </h4>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                    <span>Role: <strong>{asg.skill}</strong></span>
                    {asg.emergencyLocation && (
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <MapPin size={12} color="var(--color-primary)" />
                        {asg.emergencyLocation}
                      </span>
                    )}
                  </div>
                </div>

                <Badge variant="success">Mission Verified</Badge>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

export default VolunteerAnalyticsPage;
