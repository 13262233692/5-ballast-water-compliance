export interface BallastTank {
  id: number;
  ship_id: number;
  ship_name?: string;
  tank_code: string;
  tank_name: string;
  tank_type: 'fore_peak' | 'after_peak' | 'double_bottom' | 'side' | 'topside' | 'other';
  capacity: number;
  current_volume?: number;
  location?: string;
  description?: string;
  status: 'normal' | 'maintenance' | 'disabled';
  created_at?: string;
  updated_at?: string;
}

export interface BallastTankCreate {
  ship_id: number;
  tank_code: string;
  tank_name: string;
  tank_type: 'fore_peak' | 'after_peak' | 'double_bottom' | 'side' | 'topside' | 'other';
  capacity: number;
  current_volume?: number;
  location?: string;
  description?: string;
  status?: 'normal' | 'maintenance' | 'disabled';
}

export interface BallastTankUpdate extends Partial<BallastTankCreate> {}

export interface BallastTankListResponse {
  items: BallastTank[];
  total: number;
  page: number;
  page_size: number;
}
