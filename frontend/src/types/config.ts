export interface Port {
  id: number;
  port_code: string;
  port_name: string;
  country?: string;
  region?: string;
  longitude?: number;
  latitude?: number;
  is_whitelist: boolean;
  special_requirements?: string;
  created_at?: string;
  updated_at?: string;
}

export interface PortCreate {
  port_code: string;
  port_name: string;
  country?: string;
  region?: string;
  longitude?: number;
  latitude?: number;
  is_whitelist?: boolean;
  special_requirements?: string;
}

export interface PortUpdate extends Partial<PortCreate> {}

export interface PortListResponse {
  items: Port[];
  total: number;
  page: number;
  page_size: number;
}

export interface DischargeRule {
  id: number;
  rule_code: string;
  rule_name: string;
  rule_type: 'concentration' | 'volume' | 'exchange' | 'treatment';
  description?: string;
  standard_value: number;
  unit: string;
  organism_type?: string;
  size_range?: string;
  region?: string;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface DischargeRuleCreate {
  rule_code: string;
  rule_name: string;
  rule_type: 'concentration' | 'volume' | 'exchange' | 'treatment';
  description?: string;
  standard_value: number;
  unit: string;
  organism_type?: string;
  size_range?: string;
  region?: string;
  is_active?: boolean;
}

export interface DischargeRuleUpdate extends Partial<DischargeRuleCreate> {}

export interface DischargeRuleListResponse {
  items: DischargeRule[];
  total: number;
  page: number;
  page_size: number;
}

export interface ImportResult {
  success: boolean;
  total_count: number;
  success_count: number;
  failed_count: number;
  errors: string[];
}
