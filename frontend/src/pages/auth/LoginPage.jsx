import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, ArrowLeft, KeyRound, Phone, Mail, Radio, CheckCircle, AlertCircle } from 'lucide-react';
import Input from '../../components/common/Input';
import Button from '../../components/common/Button';
import Modal from '../../components/common/Modal';
import { useAuth } from '../../context/AuthContext';
import authService from '../../services/authService';
import { ROLES } from '../../utils/roles';

export const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  // Credential Recovery Modal State
  const [isRecoveryOpen, setIsRecoveryOpen] = useState(false);
  const [recoveryEmail, setRecoveryEmail] = useState('');
  const [recoveryToken, setRecoveryToken] = useState('');
  const [recoveryNewPassword, setRecoveryNewPassword] = useState('');
  const [recoveryStep, setRecoveryStep] = useState('request'); // 'request' | 'confirm'
  const [isRecovering, setIsRecovering] = useState(false);
  const [recoveryError, setRecoveryError] = useState(null);
  const [recoverySuccess, setRecoverySuccess] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      // Authenticates with backend (role is determined by backend user record)
      const result = await login({ email, password });
      
      // Route user to appropriate application area based on backend-provided role
      if (result?.user?.role === ROLES.ADMIN) {
        navigate('/admin/dashboard');
      } else {
        navigate('/volunteer/dashboard');
      }
    } catch (err) {
      setErrorMessage(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleOpenRecovery = () => {
    setRecoveryEmail(email || '');
    setRecoveryToken('');
    setRecoveryNewPassword('');
    setRecoveryStep('request');
    setRecoveryError(null);
    setRecoverySuccess(null);
    setIsRecoveryOpen(true);
  };

  const handleRequestResetToken = async (e) => {
    e.preventDefault();
    if (!recoveryEmail.trim()) {
      setRecoveryError('Please enter your registered email address.');
      return;
    }

    setIsRecovering(true);
    setRecoveryError(null);
    setRecoverySuccess(null);

    try {
      const res = await authService.requestPasswordReset(recoveryEmail.trim());
      setRecoverySuccess(res.message);
      setRecoveryStep('confirm');
    } catch (err) {
      setRecoveryError(err.message || 'Could not initiate password reset.');
    } finally {
      setIsRecovering(false);
    }
  };

  const handlePasswordReset = async (e) => {
    e.preventDefault();
    if (!recoveryToken.trim() || !recoveryNewPassword.trim()) {
      setRecoveryError('Please provide both your single-use reset token and new password.');
      return;
    }
    if (recoveryNewPassword.length < 8) {
      setRecoveryError('New password must be at least 8 characters long.');
      return;
    }

    setIsRecovering(true);
    setRecoveryError(null);
    setRecoverySuccess(null);

    try {
      await authService.confirmPasswordReset({
        token: recoveryToken.trim(),
        newPassword: recoveryNewPassword
      });
      setRecoverySuccess('Password reset successfully! You can now sign in with your updated credentials.');
      if (recoveryEmail.trim()) setEmail(recoveryEmail.trim());
      setPassword(recoveryNewPassword);
    } catch (err) {
      setRecoveryError(err.message || 'Password reset request failed.');
    } finally {
      setIsRecovering(false);
    }
  };

  return (
    <div className="auth-page-container">
      <div className="auth-card">
        <div style={{ marginBottom: 'var(--space-4)' }}>
          <Link to="/" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
            <ArrowLeft size={14} /> Back to Public Home
          </Link>
        </div>

        <div className="auth-header">
          <img src="/logo.svg" alt="CSB Shield Logo" className="auth-logo" />
          <h2 style={{ fontSize: 'var(--font-2xl)' }}>Sign In to Skill Bank</h2>
          <p className="auth-subtitle">
            Disaster & Emergency Response Coordination
          </p>
        </div>

        {errorMessage && (
          <div
            style={{
              padding: 'var(--space-3)',
              borderRadius: 'var(--radius-md)',
              background: 'var(--badge-critical-bg)',
              border: '1px solid var(--badge-critical-border)',
              color: 'var(--badge-critical-text)',
              fontSize: 'var(--font-xs)',
              marginBottom: 'var(--space-4)'
            }}
          >
            {errorMessage}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <Input
            label="Email Address"
            id="login-email"
            type="email"
            required
            placeholder="responder@skillbank.org"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />

          <Input
            label="Password"
            id="login-password"
            type="password"
            required
            placeholder="••••••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 'var(--space-5)' }}>
            <button
              type="button"
              onClick={handleOpenRecovery}
              style={{
                background: 'none',
                border: 'none',
                padding: 0,
                fontSize: 'var(--font-xs)',
                color: 'var(--color-primary)',
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                textDecoration: 'underline'
              }}
            >
              Forgot credentials? Contact Incident Command
            </button>
          </div>

          <Button
            type="submit"
            variant="primary"
            size="lg"
            style={{ width: '100%' }}
            isLoading={isSubmitting}
            endIcon={<ArrowRight size={18} />}
          >
            Sign In to Console
          </Button>
        </form>

        <div style={{ textAlign: 'center', marginTop: 'var(--space-6)', fontSize: 'var(--font-sm)', color: 'var(--text-secondary)' }}>
          New emergency responder?{' '}
          <Link to="/register" style={{ fontWeight: 600 }}>
            Register as Volunteer
          </Link>
        </div>
      </div>

      {/* Credential Recovery & Incident Command Support Modal */}
      <Modal
        isOpen={isRecoveryOpen}
        onClose={() => setIsRecoveryOpen(false)}
        title="Verified Credential Recovery"
        maxWidth="540px"
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <p style={{ fontSize: 'var(--font-sm)', color: 'var(--text-secondary)', margin: 0 }}>
            Password recovery requires a verified, expiring single-use reset token (valid for 15 minutes). Request a token below or obtain one from Incident Command Dispatch.
          </p>

          <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
            <Button
              type="button"
              variant={recoveryStep === 'request' ? 'primary' : 'outline'}
              size="sm"
              onClick={() => { setRecoveryStep('request'); setRecoveryError(null); }}
            >
              1. Request Reset Token
            </Button>
            <Button
              type="button"
              variant={recoveryStep === 'confirm' ? 'primary' : 'outline'}
              size="sm"
              onClick={() => { setRecoveryStep('confirm'); setRecoveryError(null); }}
            >
              2. Enter Token & New Password
            </Button>
          </div>

          {recoverySuccess && (
            <div
              style={{
                padding: 'var(--space-3)',
                borderRadius: 'var(--radius-md)',
                background: 'rgba(34, 197, 94, 0.1)',
                border: '1px solid rgba(34, 197, 94, 0.3)',
                color: 'var(--color-success)',
                fontSize: 'var(--font-xs)',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
            >
              <CheckCircle size={16} />
              <span>{recoverySuccess}</span>
            </div>
          )}

          {recoveryError && (
            <div
              style={{
                padding: 'var(--space-3)',
                borderRadius: 'var(--radius-md)',
                background: 'var(--badge-critical-bg)',
                border: '1px solid var(--badge-critical-border)',
                color: 'var(--badge-critical-text)',
                fontSize: 'var(--font-xs)',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
            >
              <AlertCircle size={16} />
              <span>{recoveryError}</span>
            </div>
          )}

          {recoveryStep === 'request' ? (
            <form onSubmit={handleRequestResetToken} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <Input
                label="Registered Email Address"
                id="recovery-email"
                type="email"
                required
                placeholder="responder@skillbank.org"
                value={recoveryEmail}
                onChange={(e) => setRecoveryEmail(e.target.value)}
              />

              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
                <Button
                  type="submit"
                  variant="primary"
                  size="md"
                  isLoading={isRecovering}
                  icon={<KeyRound size={16} />}
                >
                  Request Reset Token
                </Button>
                <button
                  type="button"
                  onClick={() => {
                    setRecoveryError(null);
                    setRecoveryStep('confirm');
                  }}
                  style={{
                    background: 'none',
                    border: 'none',
                    padding: 0,
                    fontSize: 'var(--font-xs)',
                    color: 'var(--color-primary)',
                    cursor: 'pointer',
                    fontWeight: 600
                  }}
                >
                  Already have an admin-issued token?
                </button>
              </div>
            </form>
          ) : (
            <form onSubmit={handlePasswordReset} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <Input
                label="Single-Use Reset Token"
                id="recovery-token"
                type="text"
                required
                placeholder="Paste verified reset token"
                value={recoveryToken}
                onChange={(e) => setRecoveryToken(e.target.value)}
              />

              <Input
                label="New Password"
                id="recovery-password"
                type="password"
                required
                placeholder="Minimum 8 characters"
                value={recoveryNewPassword}
                onChange={(e) => setRecoveryNewPassword(e.target.value)}
              />

              <Button
                type="submit"
                variant="primary"
                size="md"
                isLoading={isRecovering}
                icon={<KeyRound size={16} />}
                style={{ alignSelf: 'flex-start' }}
              >
                Verify Token & Update Password
              </Button>
            </form>
          )}

          {/* Incident Command Dispatch Help Desk */}
          <div
            style={{
              marginTop: 'var(--space-2)',
              padding: 'var(--space-4)',
              background: 'var(--bg-surface-elevated)',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-subtle)',
              fontSize: 'var(--font-xs)'
            }}
          >
            <div style={{ fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Radio size={14} color="var(--color-primary)" />
              Incident Command Dispatch Support
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', color: 'var(--text-secondary)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Phone size={13} color="var(--color-primary)" />
                <span>24/7 Operations Desk: <strong>+1 (800) 555-RESP (7377)</strong></span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Mail size={13} color="var(--color-primary)" />
                <span>Dispatch Email: <strong>dispatch@skillbank.org</strong></span>
              </div>
            </div>
          </div>
        </div>
      </Modal>
    </div>
  );
};

export default LoginPage;

