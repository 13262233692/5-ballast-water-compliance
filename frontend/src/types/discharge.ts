export interface DischargeDeclaration {
  id: number;
  declaration_number: string;
  voyage_id: number;
  voyage_number?: string;
  ship_id?: number;
  ship_name?: string;
  imo_number?: string;
  discharge_port: string;
  discharge_time?: string;
  ballast_volume: number;
  discharge_method?: string;
  status: 'draft' | 'submitted' | 'approved' | 'rejected' | 'cancelled';
  compliance_result?: 'compliant' | 'non_compliant' | 'pending';
  compliance_score?: number;
  submission_time?: string;
  approval_time?: string;
  approver?: string;
  remarks?: string;
  created_at?: string;
  updated_at?: string;
}

export interface DischargeDeclarationCreate {
  voyage_id: number;
  discharge_port: string;
  discharge_time?: string;
  ballast_volume: number;
  discharge_method?: string;
  remarks?: string;
}

export interface DischargeDeclarationUpdate extends Partial<DischargeDeclarationCreate> {
  status?: 'draft' | 'submitted' | 'approved' | 'rejected' | 'cancelled';
}

export interface DischargeDeclarationListResponse {
  items: DischargeDeclaration[];
  total: number;
  page: number;
  page_size: number;
}

export interface ComplianceCheckResult {
  declaration_id: number;
  is_compliant: boolean;
  compliance_score: number;
  checks: ComplianceCheckItem[];
  summary?: string;
}

export interface ComplianceCheckItem {
  name: string;
  passed: boolean;
  description?: string;
  actual_value?: string;
  required_value?: string;
}
