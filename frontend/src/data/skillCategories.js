/**
 * Canonical Emergency & Disaster Skill Categories, Proficiency Levels, and Availability
 * Aligned 1-to-1 with backend app/utils/taxonomy.py and GET /api/skills/categories.
 */

export const SKILL_CATEGORIES = [
  'Medical & First Aid',
  'Search & Rescue',
  'Firefighting & Hazard Control',
  'Logistics & Transportation',
  'Technical, Electrical & Mechanics',
  'Shelter & Food Management',
  'Communications & IT',
  'Psychological & Community Support',
  'General Emergency Assistance'
];

export const CATEGORY_ALIASES = {
  'medical & first aid': 'Medical & First Aid',
  'medical & trauma care': 'Medical & First Aid',
  'medical & healthcare': 'Medical & First Aid',
  'medical': 'Medical & First Aid',
  'first aid': 'Medical & First Aid',
  'search & rescue': 'Search & Rescue',
  'search & rescue (sar)': 'Search & Rescue',
  'water & flood defense': 'Search & Rescue',
  'firefighting & hazard control': 'Firefighting & Hazard Control',
  'hazardous materials & safety': 'Firefighting & Hazard Control',
  'logistics & transportation': 'Logistics & Transportation',
  'logistics & supply distribution': 'Logistics & Transportation',
  'technical, electrical & mechanics': 'Technical, Electrical & Mechanics',
  'heavy equipment & operations': 'Technical, Electrical & Mechanics',
  'shelter & food management': 'Shelter & Food Management',
  'shelter management & food relief': 'Shelter & Food Management',
  'communications & it': 'Communications & IT',
  'emergency communications & radio': 'Communications & IT',
  'psychological & community support': 'Psychological & Community Support',
  'mental health & crisis counseling': 'Psychological & Community Support',
  'community outreach & evacuation': 'Psychological & Community Support',
  'general emergency assistance': 'General Emergency Assistance',
  'general emergency': 'General Emergency Assistance',
  'general': 'General Emergency Assistance',
  'incident command & coordination': 'General Emergency Assistance'
};

export const normalizeSkillCategory = (category) => {
  if (!category) return '';
  const cleaned = String(category).trim();
  return CATEGORY_ALIASES[cleaned.toLowerCase()] || cleaned;
};

/**
 * Strict Proficiency Levels (case-aligned with backend beginner/intermediate/advanced/expert)
 */
export const PROFICIENCY_LEVELS = [
  'Beginner',
  'Intermediate',
  'Advanced',
  'Expert'
];

/**
 * Canonical Availability Options aligned with backend SyncService & matching eligibility
 */
export const AVAILABILITY_OPTIONS = [
  'available',
  'busy',
  'unavailable'
];

export const AVAILABILITY_LABELS = {
  available: 'Available (Emergency Deployment)',
  busy: 'Busy (Limited / On-Call)',
  unavailable: 'Unavailable (Stand-Down)'
};

export const normalizeAvailability = (value) => {
  if (!value) return 'available';
  const cleaned = String(value).trim().toLowerCase();
  if (AVAILABILITY_OPTIONS.includes(cleaned)) return cleaned;
  if (cleaned.includes('unavailable') || cleaned.includes('stand-down') || cleaned.includes('offline')) {
    return 'unavailable';
  }
  if (cleaned.includes('busy') || cleaned.includes('on-call') || cleaned.includes('weekend') || cleaned.includes('drill') || cleaned.includes('evening')) {
    return 'busy';
  }
  return 'available';
};

/**
 * Transportation Options for Volunteer Profiles
 */
export const TRANSPORTATION_OPTIONS = [
  'Personal 4x4 / Off-Road Vehicle',
  'Standard Passenger Vehicle (Sedan / SUV)',
  'Light Truck / Van (Cargo Capacity)',
  'Motorcycle / Scooter',
  'Bicycle / e-Bike',
  'Public Transit / Carpool Only',
];

/**
 * Master Disaster & Emergency Skills Taxonomy
 * Official ontology defining capabilities, certification requirements, and verification standards.
 */
export const MASTER_SKILLS_TAXONOMY = [
  {
    id: 'sk-tax-01',
    title: 'Emergency Triage & Trauma Care',
    category: 'Medical & First Aid',
    description: 'Rapid START triage classification, severe hemorrhage control with tactical tourniquets, airway stabilization, and mass casualty intake.',
    proficiency: 'Expert',
    requiredCertifications: ['BLS / ACLS Healthcare Provider', 'EMT-Basic or Paramedic'],
    verificationCriteria: 'Active state medical license or verified American Heart Association registry transcript.',
    disasterScenarios: ['Mass Casualty', 'Earthquake', 'Flash Flood'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-02',
    title: 'Swift Water & Flood Rescue',
    category: 'Search & Rescue',
    description: 'Deployment of motorized inflatable rescue craft, high-line technical rope rigging, throw-bag retrieval, and turbulent river evacuation.',
    proficiency: 'Advanced',
    requiredCertifications: ['NFPA 1670 Swiftwater Technician', 'Rescue 3 SRT'],
    verificationCriteria: 'Accredited international rescue academy practical examination certificate.',
    disasterScenarios: ['River Surge', 'Dam Breach', 'Atmospheric Storm'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-03',
    title: 'Emergency Radio Mesh & Tactical Telecommunications',
    category: 'Communications & IT',
    description: 'Establishment of off-grid VHF/UHF amateur repeaters, LoRa emergency packet mesh networks, and Winlink disaster email systems without grid power.',
    proficiency: 'Intermediate',
    requiredCertifications: ['FCC Amateur Radio License (General/Extra)', 'ARRL ARES Level 2'],
    verificationCriteria: 'Federal Communications Commission Universal Licensing System callsign match.',
    disasterScenarios: ['Grid Blackout', 'Earthquake', 'Wildfire Telecom Severance'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-04',
    title: 'Urban Search & Canine Rescue (USAR)',
    category: 'Search & Rescue',
    description: 'Structural collapse void-space search, acoustic listening telemetry, disaster canine direction, and victim extrication coordination.',
    proficiency: 'Expert',
    requiredCertifications: ['FEMA USAR Specialist', 'NASAR SARTECH II'],
    verificationCriteria: 'National search and rescue association field certification and canine registry.',
    disasterScenarios: ['Earthquake', 'Structural Collapse', 'Tornado'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-05',
    title: 'Hazardous Materials Containment & Decon',
    category: 'Firefighting & Hazard Control',
    description: 'Chemical perimeter isolation, Level B/C encapsulated suit operations, containment boom deployment, and gross decontamination corridors.',
    proficiency: 'Advanced',
    requiredCertifications: ['OSHA HAZWOPER 40-hr', 'NFPA 472 Hazmat Operations'],
    verificationCriteria: 'Certified training academy course certificate and annual refresher documentation.',
    disasterScenarios: ['Chemical Spill', 'Train Derailment', 'Pipeline Leak'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-06',
    title: 'Disaster Relief Staging Logistics & Intake',
    category: 'Logistics & Transportation',
    description: 'Emergency supply chain staging, pallet manifest tracking, distribution point (POD) setup, and emergency freight intake operations.',
    proficiency: 'Intermediate',
    requiredCertifications: ['FEMA IS-26: Points of Distribution', 'OSHA Forklift Operator'],
    verificationCriteria: 'FEMA Emergency Management Institute credential and powered vehicle card.',
    disasterScenarios: ['Regional Evacuation', 'Hurricane Relief', 'Prolonged Outage'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-07',
    title: 'Mass Evacuation Shelter Operations',
    category: 'Shelter & Food Management',
    description: 'Congregate evacuee shelter registration, cot staging, ADA accessibility accommodations, sanitary food distribution, and family reunification.',
    proficiency: 'Intermediate',
    requiredCertifications: ['Red Cross Disaster Shelter Fundamentals', 'ServSafe Food Handler'],
    verificationCriteria: 'American Red Cross Disaster Services volunteer authorization transcript.',
    disasterScenarios: ['Wildfire Evacuation', 'Hurricane Landfall', 'Tsunami Warning'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-08',
    title: 'Crisis Psychological First Aid (PFA)',
    category: 'Psychological & Community Support',
    description: 'Acute psychological trauma support, survivor emotional grounding, bereavement guidance, and frontline responder debriefing sessions.',
    proficiency: 'Advanced',
    requiredCertifications: ['Psychological First Aid (PFA) NCTSN', 'Licensed Counselor / MSW'],
    verificationCriteria: 'State behavioral health licensing board or national PFA training certificate.',
    disasterScenarios: ['All-Hazards Trauma', 'Prolonged Displacement', 'Responder Fatigue'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-09',
    title: 'Incident Command System (ICS) Section Operations',
    category: 'General Emergency Assistance',
    description: 'Incident Action Plan (IAP) formulation, branch director oversight, operational period briefings, and unified command inter-agency liaison.',
    proficiency: 'Expert',
    requiredCertifications: ['FEMA ICS-100', 'FEMA ICS-200', 'FEMA ICS-300'],
    verificationCriteria: 'FEMA Emergency Management Institute official course completions.',
    disasterScenarios: ['Major Disaster Declaration', 'Multi-Jurisdictional Crisis'],
    status: 'Standardized'
  },
  {
    id: 'sk-tax-10',
    title: 'Heavy Equipment & Structural Shoring',
    category: 'Technical, Electrical & Mechanics',
    description: 'Operation of hydraulic excavators and skid-steers for debris clearance, timber T-shore and vertical shoring for compromised building envelopes.',
    proficiency: 'Advanced',
    requiredCertifications: ['State Commercial Operator License', 'FEMA Structural Collapse Shoring'],
    verificationCriteria: 'Department of Transportation heavy machinery certification and trade guild proof.',
    disasterScenarios: ['Earthquake Debris', 'Landslide', 'Structural Collapse'],
    status: 'Standardized'
  }
];

export default SKILL_CATEGORIES;
