import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  MapPin,
  Map,
  Users,
  Clock,
  ChevronRight,
  Layers,
  Edit3,
  Trash2,
  AlertTriangle
} from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import EmergencyStatusBadge from './EmergencyStatusBadge';
import EmergencySeverityBadge from './EmergencySeverityBadge';

/**
 * Reusable Emergency Card Component
 * Formats emergency information with status, severity, requirements summary, and metadata.
 */
export const EmergencyCard = ({
  emergency,
  isAdmin = false,
  onEdit = null,
  onDelete = null,
  onStatusChange = null
}) => {
  const navigate = useNavigate();

  const handleViewDetails = () => {
    const detailUrl = isAdmin
      ? `/admin/emergencies/${emergency.id}`
      : `/volunteer/emergencies/${emergency.id}`;
    navigate(detailUrl);
  };

  const handleViewMap = () => {
    const mapUrl = isAdmin
      ? `/admin/emergencies/${emergency.id}?tab=map`
      : `/volunteer/emergencies/${emergency.id}?tab=map`;
    navigate(mapUrl);
  };

  const formattedCreated = emergency.createdTime
    ? new Date(emergency.createdTime).toLocaleDateString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    : 'Recently';

  const formattedUpdated = emergency.updatedTime
    ? new Date(emergency.updatedTime).toLocaleDateString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    : formattedCreated;

  const reqCount = emergency.requirements?.length || 0;

  return (
    <Card
      hoverable
      className="emergency-card"
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        padding: 'var(--space-5)',
        minWidth: 0,
        maxWidth: '100%',
        boxSizing: 'border-box',
        borderLeft: `4px solid ${
          emergency.severity === 'critical'
            ? 'var(--color-critical)'
            : emergency.severity === 'high'
            ? 'var(--color-primary)'
            : emergency.severity === 'medium'
            ? 'var(--color-info)'
            : 'var(--border-default)'
        }`
      }}
    >
      <div style={{ minWidth: 0, maxWidth: '100%', boxSizing: 'border-box' }}>
        {/* Top Badges & Meta */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 'var(--space-2)',
            marginBottom: 'var(--space-3)',
            flexWrap: 'wrap',
            minWidth: 0
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap', minWidth: 0 }}>
            <EmergencySeverityBadge severity={emergency.severity} />
            <EmergencyStatusBadge status={emergency.status} />
          </div>

          <div
            style={{
              fontSize: 'var(--font-xs)',
              color: 'var(--text-muted)',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              flexShrink: 0
            }}
          >
            <Clock size={12} />
            <span>Updated: {formattedUpdated}</span>
          </div>
        </div>

        {/* Title */}
        <h3
          style={{
            fontSize: '1.15rem',
            fontWeight: 700,
            color: 'var(--text-primary)',
            marginBottom: 'var(--space-2)',
            lineHeight: 1.35,
            cursor: 'pointer',
            minWidth: 0,
            overflowWrap: 'anywhere',
            wordBreak: 'break-word'
          }}
          onClick={handleViewDetails}
        >
          {emergency.title}
        </h3>

        {/* Location */}
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '6px',
            fontSize: 'var(--font-xs)',
            color: 'var(--color-primary)',
            marginBottom: 'var(--space-2)',
            minWidth: 0,
            maxWidth: '100%',
            boxSizing: 'border-box'
          }}
        >
          <MapPin size={13} style={{ flexShrink: 0 }} />
          <span style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {emergency.location}
          </span>
        </div>

        {/* Short Summary */}
        <p
          style={{
            fontSize: 'var(--font-xs)',
            color: 'var(--text-secondary)',
            lineHeight: 1.5,
            marginBottom: 'var(--space-3)',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
            minWidth: 0,
            overflowWrap: 'anywhere',
            wordBreak: 'break-word'
          }}
        >
          {emergency.description}
        </p>

        {/* Compact Status / Category Indicators */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 'var(--space-2)',
            marginBottom: 'var(--space-2)',
            fontSize: 'var(--font-xs)',
            flexWrap: 'wrap'
          }}
        >
          <span
            style={{
              padding: '2px 8px',
              borderRadius: 'var(--radius-sm)',
              background: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-secondary)'
            }}
          >
            <Users size={12} style={{ display: 'inline', marginRight: '4px', verticalAlign: '-1px' }} />
            {emergency.requiredVolunteers} Volunteers Required
          </span>

          {reqCount > 0 && (
            <span
              style={{
                padding: '2px 8px',
                borderRadius: 'var(--radius-sm)',
                background: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-secondary)'
              }}
            >
              <Layers size={12} style={{ display: 'inline', marginRight: '4px', verticalAlign: '-1px' }} />
              {reqCount} {reqCount === 1 ? 'Quota' : 'Quotas'}
            </span>
          )}
        </div>
      </div>

      {/* Action Footer with View Details */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderTop: '1px solid var(--border-subtle)',
          paddingTop: 'var(--space-3)',
          marginTop: 'var(--space-2)',
          gap: 'var(--space-2)',
          flexWrap: 'wrap',
          minWidth: 0,
          boxSizing: 'border-box'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)' }}>
          {isAdmin && onEdit && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => onEdit(emergency)}
              icon={<Edit3 size={13} />}
            >
              Edit
            </Button>
          )}

          {isAdmin && onDelete && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onDelete(emergency)}
              icon={<Trash2 size={13} color="var(--color-critical)" />}
              style={{ color: 'var(--color-critical)' }}
            >
              Delete
            </Button>
          )}

          <Button
            variant="ghost"
            size="sm"
            onClick={handleViewMap}
            icon={<Map size={13} />}
          >
            Map
          </Button>
        </div>

        <Button
          variant="primary"
          size="sm"
          onClick={handleViewDetails}
          endIcon={<ChevronRight size={14} />}
        >
          View Details
        </Button>
      </div>
    </Card>
  );
};

export default EmergencyCard;
