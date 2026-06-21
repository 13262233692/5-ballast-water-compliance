export interface Sample {
  id: number;
  voyage_id: number;
  voyage_number?: string;
  ship_id?: number;
  ship_name?: string;
  tank_id: number;
  tank_code?: string;
  tank_name?: string;
  sample_code: string;
  sample_type: 'intake' | 'discharge' | 'mid_voyage';
  sampling_time: string;
  sampling_location?: string;
  sampler?: string;
  temperature?: number;
  salinity?: number;
  ph?: number;
  turbidity?: number;
  dissolved_oxygen?: number;
  status: 'pending' | 'testing' | 'completed' | 'failed';
  remarks?: string;
  created_at?: string;
  updated_at?: string;
}

export interface SampleCreate {
  voyage_id: number;
  tank_id: number;
  sample_code: string;
  sample_type: 'intake' | 'discharge' | 'mid_voyage';
  sampling_time: string;
  sampling_location?: string;
  sampler?: string;
  temperature?: number;
  salinity?: number;
  ph?: number;
  turbidity?: number;
  dissolved_oxygen?: number;
  status?: 'pending' | 'testing' | 'completed' | 'failed';
  remarks?: string;
}

export interface SampleUpdate extends Partial<SampleCreate> {}

export interface SampleListResponse {
  items: Sample[];
  total: number;
  page: number;
  page_size: number;
}

export interface SampleMessageParseResult {
  success: boolean;
  sample_data?: Sample;
  errors?: string[];
  raw_message?: string;
}
