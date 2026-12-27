import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  User,
  MapPin,
  Clock,
  Edit3,
  Save,
  X,
  CheckCircle,
  AlertCircle,
  LocateFixed,
  Phone,
  Zap,
  CreditCard
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import Input from '../../components/common/Input';
import Select from '../../components/common/Select';
import Textarea from '../../components/common/Textarea';
import LoadingState from '../../components/states/LoadingState';
import { useAuth } from '../../context/AuthContext';
import userService from '../../services/userService';
import locationService from '../../services/locationService';
import { ROLE_LABELS, ROLE_BADGE_VARIANTS } from '../../utils/roles';
import { AVAILABILITY_OPTIONS, AVAILABILITY_LABELS, TRANSPORTATION_OPTIONS } from '../../data/skillCategories';

export const ProfilePage = () => {
  const { currentUser } = useAuth();
  const [profile, setProfile] = useState(null);
  const [formData, setFormData] = useState(null);
  const [isEditing, setIsEditing] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [errors, setErrors] = useState({});
  const [successMessage, setSuccessMessage] = useState(null);
  const [isDetectingLocation, setIsDetectingLocation] = useState(false);
  const [locationStatus, setLocationStatus] = useState(null);

  useEffect(() => {
    const loadProfile = async () => {
      setIsLoading(true);
      try {
        const data = await userService.getProfile(currentUser?.id);
        setProfile(data);
        setFormData(data);
      } catch (err) {
        console.error('[ProfilePage] Failed to load profile:', err);
      } finally {
        setIsLoading(false);
      }
    };

    loadProfile();
  }, [currentUser?.id]);

  const handleFieldChange = (field, value) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value
    }));
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: null }));
    }
  };

  const handleEmergencyContactChange = (field, value) => {
    setFormData((prev) => ({
      ...prev,
      emergencyContact: {
        ...prev.emergencyContact,
        [field]: value
      }
    }));
    if (errors[`emergency_${field}`]) {
      setErrors((prev) => ({ ...prev, [`emergency_${field}`]: null }));
    }
  };

  const validate = () => {
    const newErrors = {};

    if (!formData.fullName || formData.fullName.trim() === '') {
      newErrors.fullName = 'Full name is required.';
    }

    if (formData.maxTravelDistance !== '' && formData.maxTravelDistance !== undefined) {
      const dist = Number(formData.maxTravelDistance);
      if (isNaN(dist) || dist <= 0) {
        newErrors.maxTravelDistance = 'Maximum deployment radius must be a positive number.';
      }
    }

    if (formData.latitude !== '' && formData.latitude !== undefined && formData.latitude !== null) {
      const lat = Number(formData.latitude);
      if (isNaN(lat) || lat < -90 || lat > 90) {
        newErrors.latitude = 'Latitude must be between -90 and 90.';
      }
    }

    if (formData.longitude !== '' && formData.longitude !== undefined && formData.longitude !== null) {
      const lng = Number(formData.longitude);
      if (isNaN(lng) || lng < -180 || lng > 180) {
        newErrors.longitude = 'Longitude must be between -180 and 180.';
      }
    }

    if (formData.emergencyContact?.name && !formData.emergencyContact?.phone) {
      newErrors.emergency_phone = 'Phone number is required when emergency contact name is specified.';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setIsSaving(true);
    setSuccessMessage(null);
    try {
      const updated = await userService.updateProfile(currentUser?.id, formData);
      setProfile(updated);
      setFormData(updated);
      setIsEditing(false);
      setLocationStatus(null);
      setSuccessMessage('Volunteer operational profile updated successfully.');
      setTimeout(() => setSuccessMessage(null), 5000);
    } catch (err) {
      console.error('[ProfilePage] Error saving profile:', err);
      setErrors({ form: err.message || 'Failed to save profile changes.' });
    } finally {
      setIsSaving(false);
    }
  };

  const handleDetectLocation = () => {
    if (isDetectingLocation) return;

    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setLocationStatus({
        type: 'error',
        message: 'Geolocation is not supported by your browser.'
      });
      return;
    }

    setIsDetectingLocation(true);
    setLocationStatus({
      type: 'info',
      message: 'Requesting device GPS coordinates...'
    });

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const rawLat = position.coords.latitude;
        const rawLng = position.coords.longitude;
        const lat = Number(rawLat.toFixed(4));
        const lng = Number(rawLng.toFixed(4));

        setFormData((prev) => ({
          ...prev,
          latitude: lat,
          longitude: lng
        }));

        locationService.reverseGeocode(lat, lng).then((resolvedLoc) => {
          if (resolvedLoc) {
            setFormData((prev) => ({
              ...prev,
              location: resolvedLoc
            }));
          }
        }).catch(() => {});

        setErrors((prev) => ({
          ...prev,
          latitude: null,
          longitude: null
        }));

        setIsDetectingLocation(false);
        setLocationStatus({
          type: 'success',
          message: `Location detected: ${lat}, ${lng}`
        });
      },
      (error) => {
        setIsDetectingLocation(false);
        setLocationStatus({
          type: 'error',
          message: error.message || 'Unable to retrieve location coordinates.'
        });
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleCancel = () => {
    setFormData(profile);
    setErrors({});
    setIsEditing(false);
    setLocationStatus(null);
  };

  if (isLoading || !profile) {
    return <LoadingState message="Loading authenticated volunteer profile..." minHeight="400px" />;
  }

  const roleLabel = ROLE_LABELS[profile.role] || 'Community Volunteer';
  const badgeVariant = ROLE_BADGE_VARIANTS[profile.role] || 'badge-neutral';
  const initial = profile.fullName ? profile.fullName.charAt(0).toUpperCase() : 'V';

  return (
    <div style={{ maxWidth: '1150px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Page Header */}
      <PageHeader
        title="Volunteer Profile"
        subtitle="Manage your operational identity, response sector, readiness availability, and emergency contact credentials."
        icon={<User size={24} color="var(--color-primary)" />}
        actions={
          isEditing ? (
            <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
              <Button
                variant="secondary"
                size="md"
                onClick={handleCancel}
                icon={<X size={16} />}
                disabled={isSaving}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="md"
                onClick={handleSave}
                icon={<Save size={16} />}
                isLoading={isSaving}
              >
                Save Changes
              </Button>
            </div>
          ) : (
            <Button
              variant="primary"
              size="md"
              onClick={() => setIsEditing(true)}
              icon={<Edit3 size={16} />}
            >
              Edit Profile
            </Button>
          )
        }
      />

      {/* Success Notification */}
      {successMessage && (
        <div
          style={{
            padding: 'var(--space-4)',
            borderRadius: 'var(--radius-md)',
            background: 'var(--badge-success-bg)',
            border: '1px solid var(--badge-success-border)',
            color: 'var(--badge-success-text)',
            fontSize: 'var(--font-sm)',
            display: 'flex',
            alignItems: 'center',
            gap: 'var(--space-3)'
          }}
        >
          <CheckCircle size={18} color="var(--color-success)" />
          <span>{successMessage}</span>
        </div>
      )}

      {/* Form Error Toast */}
      {errors.form && (
        <div
          style={{
            padding: 'var(--space-4)',
            borderRadius: 'var(--radius-md)',
            background: 'var(--color-critical-bg)',
            border: '1px solid var(--color-critical-border)',
            color: 'var(--color-critical)',
            fontSize: 'var(--font-sm)',
            display: 'flex',
            alignItems: 'center',
            gap: 'var(--space-3)'
          }}
        >
          <AlertCircle size={18} />
          <span>{errors.form}</span>
        </div>
      )}

      {/* TWO-COLUMN COMMAND-CENTER LAYOUT */}
      <form onSubmit={handleSave}>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
            gap: 'var(--space-6)',
            alignItems: 'start'
          }}
        >
          {/* ============================================================== */}
          {/* LEFT COLUMN: IDENTITY & QUICK CREDENTIALS CARD                 */}
          {/* ============================================================== */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
            <Card style={{ padding: 'var(--space-6)', textAlign: 'center' }}>
              {/* Profile Avatar */}
              <div
                style={{
                  width: '88px',
                  height: '88px',
                  borderRadius: '50%',
                  background: 'linear-gradient(135deg, var(--color-primary), #ea580c)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto var(--space-4)',
                  fontSize: '2rem',
                  fontWeight: 700,
                  color: '#FFFFFF',
                  boxShadow: '0 4px 16px rgba(249, 115, 22, 0.35)'
                }}
              >
                {initial}
              </div>

              {/* Name & Role */}
              <h2 style={{ fontSize: 'var(--font-xl)', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
                {profile.fullName || 'Not specified'}
              </h2>
              <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block', marginBottom: 'var(--space-3)' }}>
                {profile.email}
              </span>

              {/* Compact Status Badges */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', justifyContent: 'center', marginBottom: 'var(--space-5)' }}>
                <Badge variant={badgeVariant}>
                  {roleLabel}
                </Badge>
                <Badge variant={profile.is_active ? 'success' : 'neutral'}>
                  {profile.is_active ? 'Active Responder' : 'Inactive'}
                </Badge>
                <Badge variant="success">
                  <CheckCircle size={12} />
                  <span>{profile.verification_status === 'verified' ? 'Verified Identity' : 'Pending Verification'}</span>
                </Badge>
              </div>

              {/* Identity & Registry Attributes */}
              <div
                style={{
                  textAlign: 'left',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 'var(--space-3)',
                  paddingTop: 'var(--space-4)',
                  borderTop: '1px solid var(--border-subtle)',
                  fontSize: 'var(--font-sm)'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>Registry User ID:</span>
                  <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--text-primary)' }}>
                    #{profile.id}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>Contact Phone:</span>
                  <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                    {profile.phone || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not provided</em>}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>Primary Sector:</span>
                  <span style={{ fontWeight: 600, color: 'var(--text-primary)', textAlign: 'right', maxWidth: '180px', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' }}>
                    {profile.location || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>Mobility Transport:</span>
                  <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                    {profile.transportation || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: 'var(--font-xs)' }}>Deployment Radius:</span>
                  <span style={{ fontWeight: 600, color: 'var(--color-primary)' }}>
                    {profile.maxTravelDistance ? `${profile.maxTravelDistance} km` : <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                  </span>
                </div>
              </div>

              {/* Skill Passport Quick Action */}
              <div style={{ marginTop: 'var(--space-5)', paddingTop: 'var(--space-4)', borderTop: '1px solid var(--border-subtle)' }}>
                <Link to="/volunteer/skill-passport" style={{ textDecoration: 'none' }}>
                  <Button variant="outline" size="sm" style={{ width: '100%' }} icon={<CreditCard size={15} />}>
                    Open Skill Passport
                  </Button>
                </Link>
              </div>
            </Card>

            {/* Quick Skills & Preparedness Overview */}
            <Card style={{ padding: 'var(--space-5)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 'var(--space-3)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Zap size={18} color="var(--color-primary)" />
                  <h4 style={{ fontSize: 'var(--font-sm)', fontWeight: 700, margin: 0 }}>Verified Credentials</h4>
                </div>
                <Link to="/volunteer/skills" style={{ fontSize: 'var(--font-xs)', color: 'var(--color-primary)', textDecoration: 'none' }}>
                  Manage Skills
                </Link>
              </div>
              <p style={{ fontSize: 'var(--font-xs)', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                Maintain verified skill endorsements and active certificates to rank higher in emergency mobilization.
              </p>
            </Card>
          </div>

          {/* ============================================================== */}
          {/* RIGHT COLUMN: DETAILED OPERATIONAL MODULES                     */}
          {/* ============================================================== */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
            {/* 1. OPERATIONAL BRIEF & BIOGRAPHY */}
            <Card style={{ padding: 'var(--space-6)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: 'var(--space-4)' }}>
                <User size={18} color="var(--color-primary)" />
                <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700, margin: 0 }}>Operational Brief & Biography</h3>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
                {isEditing ? (
                  <Input
                    label="Full Name"
                    required
                    value={formData.fullName}
                    error={errors.fullName}
                    onChange={(e) => handleFieldChange('fullName', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Full Name</span>
                    <strong style={{ fontSize: 'var(--font-base)', color: 'var(--text-primary)' }}>
                      {profile.fullName || 'Not specified'}
                    </strong>
                  </div>
                )}

                {isEditing ? (
                  <Textarea
                    label="Operational Biography / Brief"
                    rows={3}
                    placeholder="Brief background summary, community roles, and operational interests..."
                    value={formData.bio}
                    onChange={(e) => handleFieldChange('bio', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Operational Brief</span>
                    <p style={{ fontSize: 'var(--font-sm)', color: 'var(--text-secondary)', lineHeight: 1.6, margin: '2px 0 0 0' }}>
                      {profile.bio || <em style={{ color: 'var(--text-muted)' }}>Not provided</em>}
                    </p>
                  </div>
                )}

                {isEditing ? (
                  <Textarea
                    label="Disaster & Emergency Field Experience"
                    rows={3}
                    placeholder="Prior field missions, CERT training, relief activations, or emergency service history..."
                    value={formData.experience}
                    onChange={(e) => handleFieldChange('experience', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Field Response Experience</span>
                    <p style={{ fontSize: 'var(--font-sm)', color: 'var(--text-secondary)', lineHeight: 1.6, margin: '2px 0 0 0' }}>
                      {profile.experience || <em style={{ color: 'var(--text-muted)' }}>No prior disaster experience recorded.</em>}
                    </p>
                  </div>
                )}
              </div>
            </Card>

            {/* 2. RESPONSE SECTOR, MOBILITY & GPS COORDINATES */}
            <Card style={{ padding: 'var(--space-6)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: 'var(--space-4)' }}>
                <MapPin size={18} color="var(--color-primary)" />
                <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700, margin: 0 }}>Location, Mobility & Deployment Radius</h3>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 'var(--space-4)' }}>
                {isEditing ? (
                  <Input
                    label="Contact Phone"
                    placeholder="+1 (555) 000-0000"
                    value={formData.phone}
                    error={errors.phone}
                    onChange={(e) => handleFieldChange('phone', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Contact Phone</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.phone || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not provided</em>}
                    </strong>
                  </div>
                )}

                {isEditing ? (
                  <Input
                    label="Home Sector / Municipality Location"
                    placeholder="e.g. Ward 12, River District"
                    value={formData.location}
                    error={errors.location}
                    onChange={(e) => handleFieldChange('location', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Home Sector Location</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.location || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                    </strong>
                  </div>
                )}

                {isEditing ? (
                  <Select
                    label="Transportation Capability"
                    options={TRANSPORTATION_OPTIONS.map((opt) => ({ value: opt, label: opt }))}
                    value={formData.transportation}
                    onChange={(e) => handleFieldChange('transportation', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Transportation</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.transportation || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                    </strong>
                  </div>
                )}

                {isEditing ? (
                  <Input
                    label="Max Deployment Radius (km)"
                    type="number"
                    min="1"
                    max="500"
                    value={formData.maxTravelDistance}
                    error={errors.maxTravelDistance}
                    onChange={(e) => handleFieldChange('maxTravelDistance', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Max Deployment Radius</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.maxTravelDistance ? `${profile.maxTravelDistance} km` : <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                    </strong>
                  </div>
                )}
              </div>

              {/* Coordinates Section */}
              <div
                style={{
                  marginTop: 'var(--space-4)',
                  padding: 'var(--space-4)',
                  background: 'var(--bg-surface-elevated)',
                  borderRadius: 'var(--radius-md)',
                  border: '1px solid var(--border-subtle)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 'var(--space-3)'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', fontWeight: 600, color: 'var(--text-primary)', display: 'block' }}>
                      Deployment GPS Coordinates
                    </span>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
                      Used for proximity dispatch matching.
                    </span>
                  </div>

                  {isEditing && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      icon={<LocateFixed size={14} />}
                      onClick={handleDetectLocation}
                      disabled={isDetectingLocation}
                    >
                      {isDetectingLocation ? 'Detecting...' : 'Use Current Location'}
                    </Button>
                  )}
                </div>

                {locationStatus && (
                  <div
                    style={{
                      padding: '4px 8px',
                      borderRadius: 'var(--radius-sm)',
                      fontSize: '11px',
                      background: locationStatus.type === 'success' ? 'var(--badge-success-bg)' : 'var(--color-critical-bg)',
                      color: locationStatus.type === 'success' ? 'var(--badge-success-text)' : 'var(--color-critical)'
                    }}
                  >
                    {locationStatus.message}
                  </div>
                )}

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 'var(--space-3)' }}>
                  <div>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>Latitude</span>
                    {isEditing ? (
                      <Input
                        value={formData.latitude ?? ''}
                        placeholder="34.0522"
                        onChange={(e) => handleFieldChange('latitude', e.target.value)}
                        error={errors.latitude}
                        style={{ marginBottom: 0 }}
                      />
                    ) : (
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--font-xs)', color: 'var(--text-primary)' }}>
                        {profile.latitude !== null && profile.latitude !== undefined && profile.latitude !== '' ? profile.latitude : <em style={{ color: 'var(--text-muted)' }}>Not detected</em>}
                      </span>
                    )}
                  </div>

                  <div>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>Longitude</span>
                    {isEditing ? (
                      <Input
                        value={formData.longitude ?? ''}
                        placeholder="-118.2437"
                        onChange={(e) => handleFieldChange('longitude', e.target.value)}
                        error={errors.longitude}
                        style={{ marginBottom: 0 }}
                      />
                    ) : (
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--font-xs)', color: 'var(--text-primary)' }}>
                        {profile.longitude !== null && profile.longitude !== undefined && profile.longitude !== '' ? profile.longitude : <em style={{ color: 'var(--text-muted)' }}>Not detected</em>}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </Card>

            {/* 3. OPERATIONAL AVAILABILITY & READINESS */}
            <Card style={{ padding: 'var(--space-6)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: 'var(--space-4)' }}>
                <Clock size={18} color="var(--color-primary)" />
                <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700, margin: 0 }}>Operational Availability & Standby</h3>
              </div>

              {isEditing ? (
                <Select
                  label="Deployment Availability Status"
                  options={AVAILABILITY_OPTIONS.map((opt) => ({ value: opt, label: AVAILABILITY_LABELS[opt] || opt }))}
                  value={formData.availability}
                  onChange={(e) => handleFieldChange('availability', e.target.value)}
                />
              ) : (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: 'var(--space-3) var(--space-4)', background: 'var(--bg-surface-elevated)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Current Availability</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {AVAILABILITY_LABELS[profile.availability] || profile.availability || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not specified</em>}
                    </strong>
                  </div>
                  <Badge variant={profile.availability === 'unavailable' ? 'critical' : profile.availability === 'busy' ? 'warning' : 'success'}>
                    {profile.availability === 'unavailable' ? 'Stand-Down' : profile.availability === 'busy' ? 'Busy / On-Call' : 'Standby Ready'}
                  </Badge>
                </div>
              )}
            </Card>

            {/* 4. EMERGENCY CONTACT DETAILS */}
            <Card style={{ padding: 'var(--space-6)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: 'var(--space-4)' }}>
                <Phone size={18} color="var(--color-primary)" />
                <h3 style={{ fontSize: 'var(--font-base)', fontWeight: 700, margin: 0 }}>Emergency Contact Details</h3>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)' }}>
                {isEditing ? (
                  <Input
                    label="Contact Full Name"
                    placeholder="e.g. Jane Doe"
                    value={formData.emergencyContact?.name || ''}
                    onChange={(e) => handleEmergencyContactChange('name', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Emergency Contact Name</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.emergencyContact?.name || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not provided</em>}
                    </strong>
                  </div>
                )}

                {isEditing ? (
                  <Input
                    label="Emergency Phone"
                    placeholder="+1 (555) 000-0000"
                    value={formData.emergencyContact?.phone || ''}
                    error={errors.emergency_phone}
                    onChange={(e) => handleEmergencyContactChange('phone', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Emergency Phone</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.emergencyContact?.phone || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not provided</em>}
                    </strong>
                  </div>
                )}

                {isEditing ? (
                  <Input
                    label="Relationship"
                    placeholder="e.g. Spouse, Parent"
                    value={formData.emergencyContact?.relationship || ''}
                    onChange={(e) => handleEmergencyContactChange('relationship', e.target.value)}
                  />
                ) : (
                  <div>
                    <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)', display: 'block' }}>Relationship</span>
                    <strong style={{ fontSize: 'var(--font-sm)', color: 'var(--text-primary)' }}>
                      {profile.emergencyContact?.relationship || <em style={{ color: 'var(--text-muted)', fontWeight: 400 }}>Not provided</em>}
                    </strong>
                  </div>
                )}
              </div>
            </Card>
          </div>
        </div>
      </form>
    </div>
  );
};

export default ProfilePage;
