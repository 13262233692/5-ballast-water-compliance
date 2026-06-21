export interface Ship {
  id: number;
  name: string;
  imo_number: string;
  mmsi?: string;
  flag?: string;
  gross_tonnage?: number;
  ship_type?: string;
  built_year?: number;
  ballast_capacity?: number;
  operator?: string;
  status: 'active' | 'inactive' | 'maintenance';
  created_at?: string;
  updated_at?: string;
}

export interface ShipCreate {
  name: string;
  imo_number: string;
  mmsi?: string;
  flag?: string;
  gross_tonnage?: number;
  ship_type?: string;
  built_year?: number;
  ballast_capacity?: number;
  operator?: string;
  status?: 'active' | 'inactive' | 'maintenance';
}

export interface ShipUpdate extends Partial<ShipCreate> {}

export interface ShipListResponse {
  items: Ship[];
  total: number;
  page: number;
  page_size: number;
}
