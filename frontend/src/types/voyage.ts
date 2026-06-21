export interface Voyage {
  id: number;
  ship_id: number;
  ship_name?: string;
  voyage_number: string;
  departure_port: string;
  arrival_port: string;
  departure_time?: string;
  arrival_time?: string;
  status: 'planned' | 'in_progress' | 'completed' | 'cancelled';
  captain?: string;
  crew_count?: number;
  cargo_description?: string;
  ballast_volume?: number;
  created_at?: string;
  updated_at?: string;
}

export interface VoyageCreate {
  ship_id: number;
  voyage_number: string;
  departure_port: string;
  arrival_port: string;
  departure_time?: string;
  arrival_time?: string;
  status?: 'planned' | 'in_progress' | 'completed' | 'cancelled';
  captain?: string;
  crew_count?: number;
  cargo_description?: string;
  ballast_volume?: number;
}

export interface VoyageUpdate extends Partial<VoyageCreate> {}

export interface VoyageListResponse {
  items: Voyage[];
  total: number;
  page: number;
  page_size: number;
}
