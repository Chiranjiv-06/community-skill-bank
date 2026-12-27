import React from 'react';
import { BookOpen, Clock, ChevronRight } from 'lucide-react';
import Badge from '../common/Badge';
import Button from '../common/Button';

export const KnowledgeCard = ({ document, onSelect }) => {
  const {
    title,
    summary,
    category,
    disasterType,
    readingTime,
    priority
  } = document;

  const getPriorityBadge = (p) => {
    switch (p) {
      case 'critical':
        return <Badge variant="critical">Critical Protocol</Badge>;
      case 'high':
        return <Badge variant="warning">High Priority</Badge>;
      default:
        return null;
    }
  };

  return (
    <div
      className="card knowledge-listing-item"
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        padding: 'var(--space-4) var(--space-5)',
        border: priority === 'critical' ? '1px solid var(--color-critical-border)' : '1px solid var(--border-subtle)',
        borderLeft: priority === 'critical' ? '4px solid var(--color-critical)' : '4px solid var(--color-primary)',
        background: 'var(--bg-surface-elevated)',
        borderRadius: 'var(--radius-md)',
        boxShadow: 'var(--shadow-sm)',
        transition: 'border-color var(--transition-fast), box-shadow var(--transition-fast)',
        minWidth: 0,
        boxSizing: 'border-box'
      }}
    >
      <div>
        {/* Top Badges & Meta */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 'var(--space-2)',
            marginBottom: 'var(--space-2)',
            flexWrap: 'wrap'
          }}
        >
          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
            <Badge variant="primary">{category}</Badge>
            <Badge variant="neutral">{disasterType}</Badge>
            {getPriorityBadge(priority)}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
            <Clock size={12} />
            <span>{readingTime || '4 min read'}</span>
          </div>
        </div>

        {/* Title */}
        <h3
          style={{
            margin: '0 0 var(--space-2) 0',
            fontSize: 'var(--font-base)',
            fontWeight: 700,
            lineHeight: 1.4,
            color: 'var(--text-primary)'
          }}
        >
          {title}
        </h3>

        {/* Summary (Clean, concise) */}
        <p
          style={{
            margin: '0 0 var(--space-3) 0',
            fontSize: 'var(--font-xs)',
            color: 'var(--text-secondary)',
            lineHeight: 1.5,
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden'
          }}
        >
          {summary}
        </p>
      </div>

      {/* Footer with View Details Button */}
      <div
        style={{
          borderTop: '1px solid var(--border-subtle)',
          paddingTop: 'var(--space-3)',
          display: 'flex',
          justifyContent: 'flex-end',
          alignItems: 'center'
        }}
      >
        <Button
          variant="outline"
          size="sm"
          onClick={() => onSelect(document)}
          icon={<BookOpen size={14} />}
          endIcon={<ChevronRight size={14} />}
        >
          View Details
        </Button>
      </div>
    </div>
  );
};

export default KnowledgeCard;

