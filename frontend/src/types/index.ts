export type UserRole = 'admin' | 'issuer' | 'viewer' | 'recruiter';

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_login_at?: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface HealthResponse {
  status: string;
  database?: string;
}

export interface BlockchainStatusResponse {
  connected: boolean;
  network: string;
  chain_id: number;
  wallet_address: string;
  contract_address: string;
  wallet_is_authorized_issuer: boolean;
  contract_owner: string;
}

export interface CredentialFields {
  student_name: string | null;
  institution_name: string | null;
  degree: string | null;
  branch: string | null;
  certificate_number: string | null;
  graduation_year: number | null;
  skills_explicitly_mentioned: string[];
  extraction_status: Record<string, 'found' | 'not_found'>;
}

export interface TextExtractionDetails {
  character_count: number;
  extracted_text: string;
  truncated: boolean;
  ocr_recommended: boolean;
  ocr_used: boolean;
  ocr_pages_processed: number;
  extraction_method: 'native' | 'ocr';
}

export interface PdfMetadata {
  title: string | null;
  author: string | null;
  subject: string | null;
  keywords: string | null;
  creator: string | null;
  producer: string | null;
  creationDate: string | null;
  modDate: string | null;
  format: string | null;
}

export interface PdfValidationResult {
  valid: boolean;
  file_type: string;
  page_count: number;
  file_size_bytes: number;
  sha256: string;
  metadata: PdfMetadata;
  credential_fields: CredentialFields;
  text_extraction: TextExtractionDetails;
  message: string;
}

export interface BlockchainValidationResult {
  checked: boolean;
  valid: boolean | null;
  registered?: boolean | null;
  revoked?: boolean | null;
  issuer?: string | null;
  message: string;
}

export interface ValidateCredentialResponse {
  status: 'success' | 'error';
  filename: string;
  validation: PdfValidationResult;
  blockchain: BlockchainValidationResult;
}

export interface RegisterCredentialResponse {
  status: string;
  filename: string;
  sha256_hash: string;
  transaction_hash: string;
  message: string;
  db_persisted?: boolean;
}

export interface RevokeCredentialResponse {
  status: string;
  sha256_hash: string;
  transaction_hash: string;
  message: string;
  db_updated?: boolean;
}

export interface VerifyHashResponse {
  sha256_hash: string;
  registered: boolean;
  revoked: boolean;
  valid: boolean;
  issuer?: string | null;
  message: string;
  metadata_available?: boolean;
  metadata?: Record<string, any> | null;
}

export interface ExtractedSkill {
  name: string;
  category: string;
  evidence: string;
  evidence_type: 'explicit' | 'inferred';
}

export interface ExtractedProject {
  name: string;
  description: string;
  technologies: string[];
}

export interface SkillAnalysisData {
  skills: ExtractedSkill[];
  projects: ExtractedProject[];
  summary: string;
}

export interface SkillAnalysisResponse {
  status: string;
  analysis: SkillAnalysisData;
}

export interface CredentialHistoryItem {
  id: string;
  credential_hash: string;
  filename: string;
  issuer_user_id: string;
  issuer_name: string;
  network: string;
  chain_id: number;
  contract_address: string;
  registration_tx_hash: string;
  registered_at: string;
  revocation_tx_hash?: string | null;
  revoked_at?: string | null;
  revoked_by_user_id?: string | null;
  is_revoked: boolean;
  metadata?: Record<string, any>;
  source?: 'mongodb' | 'sepolia';
  registered?: boolean;
  valid?: boolean;
  issuer?: string | null;
  registration_block?: number;
}

export interface CredentialHistoryResponse {
  items: CredentialHistoryItem[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface SepoliaHistoryResponse extends CredentialHistoryResponse {
  network: string;
  chain_id: number;
  contract_address: string;
  from_block: number;
  to_block: number;
  issuer_activity: Array<{
    event: string;
    address: string;
    transaction_hash: string;
    block_number: number;
    timestamp: string;
  }>;
}

export interface DashboardStatistics {
  database: {
    total_registered: number;
    active_credentials: number;
    revoked_credentials: number;
  };
  users: {
    total_users: number;
  };
  blockchain: {
    connected: boolean;
    network: string;
    contract_address: string;
    wallet_is_authorized_issuer: boolean;
  };
}

export interface SessionActivity {
  id: string;
  type: 'verify' | 'register' | 'revoke' | 'skill_analysis' | 'profile';
  title: string;
  filename: string;
  status: 'success' | 'warning' | 'error';
  timestamp: Date;
  details: string;
  sha256?: string;
  txHash?: string;
}

export interface ProfilePersonalDetails {
  student_name: string | null;
  institution_name: string | null;
  degree: string | null;
  branch: string | null;
  certificate_number: string | null;
  graduation_year: number | null;
}

export interface ProfileCertificate {
  url: string;
  final_url?: string | null;
  filename?: string | null;
  status: 'verified' | 'revoked' | 'unregistered' | 'unavailable' | 'fetch_failed';
  message: string;
  sha256?: string | null;
  registered?: boolean | null;
  revoked?: boolean | null;
  valid?: boolean | null;
  issuer?: string | null;
  verified_at: string;
  preview_token?: string | null;
  metadata?: { pages?: number | null; title?: string | null };
}

export interface ResumeProfile {
  id: string;
  user_id: string;
  source_resume_hash: string;
  personal_details: ProfilePersonalDetails;
  explicit_skills: string[];
  ai_skill_analysis: SkillAnalysisData;
  certificates: ProfileCertificate[];
  warnings: string[];
  updated_at: string;
}

export interface ResumeProfileResponse {
  status: string;
  message: string;
  profile: ResumeProfile;
}

export type ActiveTab = 'overview' | 'verify' | 'register' | 'skills' | 'history' | 'profile' | 'admin';
