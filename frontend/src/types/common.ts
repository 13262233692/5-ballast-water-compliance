export interface DashboardStats {
  total_ships: number;
  active_voyages: number;
  pending_inspections: number;
  compliance_rate: number;
  total_declarations: number;
  approved_declarations: number;
  total_samples: number;
  completed_tasks: number;
}

export interface RecentTask {
  id: number;
  task_code: string;
  ship_name: string;
  sample_code: string;
  status: string;
  created_at: string;
}

export interface ComplianceStatusData {
  compliant: number;
  non_compliant: number;
  pending: number;
}

export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

export interface ListResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
}
