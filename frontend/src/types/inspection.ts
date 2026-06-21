export interface InspectionImage {
  id: number;
  sample_id: number;
  sample_code?: string;
  image_url: string;
  image_type: 'overview' | 'zoom' | 'fluorescence' | 'other';
  magnification?: string;
  captured_at?: string;
  file_size?: number;
  width?: number;
  height?: number;
  uploaded_by?: string;
  created_at?: string;
}

export interface InspectionTask {
  id: number;
  sample_id: number;
  sample_code?: string;
  voyage_id?: number;
  voyage_number?: string;
  ship_name?: string;
  task_code: string;
  task_type: 'automated' | 'manual';
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'reviewing';
  total_organisms?: number;
  viable_organisms?: number;
  zooplankton_count?: number;
  phytoplankton_count?: number;
  bacteria_count?: number;
  result?: 'pass' | 'fail' | 'pending';
  started_at?: string;
  completed_at?: string;
  reviewed_by?: string;
  review_comment?: string;
  created_at?: string;
  updated_at?: string;
}

export interface InspectionTaskCreate {
  sample_id: number;
  task_type: 'automated' | 'manual';
}

export interface InspectionReviewData {
  result: 'pass' | 'fail';
  review_comment: string;
  total_organisms?: number;
  viable_organisms?: number;
}

export interface InspectionImageListResponse {
  items: InspectionImage[];
  total: number;
  page: number;
  page_size: number;
}

export interface InspectionTaskListResponse {
  items: InspectionTask[];
  total: number;
  page: number;
  page_size: number;
}

export interface UploadResult {
  success: boolean;
  image_id?: number;
  image_url?: string;
  message?: string;
}
